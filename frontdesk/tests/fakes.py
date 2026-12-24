"""A stand-in for the Anthropic client, so tests run without a key."""

import re
from types import SimpleNamespace


def block(content, label):
    m = re.search(rf'<untrusted_input source="{label}">\n(.*?)\n</untrusted_input>', content, re.S)
    return m.group(1) if m else ""


def other_forms(kw):
    """Stand-in answers for the onboarding forms. The email reader is written
    to misbehave the way a model might: its summary of the survey email
    repeats the survey, so the code filter has something to catch."""
    name = kw["tool_choice"]["name"]
    content = kw["messages"][0]["content"]
    if name == "read_email":
        body = block(content, "email_body")
        low = body.lower()
        m = re.search(r"about (\d+) minutes a week", low)
        pause = ["fundraising_appeals"] if "pause the fundraising" in low else []
        summary = ("Filled out the GREATER wellbeing survey." if "survey" in low else
                   "Has about 15 minutes a week now." if m else "Asked to pause fundraising emails." if pause else "")
        return {"minutes_per_week": int(m.group(1)) if m else None, "pause_purposes": pause, "resume_purposes": [],
                "needs_person_reason": "Asks for a 2026 gift summary." if "summary of what i gave" in low else "",
                "summary": summary}
    if name == "draft_message":
        title = re.search(r"^task_title: (.*)$", content, re.M)
        return {"subject": "From QWELL",
                "body": "Hi, " + (f"would you like this task: {title.group(1)}?" if title else "thank you.")
                        + "\n\nThe QWELL team"}
    if name == "digest_prose":   # repeats two numbers it was given
        n = dict(re.findall(r"^Last week: (.+?): (\d+)$", content, re.M))
        return {"prose": f"Last week brought {n['New website signups']} new signups, and "
                         f"{n['First replies to website signups']} people got a first reply."}
    return {}


class FakeClient:
    def __init__(self, reply=None, raise_exc=None, usage=(120, 40)):
        self.reply = reply or {}
        self.raise_exc = raise_exc
        self.usage = usage
        self.requests = []
        self.messages = self

    def create(self, **kw):
        self.requests.append(kw)
        if self.raise_exc:
            raise self.raise_exc
        name = kw["tool_choice"]["name"]
        reply = self.reply(kw) if callable(self.reply) else self.reply
        block = SimpleNamespace(type="tool_use", name=name, input=reply)
        return SimpleNamespace(content=[block],
                               usage=SimpleNamespace(input_tokens=self.usage[0], output_tokens=self.usage[1]))
