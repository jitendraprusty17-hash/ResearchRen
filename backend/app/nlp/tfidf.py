from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer

from app.nlp.preprocess import build_paper_text, clean_text, tokenize

MAX_EXTRA_CORPUS_TEXTS = 2000


@dataclass(frozen=True)
class TfidfResult:
    vectorizer: TfidfVectorizer | None
    doc_matrix: csr_matrix | None
    query_vector: csr_matrix | None
    doc_texts: list[str]
    vocabulary_size: int


def vectorize_corpus_and_query(
    query: str | None,
    papers: list[dict[str, Any]],
    *,
    extra_corpus_texts: list[str] | None = None,
    ngram_range: tuple[int, int] = (1, 2),
    min_df: int = 1,
    max_df: float = 0.85,
    sublinear_tf: bool = True,
) -> TfidfResult:
    """Fit a single TfidfVectorizer on paper texts (+ optional corpus) and transform query."""
    doc_texts = [build_paper_text(paper) for paper in papers]
    if not papers:
        return TfidfResult(
            vectorizer=None,
            doc_matrix=None,
            query_vector=None,
            doc_texts=[],
            vocabulary_size=0,
        )

    fit_texts = list(doc_texts)
    if extra_corpus_texts:
        fit_texts.extend(extra_corpus_texts[:MAX_EXTRA_CORPUS_TEXTS])

    non_empty_docs = sum(1 for text in fit_texts if tokenize(text))
    if non_empty_docs == 0:
        return TfidfResult(
            vectorizer=None,
            doc_matrix=None,
            query_vector=None,
            doc_texts=doc_texts,
            vocabulary_size=0,
        )

    # Guard against scikit-learn ValueError when corpus is tiny (e.g., 1-3 docs with max_df < 1.0).
    effective_max_df: float = 1.0 if non_empty_docs <= 3 else max_df
    effective_min_df = min(min_df, non_empty_docs)

    vectorizer = TfidfVectorizer(
        analyzer="word",
        tokenizer=tokenize,
        preprocessor=None,
        lowercase=False,
        token_pattern=None,
        ngram_range=ngram_range,
        sublinear_tf=sublinear_tf,
        min_df=effective_min_df,
        max_df=effective_max_df,
    )

    try:
        vectorizer.fit(fit_texts)
    except ValueError:
        return TfidfResult(
            vectorizer=None,
            doc_matrix=None,
            query_vector=None,
            doc_texts=doc_texts,
            vocabulary_size=0,
        )

    doc_matrix = vectorizer.transform(doc_texts)
    query_vector = vectorizer.transform([clean_text(query)])

    return TfidfResult(
        vectorizer=vectorizer,
        doc_matrix=doc_matrix,
        query_vector=query_vector,
        doc_texts=doc_texts,
        vocabulary_size=len(vectorizer.vocabulary_),
    )
