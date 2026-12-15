"""The front desk's memory: one JSON file, frontdesk/state/state.json.
Git ignores it. Emails and phone numbers are never stored here."""

import json
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PATH = HERE / "state" / "state.json"

_lock = threading.Lock()


def empty():
    return {"people": {}, "drafts": {}, "promises": {}, "gifts": {}, "runs": [],
            "meta": {"version": 1, "clock_last_run": None, "next_ids": {}}}


class Store:
    def __init__(self, path=DEFAULT_PATH):
        self.path = Path(path)

    def load(self):
        with _lock:
            if not self.path.exists():
                return empty()
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)

    def save(self, state):
        with _lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
                f.write("\n")
            tmp.replace(self.path)

    def update(self, fn):
        """Load, apply fn(state), save, all under one lock. Returns fn's result."""
        with _lock:
            state = empty()
            if self.path.exists():
                with open(self.path, encoding="utf-8") as f:
                    state = json.load(f)
            result = fn(state)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
                f.write("\n")
            tmp.replace(self.path)
            return result

    def reset(self):
        self.save(empty())


def next_id(state, prefix):
    ids = state["meta"].setdefault("next_ids", {})
    n = ids.get(prefix, 1)
    ids[prefix] = n + 1
    return f"{prefix}-{n:04d}"
