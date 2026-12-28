from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from app.config import settings
from app.domain_taxonomy import RESEARCH_DOMAINS

_VOCAB_PATH = Path(__file__).resolve().parent / "vocab" / "academic_vocab.txt"
_PREFIX_LENGTH = 7
_CORPUS_CACHE_TTL_SECONDS = 300.0
_MAX_CORPUS_TERMS = 4000

# Matches quoted phrases, URLs, DOIs, hyphenated/alphanumeric words, numbers, or separators.
_SPAN_RE = re.compile(
    r'(?P<quoted>"[^"]*")'
    r"|(?P<url>https?://\S+|www\.\S+)"
    r"|(?P<doi>10\.\d{4,9}/\S+)"
    r"|(?P<token>[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)"
    r"|(?P<other>[^A-Za-z0-9\"]+)"
)
_ALPHA_WORD_RE = re.compile(r"^[A-Za-z]+$")
_CORPUS_TOKEN_RE = re.compile(r"[a-z]{4,}")


@dataclass(frozen=True)
class TokenCorrection:
    original: str
    suggested: str
    edit_distance: int
    confidence: float
    ambiguous: bool
    applied: bool
    reason: str
    alternatives: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "original": self.original,
            "suggested": self.suggested,
            "edit_distance": self.edit_distance,
            "confidence": round(self.confidence, 4),
            "ambiguous": self.ambiguous,
            "applied": self.applied,
            "reason": self.reason,
            "alternatives": list(self.alternatives),
        }


@dataclass(frozen=True)
class QueryCorrectionResult:
    original_query: str
    corrected_query: str
    effective_query: str
    has_correction: bool
    applied: bool
    confidence: float
    latency_ms: float
    token_corrections: list[TokenCorrection] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_query": self.original_query,
            "corrected_query": self.corrected_query,
            "effective_query": self.effective_query,
            "has_correction": self.has_correction,
            "applied": self.applied,
            "confidence": round(self.confidence, 4),
            "latency_ms": round(self.latency_ms, 3),
            "token_corrections": [tc.to_dict() for tc in self.token_corrections],
            "warnings": list(self.warnings),
        }


def damerau_levenshtein(a: str, b: str) -> int:
    """Compute Optimal String Alignment (restricted Damerau-Levenshtein) distance."""
    la, lb = len(a), len(b)
    if a == b:
        return 0
    if la == 0:
        return lb
    if lb == 0:
        return la

    # Use a compact 2D table (tokens are short query words).
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j

    for i in range(1, la + 1):
        ai = a[i - 1]
        for j in range(1, lb + 1):
            bj = b[j - 1]
            cost = 0 if ai == bj else 1
            best = min(
                dp[i - 1][j] + 1,       # deletion
                dp[i][j - 1] + 1,       # insertion
                dp[i - 1][j - 1] + cost # substitution
            )
            if i > 1 and j > 1 and ai == b[j - 2] and a[i - 2] == bj:
                best = min(best, dp[i - 2][j - 2] + 1)  # transposition
            dp[i][j] = best

    return dp[la][lb]


def _generate_deletes(word: str, max_distance: int) -> set[str]:
    """Generate delete variants up to max_distance for SymSpell indexing/lookup."""
    deletes: set[str] = set()
    queue: set[str] = {word}
    for _ in range(max_distance):
        next_queue: set[str] = set()
        for item in queue:
            if len(item) <= 1:
                continue
            for i in range(len(item)):
                variant = item[:i] + item[i + 1 :]
                if variant not in deletes:
                    deletes.add(variant)
                    next_queue.add(variant)
        queue = next_queue
    return deletes


def _preserve_case(original: str, corrected_lower: str) -> str:
    if original.isupper():
        return corrected_lower.upper()
    if original[:1].isupper() and original[1:].islower():
        return corrected_lower.capitalize()
    return corrected_lower


def _load_base_vocabulary() -> dict[str, int]:
    """Load base academic/English vocabulary, stopwords, and domain taxonomy terms."""
    vocab: dict[str, int] = {}

    if _VOCAB_PATH.exists():
        for raw_line in _VOCAB_PATH.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            word = parts[0].strip().lower()
            try:
                freq = int(parts[1])
            except ValueError:
                continue
            if word and _ALPHA_WORD_RE.match(word) and freq > 0:
                vocab[word] = max(vocab.get(word, 0), freq)

    # Ensure sklearn English stopwords are always recognised as valid words.
    for sw in ENGLISH_STOP_WORDS:
        if sw and _ALPHA_WORD_RE.match(sw):
            vocab[sw] = max(vocab.get(sw, 0), 50000)

    # Enrich deterministically from the curated ResearchRen domain taxonomy.
    for dom in RESEARCH_DOMAINS:
        text_blobs = [
            dom.get("name", ""),
            dom.get("description", ""),
            dom.get("openalex_label", ""),
            *(dom.get("subdomains") or []),
        ]
        for blob in text_blobs:
            for tok in _CORPUS_TOKEN_RE.findall(str(blob).lower()):
                vocab[tok] = max(vocab.get(tok, 0), 18000)

    return vocab


def _load_corpus_vocabulary(
    db_path: Path | str | None,
    min_doc_freq: int,
) -> dict[str, int]:
    """Load frequent, deduplicated academic terms from persisted SQLite papers.

    Controlled expansion:
    - Reads once per cache refresh window (never per token).
    - Requires a term to appear in >= min_doc_freq distinct papers.
    - Keeps only lowercase alphabetic tokens of length >= 4.
    - Never fails search if the database does not exist or is unreadable.
    """
    target = Path(db_path) if db_path is not None else settings.resolved_db_path
    if not target.exists():
        return {}

    doc_counts: Counter[str] = Counter()
    try:
        conn = sqlite3.connect(str(target), timeout=2.0)
        try:
            paper_rows = conn.execute(
                "SELECT title, abstract FROM papers LIMIT 2000"
            ).fetchall()
            for title, abstract in paper_rows:
                combined = f"{title or ''} {abstract or ''}".lower()
                unique_terms = set(_CORPUS_TOKEN_RE.findall(combined))
                for term in unique_terms:
                    doc_counts[term] += 1

            kw_rows = conn.execute(
                "SELECT keywords_json FROM search_results LIMIT 5000"
            ).fetchall()
            for (kw_json,) in kw_rows:
                if not kw_json:
                    continue
                try:
                    kws = json.loads(kw_json)
                except ValueError:
                    continue
                for kw in kws:
                    for term in _CORPUS_TOKEN_RE.findall(str(kw).lower()):
                        doc_counts[term] += 1
        finally:
            conn.close()
    except sqlite3.Error:
        return {}

    expanded: dict[str, int] = {}
    for term, count in doc_counts.most_common(_MAX_CORPUS_TERMS):
        if count >= max(2, min_doc_freq):
            # Keep corpus frequency moderate so common curated terms remain authoritative.
            expanded[term] = min(15000, 1000 + count * 250)
    return expanded


class SymSpellIndex:
    """Lightweight, thread-safe symmetric-delete spelling correction index."""

    def __init__(self, vocabulary: dict[str, int], max_edit_distance: int = 2) -> None:
        self.max_edit_distance = max(1, min(int(max_edit_distance), 2))
        self.words: dict[str, int] = dict(vocabulary)
        self.deletes: dict[str, list[str]] = defaultdict(list)
        self._build_index()

    def _build_index(self) -> None:
        for word in self.words:
            if len(word) < 3:
                continue
            prefix = word[:_PREFIX_LENGTH]
            for variant in _generate_deletes(prefix, self.max_edit_distance):
                self.deletes[variant].append(word)

    def lookup(self, word_lower: str, max_distance: int) -> list[tuple[str, int, int]]:
        """Return candidate tuples (word, edit_distance, frequency) sorted best-first."""
        if word_lower in self.words:
            return [(word_lower, 0, self.words[word_lower])]

        effective_max = min(max_distance, self.max_edit_distance)
        seen: set[str] = set()
        candidates: list[tuple[str, int, int]] = []

        prefix = word_lower[:_PREFIX_LENGTH]
        query_keys = {prefix} | _generate_deletes(prefix, effective_max)

        for key in query_keys:
            # Direct exact match on a deleted form (handles 1–2 extra chars in input)
            if key in self.words and key not in seen and len(word_lower) <= _PREFIX_LENGTH:
                seen.add(key)
                dist = damerau_levenshtein(word_lower, key)
                if dist <= effective_max:
                    candidates.append((key, dist, self.words[key]))

            for cand in self.deletes.get(key, ()):
                if cand in seen:
                    continue
                if abs(len(cand) - len(word_lower)) > effective_max:
                    continue
                seen.add(cand)
                dist = damerau_levenshtein(word_lower, cand)
                if dist <= effective_max:
                    candidates.append((cand, dist, self.words[cand]))

        candidates.sort(key=lambda item: (item[1], -item[2], item[0]))
        return candidates


_index_lock = threading.Lock()
_cached_index: SymSpellIndex | None = None
_cached_db_key: str = ""
_cached_built_at: float = 0.0
_cached_max_dist: int = 2
_cached_min_doc_freq: int = 2


def reset_query_correction_cache() -> None:
    """Clear the cached SymSpell index (useful for deterministic testing)."""
    global _cached_index, _cached_db_key, _cached_built_at
    with _index_lock:
        _cached_index = None
        _cached_db_key = ""
        _cached_built_at = 0.0


def _get_index(
    *,
    db_path: Path | str | None = None,
    max_edit_distance: int | None = None,
    min_doc_freq: int | None = None,
) -> SymSpellIndex:
    global _cached_index, _cached_db_key, _cached_built_at, _cached_max_dist, _cached_min_doc_freq

    eff_dist = (
        settings.query_correction_max_edit_distance
        if max_edit_distance is None
        else max_edit_distance
    )
    eff_min_df = (
        settings.query_correction_corpus_min_doc_freq
        if min_doc_freq is None
        else min_doc_freq
    )
    resolved_db = str(Path(db_path) if db_path is not None else settings.resolved_db_path)
    now = time.monotonic()

    with _index_lock:
        if (
            _cached_index is not None
            and _cached_db_key == resolved_db
            and _cached_max_dist == eff_dist
            and _cached_min_doc_freq == eff_min_df
            and (now - _cached_built_at) < _CORPUS_CACHE_TTL_SECONDS
        ):
            return _cached_index

        vocab = _load_base_vocabulary()
        corpus_vocab = _load_corpus_vocabulary(resolved_db, eff_min_df)
        for term, freq in corpus_vocab.items():
            # Base curated vocabulary frequencies always take precedence over corpus additions.
            if term not in vocab:
                vocab[term] = freq

        _cached_index = SymSpellIndex(vocab, max_edit_distance=eff_dist)
        _cached_db_key = resolved_db
        _cached_max_dist = eff_dist
        _cached_min_doc_freq = eff_min_df
        _cached_built_at = now
        return _cached_index


def _evaluate_word(
    word: str,
    *,
    index: SymSpellIndex,
    is_sentence_start: bool,
    min_confidence: float,
) -> tuple[str, TokenCorrection | None]:
    """Evaluate a single alphabetic word and return (replacement, metadata_or_none)."""
    word_lower = word.lower()

    # Preserve already-valid words immediately.
    if word_lower in index.words:
        return word, None

    # Preserve short tokens (<= 3 chars) and all-caps acronyms.
    if len(word_lower) < 4 or word.isupper():
        return word, None

    # Use conservative edit distance thresholds based on token length.
    allowed_dist = 1 if len(word_lower) < 6 else index.max_edit_distance
    candidates = index.lookup(word_lower, max_distance=allowed_dist)
    if not candidates:
        return word, None

    best_word, best_dist, best_freq = candidates[0]
    if best_dist == 0 or best_word == word_lower:
        return word, None

    # Extra caution for mid-sentence capitalized tokens (likely proper nouns / researcher names).
    is_proper_noun_like = (not is_sentence_start) and word[:1].isupper() and word[1:].islower()
    if is_proper_noun_like and best_dist > 1:
        return word, None

    # Check ambiguity against runner-up candidate at the same edit distance.
    alternatives = [c[0] for c in candidates[1:4]]
    ambiguous = False
    if len(candidates) >= 2:
        _, second_dist, second_freq = candidates[1]
        if second_dist == best_dist and best_freq < second_freq * 2.0:
            ambiguous = True

    # Heuristic confidence score grounded in edit distance, length ratio, frequency, and ambiguity.
    norm_edit = best_dist / max(len(word_lower), len(best_word))
    base_conf = 0.96 - (0.16 * (best_dist - 1)) - (0.35 * norm_edit)
    if best_freq >= 20000:
        base_conf += 0.06
    elif best_freq < 5000:
        base_conf -= 0.08
    if is_proper_noun_like:
        base_conf -= 0.22
    if ambiguous:
        base_conf = min(base_conf - 0.28, 0.55)

    confidence = max(0.0, min(1.0, base_conf))
    suggested = _preserve_case(word, best_word)

    # Do not surface wildly speculative distance-2 edits on low-frequency words.
    if best_dist >= 2 and best_freq < 10000 and confidence < min_confidence:
        return word, None

    should_apply = (not ambiguous) and (confidence >= min_confidence)
    if ambiguous:
        reason = f"Multiple plausible corrections found ({best_word}, {alternatives[0] if alternatives else ''})."
    elif should_apply:
        reason = f"Edit distance {best_dist} match to high-frequency academic/English term."
    else:
        reason = f"Low-confidence suggestion (edit distance {best_dist}); original preserved."

    tc = TokenCorrection(
        original=word,
        suggested=suggested,
        edit_distance=best_dist,
        confidence=confidence,
        ambiguous=ambiguous,
        applied=should_apply,
        reason=reason,
        alternatives=alternatives,
    )
    return (suggested if should_apply else word), tc


def correct_query(
    query: str,
    *,
    use_original: bool = False,
    enabled: bool | None = None,
    min_confidence: float | None = None,
    db_path: Path | str | None = None,
) -> QueryCorrectionResult:
    """Analyse an academic search query and produce safe, traceable typo corrections."""
    start = time.perf_counter()
    original_query = query if isinstance(query, str) else ""

    eff_enabled = settings.query_correction_enabled if enabled is None else enabled
    eff_min_conf = (
        settings.query_correction_min_confidence
        if min_confidence is None
        else min_confidence
    )

    if not eff_enabled or not original_query.strip():
        return QueryCorrectionResult(
            original_query=original_query,
            corrected_query=original_query,
            effective_query=original_query,
            has_correction=False,
            applied=False,
            confidence=1.0,
            latency_ms=(time.perf_counter() - start) * 1000.0,
        )

    index = _get_index(db_path=db_path)

    suggested_parts: list[str] = []
    applied_parts: list[str] = []
    token_corrections: list[TokenCorrection] = []
    warnings: list[str] = []
    seen_word = False

    for match in _SPAN_RE.finditer(original_query):
        kind = match.lastgroup
        raw_span = match.group(0)

        # Preserve quoted phrases, URLs, DOIs, and punctuation/whitespace verbatim.
        if kind in ("quoted", "url", "doi", "other"):
            suggested_parts.append(raw_span)
            applied_parts.append(raw_span)
            continue

        is_sentence_start = not seen_word
        seen_word = True

        # Preserve numeric tokens and mixed alphanumeric identifiers (e.g. GPT-4, v2, 3D, ResNet50).
        if any(ch.isdigit() for ch in raw_span):
            suggested_parts.append(raw_span)
            applied_parts.append(raw_span)
            continue

        # Hyphenated technical terminology: check each alphabetic part independently while keeping hyphens.
        if "-" in raw_span:
            subparts = raw_span.split("-")
            sub_sugg: list[str] = []
            sub_app: list[str] = []
            for sp_idx, sp in enumerate(subparts):
                if not sp or not _ALPHA_WORD_RE.match(sp):
                    sub_sugg.append(sp)
                    sub_app.append(sp)
                    continue
                repl, tc = _evaluate_word(
                    sp,
                    index=index,
                    is_sentence_start=(is_sentence_start and sp_idx == 0),
                    min_confidence=eff_min_conf,
                )
                if tc is not None:
                    token_corrections.append(tc)
                    sub_sugg.append(tc.suggested)
                    sub_app.append(repl)
                else:
                    sub_sugg.append(sp)
                    sub_app.append(sp)
            suggested_parts.append("-".join(sub_sugg))
            applied_parts.append("-".join(sub_app))
            continue

        if not _ALPHA_WORD_RE.match(raw_span):
            suggested_parts.append(raw_span)
            applied_parts.append(raw_span)
            continue

        repl, tc = _evaluate_word(
            raw_span,
            index=index,
            is_sentence_start=is_sentence_start,
            min_confidence=eff_min_conf,
        )
        if tc is not None:
            token_corrections.append(tc)
            suggested_parts.append(tc.suggested)
            applied_parts.append(repl)
        else:
            suggested_parts.append(raw_span)
            applied_parts.append(raw_span)

    corrected_query = "".join(suggested_parts)
    auto_applied_query = "".join(applied_parts)
    has_correction = len(token_corrections) > 0 and (corrected_query != original_query)
    any_auto_applied = any(tc.applied for tc in token_corrections)

    if use_original:
        effective_query = original_query
        applied = False
        if has_correction:
            warnings.append("Using your original query as requested.")
    elif any_auto_applied:
        effective_query = auto_applied_query
        applied = True
        warnings.append(
            f"Query spelling corrected from '{original_query}' to '{effective_query}'."
        )
    else:
        effective_query = original_query
        applied = False
        if has_correction:
            warnings.append(
                f"Possible spelling suggestion: '{corrected_query}' (original query preserved due to ambiguity or low confidence)."
            )

    overall_conf = (
        round(min(tc.confidence for tc in token_corrections), 4)
        if token_corrections
        else 1.0
    )

    return QueryCorrectionResult(
        original_query=original_query,
        corrected_query=corrected_query,
        effective_query=effective_query,
        has_correction=has_correction,
        applied=applied,
        confidence=overall_conf,
        latency_ms=(time.perf_counter() - start) * 1000.0,
        token_corrections=token_corrections,
        warnings=warnings,
    )
