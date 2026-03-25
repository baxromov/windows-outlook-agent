# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**outlook-agent** is an AI-powered Outlook email automation agent for Ipoteka Bank. It connects to the running Outlook desktop app via COM automation and uses a local Ollama LLM for all AI processing — no data leaves the machine.

Core features: email categorization, response drafting, summarization, action item extraction.

Two interfaces: **Desktop GUI** (primary, for end users) and **CLI** (for developers/power users).

## Tech Stack

- Python 3.12, managed with `uv`
- Outlook COM automation via `pywin32` (`win32com.client`)
- Local LLM via Ollama (`gpt-oss:20b-cloud` model)
- Desktop GUI: `customtkinter` + `pystray` (system tray)
- CLI: Typer + Rich
- Pydantic for AI response validation, pydantic-settings for config
- BeautifulSoup + lxml for HTML email body cleaning

## Commands

```bash
# Install dependencies
uv sync

# Launch desktop GUI (primary interface — no console window)
uv run outlook-agent-gui

# CLI commands (requires Outlook running)
uv run outlook-agent folders
uv run outlook-agent inbox --limit 10
uv run outlook-agent categorize --limit 5 --apply
uv run outlook-agent summarize
uv run outlook-agent actions --limit 5
uv run outlook-agent draft --tone formal
uv run outlook-agent process --limit 5

# Run tests
uv run pytest
```

## Architecture

```
src/outlook_agent/
├── config.py              # Settings from .env (OLLAMA_MODEL, OLLAMA_BASE_URL)
├── models/
│   ├── email.py           # EmailMessage dataclass
│   └── analysis.py        # Pydantic: EmailCategory, EmailSummary, ActionItem, DraftResponse
├── adapters/
│   ├── outlook_com.py     # OutlookClient — full COM adapter (read, send, draft, move, attachments)
│   └── ollama_llm.py      # OllamaClient — HTTP client for Ollama /api/chat
├── prompts/               # System prompts + user prompt builders per feature
├── services/              # Each service: prompt + LLM → Pydantic model
│   ├── categorizer.py, summarizer.py, action_extractor.py, response_drafter.py
│   └── html_cleaner.py    # HTML→text + truncation
├── pipeline/
│   └── processor.py       # EmailProcessor: fetch → AI → apply
├── gui/                   # Desktop GUI (customtkinter)
│   ├── app.py             # Main window + system tray integration
│   ├── workers.py         # BackgroundWorker thread (owns COM + LLM)
│   └── frames/            # toolbar, email_list, detail_panel, status_bar
└── cli/
    └── main.py            # Typer CLI
```

## Key Patterns

### COM Threading
- `OutlookClient(init_com=True)` — CLI usage, auto-initializes COM apartment
- `OutlookClient(init_com=False)` — GUI usage, worker thread calls `pythoncom.CoInitialize()` first
- GUI uses a single `BackgroundWorker` thread with `queue.Queue` — all COM/LLM ops run there
- Results posted to GUI thread via `root.after(0, callback)` — never update UI from worker thread

### Outlook COM Gotchas
- `.Restrict()` used for fast server-side filtering instead of slow item-by-item iteration
- `.To` and `.CC` string properties used instead of `.Recipients` collection (avoids security prompts)
- All COM property access wrapped in `_safe_get()` — handles Outlook programmatic access blocks
- Exchange DN sender addresses (start with `/`) fall back to `SenderName`
- 1-based indexing on all COM collections

### LLM Integration
- Ollama `format: "json"` for structured output, parsed into Pydantic models
- Email body truncated to `max_body_length` (4000 chars) before sending to LLM
- Prompts in `prompts/` module — each file has `SYSTEM_PROMPT` + `build_user_prompt()`

## Environment Variables (.env)

- `OLLAMA_MODEL` — Ollama model name (default: `gpt-oss:20b-cloud`)
- `OLLAMA_BASE_URL` — Ollama server URL (default: `http://localhost:11434`)
