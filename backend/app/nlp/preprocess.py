from __future__ import annotations

import html
import re
import unicodedata
from typing import Any

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

ACADEMIC_STOP_WORDS: frozenset[str] = frozenset(
    {
        "paper",
        "study",
        "propose",
        "proposed",
        "result",
        "results",
        "approach",
        "method",
        "methods",
        "using",
        "based",
    }
)

ALL_STOP_WORDS: frozenset[str] = frozenset(ENGLISH_STOP_WORDS) | ACADEMIC_STOP_WORDS

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
# Matches alphanumeric tokens and internal hyphens (e.g. tf-idf, bert-base, covid-19).
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_WHITESPACE_RE = re.compile(r"\s+")


def clean_text(text: str | None) -> str:
    """Normalise text for lexical NLP without destroying technical terms.

    What this does:
    - Handles None / non-string inputs safely (returns "").
    - Applies Unicode NFKC normalisation and HTML entity unescaping.
    - Strips HTML/JATS tags and URLs.
    - Converts to lowercase and collapses repeated whitespace.

    What this deliberately does NOT do:
    - Does not stem or lemmatise words, preserving acronyms and technical
      terms such as NLP, CNN, BERT, TF-IDF, and API.
    - Does not drop unfamiliar or domain-specific vocabulary.
    """
    if not isinstance(text, str) or not text.strip():
        return ""

    normalised = unicodedata.normalize("NFKC", text)
    normalised = html.unescape(normalised)
    normalised = _HTML_TAG_RE.sub(" ", normalised)
    normalised = _URL_RE.sub(" ", normalised)
    normalised = normalised.lower()
    normalised = _WHITESPACE_RE.sub(" ", normalised).strip()
    return normalised


def tokenize(text: str | None, *, remove_stopwords: bool = True) -> list[str]:
    """Tokenise cleaned text while preserving hyphenated and technical tokens."""
    cleaned = clean_text(text)
    if not cleaned:
        return []

    raw_tokens = _TOKEN_RE.findall(cleaned)
    tokens: list[str] = []
    for tok in raw_tokens:
        if len(tok) < 2:
            continue
        if remove_stopwords and tok in ALL_STOP_WORDS:
            continue
        tokens.append(tok)
    return tokens


def build_paper_text(paper: dict[str, Any]) -> str:
    """Construct the lexical text basis from a paper's title and abstract."""
    raw_title = paper.get("title")
    raw_abstract = paper.get("abstract")

    title = raw_title.strip() if isinstance(raw_title, str) else ""
    abstract = raw_abstract.strip() if isinstance(raw_abstract, str) else ""

    if title and abstract:
        return f"{title}. {abstract}"
    if title:
        return title
    if abstract:
        return abstract
    return ""
