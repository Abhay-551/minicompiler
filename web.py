"""Dependency-free local web playground for minicompiler."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

from compiler import CompileError, SUPPORTED_TARGETS, compile_source
from compiler.lexer import tokenize
from compiler.parser import Parser


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"


class PlaygroundHandler(BaseHTTPRequestHandler):
    server_version = "MiniCompiler/1.0"

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/targets":
            self.send_json(200, {"targets": list(SUPPORTED_TARGETS)})
            return
        if path == "/":
            path = "/index.html"

        requested = (WEB_ROOT / path.lstrip("/")).resolve()
        if WEB_ROOT not in requested.parents:
            self.send_json(403, {"error": "Forbidden"})
            return
        if not requested.is_file():
            self.send_json(404, {"error": "Not found"})
            return

        body = requested.read_bytes()
        content_type = mimetypes.guess_type(requested.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != "/api/compile":
            self.send_json(404, {"error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 20000:
                self.send_json(413, {"error": "Source must be 20,000 characters or fewer"})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            source = payload.get("source", "")
            target = payload.get("target", "python")
            include = payload.get("include", [])
            code = compile_source(source, target, filename="<web>")

            response = {"code": code, "target": target}
            if "tokens" in include:
                response["tokens"] = tokenize(source)
            if "ast" in include:
                response["ast"] = repr(Parser(tokenize(source), filename="<input>").parse())
            self.send_json(200, response)
        except CompileError as error:
            self.send_json(400, {"error": str(error)})
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "Invalid JSON request"})

    def log_message(self, format_string, *args):
        print(f"[web] {format_string % args}")


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8080), PlaygroundHandler)
    print("Mini compiler playground: http://127.0.0.1:8080")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
