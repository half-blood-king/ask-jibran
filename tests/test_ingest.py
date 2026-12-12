from app.ingest import build_chunks, chunk_markdown

DOC = """# Title

First paragraph about Go.

## Part A

Alpha sentence one. Alpha sentence two.

Beta paragraph.

## Part B

Gamma paragraph.
"""


def test_headings_become_chunk_context():
    chunks = chunk_markdown("doc.md", DOC)
    assert [c.heading for c in chunks] == ["Title", "Part A", "Part B"]
    assert chunks[1].text == "Alpha sentence one. Alpha sentence two. Beta paragraph."


def test_chunk_ids_are_stable_and_unique():
    chunks = chunk_markdown("doc.md", DOC)
    ids = [c.id for c in chunks]
    assert ids == [f"doc.md#{i}" for i in range(len(chunks))]
    assert len(set(ids)) == len(ids)


def test_long_paragraph_is_split_with_overlap():
    words = [f"w{i}" for i in range(250)]
    chunks = chunk_markdown("long.md", "# H\n\n" + " ".join(words), max_words=100, overlap=20)
    assert len(chunks) >= 3
    assert all(len(c.text.split()) <= 100 for c in chunks)
    first, second = chunks[0].text.split(), chunks[1].text.split()
    assert first[-20:] == second[:20]


def test_empty_document_has_no_chunks():
    assert chunk_markdown("empty.md", "") == []


def test_real_knowledge_base_loads():
    chunks = build_chunks("data")
    assert len(chunks) > 10
    assert {c.source for c in chunks} >= {"experience.md", "skills.md", "education.md"}
