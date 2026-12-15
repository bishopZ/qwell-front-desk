"""The front desk's local web server (standard library only).
Serves the dashboard page and a small JSON API on http://127.0.0.1:8788."""

import json
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from . import gifts as gifts_mod
from . import settings as settings_mod
from .claude import Claude, ClaudeError
from .jobs.intake import Intake
from .mockapi import MockAPI, MockAPIError
from .store import Store

STATIC = Path(__file__).resolve().parent / "static"


class App:
    """Holds what a request needs. Tests build one with their own ports and store."""

    def __init__(self, settings=None, store=None, mock=None, claude=None):
        self.settings = settings or settings_mod.load()
        self.store = store or Store()
        self.mock = mock or MockAPI(self.settings["mock_api"])
        self.claude = claude or Claude(self.settings, store=self.store, clock=self.now)
        self.get_routes = {"/api/state": self.state, "/api/gifts": self.gifts_list,
                           "/api/gifts.csv": self.gifts_csv}
        self.settings_path = settings_mod.SETTINGS_PATH
        self.post_routes = {"/api/clock/advance": self.clock_advance, "/api/gifts": self.gift_add,
                            "/api/run": self.run, "/api/pause": self.pause}
        self.get_routes["/api/people"] = self.people
        # (regex, handler) for paths with an id in them
        self.post_patterns = [
            (re.compile(r"^/api/gifts/([A-Za-z0-9-]+)/approve$"), self.gift_approve),
            (re.compile(r"^/api/gifts/([A-Za-z0-9-]+)/thank-you$"), self.gift_thank_you),
        ]

    def now(self):
        try:
            return self.mock.clock()["now"]
        except OSError:
            return None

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

    # Jobs
    def run(self, body=None):
        return {"intake": Intake(self.mock, self.claude, self.store, self.settings).run()}

    def pause(self, body):
        """FR-16: one switch stops all agent drafting. Queued drafts stay queued."""
        self.settings["paused"] = bool((body or {}).get("paused"))
        cfg = settings_mod.load(self.settings_path)
        cfg["paused"] = self.settings["paused"]
        settings_mod.save(cfg, self.settings_path)
        return {"paused": self.settings["paused"]}

    def people(self):
        st = self.store.load()
        return {"people": st["people"], "drafts": st["drafts"]}

    # Gifts (FR-15, the track's minimum demo)
    def gifts_list(self):
        st = self.store.load()
        return {"gifts": list(st["gifts"].values()), "total": gifts_mod.total(st)}

    def gift_add(self, body):
        text = (body or {}).get("text", "").strip()
        if not text:
            raise ValueError("Paste a gift notice first.")
        st = self.store.load()
        result = gifts_mod.add_notice(st, text, clock_now=self.now())
        self.store.save(st)
        return result

    def gift_approve(self, body, key):
        st = self.store.load()
        if key not in st["gifts"]:
            raise KeyError(key)
        g = gifts_mod.approve_row(st, key, body or {})
        self.store.save(st)
        if not g.get("thank_you"):
            ty = gifts_mod.draft_thank_you(self.claude, g)  # saves a run record
            st = self.store.load()
            st["gifts"][key]["thank_you"] = ty
            self.store.save(st)
            g = st["gifts"][key]
        return g

    def gift_thank_you(self, body, key):
        from .messages import has_required_lines, with_footer
        st = self.store.load()
        g = st["gifts"].get(key)
        if not g or not g.get("thank_you"):
            raise KeyError(key)
        ty = g["thank_you"]
        if "body" in body:
            ty["body"] = with_footer(body["body"], kind="gift")
            ty["edited"] = True
        if "subject" in body:
            ty["subject"] = body["subject"]
        ty["names_purpose"] = g["purpose"].lower() in ty["body"].lower()
        ty["required_lines"] = has_required_lines(ty["body"])
        if body.get("approve"):
            ty["status"] = "approved"
        self.store.save(st)
        return g

    def gifts_csv(self):
        return gifts_mod.to_csv(self.store.load()).encode(), "text/csv; charset=utf-8"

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

        def _dispatch(self, routes, body=None, patterns=()):
            path = urlparse(self.path).path
            if path == "/" and self.command == "GET":
                return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
            fn, args = routes.get(path), ()
            if not fn:
                for rx, handler in patterns:
                    m = rx.match(path)
                    if m:
                        fn, args = handler, m.groups()
                        break
            if not fn:
                return self._send(404, {"error": "not_found", "path": path})
            try:
                out = fn(body, *args) if body is not None else fn(*args)
                if isinstance(out, tuple):
                    return self._send(200, out[0], out[1])
                return self._send(200, out)
            except KeyError as e:
                return self._send(404, {"error": "not_found", "detail": str(e)})
            except ClaudeError as e:
                return self._send(HTTPStatus.BAD_GATEWAY, {"error": "claude", "detail": str(e)})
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
            self._dispatch(app.post_routes, body, app.post_patterns)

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
