# LocalChat — a ChatGPT-style chat app that runs on your own computer

A chat website that looks and behaves like ChatGPT, but the "brain" (the AI model)
runs **on your machine**. Nothing you type is sent to a company's servers. No
accounts, no API keys, no bills.

## What it does

- ChatGPT-style dark interface: conversation list on the left, chat in the middle
- Messages stream in token by token (you see the answer being written)
- Keeps multiple conversations in the sidebar; click one to switch back
- Shows which local model is loaded and whether it is ready
- Two ways to run the model:
  1. **Ollama** — if you have it installed, the easiest option
  2. **Transformers + PyTorch** — the app downloads a model and runs it itself

## How to run it

### Option A: with Ollama (recommended, easiest)

1. Install Ollama from <https://ollama.com/download> (one click, no admin needed).
2. Open a terminal and pull a small model:
   ```powershell
   ollama pull llama3.2:1b
   ```
3. Start the app:
   ```powershell
   pip install -r requirements.txt
   python server.py
   ```
4. Open <http://localhost:8000>

The app finds Ollama automatically on `http://127.0.0.1:11434`.

### Option B: built-in Transformers engine (no Ollama)

```powershell
pip install -r requirements.txt
python server.py
```

The first start downloads the default model
(`HuggingFaceTB/SmolLM2-135M-Instruct`, ~270 MB) into your Hugging Face cache.
Wait for the sidebar badge to say "Ready", then chat.

> Pick a different model with the `LOCAL_MODEL` setting, e.g.
> `$env:LOCAL_MODEL="Qwen/Qwen2.5-0.5B-Instruct"; python server.py`

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `BACKEND` | `auto` | `auto`, `ollama`, or `transformers` |
| `LOCAL_MODEL` | `HuggingFaceTB/SmolLM2-135M-Instruct` | Hugging Face model id |
| `OLLAMA_MODEL` | `llama3.2:1b` | Ollama model name |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Where Ollama listens |
| `PORT` | `8000` | Web server port |

## Files

```
server.py            the web server + model backends (single file, no framework)
static/index.html    the page
static/style.css     the look
static/app.js        the chat logic (streams replies, keeps conversations)
requirements.txt     Python packages
```

## Status

Working and tested on Windows 11:

- `GET /` serves the chat page; `/style.css` and `/app.js` load (200s)
- `GET /api/health` reports the loaded model and backend
- `POST /api/chat` streams tokens as Server-Sent Events

Verified run with `HuggingFaceTB/SmolLM2-135M-Instruct` on CPU:

```
READY: transformers HuggingFaceTB/SmolLM2-135M-Instruct
Turn 1 (6.0s): Sam, I'm glad you're enjoying our conversation...
Turn 2 (4.7s): I'm glad you're interested in learning more about my name.
```

The 135M model is tiny, so it forgets details between turns. That is a model
size limit, not an app bug — use a bigger model (see Settings) for better memory.

## Notes / limits

- Speed depends on your machine. CPU-only inference is slow but usable for
  short answers; a GPU makes it much faster.
- Conversations live in browser memory only — refreshing the page clears them.
- The default 360M model is small, so answers are simple. Bigger models
  (Qwen2.5-3B, Llama 3.2 3B) give much better results if your machine can
  handle them.
