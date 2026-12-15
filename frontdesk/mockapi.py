"""A thin client for the pack's mock API (python mock-api/server.py).
The mock stands in for every QWELL system. Nothing it receives is sent."""

import json
import urllib.error
import urllib.parse
import urllib.request


class MockAPIError(Exception):
    def __init__(self, status, body):
        super().__init__(f"mock API {status}: {body}")
        self.status = status
        self.body = body


class MockAPI:
    def __init__(self, base="http://127.0.0.1:8787", timeout=10):
        self.base = base.rstrip("/")
        self.timeout = timeout

    def _call(self, method, path, params=None, body=None):
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                parsed = json.loads(raw)
            except ValueError:
                parsed = raw.decode(errors="replace")
            raise MockAPIError(e.code, parsed) from None

    def get(self, path, **params):
        return self._call("GET", path, params=params)

    def post(self, path, body=None):
        return self._call("POST", path, body=body or {})

    # Shortcuts used across the jobs.
    def clock(self):
        return self.get("/clock")

    def clock_date(self):
        return self.clock()["now"][:10]

    def activation(self, as_of=None):
        return self.get("/org/activation", as_of=as_of)
