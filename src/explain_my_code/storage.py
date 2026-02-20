from __future__ import annotations

import json
from pathlib import Path

from .models import RepoIndex


def save_index(index: RepoIndex, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(index.to_dict(), ensure_ascii=True, indent=2), encoding="utf-8")


def load_index(path: Path) -> RepoIndex:
    data = json.loads(path.read_text(encoding="utf-8"))
    return RepoIndex.from_dict(data)

