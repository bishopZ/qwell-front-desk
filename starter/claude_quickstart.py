#!/usr/bin/env python3
"""A small working example: read one sponsor's numbers from the mock API, ask Claude
for a short summary, and check every number in the summary against the data.

    python -m pip install --upgrade "anthropic>=2"   # needs Python 3.10 or newer
    ant auth login                         # or set ANTHROPIC_API_KEY
    python mock-api/server.py              # in another terminal
    python starter/claude_quickstart.py S004
"""
import json
import re
import sys
import urllib.error
import urllib.request

import anthropic

MOCK_API = "http://127.0.0.1:8787"
MODEL = "claude-opus-5-5"
PRICE_PER_MILLION = {"input": 4.00, "output": 20.00}  # USD, Claude Opus 5.5 list price

SYSTEM = (
    "You write for QWELL, an LGBTQIA+ community nonprofit in Austin. Your tone is warm, plain and direct. "
    "Use only numbers that appear in the data you're given. A null value was withheld to protect members' "
    "privacy: say it was withheld and never estimate it. Don't mention individual people."
)


def get(path):
    with urllib.request.urlopen(MOCK_API + path, timeout=10) as r:
        return json.load(r)


def numbers(text):
    """Every number in a piece of text, with thousands separators removed."""
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def main():
    sponsor_id = sys.argv[1] if len(sys.argv) > 1 else "S004"
    try:
        data = get(f"/impact/sponsors/{sponsor_id}/monthly")
    except urllib.error.URLError as e:
        sys.exit(f"Couldn't reach the mock API at {MOCK_API} ({e}). Start it with: python mock-api/server.py")

    client = anthropic.Anthropic()  # uses `ant auth login` or ANTHROPIC_API_KEY
    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "medium"},
            # If Claude declines, the API retries on a fallback model in the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM,
            messages=[{
                "role": "user",
                "content": "Write a three-sentence summary of this sponsor's year with QWELL, "
                           "for their marketing director.\n\n" + json.dumps(data),
            }],
        )
    except anthropic.AuthenticationError:
        sys.exit("Claude didn't accept the credentials. Run `ant auth login`, or set ANTHROPIC_API_KEY.")
    except anthropic.PermissionDeniedError as e:
        sys.exit(f"The credentials can't use this model or feature: {e.message}")
    except anthropic.RateLimitError:
        sys.exit("Rate limited, even after retries. Wait a minute and try again.")
    except anthropic.APIStatusError as e:
        sys.exit(f"Claude API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("Couldn't reach the Claude API. Check the internet connection.")

    if response.stop_reason == "refusal":
        sys.exit("Claude declined this request.")
    summary = "".join(block.text for block in response.content if block.type == "text").strip()
    print(summary)
    if response.stop_reason == "max_tokens":
        print("\n(The answer was cut off at max_tokens.)")

    # Every number Claude wrote must come from the data.
    unchecked = numbers(summary) - numbers(json.dumps(data))
    print()
    if unchecked:
        print(f"Check before sending: these numbers aren't in the data: {', '.join(sorted(unchecked))}")
    else:
        print("Every number in the summary appears in the data.")

    u = response.usage
    cost = (u.input_tokens * PRICE_PER_MILLION["input"] + u.output_tokens * PRICE_PER_MILLION["output"]) / 1_000_000
    print(f"Tokens: {u.input_tokens} in, {u.output_tokens} out. About ${cost:.3f} for this run.")


if __name__ == "__main__":
    main()
