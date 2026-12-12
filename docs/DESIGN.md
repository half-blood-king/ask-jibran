# Design notes

## Goals

1. Show a complete RAG loop that anyone can clone and run in a minute.
2. Make quality measurable, so a change can be judged by numbers, not by feel.
3. Refuse and abstain rather than guess.

## Decisions and trade-offs

**Extractive answers, not generated ones.** The service returns the most relevant sentences from the sources. This makes every answer verifiable (the text is a quote, with a citation) and removes the need for an API key. The cost is that answers read like excerpts and cannot combine facts across sources. An LLM generation step, constrained to retrieved chunks, is the next step.

**LSA instead of neural embeddings.** Latent semantic analysis (SVD over TF-IDF) gives a dense representation with no downloads. On a 27-chunk corpus it behaves almost like TF-IDF. It exists so the hybrid fusion code and the `Retriever` interface are real and tested; for a larger corpus, swap in embeddings plus pgvector.

**Reciprocal rank fusion.** RRF combines two rankings without tuning score scales. The reported score is the sparse cosine, because the dense score is unreliable for short queries and the abstention rule needs a score that is 0 when no query term appears in the corpus.

**Abstention threshold.** `MIN_SCORE = 0.08` was chosen by looking at the golden set. A coverage-based rule (what fraction of the question's content words the evidence contains) would be more robust and is on the roadmap. The held-out evaluation shows the current rule leaks on questions that share one word with the corpus.

**Query expansion.** A glossary appends related terms. It is transparent and easy to edit, and it improved the golden set. It is also overfit to the questions I wrote it against, which is why a separate held-out file exists.

**Guardrails as pure functions.** Input and output checks are small functions with direct tests. Pattern matching will not stop a determined attacker; the stronger protection is that the service can only return text that already exists in `data/`.

**Tracing.** One JSON line per request with per-stage timings. It is the minimum needed to find a slow stage and is the shape a hosted tracing tool would expect.

## Testing strategy

- Unit tests for chunking, retrieval, guardrails and answer selection.
- API tests drive the ASGI app directly (no extra HTTP client dependency), including rate limiting and malformed input.
- Evaluation tests set regression floors on both question sets. The floors are deliberately close to current results and only protect against regressions.

## Known limitations

- Vocabulary gaps beyond the glossary reduce recall.
- Out-of-scope questions that share a word with the corpus can get an answer.
- The corpus is small, so retriever comparisons are not statistically meaningful.
- No streaming, authentication or persistence; the rate limiter is in memory and per process.
