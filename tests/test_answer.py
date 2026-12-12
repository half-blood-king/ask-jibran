from app.answer import ABSTAIN_TEXT, build_answer
from app.ingest import Chunk
from app.retrieval import Hit


def hit(text, score=0.5, heading="H", cid="a#0"):
    return Hit(Chunk(cid, "a.md", heading, text), score)


def test_abstains_without_hits():
    a = build_answer("anything", [])
    assert a.abstained and a.text == ABSTAIN_TEXT and a.citations == []


def test_abstains_below_threshold():
    assert build_answer("kafka backfill", [hit("Kafka backfill worked.", score=0.01)], min_score=0.08).abstained


def test_answer_cites_the_chunk_it_used():
    hits = [hit("He cut latency by 35 percent. He likes tea.", cid="a#7", heading="Results")]
    a = build_answer("How much latency was cut?", hits)
    assert not a.abstained
    assert "35 percent" in a.text and "tea" not in a.text
    assert a.citations[0]["id"] == "a#7" and a.citations[0]["heading"] == "Results"


def test_heading_words_count_toward_matching():
    hits = [hit("Jibran built WordPress sites.", heading="Zedmetric")]
    assert not build_answer("Tell me about Zedmetric", hits).abstained


def test_sentences_keep_source_order():
    hits = [hit("Alpha matches query. Beta also matches query. Gamma matches query too.")]
    a = build_answer("query matches", hits, max_sentences=3)
    assert a.text.index("Alpha") < a.text.index("Beta") < a.text.index("Gamma")


def test_low_coverage_question_abstains():
    from app.config import Settings
    from app.pipeline import Pipeline

    p = Pipeline(Settings(data_dir="data"))
    out = p.ask("Can you recommend a restaurant in Lahore?")
    assert out["abstained"] is True
    ok = p.ask("Which databases has he used?")
    assert ok["abstained"] is False and ok["citations"]
