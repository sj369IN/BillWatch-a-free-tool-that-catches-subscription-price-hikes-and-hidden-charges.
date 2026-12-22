"""BillWatch: a local web app. Run: python app.py"""
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from detector import analyze

PAGE = Path(__file__).parent / "static" / "index.html"
MAX_BYTES = 5_000_000


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html")
        else:
            self.send(404, b"Not found", "text/plain")

    def do_POST(self):
        if self.path != "/analyze":
            return self.send(404, b"Not found", "text/plain")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BYTES:
                raise ValueError("Choose a CSV file under 5 MB.")
            result, code = analyze(self.rfile.read(size).decode("utf-8-sig", "replace")), 200
        except ValueError as error:
            result, code = {"error": str(error)}, 400
        self.send(code, json.dumps(result).encode(), "application/json")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)  # this computer only
    print("BillWatch is running at http://127.0.0.1:8000 (Ctrl+C to stop)")
    webbrowser.open("http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
