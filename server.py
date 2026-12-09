"""
LocalChat server — a small, dependency-light web server that runs a language
model ON THIS MACHINE. No API keys, no cloud calls.

Two backends:
  * "ollama"       — talks to a local Ollama daemon (http://localhost:11434).
                     Easiest if you have Ollama installed; it manages the model.
  * "transformers" — loads a Hugging Face model directly with PyTorch.

Pick one with the BACKEND env var. If unset, the server auto-detects: it uses
Ollama when reachable, otherwise Transformers.

Environment variables:
  BACKEND      = auto | ollama | transformers
  LOCAL_MODEL  = model id (default: HuggingFaceTB/SmolLM2-360M-Instruct)
  OLLAMA_MODEL = model name for Ollama (default: llama3.2:1b)
  OLLAMA_HOST  = default http://127.0.0.1:11434
  PORT         = default 8000
"""

import json
import os
import threading
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

MODEL_ID = os.environ.get("LOCAL_MODEL", "HuggingFaceTB/SmolLM2-135M-Instruct")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
PORT = int(os.environ.get("PORT", "8000"))
BACKEND = os.environ.get("BACKEND", "auto").lower()
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

state = {
    "ready": False,
    "status": "starting",
    "backend": BACKEND,
    "model": MODEL_ID,
    "error": None,
}


# --------------------------------------------------------------------------
# Ollama backend
# --------------------------------------------------------------------------
def ollama_available():
    try:
        with urllib.request.urlopen(OLLAMA_HOST + "/api/tags", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def ollama_stream(messages, write):
    """POST to Ollama's chat API and forward each token as an SSE delta."""
    payload = json.dumps(
        {"model": OLLAMA_MODEL, "messages": messages, "stream": True}
    ).encode()
    req = urllib.request.Request(
        OLLAMA_HOST + "/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as resp:
        for raw in resp:
            raw = raw.strip()
            if not raw:
                continue
            try:
                obj = json.loads(raw)
            except Exception:
                continue
            chunk = (obj.get("message") or {}).get("content")
            if chunk:
                write(chunk)
            if obj.get("done"):
                break


# --------------------------------------------------------------------------
# Transformers backend
# --------------------------------------------------------------------------
_model = None
_tokenizer = None


def load_transformers():
    global _model, _tokenizer
    try:
        state["status"] = "importing transformers..."
        from transformers import AutoModelForCausalLM, AutoTokenizer

        state["status"] = "downloading / loading model (first run can take a while)..."
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        _model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype="auto")
        _model.eval()
        state["ready"] = True
        state["status"] = "ready"
        print("Model loaded:", MODEL_ID, flush=True)
    except Exception as exc:  # noqa: BLE001
        state["error"] = str(exc)
        state["status"] = "error: " + str(exc)
        print("Model load error:", exc, flush=True)


def transformers_stream(messages, write):
    import torch
    from transformers import TextIteratorStreamer

    if hasattr(_tokenizer, "apply_chat_template"):
        try:
            prompt = _tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        except Exception:
            prompt = _plain_prompt(messages)
    else:
        prompt = _plain_prompt(messages)

    inputs = _tokenizer(prompt, return_tensors="pt")
    streamer = TextIteratorStreamer(
        _tokenizer, skip_prompt=True, skip_special_tokens=True
    )
    kwargs = dict(
        **inputs,
        streamer=streamer,
        max_new_tokens=512,
        do_sample=True,
        temperature=0.7,
        top_p=0.9,
        pad_token_id=_tokenizer.eos_token_id,
    )

    thread = threading.Thread(
        target=lambda: _generate(torch, kwargs), daemon=True
    )
    thread.start()

    for text in streamer:
        if text:
            write(text)
    thread.join(timeout=1)


def _generate(torch, kwargs):
    with torch.no_grad():
        _model.generate(**kwargs)


def _plain_prompt(messages):
    out = ""
    for m in messages:
        out += f"{str(m.get('role', 'user')).capitalize()}: {m.get('content', '')}\n"
    return out + "Assistant: "


# --------------------------------------------------------------------------
# Startup
# --------------------------------------------------------------------------
def start_backend():
    global state
    if BACKEND in ("auto", "ollama") and ollama_available():
        state["backend"] = "ollama"
        state["model"] = OLLAMA_MODEL
        state["ready"] = True
        state["status"] = "ready (Ollama)"
        state["refresh_ready"] = True
        print(f"Using Ollama at {OLLAMA_HOST} with model {OLLAMA_MODEL}", flush=True)
        # Warm the model so /api/chat does not hang on first message.
        threading.Thread(target=_ollama_warmup, daemon=True).start()
        return

    if BACKEND == "ollama":
        state["status"] = "error: Ollama not reachable at " + OLLAMA_HOST
        state["error"] = state["status"]
        return

    state["backend"] = "transformers"
    state["model"] = MODEL_ID
    load_transformers()


def _ollama_warmup():
    try:
        payload = json.dumps(
            {"model": OLLAMA_MODEL, "messages": [{"role": "user", "content": "hi"}],
             "stream": False, "options": {"num_predict": 1}}
        ).encode()
        req = urllib.request.Request(
            OLLAMA_HOST + "/api/chat", data=payload,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=900).read()
        state["status"] = "ready (Ollama)"
        print("Ollama model warmed up:", OLLAMA_MODEL, flush=True)
    except Exception as exc:  # noqa: BLE001
        state["status"] = "ready (Ollama; first reply may load the model)"
        print("Ollama warmup skipped:", exc, flush=True)


# --------------------------------------------------------------------------
# HTTP layer
# --------------------------------------------------------------------------
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self.send_json(state)
            return
        if path in ("/", "/index.html"):
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/chat":
            self.handle_chat()
            return
        self.send_error(404)

    def handle_chat(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            messages = json.loads(self.rfile.read(length).decode("utf-8")).get(
                "messages", []
            )
        except Exception as exc:  # noqa: BLE001
            self.send_error(400, str(exc))
            return

        self.send_sse_headers()

        def write(delta):
            self.wfile.write(
                ("data: " + json.dumps({"delta": delta}) + "\n\n").encode()
            )
            self.wfile.flush()

        try:
            if state["backend"] == "ollama" and "refresh_ready" in state:
                ollama_stream(messages, write)
            elif state["ready"]:
                transformers_stream(messages, write)
            else:
                self.wfile.write(
                    ("data: " + json.dumps({"error": "Model not ready: " + state["status"]}) + "\n\n").encode()
                )
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as exc:  # noqa: BLE001
            try:
                self.wfile.write(
                    ("data: " + json.dumps({"error": str(exc)}) + "\n\n").encode()
                )
            except Exception:
                pass
        finally:
            try:
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
            except Exception:
                pass

    def send_json(self, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_sse_headers(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    print(f"LocalChat on http://localhost:{PORT}", flush=True)
    threading.Thread(target=start_backend, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
