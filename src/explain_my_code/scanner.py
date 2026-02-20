from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .config import AppConfig
from .models import FileDoc


WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{1,}")
SYMBOL_PATTERNS = [
    re.compile(r"^\s*def\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE),
    re.compile(r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE),
    re.compile(r"^\s*function\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE),
    re.compile(r"^\s*const\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\(", re.MULTILINE),
    re.compile(r"^\s*export\s+function\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE),
    re.compile(r"^\s*interface\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE),
]


@dataclass(slots=True)
class ScanStats:
    scanned: int = 0
    indexed: int = 0
    skipped: int = 0


def _should_include(path: Path, config: AppConfig) -> bool:
    if path.name in config.ignore_files:
        return False
    if path.suffix.lower() in config.include_extensions:
        return True
    return path.name in {"Dockerfile", "Makefile", "README", "README.md"}


def _read_text(path: Path, max_file_chars: int) -> str | None:
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            content = path.read_text(encoding="latin-1")
        except UnicodeDecodeError:
            return None
    except OSError:
        return None
    return content[:max_file_chars]


def _extract_symbols(content: str) -> list[str]:
    found: set[str] = set()
    for pattern in SYMBOL_PATTERNS:
        for match in pattern.findall(content):
            if isinstance(match, tuple):
                match = match[0]
            if match:
                found.add(match)
    return sorted(found)[:80]


def _extract_keywords(path: Path, content: str) -> list[str]:
    words = WORD_RE.findall(f"{path.as_posix()} {content[:12000]}")
    common_stop = {
        "the",
        "and",
        "for",
        "with",
        "this",
        "that",
        "from",
        "true",
        "false",
        "null",
        "none",
        "import",
        "return",
        "const",
        "class",
        "function",
        "public",
        "private",
        "string",
        "number",
        "bool",
        "void",
    }
    filtered = [w.lower() for w in words if len(w) > 2 and w.lower() not in common_stop]
    uniq: list[str] = []
    seen: set[str] = set()
    for token in filtered:
        if token not in seen:
            uniq.append(token)
            seen.add(token)
        if len(uniq) >= 220:
            break
    return uniq


def scan_repository(root: Path, config: AppConfig) -> tuple[list[FileDoc], ScanStats]:
    stats = ScanStats()
    docs: list[FileDoc] = []

    for path in root.rglob("*"):
        if path.is_dir():
            continue
        stats.scanned += 1

        rel_parts = set(path.relative_to(root).parts)
        if rel_parts & config.ignore_dirs:
            stats.skipped += 1
            continue
        if not _should_include(path, config):
            stats.skipped += 1
            continue
        try:
            size = path.stat().st_size
        except OSError:
            stats.skipped += 1
            continue
        if size > config.max_file_bytes:
            stats.skipped += 1
            continue
        content = _read_text(path, config.max_file_chars)
        if content is None:
            stats.skipped += 1
            continue

        digest = hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()
        rel = path.relative_to(root).as_posix()
        docs.append(
            FileDoc(
                path=rel,
                bytes_size=size,
                line_count=content.count("\n") + 1,
                modified_epoch=path.stat().st_mtime,
                content_hash=digest,
                content=content,
                symbols=_extract_symbols(content),
                keywords=_extract_keywords(path, content),
            )
        )
        stats.indexed += 1

    docs.sort(key=lambda d: d.path)
    return docs, stats

