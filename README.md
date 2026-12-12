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
python -m pytest -q          # 42 tests
python -m eval.run_eval      # retrieval quality, golden and held-out sets
```

## How it works

```
question
   |
   v
[guardrails: length, control chars, prompt-injection patterns] --blocked--> refusal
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
| Guardrails | `app/guardrails.py` | Input checks and output redaction (pure functions) |
| Tracing | `app/tracing.py` | JSON log line per request with `guard`, `retrieve`, `answer` timings |
| API | `app/server.py` | Starlette app, sliding-window rate limiter, one-page UI |

## Evaluation

`eval/golden.yaml` and `eval/heldout.yaml` hold questions with the phrase a correct retrieval must contain, plus out-of-scope questions that must be refused. Metrics: hit@4 (is the expected phrase in the top 4 chunks), MRR, and whether the service abstains correctly.

| Set | Retriever | hit@4 | MRR | Abstained when out of scope |
|---|---|---|---|---|
| golden (18 + 6) | TF-IDF | 1.00 | 0.94 | 1.00 |
| golden | LSA | 1.00 | 1.00 | 1.00 |
| golden | Hybrid | 1.00 | 0.97 | 1.00 |
| held-out (11 + 4) | TF-IDF | 0.73 | 0.68 | 0.50 |
| held-out | LSA | 0.73 | 0.68 | 0.50 |
| held-out | Hybrid | 0.73 | 0.68 | 0.50 |

**Read these honestly.**

- The glossary in `app/expand.py` was tuned against the golden set, so the golden numbers are optimistic. The held-out set was written afterwards and never used for tuning. **The held-out row is the realistic one.**
- The corpus is 27 chunks, so the three retrievers are not meaningfully different. Do not read the table as "hybrid is best".
- Known failures on the held-out set: vocabulary gaps ("reduce spend" vs "cost", "authentication tools" vs "Keycloak"), the word "own" being dropped as a stop word, and out-of-scope questions that share a word with the corpus ("best programming **language**", "restaurant in **Lahore**") answering when they should abstain.

## Guardrails

- **Prompt injection:** common override patterns ("ignore previous instructions", "reveal the system prompt", "you are now...") are refused. Pattern matching is a first line of defence, not a complete one.
- **Abstention:** no answer when retrieval finds no evidence above `MIN_SCORE`.
- **Redaction:** phone numbers and national-ID-shaped numbers are masked in output.
- **Rate limiting:** 30 requests per minute per client by default.
- **Scope:** the service can only quote what is in `data/`. Review those files before publishing; do not put private data in them.

## Make it yours

Replace the files in `data/` with your own markdown (use `#` and `##` headings; one topic per section), adjust `GLOSSARY` in `app/expand.py` for your vocabulary, add questions to `eval/golden.yaml`, and re-run `python -m eval.run_eval`.

## Configuration

Environment variables (see `.env.example`): `DATA_DIR`, `TOP_K`, `MIN_SCORE`, `MAX_QUESTION_CHARS`, `REDACT_PHONES`, `RATE_LIMIT_PER_MINUTE`, `RETRIEVER` (`tfidf`, `lsa` or `hybrid`).

## Roadmap

- [ ] Replace LSA with real embeddings stored in PostgreSQL with pgvector (the `Retriever` interface is the swap point).
- [ ] Generate answers with an LLM, constrained to the retrieved chunks, with a check that every claim is cited.
- [ ] Larger held-out set and a stricter abstention rule (fraction of question terms covered by the evidence).
- [ ] Deploy a public demo and add the link here.

Design notes and trade-offs are in [`docs/DESIGN.md`](docs/DESIGN.md).

## License

MIT
