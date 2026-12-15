"""The front desk's local web server (standard library only).
Serves the dashboard page and a small JSON API on http://127.0.0.1:8788."""

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from . import settings as settings_mod
from .mockapi import MockAPI, MockAPIError
from .store import Store

STATIC = Path(__file__).resolve().parent / "static"


class App:
    """Holds what a request needs. Tests build one with their own ports and store."""

    def __init__(self, settings=None, store=None, mock=None):
        self.settings = settings or settings_mod.load()
        self.store = store or Store()
        self.mock = mock or MockAPI(self.settings["mock_api"])
        self.get_routes = {"/api/state": self.state}
        self.post_routes = {"/api/clock/advance": self.clock_advance}

    def header(self, state):
        """The one-line count strip. Filled in as later tasks add people and drafts."""
        people = state["people"].values()
        drafts = state["drafts"].values()
        return {
            "waiting_on_reply": sum(1 for p in people if p.get("column") == "to_reply"),
            "needs_you": sum(1 for d in drafts if d.get("status") in ("pending", "blocked"))
                         + sum(1 for p in people if p.get("column") == "needs_you" and not p.get("draft")),
            "stuck": sum(1 for p in people if p.get("column") == "stuck"),
        }

    def state(self, query=None):
        clock = self.mock.clock()
        date = clock["now"][:10]
        activation = self.mock.activation(as_of=date)
        st = self.store.load()
        return {
            "clock": {"now": clock["now"], "date": date,
                      "jumps": [j["name"] for j in clock.get("suggested_jumps", [])]},
            "counts": activation["counts"],
            "counts_rule": activation.get("rule"),
            "header": self.header(st),
            "paused": self.settings.get("paused", False),
            "model": self.settings.get("model"),
        }

    def clock_advance(self, body):
        to = (body or {}).get("to")
        if not to:
            raise ValueError("Say where to move the clock, for example {\"to\": \"event_day\"}.")
        return self.mock.post("/clock/advance", {"to": to})


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

        def _send(self, status, payload, ctype="application/json"):
            body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _dispatch(self, routes, body=None):
            path = urlparse(self.path).path
            if path == "/" and self.command == "GET":
                return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
            fn = routes.get(path)
            if not fn:
                return self._send(404, {"error": "not_found", "path": path})
            try:
                return self._send(200, fn(body) if body is not None else fn())
            except MockAPIError as e:
                return self._send(HTTPStatus.BAD_GATEWAY,
                                  {"error": "mock_api", "status": e.status, "detail": e.body})
            except ConnectionError:
                return self._send(HTTPStatus.BAD_GATEWAY, {"error": "mock_api_unreachable"})
            except OSError:
                return self._send(HTTPStatus.BAD_GATEWAY,
                                  {"error": "mock_api_unreachable",
                                   "detail": "Start it with: python mock-api/server.py"})
            except ValueError as e:
                return self._send(400, {"error": "bad_request", "detail": str(e)})

        def do_GET(self):
            self._dispatch(app.get_routes)

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b"{}"
            try:
                body = json.loads(raw or b"{}")
            except ValueError:
                return self._send(400, {"error": "bad_json"})
            self._dispatch(app.post_routes, body)

    return Handler


def serve(app=None, host="127.0.0.1", port=None):
    app = app or App()
    port = port or app.settings.get("port", 8788)
    httpd = ThreadingHTTPServer((host, port), make_handler(app))
    print(f"Front desk on http://{host}:{port}  (mock API {app.mock.base})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
