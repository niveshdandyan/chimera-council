#!/usr/bin/env python3
"""Chimera Council — HTTP Server.

Serves the dashboard UI and runs the Chimera pipeline via SSE-streamed API.
"""

import json
import os
import signal
import sys
import threading
import time
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Empty, Queue

from chimera import run_chimera, MODES, DEFAULT_MODELS

STATIC_DIR = Path(__file__).resolve().parent / "static"

AVAILABLE_MODELS = [
    {"id": "anthropic/claude-sonnet-4.5", "name": "Claude Sonnet 4.5", "provider": "Anthropic"},
    {"id": "anthropic/claude-opus-4.5", "name": "Claude Opus 4.5", "provider": "Anthropic"},
    {"id": "openai/gpt-4o", "name": "GPT-4o", "provider": "OpenAI"},
    {"id": "openai/gpt-5.1", "name": "GPT-5.1", "provider": "OpenAI"},
    {"id": "google/gemini-2.5-flash", "name": "Gemini 2.5 Flash", "provider": "Google"},
    {"id": "google/gemini-2.5-pro", "name": "Gemini 2.5 Pro", "provider": "Google"},
    {"id": "x-ai/grok-4", "name": "Grok 4", "provider": "xAI"},
    {"id": "moonshotai/kimi-k2.5", "name": "Kimi K2.5", "provider": "Moonshot"},
    {"id": "deepseek/deepseek-r1", "name": "DeepSeek R1", "provider": "DeepSeek"},
]

MIME_TYPES = {
    ".html": "text/html", ".css": "text/css", ".js": "application/javascript",
    ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}


class ChimeraRequestHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, api_key: str = "", **kwargs):
        self.api_key = api_key
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, data, status=HTTPStatus.OK):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status, message):
        self._send_json({"error": message}, status=status)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return None
        return json.loads(self.rfile.read(length))

    def _serve_static(self, filepath: Path):
        if not filepath.is_file():
            self._send_error_json(HTTPStatus.NOT_FOUND, "File not found")
            return
        mime = MIME_TYPES.get(filepath.suffix, "application/octet-stream")
        body = filepath.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        from urllib.parse import urlparse
        path = urlparse(self.path).path

        if path == "/" or path == "/index.html":
            self._serve_static(STATIC_DIR / "index.html")
        elif path.startswith("/static/"):
            safe_name = Path(path.split("/static/", 1)[1]).name
            self._serve_static(STATIC_DIR / safe_name)
        elif path == "/api/models":
            self._send_json({"models": AVAILABLE_MODELS})
        elif path == "/api/modes":
            self._send_json({"modes": {k: v["description"] for k, v in MODES.items()}})
        elif path == "/health":
            self._send_json({"status": "ok", "service": "chimera-council", "version": "1.0"})
        else:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self):
        from urllib.parse import urlparse
        path = urlparse(self.path).path

        if path == "/api/chimera/run":
            self._handle_chimera_run()
        else:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Not found")

    def _handle_chimera_run(self):
        body = self._read_json_body()
        if not body or "prompt" not in body:
            self._send_error_json(HTTPStatus.BAD_REQUEST, "Missing 'prompt'")
            return

        prompt = body["prompt"]
        mode = body.get("mode", "full")
        model_ids = body.get("models", None)

        if mode not in MODES:
            self._send_error_json(HTTPStatus.BAD_REQUEST,
                                  f"Unknown mode '{mode}'. Available: {', '.join(MODES.keys())}")
            return

        # Set up SSE response
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self._set_cors_headers()
        self.end_headers()

        event_queue = Queue()
        sentinel = object()

        def _emit(event):
            event_queue.put(event)

        def _run_pipeline():
            try:
                result = run_chimera(prompt, self.api_key, mode=mode,
                                     model_ids=model_ids, emit=_emit)
                # Send final result
                event_queue.put({"type": "final_result", "result": {
                    "prompt": result["prompt"],
                    "mode": result["mode"],
                    "final_answer": result.get("final_answer", ""),
                    "final_source": result.get("final_source", ""),
                    "total_duration": result.get("total_duration", 0),
                    # Include phase summaries (without full content to keep SSE small)
                    "phases_completed": list(result.get("phases", {}).keys()),
                }})
            except Exception as exc:
                event_queue.put({"type": "error", "error": str(exc)})
            finally:
                event_queue.put(sentinel)

        thread = threading.Thread(target=_run_pipeline, daemon=True)
        thread.start()

        try:
            keepalive_interval = 5
            last_keepalive = time.monotonic()

            while True:
                try:
                    item = event_queue.get(timeout=1)
                    if item is sentinel:
                        break
                    line = f"data: {json.dumps(item)}\n\n"
                    self.wfile.write(line.encode())
                    self.wfile.flush()
                    last_keepalive = time.monotonic()
                except Empty:
                    # Send keepalive if no events for a while
                    if time.monotonic() - last_keepalive > keepalive_interval:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
                        last_keepalive = time.monotonic()

            self.wfile.write(b"data: {\"type\":\"done\"}\n\n")
            self.wfile.flush()
            time.sleep(0.2)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            thread.join(timeout=10)

    def log_message(self, format, *args):
        sys.stderr.write(f"[chimera] {args[0]} {args[1]} {args[2]}\n")


def run_server(port: int, api_key: str):
    handler = partial(ChimeraRequestHandler, api_key=api_key)
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)

    def _shutdown(signum, _frame):
        print(f"\nReceived signal {signum}, shutting down...")
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    print(f"🧬 Chimera Council server running on http://localhost:{port}")
    print(f"   Static files: {STATIC_DIR}")
    print(f"   API key configured: {'yes' if api_key else 'NO (set AI_GATEWAY_API_KEY)'}")
    print(f"   Available modes: {', '.join(MODES.keys())}")

    try:
        server.serve_forever()
    finally:
        server.server_close()
        print("Server stopped.")


if __name__ == "__main__":
    port = int(os.environ.get("CHIMERA_PORT", "8788"))
    api_key = os.environ.get("AI_GATEWAY_API_KEY", "")
    run_server(port, api_key)
