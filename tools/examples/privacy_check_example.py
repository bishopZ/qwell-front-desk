#!/usr/bin/env python3
"""A minimal privacy check for one analytics event (track 4).

    python tools/score_privacy_check.py tools/examples/privacy_check_example.py
    python tools/examples/privacy_check_example.py      # runs the brief's two cases

The policy is an allowlist: each allowed field maps to the only values it may hold. Anything
else rejects the whole event before it is stored or logged. Messages name the field and never
repeat its value, so a rejection is safe to log. To reuse it for a second feature, call
make_check() with that feature's allowlist.
"""
import logging

log = logging.getLogger("privacy_check_example")

RESOURCE_VIEW = {
    "event": {"resource_view"},
    "topic": {"housing", "healthcare", "mental_health", "food", "legal_help", "employment", "community"},
}


def make_check(allowed: dict):
    def check(event: dict):
        if not isinstance(event, dict):
            return False, "Event must be a JSON object"
        for field in event:
            if field not in allowed:
                log.info("rejected event: unexpected field")  # no field value in the log
                return False, f"Unexpected field: {field}"
        for field, values in allowed.items():
            if field not in event:
                return False, f"Missing field: {field}"
            if not isinstance(event[field], str) or event[field] not in values:
                return False, f"Value not allowed for field: {field}"
        return True, "ok"
    return check


check = make_check(RESOURCE_VIEW)


if __name__ == "__main__":
    for e in ({"event": "resource_view", "topic": "housing"},
              {"event": "resource_view", "topic": "housing", "note": "DEMO_PRIVATE_17"}):
        print(check(e))
