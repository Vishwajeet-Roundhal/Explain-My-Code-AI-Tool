from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class AppConfig:
    model: str = "gpt-4.1-mini"
    max_file_bytes: int = 400_000
    max_file_chars: int = 80_000
    max_context_chars: int = 36_000
    include_extensions: set[str] = field(
        default_factory=lambda: {
            ".py",
            ".ts",
            ".tsx",
            ".js",
            ".jsx",
            ".java",
            ".kt",
            ".go",
            ".rs",
            ".rb",
            ".php",
            ".cs",
            ".cpp",
            ".c",
            ".h",
            ".hpp",
            ".swift",
            ".scala",
            ".sql",
            ".sh",
            ".ps1",
            ".md",
            ".yml",
            ".yaml",
            ".json",
            ".toml",
            ".ini",
            ".cfg",
            ".env",
        }
    )
    ignore_dirs: set[str] = field(
        default_factory=lambda: {
            ".git",
            ".hg",
            ".svn",
            ".idea",
            ".vscode",
            "__pycache__",
            "node_modules",
            "dist",
            "build",
            "target",
            ".next",
            ".turbo",
            ".venv",
            "venv",
            ".mypy_cache",
            ".pytest_cache",
            ".ruff_cache",
            "coverage",
            ".explainmycode",
        }
    )
    ignore_files: set[str] = field(
        default_factory=lambda: {
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
            "poetry.lock",
            "Pipfile.lock",
        }
    )


def default_index_file(root: Path) -> Path:
    return root / ".explainmycode" / "index.json"
