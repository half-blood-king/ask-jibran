import pytest

from app.ingest import Chunk
from app.retrieval import make_retriever

CHUNKS = [
    Chunk("a#0", "a.md", "Databases", "PostgreSQL and MongoDB are used for storage and indexing."),
    Chunk("a#1", "a.md", "Cloud", "Kubernetes and Terraform deploy services on AWS."),
    Chunk("a#2", "a.md", "Frontend", "Next.js and React build the user interface."),
    Chunk("a#3", "a.md", "Testing", "Playwright and SonarQube check quality on every change."),
    Chunk("a#4", "a.md", "Mentoring", "He mentored junior developers and ran code reviews."),
]


@pytest.mark.parametrize("kind", ["tfidf", "lsa", "hybrid"])
def test_obvious_query_ranks_the_right_chunk_first(kind):
    hits = make_retriever(kind, CHUNKS).search("Which tool deploys on AWS with Terraform?", 3)
    assert hits[0].chunk.id == "a#1"


@pytest.mark.parametrize("kind", ["tfidf", "lsa", "hybrid"])
def test_query_with_no_overlap_returns_nothing_or_low_scores(kind):
    hits = make_retriever(kind, CHUNKS).search("zebra giraffe", 3)
    assert all(h.score < 0.08 for h in hits)


def test_unknown_retriever_is_rejected():
    with pytest.raises(ValueError):
        make_retriever("bm25", CHUNKS)


def test_empty_index_is_rejected():
    with pytest.raises(ValueError):
        make_retriever("tfidf", [])
