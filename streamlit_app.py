from __future__ import annotations

from pathlib import Path
import re
import subprocess

import streamlit as st
from dotenv import load_dotenv

from explain_my_code.config import AppConfig
from explain_my_code.explainer import CodebaseExplainer
from explain_my_code.storage import load_index

GITHUB_RE = re.compile(
    r"^(?:https?://)?github\.com[\\/]+(?P<owner>[^/\\\s]+)[\\/]+(?P<repo>[^/\\\s]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)


def _build_explainer(repo_path: Path, model: str) -> CodebaseExplainer:
    return CodebaseExplainer(root=repo_path, config=AppConfig(model=model))


def _show_index_meta(explainer: CodebaseExplainer) -> None:
    index_path = explainer.index_path
    if not index_path.exists():
        st.sidebar.caption("Index: not found")
        return
    try:
        index = load_index(index_path)
        st.sidebar.caption(f"Index file: `{index_path}`")
        st.sidebar.caption(f"Indexed files: {len(index.files)}")
    except Exception as exc:
        st.sidebar.caption(f"Index exists but could not be read: {exc}")


def _run_overview(explainer: CodebaseExplainer, model: str) -> None:
    if st.button("Generate overview", use_container_width=True):
        with st.spinner("Analyzing codebase..."):
            try:
                result = explainer.overview(model=model)
            except Exception as exc:
                st.error(f"Overview failed: {exc}")
                return
        st.markdown(result)


def _run_chat(explainer: CodebaseExplainer, model: str, top_k: int) -> None:
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("Ask about this codebase")
    if not question:
        return

    st.session_state.chat_messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                answer = explainer.ask(question=question, top_k=top_k, model=model)
            except Exception as exc:
                answer = f"Request failed: {exc}"
        st.markdown(answer)

    st.session_state.chat_messages.append({"role": "assistant", "content": answer})


def _extract_github_target(raw_input: str) -> tuple[str, str] | None:
    raw = raw_input.strip()
    if not raw:
        return None

    direct = GITHUB_RE.match(raw)
    if direct:
        return direct.group("owner"), direct.group("repo")

    normalized = raw.replace("\\", "/")
    mixed = re.search(r"github\.com[/\\]+([^/\\\s]+)[/\\]+([^/\\\s]+)", normalized, re.IGNORECASE)
    if mixed:
        owner = mixed.group(1)
        repo = mixed.group(2)
        repo = repo[:-4] if repo.lower().endswith(".git") else repo
        return owner, repo

    return None


def _sync_github_repo(owner: str, repo: str) -> tuple[Path, str]:
    cache_root = Path.home() / ".explainmycode" / "remotes"
    cache_root.mkdir(parents=True, exist_ok=True)
    local_dir = cache_root / f"{owner}__{repo}"
    remote = f"https://github.com/{owner}/{repo}.git"

    if not local_dir.exists():
        result = subprocess.run(
            ["git", "clone", "--depth", "1", remote, str(local_dir)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout).strip() or "git clone failed")
        return local_dir, f"Cloned {remote}"

    pull = subprocess.run(
        ["git", "-C", str(local_dir), "pull", "--ff-only"],
        capture_output=True,
        text=True,
    )
    if pull.returncode != 0:
        # Keep existing local checkout usable even if pull fails.
        return local_dir, f"Using cached repo (pull failed): {(pull.stderr or pull.stdout).strip()}"
    return local_dir, "Updated cached repo with latest changes"


def _resolve_repo_input(repo_input: str) -> tuple[Path | None, str | None]:
    target = _extract_github_target(repo_input)
    if target:
        owner, repo = target
        path, message = _sync_github_repo(owner, repo)
        return path.resolve(), message

    candidate = Path(repo_input.strip()).expanduser()
    if candidate.exists() and candidate.is_dir():
        return candidate.resolve(), None
    return None, None


def main() -> None:
    load_dotenv()
    st.set_page_config(page_title="Explain My Code", page_icon=":mag:")
    st.title("Explain My Code")
    st.caption("AI-powered codebase explainer using your local repository + OpenAI.")

    default_repo = Path.cwd()
    repo_input = st.sidebar.text_input("Repository path or GitHub URL", str(default_repo))
    model = st.sidebar.text_input("Model", "gpt-4.1-mini")
    top_k = st.sidebar.slider("Top files per answer", min_value=2, max_value=20, value=8)

    try:
        repo_path, repo_message = _resolve_repo_input(repo_input)
    except Exception as exc:
        st.error(f"Could not prepare repository: {exc}")
        return
    if repo_path is None:
        st.error(f"Invalid repository path or GitHub URL: {repo_input}")
        return
    if repo_message:
        st.sidebar.info(repo_message)

    explainer = _build_explainer(repo_path, model)
    st.sidebar.markdown("---")
    st.sidebar.caption("Tip: set OPENAI_API_KEY in `.env` or your environment.")

    if st.sidebar.button("Build / Refresh index", use_container_width=True):
        with st.spinner("Indexing repository..."):
            try:
                index, stats = explainer.build_index()
            except Exception as exc:
                st.error(f"Indexing failed: {exc}")
                return
        st.sidebar.success(
            f"Indexed {len(index.files)} files (scanned: {stats.scanned}, skipped: {stats.skipped})"
        )

    _show_index_meta(explainer)

    tab_overview, tab_chat = st.tabs(["Overview", "Ask"])
    with tab_overview:
        _run_overview(explainer, model)
    with tab_chat:
        _run_chat(explainer, model, top_k)


if __name__ == "__main__":
    main()
