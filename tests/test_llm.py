import urllib.error

import pytest

from app import llm
from app.config import Settings
from app.pipeline import Pipeline


@pytest.fixture()
def pipeline():
    return Pipeline(Settings(data_dir="data"))


def test_no_key_falls_back_to_extractive(pipeline, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "extractive" and out["citations"]


def test_llm_answer_is_used_when_it_cites_sources(pipeline, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: "He uses PostgreSQL and MongoDB [1].")
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "llm"
    assert out["answer"].startswith("He uses PostgreSQL")
    assert len(out["citations"]) == 1


def test_uncited_llm_answer_is_rejected(pipeline, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: "He likes databases a lot.")
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "extractive"


def test_out_of_range_citation_is_rejected(pipeline, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: "PostgreSQL [99].")
    assert pipeline.ask("Which databases has he used?")["mode"] == "extractive"


def test_api_error_falls_back(pipeline, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def boom(*a, **k):
        raise urllib.error.HTTPError("u", 429, "rate", {}, None)

    monkeypatch.setattr(llm, "_call", boom)
    assert pipeline.ask("Which databases has he used?")["mode"] == "extractive"


def test_llm_not_called_when_abstaining(pipeline, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    called = []
    monkeypatch.setattr(llm, "_call", lambda *a, **k: called.append(1) or "x [1]")
    out = pipeline.ask("What is the population of Karachi?")
    assert out["abstained"] is True and not called


def test_prompt_contains_numbered_sources_only(pipeline):
    hits = pipeline.retriever.search("databases", 2)
    prompt = llm.build_prompt("Which databases?", hits)
    assert "[1]" in prompt and "[2]" in prompt and "Question: Which databases?" in prompt
