"""Sparse (TF-IDF), dense (LSA) and hybrid retrieval with reciprocal rank fusion.

The dense side uses latent semantic analysis (TruncatedSVD over TF-IDF) so the
project runs with no model downloads and no API keys. The Retriever interface is
the swap point for pgvector or a hosted embedding model.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from .ingest import Chunk


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float  # cosine similarity of the best-matching retriever, 0..1


class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[Hit]: ...


def _doc_text(c: Chunk) -> str:
    return f"{c.heading}. {c.text}"


class TfidfRetriever:
    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("no chunks to index")
        self.chunks = chunks
        self.vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.matrix = self.vec.fit_transform([_doc_text(c) for c in chunks])

    def scores(self, query: str) -> np.ndarray:
        q = self.vec.transform([query])
        return (self.matrix @ q.T).toarray().ravel()

    def search(self, query: str, k: int = 4) -> list[Hit]:
        s = self.scores(query)
        order = np.argsort(-s)[:k]
        return [Hit(self.chunks[i], float(s[i])) for i in order if s[i] > 0]


class LsaRetriever:
    def __init__(self, chunks: list[Chunk], components: int = 24):
        if not chunks:
            raise ValueError("no chunks to index")
        self.chunks = chunks
        self.vec = TfidfVectorizer(sublinear_tf=True, stop_words="english")
        tfidf = self.vec.fit_transform([_doc_text(c) for c in chunks])
        n_comp = max(1, min(components, tfidf.shape[0] - 1, tfidf.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=n_comp, random_state=0)
        self.matrix = normalize(self.svd.fit_transform(tfidf))

    def scores(self, query: str) -> np.ndarray:
        q = normalize(self.svd.transform(self.vec.transform([query])))
        return np.clip(self.matrix @ q.ravel(), 0.0, 1.0)

    def search(self, query: str, k: int = 4) -> list[Hit]:
        s = self.scores(query)
        order = np.argsort(-s)[:k]
        return [Hit(self.chunks[i], float(s[i])) for i in order if s[i] > 0]


class HybridRetriever:
    """Reciprocal rank fusion of TF-IDF and LSA rankings.

    Fusion decides the order. The reported score is the sparse cosine, because the
    dense score is noisy for short queries and the abstention threshold needs a
    signal that is 0 when no query term appears in the corpus.
    """

    def __init__(self, chunks: list[Chunk], rrf_k: int = 60):
        self.chunks = chunks
        self.sparse = TfidfRetriever(chunks)
        self.dense = LsaRetriever(chunks)
        self.rrf_k = rrf_k

    def search(self, query: str, k: int = 4) -> list[Hit]:
        sparse = self.sparse.scores(query)
        if not np.any(sparse > 0):
            return []
        dense = self.dense.scores(query)
        fused = np.zeros(len(self.chunks))
        for scores in (sparse, dense):
            ranks = np.argsort(np.argsort(-scores))
            fused += 1.0 / (self.rrf_k + ranks + 1)
        order = np.argsort(-fused)[:k]
        return [Hit(self.chunks[i], float(sparse[i])) for i in order]


def make_retriever(kind: str, chunks: list[Chunk]) -> Retriever:
    kinds = {"tfidf": TfidfRetriever, "lsa": LsaRetriever, "hybrid": HybridRetriever}
    if kind not in kinds:
        raise ValueError(f"unknown retriever {kind!r}; choose from {sorted(kinds)}")
    return kinds[kind](chunks)
