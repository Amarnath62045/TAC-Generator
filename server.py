"""Local HTTP server for the Three-Address Code Generator Web Studio."""

import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from tac_compiler import compile_source

PROJECT_ROOT = Path(__file__).resolve().parent
WEB_DIR = PROJECT_ROOT / "web"
SAMPLES_DIR = PROJECT_ROOT / "samples"


def load_samples() -> list[dict]:
    samples: list[dict] = []
    for path in sorted(SAMPLES_DIR.glob("*.mc")):
        text = path.read_text(encoding="utf-8")
        first_line = text.splitlines()[0].lstrip("/ ").strip() if text else path.stem
        samples.append(
            {
                "id": path.name,
                "title": first_line or path.stem,
                "code": text,
            }
        )
    return samples


class StudioRequestHandler(BaseHTTPRequestHandler):
    """Serves static Web Studio assets and JSON compiler API endpoints."""

    def log_message(self, format: str, *args) -> None:
        return  # Keep terminal output clean

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            self.send_error(404, "File not found")
            return
        ctype, _ = mimetypes.guess_type(str(file_path))
        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(200, {"status": "ok"})
            return
        if parsed.path == "/api/samples":
            self._send_json(200, {"samples": load_samples()})
            return

        rel = "index.html" if parsed.path in ("/", "") else parsed.path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())):
            self.send_error(403, "Forbidden")
            return
        self._send_file(target)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/compile":
            self._send_json(404, {"error": "Endpoint not found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length)
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"success": False, "error": {"message": "Invalid JSON body"}})
            return

        source = data.get("source", "")
        optimize = bool(data.get("optimize", True))
        run_vm = bool(data.get("run_vm", True))

        result = compile_source(source, optimize=optimize, run_vm=run_vm)
        self._send_json(200, result.to_dict())


def start_server(port: int = 8080, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioRequestHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"TAC Compiler Studio running at {url}")
    print("Press Ctrl+C to stop the server.")

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down TAC Compiler Studio...")
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    start_server()
