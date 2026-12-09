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
(`HuggingFaceTB/SmolLM2-360M-Instruct`, ~700 MB) into your Hugging Face cache.
Wait for the sidebar badge to say "Model ready", then chat.

> Pick a different model with the `LOCAL_MODEL` setting, e.g.
> `$env:LOCAL_MODEL="Qwen/Qwen2.5-0.5B-Instruct"; python server.py`

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `BACKEND` | `auto` | `auto`, `ollama`, or `transformers` |
| `LOCAL_MODEL` | `HuggingFaceTB/SmolLM2-360M-Instruct` | Hugging Face model id |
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

Working: chat UI, streaming replies, multiple conversations, Ollama and
Transformers backends. Verified end-to-end on Windows with a small
SmolLM2 model (see WORKLOG.md).

## Notes / limits

- Speed depends on your machine. CPU-only inference is slow but usable for
  short answers; a GPU makes it much faster.
- Conversations live in browser memory only — refreshing the page clears them.
- The default 360M model is small, so answers are simple. Bigger models
  (Qwen2.5-3B, Llama 3.2 3B) give much better results if your machine can
  handle them.
