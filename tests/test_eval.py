"""Regression floors on retrieval quality. They guard against regressions; they do not
claim the held-out numbers are good (see README for the honest figures)."""
from eval.run_eval import evaluate


def test_golden_set_quality():
    r = evaluate("hybrid", golden_file="golden.yaml")
    assert r["hit@4"] >= 0.9
    assert r["abstained_when_out_of_scope"] >= 0.9


def test_heldout_set_floor():
    r = evaluate("hybrid", golden_file="heldout.yaml")
    assert r["hit@4"] >= 0.65
    assert r["abstained_when_out_of_scope"] >= 0.4
