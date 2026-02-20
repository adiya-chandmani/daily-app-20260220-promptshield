# PromptShield (Daily App Builder — 2026-02-20)

**Trend used:** The viral “ChatGPT AI caricature / ‘based on everything you know about me’” prompt trend — and the privacy/security warnings being published about it.

PromptShield is a tiny web app that:
- scans a prompt for common sensitive patterns (email/phone/token/card/DOB + oversharing intent),
- shows a simple risk score,
- generates a redacted version,
- provides a **safe caricature-prompt template** that explicitly forbids using hidden chat history.

## What it does

### Core features
1. **Prompt Risk Analyzer**: heuristic scan + risk score (0–10) + findings.
2. **Redaction**: auto-masks detected patterns (email/phone/token/card/DOB).
3. **Safe Prompt Template**: a minimal-input template for the caricature trend (name/role/vibe/style) that avoids oversharing.

### Scope cuts (not building today)
- No LLM calls / no OpenAI integration (privacy-first, deterministic).
- No user accounts, storage, or analytics.
- No “perfect” PII detection (this is a quick guardrail tool, not a compliance scanner).

## Run locally

Requirements: Python 3.10+

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'

uvicorn app.main:app --reload
```

Open: http://127.0.0.1:8000

## Test

```bash
pytest -q
```

## Lint

```bash
ruff check .
```

## Notes
This app is intentionally small and fast to build. It’s designed as a “paste your prompt → get a safer version” helper for the current viral prompt pattern.
