from __future__ import annotations

import re
from dataclasses import dataclass

from .models import FileDoc


TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{1,}")


@dataclass(slots=True)
class RetrievalResult:
    file: FileDoc
    score: float


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]


def score_file(question_tokens: list[str], file: FileDoc) -> float:
    if not question_tokens:
        return 0.0
    token_set = set(file.keywords)
    symbol_set = {s.lower() for s in file.symbols}
    path_tokens = set(tokenize(file.path))
    qset = set(question_tokens)

    overlap = len(qset & token_set)
    path_overlap = len(qset & path_tokens)
    symbol_overlap = len(qset & symbol_set)

    size_penalty = min(file.line_count / 2000.0, 0.75)
    score = (overlap * 1.0) + (path_overlap * 1.6) + (symbol_overlap * 1.2) - size_penalty
    return score


def retrieve(question: str, files: list[FileDoc], top_k: int = 8) -> list[RetrievalResult]:
    qtokens = tokenize(question)
    if not qtokens:
        return []

    scored = [RetrievalResult(file=f, score=score_file(qtokens, f)) for f in files]
    scored.sort(key=lambda x: x.score, reverse=True)
    return [row for row in scored[:top_k] if row.score > 0]

