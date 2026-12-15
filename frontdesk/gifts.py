"""The track's minimum demo (PRD FR-15): a pasted gift notice becomes a row a
volunteer can check against the source, then one thank-you draft and a CSV.
The numbers come from code, never from a model."""

import csv
import datetime as dt
import io
import re

from .messages import has_required_lines, with_footer

NOTICE_RE = re.compile(
    r"^\s*(?P<date>[A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})\.\s+"
    r"(?P<donor>.+?) gave \$(?P<amount>\d[\d,]*(?:\.\d{2})?) for (?P<purpose>.+?)\.\s+"
    r"Gift reference (?P<ref>[A-Za-z0-9-]+)\.?\s*$")

FIELDS = ["date", "donor", "amount", "purpose", "reference"]


def _date(text):
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%b. %d, %Y"):
        try:
            return dt.datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def parse(text):
    """Return the row and whether every field was found."""
    m = NOTICE_RE.match(text or "")
    if not m:
        return {f: "" for f in FIELDS}, False
    amount = float(m["amount"].replace(",", ""))
    row = {"date": _date(m["date"]), "donor": m["donor"].strip(),
           "amount": int(amount) if amount.is_integer() else amount,
           "purpose": m["purpose"].strip(), "reference": m["ref"].strip()}
    return row, all(row.values())


def add_notice(state, text, clock_now=None):
    """Store a pasted notice. A reference already seen is flagged, not added."""
    row, complete = parse(text)
    ref = row["reference"]
    if ref and ref in state["gifts"]:
        g = state["gifts"][ref]
        g["duplicates_seen"] = g.get("duplicates_seen", 0) + 1
        g.setdefault("duplicate_sources", []).append(text.strip())
        return {"duplicate": True, "gift": g}
    key = ref or f"UNREAD-{len(state['gifts']) + 1:03d}"
    g = {**row, "key": key, "source": text.strip(), "complete": complete, "status": "to_check",
         "duplicates_seen": 0, "added_at": clock_now, "thank_you": None}
    state["gifts"][key] = g
    return {"duplicate": False, "gift": g}


def approve_row(state, key, edits):
    g = state["gifts"][key]
    for f in FIELDS:
        if f in edits:
            g[f] = edits[f]
    if not str(g.get("amount", "")).strip():
        raise ValueError("The amount is empty. Check it against the source.")
    g["amount"] = float(str(g["amount"]).replace("$", "").replace(",", ""))
    if g["amount"].is_integer():
        g["amount"] = int(g["amount"])
    g["status"] = "approved"
    return g


def draft_thank_you(claude, gift):
    out = claude.ask(
        "gifts", "draft_message",
        {"task": "Write a short thank-you email from QWELL for this gift. Name what the gift is for, "
                 "say plainly what it helps with, and do not invent any facts, numbers or promises.",
         "donor_label": gift["donor"], "amount_usd": gift["amount"], "stated_purpose": gift["purpose"],
         "gift_date": gift["date"], "sign_off": "The QWELL team"},
        subject_id=gift["key"], max_tokens=600)
    body = with_footer(out.get("body", ""), kind="gift")
    return {"subject": out.get("subject", "Thank you"), "body": body, "status": "draft",
            "names_purpose": gift["purpose"].lower() in body.lower(),
            "required_lines": has_required_lines(body)}


def to_csv(state):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "donor", "amount", "purpose", "reference", "source", "thank_you_status", "thank_you"])
    for g in state["gifts"].values():
        if g["status"] != "approved":
            continue
        ty = g.get("thank_you") or {}
        w.writerow([g["date"], g["donor"], g["amount"], g["purpose"], g["reference"], g["source"],
                    ty.get("status", ""), ty.get("body", "")])
    return buf.getvalue()


def total(state):
    return sum(g["amount"] for g in state["gifts"].values() if g["status"] == "approved")
