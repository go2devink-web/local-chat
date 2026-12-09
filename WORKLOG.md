# Worklog

## 2026-12-09 — LocalChat built

- Created a ChatGPT-style web chat app that runs local models for inference.
- Backend: single-file Python server (no web framework) with two modes —
  Ollama (auto-detected) and Hugging Face Transformers + PyTorch.
- Frontend: vanilla HTML/CSS/JS, dark ChatGPT-like layout, streaming replies,
  sidebar with multiple conversations, model status badge.
- Verified end-to-end: server started with SmolLM2-135M-Instruct, `/api/health`
  reported ready, `/api/chat` streamed tokens back over SSE.
- Test evidence (CPU, Windows 11):
  - `GET /` 200 (1239 bytes), `/style.css` 200, `/app.js` 200
  - Turn 1 reply in 6.0 s, turn 2 reply in 4.7 s
  - First smoke test replied "Hello!" in 17.6 s (included warm-up)
- Default model set to SmolLM2-135M-Instruct (~270 MB) so first run is short;
  bigger models can be selected with `LOCAL_MODEL`.
- Fixed Python env along the way: torch bumped to 2.15.0, transformers pinned to
  4.40.2 (5.x needs torch >= 2.6 and broke on this machine).

Next ideas:
- Save conversations to disk so they survive a refresh.
- Add a model picker in the UI instead of env vars.
- Optional markdown + code-block rendering in replies.
- One-click launcher script for Windows.
