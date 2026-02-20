from __future__ import annotations

from pathlib import Path

from .config import AppConfig, default_index_file
from .llm import LLMClient
from .models import RepoIndex
from .retriever import retrieve
from .scanner import ScanStats, scan_repository
from .storage import load_index, save_index


def _lang_from_path(path: str) -> str:
    suffix = Path(path).suffix.lower()
    mapping = {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "tsx",
        ".js": "javascript",
        ".jsx": "jsx",
        ".json": "json",
        ".md": "markdown",
        ".go": "go",
        ".rs": "rust",
        ".java": "java",
        ".sh": "bash",
        ".sql": "sql",
        ".yml": "yaml",
        ".yaml": "yaml",
        ".toml": "toml",
    }
    return mapping.get(suffix, "text")


def _trim_content(content: str, max_chars: int = 1600) -> str:
    if len(content) <= max_chars:
        return content
    head = int(max_chars * 0.68)
    tail = max_chars - head
    return f"{content[:head]}\n...\n{content[-tail:]}"


class CodebaseExplainer:
    def __init__(
        self,
        root: Path,
        config: AppConfig | None = None,
        index_path: Path | None = None,
    ) -> None:
        self.root = root.resolve()
        self.config = config or AppConfig()
        self.index_path = index_path or default_index_file(self.root)

    def build_index(self) -> tuple[RepoIndex, ScanStats]:
        files, stats = scan_repository(self.root, self.config)
        index = RepoIndex.create(str(self.root), files=files)
        save_index(index, self.index_path)
        return index, stats

    def _load_index(self) -> RepoIndex:
        if not self.index_path.exists():
            index, _ = self.build_index()
            return index
        return load_index(self.index_path)

    def ask(self, question: str, top_k: int = 8, model: str | None = None) -> str:
        index = self._load_index()
        ranked = retrieve(question, index.files, top_k=top_k)
        if not ranked:
            return (
                "I could not find matching files for that question. "
                "Try rephrasing or rebuild the index."
            )

        context_blocks: list[str] = []
        used_chars = 0
        for item in ranked:
            doc = item.file
            symbols = ", ".join(doc.symbols[:16]) if doc.symbols else "n/a"
            snippet = _trim_content(doc.content, 1800)
            block = (
                f"File: {doc.path}\n"
                f"Score: {item.score:.2f}\n"
                f"Symbols: {symbols}\n"
                f"```{_lang_from_path(doc.path)}\n{snippet}\n```\n"
            )
            if used_chars + len(block) > self.config.max_context_chars:
                break
            context_blocks.append(block)
            used_chars += len(block)

        system_prompt = (
            "You explain codebases. Only use provided context. "
            "When citing evidence, mention file paths exactly as given. "
            "If uncertain, say what is missing."
        )
        user_prompt = (
            f"Question:\n{question}\n\n"
            f"Repository root:\n{self.root.as_posix()}\n\n"
            "Context files:\n"
            + "\n".join(context_blocks)
            + "\nReturn a clear answer with a short section called Sources."
        )
        llm = LLMClient(model=model or self.config.model)
        return llm.generate(system_prompt=system_prompt, user_prompt=user_prompt)

    def overview(self, model: str | None = None) -> str:
        index = self._load_index()
        if not index.files:
            return "No source files indexed."

        sorted_files = sorted(
            index.files,
            key=lambda f: (
                0 if f.path.lower().startswith("readme") else 1,
                -len(f.symbols),
                -f.line_count,
                f.path,
            ),
        )
        picked = sorted_files[: min(14, len(sorted_files))]
        context = []
        for doc in picked:
            symbols = ", ".join(doc.symbols[:14]) if doc.symbols else "n/a"
            snippet = _trim_content(doc.content, 1200)
            context.append(
                f"File: {doc.path}\nSymbols: {symbols}\n"
                f"```{_lang_from_path(doc.path)}\n{snippet}\n```"
            )

        system_prompt = (
            "You are a software architect reviewing a repository. "
            "Produce a concise architecture explanation grounded in the file context."
        )
        user_prompt = (
            f"Repository root:\n{self.root.as_posix()}\n\n"
            f"Files in index: {len(index.files)}\n\n"
            + "\n\n".join(context)
            + "\n\nExplain: purpose, major modules, likely runtime flow, and key risks."
            + " End with Sources list."
        )
        llm = LLMClient(model=model or self.config.model)
        return llm.generate(system_prompt=system_prompt, user_prompt=user_prompt)

