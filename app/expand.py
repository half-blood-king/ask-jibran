"""Query expansion with a small domain glossary.

Lexical retrieval cannot bridge vocabulary gaps such as "databases" versus
"PostgreSQL, MongoDB" or "study" versus "education". The glossary appends related
terms when a trigger stem appears in the question. Edit GLOSSARY as the knowledge
base grows; the eval in eval/golden.yaml shows whether a change helps.
"""
from __future__ import annotations

import re

GLOSSARY: dict[str, str] = {
    "database": "PostgreSQL MongoDB Redis Redshift pgvector",
    "stud": "education degree university Bahria Computer Science",
    "universit": "education degree Bahria",
    "monitor": "observability Prometheus Grafana Datadog CloudWatch",
    "cloud": "AWS Kubernetes Terraform",
    "learn": "course certification education",
    "certif": "course Hugging Face",
    "language": "Go Java Python TypeScript Ruby",
    "mentor": "mentored junior developers",
    "test": "Playwright SonarQube coverage",
    "pay": "billing Chargebee Stripe",
}


def expand_query(question: str) -> str:
    words = re.findall(r"[a-z]+", question.lower())
    extra = [terms for stem, terms in GLOSSARY.items() if any(w.startswith(stem) for w in words)]
    return f"{question} {' '.join(extra)}".strip() if extra else question
