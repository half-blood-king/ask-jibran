# Ask Jibran

A small question-answering service that answers only from a personal knowledge base (`data/*.md`), cites the passages it used, and says "I don't have that" when the evidence is weak. It runs fully offline: no API keys, no model downloads, no database.

It is a retrieval-augmented generation (RAG) project in miniature, built to show the parts that matter in production: chunking, retrieval, guardrails, abstention, tracing, an evaluation harness and tests.

> **Status:** the retrieval, guardrails, API and tests are implemented and tested. Answers are *extractive* (the service returns the most relevant sentences, with citations) rather than written by an LLM. See [Roadmap](#roadmap).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.server:create_app --factory --port 8000
```

Open http://localhost:8000, or:

```bash
curl -s -X POST localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question": "What was the result of the Kafka backfill?"}'
```

```json
{
  "answer": "When sign-up data was missing for users who left onboarding after sign-up, Jibran backfilled it into Iterable through Kafka. The re-engagement campaigns brought about 17 percent of those users back to the platform. He is currently running an experiment on per-country billing to measure its effect on revenue; the result is not in yet.",
  "abstained": false,
  "blocked": null,
  "citations": [
    {
      "id": "experience.md#3",
      "source": "experience.md",
      "heading": "Kafka backfill and re-engagement",
      "score": 0.272
    },
    {
      "id": "experience.md#2",
      "source": "experience.md",
      "heading": "Growth team",
      "score": 0.066
    }
  ],
  "latency_ms": 1.5
}
```

Run the tests and the evaluation:

```bash
python -m pytest -q          # 54 tests
python -m eval.run_eval      # retrieval quality, golden and held-out sets
```

## How it works

```
question
   |
   v
[guardrails: length, control chars, injection, personal-detail and opinion requests] --blocked--> refusal
   |
   v
[query expansion: small domain glossary]
   |
   v
[retrieval: TF-IDF + LSA, fused with reciprocal rank fusion] --no evidence--> abstain
   |
   v
[extractive answer: best sentences + citations] --> [output redaction: phones, national IDs]
   |
   v
JSON response + one trace line (per-stage timings)
```

| Part | File | What it does |
|---|---|---|
| Ingestion | `app/ingest.py` | Heading-aware chunks (about 90 words) with overlap on long paragraphs |
| Retrieval | `app/retrieval.py` | TF-IDF, LSA (dense, no downloads) and hybrid fusion behind one `Retriever` interface |
| Query expansion | `app/expand.py` | Glossary that bridges vocabulary gaps ("databases" to "PostgreSQL, MongoDB") |
| Answering | `app/answer.py` | Picks sentences by overlap with the question, cites chunks, abstains below a threshold |
| Guardrails | `app/guardrails.py` | Input checks (length, injection, personal-detail and opinion requests) and output redaction |
| Tracing | `app/tracing.py` | JSON log line per request with `guard`, `retrieve`, `answer` timings |
| API | `app/server.py` | Starlette app, sliding-window rate limiter, one-page UI |

## Evaluation

`eval/golden.yaml`, `eval/heldout.yaml` and `eval/heldout2.yaml` hold questions with the phrase a correct retrieval must contain, plus out-of-scope questions that must be refused. Metrics: hit@4 (is the expected phrase in the top 4 chunks), MRR, the share of answerable questions that get an answer, and the share of out-of-scope questions that are refused (by the input guard, the score floor or the coverage rule).

| Set | Questions | hit@4 | MRR | Answered | Out of scope refused |
|---|---|---|---|---|---|
| golden (tuned on) | 18 + 6 | 1.00 | 0.94 | 1.00 | 1.00 |
| heldout (used to fix failures) | 11 + 4 | 0.91 | 0.82 | 1.00 | 1.00 |
| heldout2 (never tuned on) | 12 + 6 | 0.83 | 0.67 | 0.75 | 0.83 |

Hybrid retriever shown. **Read these honestly.**

- The glossary and the coverage rule were tuned on golden, and the failures in heldout were then fixed, so those two rows are optimistic. **heldout2 was written afterwards and is the realistic row.**
- The corpus is 27 chunks, so the three retrievers score almost the same. Do not read the table as "hybrid is best".
- The coverage rule (refuse when fewer than 40 percent of the question's topical words appear in the retrieved evidence; words the glossary bridges count as covered) trades recall for precision. At 0.6 every out-of-scope question in heldout2 is refused, but only 7 of 12 answerable ones are answered.
- Known failures on heldout2: "message broker" does not map to Kafka, "employs" does not map to CodingCops, and "how fast ... page loads" misses the "under 20 seconds" sentence. A vocabulary-bridging step (real embeddings) is the proper fix, see the roadmap.

## LLM step (optional)

Retrieval, guardrails and the coverage rule decide whether to answer. Only then does `app/llm.py` try to rewrite the retrieved passages into a short answer with a free-tier model, using the numbered passages as the only source and requiring a citation like [1] on each sentence. Providers are tried in order, each only if its key is set: Gemini (`GEMINI_API_KEY`), Groq (`GROQ_API_KEY`), OpenRouter (`OPENROUTER_API_KEY`). A provider is skipped on a rate limit, timeout, auth error or an uncited reply, and the next one is tried; a total time budget of 7 seconds keeps it inside a serverless limit. If none succeeds, the extractive answer is returned, so the API never breaks because of a provider.

The response fields `mode` (`llm` or `extractive`) and `provider` say which path produced the answer. Keys are read from the environment and never stored in the repo. Models can be overridden with `GEMINI_MODEL`, `GROQ_MODEL` and `OPENROUTER_MODEL`; set `USE_LLM=false` to disable the step. The eval harness measures retrieval and abstention only; it does not grade LLM-written text.

## Guardrails

- **Prompt injection:** common override patterns ("ignore previous instructions", "reveal the system prompt", "you are now...") are refused. Pattern matching is a first line of defence, not a complete one.
- **Abstention:** no answer when retrieval finds no evidence above `MIN_SCORE`, or when too few of the question's topical words appear in the evidence (`MIN_COVERAGE`).
- **Personal details and opinions:** requests for phone, ID or address details, and "best/favourite/recommend" questions, are refused.
- **Redaction:** phone numbers and national-ID-shaped numbers are masked in output.
- **Rate limiting:** 30 requests per minute per client by default.
- **Scope:** the service can only quote what is in `data/`. Review those files before publishing; do not put private data in them.

## Make it yours

Replace the files in `data/` with your own markdown (use `#` and `##` headings; one topic per section), adjust `GLOSSARY` in `app/expand.py` for your vocabulary, add questions to `eval/golden.yaml`, and re-run `python -m eval.run_eval`.

## Configuration

Environment variables (see `.env.example`): `DATA_DIR`, `TOP_K`, `MIN_SCORE`, `MIN_COVERAGE`, `USE_LLM`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, model overrides, `MAX_QUESTION_CHARS`, `REDACT_PHONES`, `RATE_LIMIT_PER_MINUTE`, `RETRIEVER` (`tfidf`, `lsa` or `hybrid`).

## Roadmap

- [ ] Replace LSA with real embeddings stored in PostgreSQL with pgvector (the `Retriever` interface is the swap point).
- [x] Generate answers with an LLM constrained to the retrieved chunks (citation required, extractive fallback).
- [ ] Check that each cited claim is actually supported by its source, and add LLM-answer evaluation.
- [x] Abstention rule based on how much of the question the evidence covers.
- [ ] Larger held-out set (heldout2 has only 12 + 6 questions).
- [x] Live demo: https://ask-jibran-psi.vercel.app (Vercel free tier; the first request after idle can be slow).

Design notes and trade-offs are in [`docs/DESIGN.md`](docs/DESIGN.md).

## License

MIT
