from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from .config import AppConfig
from .explainer import CodebaseExplainer

app = typer.Typer(help="Explain any codebase with AI.")
console = Console()


def _make_explainer(path: Path, model: Optional[str]) -> CodebaseExplainer:
    cfg = AppConfig(model=model or "gpt-4.1-mini")
    return CodebaseExplainer(root=path, config=cfg)


def _run_or_exit(action):
    try:
        return action()
    except RuntimeError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1)
    except Exception as exc:
        console.print(f"[red]Unexpected error:[/red] {exc}")
        raise typer.Exit(code=1)


@app.command()
def index(
    path: Path = typer.Argument(Path("."), exists=True, file_okay=False, dir_okay=True),
    model: Optional[str] = typer.Option(None, help="Default model to save in runtime config."),
) -> None:
    """
    Build or refresh the repository index.
    """
    load_dotenv()
    explainer = _make_explainer(path, model)
    idx, stats = explainer.build_index()
    console.print(
        Panel.fit(
            f"Indexed files: {len(idx.files)}\n"
            f"Scanned: {stats.scanned}\n"
            f"Skipped: {stats.skipped}\n"
            f"Index file: {explainer.index_path}",
            title="Index Complete",
        )
    )


@app.command()
def overview(
    path: Path = typer.Argument(Path("."), exists=True, file_okay=False, dir_okay=True),
    model: Optional[str] = typer.Option(None, help="LLM model name."),
) -> None:
    """
    Get a high-level architecture explanation for the repository.
    """
    load_dotenv()
    explainer = _make_explainer(path, model)
    result = _run_or_exit(lambda: explainer.overview(model=model))
    console.print(Panel(result, title="Codebase Overview", expand=False))


@app.command()
def ask(
    question: str = typer.Argument(..., help="Question about the codebase."),
    path: Path = typer.Option(Path("."), help="Repository path."),
    top_k: int = typer.Option(8, min=2, max=20, help="How many files to retrieve."),
    model: Optional[str] = typer.Option(None, help="LLM model name."),
) -> None:
    """
    Ask a specific question about the codebase.
    """
    load_dotenv()
    explainer = _make_explainer(path, model)
    answer = _run_or_exit(lambda: explainer.ask(question=question, top_k=top_k, model=model))
    console.print(Panel(answer, title="Answer", expand=False))


@app.command()
def chat(
    path: Path = typer.Option(Path("."), help="Repository path."),
    model: Optional[str] = typer.Option(None, help="LLM model name."),
    top_k: int = typer.Option(8, min=2, max=20, help="How many files to retrieve per question."),
) -> None:
    """
    Start an interactive chat session over the codebase.
    """
    load_dotenv()
    explainer = _make_explainer(path, model)
    console.print("[bold]Interactive mode[/bold]. Type 'exit' to quit.")
    while True:
        question = typer.prompt("you")
        if question.strip().lower() in {"exit", "quit", "q"}:
            break
        answer = _run_or_exit(lambda: explainer.ask(question=question, top_k=top_k, model=model))
        console.print(Panel(answer, title="assistant", expand=False))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
