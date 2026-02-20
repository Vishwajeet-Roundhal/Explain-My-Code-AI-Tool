# Explain My Code

AI tool that explains any codebase using retrieval + LLM responses grounded in your source files.

## What it does

- Scans and indexes your repository into `.explainmycode/index.json`
- Retrieves the most relevant files for a question
- Calls an LLM to produce architecture explanations and Q&A with file-based sources
- Supports one-shot commands and interactive chat
- Includes a Streamlit web UI

## Requirements

- Python 3.10+
- `OPENAI_API_KEY` in your environment

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -e .
```

Create `.env` from `.env.example` and set your key.

## Usage

Index repository:

```bash
explain-code index .
```

Get overview:

```bash
explain-code overview .
```

Ask question:

```bash
explain-code ask "How does authentication work?" --path .
```

Interactive mode:

```bash
explain-code chat --path .
```

Web UI:

```bash
streamlit run streamlit_app.py
```

In the sidebar, you can provide either:
- A local repository path
- A GitHub URL like `https://github.com/owner/repo` (the app will clone/cache it automatically)

## Notes

- The index stores trimmed text content to speed retrieval.
- Large/binary files and dependency folders are skipped.
- You can pick a model with `--model` (default `gpt-4.1-mini`).
