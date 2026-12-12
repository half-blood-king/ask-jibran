import urllib.error

import pytest

from app import llm
from app.config import Settings
from app.pipeline import Pipeline


def _only(monkeypatch, *providers):
    for name, env in llm.KEY_ENV.items():
        if name in providers:
            monkeypatch.setenv(env, "test-key")
        else:
            monkeypatch.delenv(env, raising=False)


@pytest.fixture()
def pipeline():
    return Pipeline(Settings(data_dir="data"))


def test_no_key_falls_back_to_extractive(pipeline, monkeypatch):
    for k in llm.KEY_ENV.values():
        monkeypatch.delenv(k, raising=False)
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "extractive" and out["citations"]


def test_llm_answer_is_used_when_it_cites_sources(pipeline, monkeypatch):
    _only(monkeypatch, "gemini")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: "He uses PostgreSQL and MongoDB [1].")
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "llm"
    assert out["answer"].startswith("He uses PostgreSQL")
    assert len(out["citations"]) == 1


def test_uncited_llm_answer_is_rejected(pipeline, monkeypatch):
    _only(monkeypatch, "gemini")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: "He likes databases a lot.")
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "extractive"


def test_out_of_range_citation_is_rejected(pipeline, monkeypatch):
    _only(monkeypatch, "gemini")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: "PostgreSQL [99].")
    assert pipeline.ask("Which databases has he used?")["mode"] == "extractive"


def test_api_error_falls_back(pipeline, monkeypatch):
    _only(monkeypatch, "gemini")

    def boom(*a, **k):
        raise urllib.error.HTTPError("u", 429, "rate", {}, None)

    monkeypatch.setattr(llm, "_call", boom)
    assert pipeline.ask("Which databases has he used?")["mode"] == "extractive"


def test_llm_not_called_when_abstaining(pipeline, monkeypatch):
    _only(monkeypatch, "gemini")
    called = []
    monkeypatch.setattr(llm, "_call", lambda *a, **k: called.append(1) or "x [1]")
    out = pipeline.ask("What is the population of Karachi?")
    assert out["abstained"] is True and not called


def test_prompt_contains_numbered_sources_only(pipeline):
    hits = pipeline.retriever.search("databases", 2)
    prompt = llm.build_prompt("Which databases?", hits)
    assert "[1]" in prompt and "[2]" in prompt and "Question: Which databases?" in prompt


def test_falls_through_providers_in_order(pipeline, monkeypatch):
    _only(monkeypatch, "gemini", "groq", "openrouter")
    calls = []

    def fake(provider, model, key, prompt, timeout):
        calls.append(provider)
        if provider == "gemini":
            raise urllib.error.HTTPError("u", 429, "rate", {}, None)
        if provider == "groq":
            return "No citation here."
        return "He uses PostgreSQL [1]."

    monkeypatch.setattr(llm, "_call", fake)
    out = pipeline.ask("Which databases has he used?")
    assert out["mode"] == "llm" and out["provider"] == "openrouter"
    assert calls[0] == "gemini" and "groq" in calls and calls[-1] == "openrouter"


def test_unknown_model_tries_next_model_then_works(pipeline, monkeypatch):
    _only(monkeypatch, "groq")
    seen = []

    def fake(provider, model, key, prompt, timeout):
        seen.append(model)
        if len(seen) == 1:
            raise urllib.error.HTTPError("u", 404, "no model", {}, None)
        return "PostgreSQL [1]."

    monkeypatch.setattr(llm, "_call", fake)
    out = pipeline.ask("Which databases has he used?")
    assert out["provider"] == "groq" and len(seen) == 2


def test_provider_reply_shape_openai_compatible(monkeypatch):
    class R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, *a):
            return b'{"choices":[{"message":{"content":"Hi [1]"}}]}'

    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **k: R())
    assert llm._call("groq", "m", "k", "p", 1.0) == "Hi [1]"
