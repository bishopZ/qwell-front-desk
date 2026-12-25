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
from .jobs import digest as digest_mod
from .jobs import onboarding as onboarding_mod
from .jobs import pulse as pulse_mod
from .jobs import reporting
from .jobs.intake import Intake
from .jobs.onboarding import Onboarding
from .messages import has_required_lines, with_footer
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
                            "/api/run": self.run, "/api/pause": self.pause, "/api/demo/reset": self.demo_reset}
        self.get_routes["/api/people"] = self.people
        # (regex, handler) for paths with an id in them
        self.post_patterns = [
            (re.compile(r"^/api/gifts/([A-Za-z0-9-]+)/approve$"), self.gift_approve),
            (re.compile(r"^/api/gifts/([A-Za-z0-9-]+)/thank-you$"), self.gift_thank_you),
        ]
        self.get_routes["/api/board"] = self.board
        self.get_routes["/api/digest"] = self.digest
        self.post_routes["/api/digest"] = self.digest_write
        self.get_routes["/api/pulse"] = self.pulse
        self.post_patterns += [
            (re.compile(r"^/api/drafts/(DR-\d+)/approve$"), self.draft_approve),
            (re.compile(r"^/api/drafts/(DR-\d+)/reject$"), self.draft_reject),
            (re.compile(r"^/api/people/([A-Za-z0-9-]+)/handled$"), self.person_handled),
            (re.compile(r"^/api/people/([A-Za-z0-9-]+)/steps$"), self.person_step),
        ]

    def now(self):
        try:
            return self.mock.clock()["now"]
        except OSError:
            return None

    def _board(self, st=None):
        st = st or self.store.load()
        return reporting.board(st, self.mock.get("/org/signups"), self.mock.get("/org/opportunities"))

    def board(self):
        b = self._board()
        b["mock_restarted"] = self.mock_restarted()
        return b

    # CEO digest (FR-13): numbers from code, optional prose that is checked
    def digest(self):
        st = self.store.load()
        return digest_mod.view(st, self.mock, self._board(st))

    def digest_write(self, body=None):
        st = self.store.load()
        return digest_mod.write_prose(st, self.mock, self._board(st), self.claude, self.store,
                                      paused=self.settings.get("paused", False))

    # Work, cost and the January measures (FR-17 to FR-20): code only
    def pulse(self):
        return pulse_mod.view(self.store.load(), self.mock, self.settings)

    def mock_restarted(self):
        """The mock keeps its outbox in memory. If approved drafts' outbox ids are
        gone, it was restarted and its outbox no longer matches the store."""
        ids = {d.get("outbox_id") for d in self.store.load()["drafts"].values() if d.get("outbox_id")}
        if not ids:
            return False
        have = {i["id"] for i in self.mock.get("/outbox").get("items", [])}
        return not ids <= have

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
            "header": self._board(st)["header"],
            "paused": self.settings.get("paused", False),
            "model": self.settings.get("model"),
        }

    # Jobs
    def onboarding(self):
        return Onboarding(self.mock, self.claude, self.store, self.settings)

    def run(self, body=None):
        intake = Intake(self.mock, self.claude, self.store, self.settings).run()
        return {"intake": intake, "onboarding": self.onboarding().run()}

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

    # Approval (FR-6, AC-9)
    def draft_approve(self, body, did):
        st = self.store.load()
        d = st["drafts"].get(did)
        if not d:
            raise KeyError(did)
        if d["status"] not in ("pending", "blocked"):
            raise ValueError(f"{did} is {d['status']}; only pending or blocked drafts can be approved.")
        sid = d["person"]
        p = st["people"][sid]
        kind = "gift" if d.get("job") == "gifts" else "volunteer"
        if body.get("body") is not None and body["body"] != d["body"]:
            d["body"] = with_footer(body["body"], kind=kind, language=p.get("language", "en"))
            d["edited"] = True
        if body.get("subject") is not None and body["subject"] != d.get("subject"):
            d["subject"] = body["subject"]
            d["edited"] = True
        d["required_lines"] = has_required_lines(d["body"])
        paused = p.get("paused_purposes") or []
        if d["purpose"] in paused:   # the person paused it in an email the mock may not know about yet
            d["status"] = "blocked"
            d["block_reason"] = f"{d['purpose'].replace('_', ' ')} paused in the person's own email."
            self.store.save(st)
            return {"draft": d, "blocked": True}
        signup = self.mock.get(f"/org/signups/{sid}")
        channel = d.get("channel", "email")
        to = signup.get("phone") if channel == "sms" else signup.get("email")
        if not to:
            channel, to = "email", signup.get("email")
        msg = {"to": to, "channel": channel, "purpose": d["purpose"], "body": d["body"]}
        if channel != "sms":
            msg["subject"] = d.get("subject") or "From QWELL"
        try:
            out = self.mock.post("/outbox", msg)
        except MockAPIError as e:
            if e.status == 409:
                d["status"] = "blocked"
                d["block_reason"] = (e.body or {}).get("detail") or (e.body or {}).get("reason")
                self.store.save(st)
                return {"draft": d, "blocked": True}
            raise
        d.update(status="approved", outbox_id=out.get("id"), outbox_warnings=out.get("warnings", []),
                 approved_at=self.now(), block_reason=None)
        if d.get("opp_id"):
            try:
                a = self.mock.post("/org/assignments", {"person_ref": sid, "opp_id": d["opp_id"],
                                                        "note": "Offered by the front desk after approval."})
                d["assignment_id"] = a["assignment"]["assignment_id"]
            except MockAPIError as e:
                d["assignment_note"] = (e.body or {}).get("error") if isinstance(e.body, dict) else str(e.body)
        onboarding_mod.on_approved(st, d, d["approved_at"])
        self.store.save(st)
        self.onboarding().refresh()
        return {"draft": self.store.load()["drafts"][did], "blocked": False}

    def draft_reject(self, body, did):
        st = self.store.load()
        d = st["drafts"].get(did)
        if not d:
            raise KeyError(did)
        if d["status"] == "approved":
            raise ValueError(f"{did} is already approved and recorded in the outbox.")
        d["status"] = "rejected"
        d["reject_note"] = (body or {}).get("note", "")
        d["rejected_at"] = self.now()
        self.store.save(st)
        return {"draft": d}

    def person_handled(self, body, sid):
        st = self.store.load()
        if sid not in st["people"]:
            raise KeyError(sid)
        p = st["people"][sid]
        body = body or {}
        if body.get("kind") == "stuck":   # a person took the stuck item; the Board still shows Stuck
            if p.get("stuck"):
                p["stuck_ack"] = p["stuck"]["key"]
                p["stuck_note_by_person"] = body.get("note", "")
            self.store.save(st)
            return {"person": p}
        if body.get("kind") == "email":
            rec = (st.get("inbox") or {}).get(body.get("message_id") or "")
            if not rec or rec["person"] != sid:
                raise KeyError(body.get("message_id"))
            rec["handled"] = True
            self.store.save(st)
            return {"person": p}
        p["handled"] = True
        p["handled_note"] = (body or {}).get("note", "")
        p["handled_at"] = self.now()
        self.store.save(st)
        return {"person": p}

    def person_step(self, body, sid):
        """Record an onboarding step done outside the front desk, for example the
        signed agreement or a finished first task (onboarding_steps.json: "Record the signed date")."""
        body = body or {}
        step = body.get("step")
        today = self.mock.clock_date()
        on = (body.get("on") or today)[:10]
        try:
            onboarding_mod.d(on)
        except ValueError:
            raise ValueError("on must be a date like 2026-12-14") from None
        if on > today:
            raise ValueError(f"{on} is after the scenario clock ({today}).")
        p = self.store.update(lambda st: onboarding_mod.record_step(st, sid, step, on))
        self.onboarding().refresh()
        return {"person": self.store.load()["people"][sid]}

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
            ty["created_at"] = self.now()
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
        before = (ty["subject"], ty["body"])
        if "body" in body:
            ty["body"] = with_footer(body["body"], kind="gift")
        if "subject" in body:
            ty["subject"] = body["subject"]
        if ty["status"] != "approved" and (ty["subject"], ty["body"]) != before:
            ty["edited"] = True   # changed before approval; the page always posts both fields
        ty["names_purpose"] = g["purpose"].lower() in ty["body"].lower()
        ty["required_lines"] = has_required_lines(ty["body"])
        if body.get("approve"):
            ty["status"] = "approved"
            ty.setdefault("approved_at", self.now())
        self.store.save(st)
        return g

    def gifts_csv(self):
        return gifts_mod.to_csv(self.store.load()).encode(), "text/csv; charset=utf-8"

    def demo_reset(self, body=None):
        """Start the demo over: clear the front desk's memory, and reset the mock's
        clock and outbox with it so the two stay in step. The mock keeps task offers
        until it is restarted, so a repeated offer may show 'already_assigned'."""
        self.store.reset()
        self.mock.post("/clock/reset")
        self.mock.post("/outbox/reset")
        return {"reset": True, "clock": self.mock.clock()["now"]}

    def clock_advance(self, body):
        to = (body or {}).get("to")
        if not to:
            raise ValueError("Say where to move the clock, for example {\"to\": \"event_day\"}.")
        out = self.mock.post("/clock/advance", {"to": to})
        self.onboarding().refresh()   # code only: Stuck and promises follow the clock
        return out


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
            except OSError as e:
                return self._send(HTTPStatus.BAD_GATEWAY,
                                  {"error": "mock_api_unreachable",
                                   "detail": f"{type(e).__name__}: {e}. Is the mock API running at "
                                             f"{app.mock.base}? Start it with: python3 mock-api/server.py"})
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
