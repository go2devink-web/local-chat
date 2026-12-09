# Worklog

## 2026-12-09 — LocalChat built

- Created a ChatGPT-style web chat app that runs local models for inference.
- Backend: single-file Python server (no web framework) with two modes —
  Ollama (auto-detected) and Hugging Face Transformers + PyTorch.
- Frontend: vanilla HTML/CSS/JS, dark ChatGPT-like layout, streaming replies,
  sidebar with multiple conversations, model status badge.
- Verified end-to-end: server started with SmolLM2-135M-Instruct, `/api/health`
  reported ready, `/api/chat` streamed tokens back over SSE.
- Fixed Python env along the way: torch bumped to 2.15.0, transformers pinned to
  4.40.2 (5.x needs torch >= 2.6 and broke on this machine).

Next ideas:
- Save conversations to disk so they survive a refresh.
- Add a model picker in the UI instead of env vars.
- Optional markdown + code-block rendering in replies.
- One-click launcher script for Windows.
