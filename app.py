import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from checker import check_answer
from examples import EXAMPLES, POLICY

INDEX_HTML = Path(__file__).with_name("index.html")


class CheckerHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            html = INDEX_HTML.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if self.path == "/api/examples":
            self._send_json(200, {"policy": POLICY, "examples": EXAMPLES})
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/check":
            self._send_json(404, {"error": "Not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        report = check_answer(
            reference=data.get("reference", ""),
            answer=data.get("answer", ""),
            required_facts=data.get("required_facts") or None,
        )
        self._send_json(200, report.to_dict())

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8000), CheckerHandler)
    print("Running Policy Claim Checker at http://127.0.0.1:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
