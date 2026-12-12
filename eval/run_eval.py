"""Compare retrievers on a golden set. Usage: python -m eval.run_eval"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.answer import build_answer  # noqa: E402
from app.config import Settings  # noqa: E402
from app.expand import expand_query  # noqa: E402
from app.guardrails import check_input  # noqa: E402
from app.ingest import build_chunks  # noqa: E402
from app.retrieval import make_retriever  # noqa: E402

K = 4


def evaluate(kind: str, min_score: float | None = None, data_dir: str | None = None, golden_file: str = "golden.yaml") -> dict:
    settings = Settings()
    min_score = settings.min_score if min_score is None else min_score
    chunks = build_chunks(data_dir or ROOT / settings.data_dir)
    retriever = make_retriever(kind, chunks)
    golden = yaml.safe_load((ROOT / "eval" / golden_file).read_text(encoding="utf-8"))

    hits_at_k, rr = 0, 0.0
    for item in golden["answerable"]:
        results = retriever.search(expand_query(item["q"]), K)
        rank = next((i + 1 for i, h in enumerate(results) if item["expect"].lower() in h.chunk.text.lower()), None)
        if rank:
            hits_at_k += 1
            rr += 1 / rank
    n = len(golden["answerable"])

    def abstains(q: str) -> bool:
        if not check_input(q).allowed:
            return True
        query = expand_query(q)
        return build_answer(query, retriever.search(query, K), min_score, original_question=q, min_coverage=settings.min_coverage).abstained

    abstained = sum(abstains(q) for q in golden["out_of_scope"])
    answered = sum(not abstains(item["q"]) for item in golden["answerable"])
    m = len(golden["out_of_scope"])
    return {
        "retriever": kind,
        f"hit@{K}": round(hits_at_k / n, 3),
        "mrr": round(rr / n, 3),
        "answered_when_answerable": round(answered / n, 3),
        "abstained_when_out_of_scope": round(abstained / m, 3),
        "questions": {"answerable": n, "out_of_scope": m},
    }


def main() -> None:
    out = {name: [evaluate(kind, golden_file=name) for kind in ("tfidf", "lsa", "hybrid")] for name in ("golden.yaml", "heldout.yaml", "heldout2.yaml")}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
