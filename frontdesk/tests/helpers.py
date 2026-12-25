"""Starts a private mock API (own port, fresh clock) and a front desk server for tests."""
import urllib.error

import json
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from frontdesk import settings as settings_mod
from frontdesk.claude import Claude
from frontdesk.mockapi import MockAPI
from frontdesk.server import App, make_handler
from frontdesk.store import Store

REPO = Path(__file__).resolve().parents[2]


def wait_for(url, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=1).read()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"nothing answered at {url}")


class Harness:
    def __init__(self, mock_port=8797, app_port=8798, app_cls=App, fake_client=None):
        self.mock_port, self.app_port = mock_port, app_port
        self.mock_proc = subprocess.Popen(
            [sys.executable, str(REPO / "mock-api" / "server.py"), "--port", str(mock_port)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=REPO)
        wait_for(f"http://127.0.0.1:{mock_port}/clock")
        self.tmp = tempfile.TemporaryDirectory()
        cfg = settings_mod.load()
        cfg["mock_api"] = f"http://127.0.0.1:{mock_port}"
        self.mock = MockAPI(cfg["mock_api"])
        store = Store(Path(self.tmp.name) / "state.json")
        claude = Claude(cfg, store=store, client=fake_client, error_log=Path(self.tmp.name) / "errors.log") \
            if fake_client is not None else None
        self.app = app_cls(settings=cfg, store=store, mock=self.mock, claude=claude)
        self.app.claude.clock = self.app.now   # as the real App does, so run records carry the scenario time
        self.httpd = ThreadingHTTPServer(("127.0.0.1", app_port), make_handler(self.app))
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def get(self, path, raw=False):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.app_port}{path}", timeout=10) as r:
            data = r.read()
            return data.decode() if raw else json.loads(data)

    def post(self, path, body):
        req = urllib.request.Request(f"http://127.0.0.1:{self.app_port}{path}",
                                     data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.mock_proc.terminate()
        self.mock_proc.wait(timeout=5)
        self.tmp.cleanup()
