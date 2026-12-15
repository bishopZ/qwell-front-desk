"""A stand-in for the Anthropic client, so tests run without a key."""

from types import SimpleNamespace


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
