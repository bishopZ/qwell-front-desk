#!/usr/bin/env python3
"""Call one mock-API extension in-process, with no server and no port.

    python tools/ext/_try.py <ext> GET /clock
    python tools/ext/_try.py <ext> POST /outbox '{"to": "a@example.org", "purpose": "program_updates"}'
    python tools/ext/_try.py <ext> --smoke tools/ext/smoke_<area>.py

<ext> is the file name in mock-api/ext without .py. Only that extension (plus the
core routes) is loaded. The payload goes through a JSON round trip, as over HTTP.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]


def load_server(ext):
    os.environ["MOCK_EXT_ONLY"] = ext
    spec = importlib.util.spec_from_file_location("mock_server", ROOT / "mock-api" / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_call(srv):
    def call(base, method, path, body=None):
        if body is not None:
            body = json.loads(json.dumps(body))
        url = urlparse(path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        p = unquote(url.path).rstrip("/") or "/"
        allowed = False
        for m, pat, fn in srv.ROUTES:
            mt = pat.match(p)
            if mt and m != method:
                allowed = True
            if mt and m == method:
                status, payload = fn(q, body if method == "POST" else None, **mt.groupdict())
                return status, json.loads(json.dumps(payload))
        return (405, {"error": "method_not_allowed"}) if allowed else (404, {"error": "no_such_endpoint"})
    return call


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    srv = load_server(sys.argv[1])
    call = make_call(srv)
    if sys.argv[2] == "--smoke":
        p = Path(sys.argv[3])
        spec = importlib.util.spec_from_file_location(p.stem, p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fails = mod.smoke(call, "")
        print("FAILED:\n - " + "\n - ".join(fails) if fails else f"{p.stem}: passed in-process")
        sys.exit(1 if fails else 0)
    method, path = sys.argv[2], sys.argv[3]
    # Git Bash turns "/clock" into "C:/Program Files/Git/clock"; undo that, and allow "clock".
    import re
    path = path.replace(chr(92), "/")
    path = re.sub(r"^[A-Za-z]:/.*?/Git(?=/)", "", path)
    if not path.startswith("/"):
        path = "/" + path
    body = json.loads(sys.argv[4]) if len(sys.argv) > 4 else ({} if method == "POST" else None)
    status, payload = call("", method, path, body)
    print(status)
    print(json.dumps(payload, indent=2)[:6000])


if __name__ == "__main__":
    main()
