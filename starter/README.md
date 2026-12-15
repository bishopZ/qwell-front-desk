# Calling Claude in five minutes

You can build with any language. This is the shortest route in Python.

## 1. Install the SDK

```
python -m pip install --upgrade "anthropic>=2"
```

Use this line even if you installed `anthropic` before: the example needs a 2026 release of the SDK, and an older copy fails with `unexpected keyword argument 'fallbacks'`.

The SDK needs Python 3.10 or newer. (The pack's own tools and mock API work on 3.9 and need nothing installed.) For JavaScript or TypeScript, use `npm install @anthropic-ai/sdk` instead.

## 2. Sign in

Use the Console account and Organization you set up for the event. The event's API credits belong to that Organization.

- **Sign-in:** run `ant auth login` (Anthropic's command-line tool) and approve in the browser. The SDK picks the sign-in up with no key in your code. Install steps for `ant` are at platform.claude.com/docs (search for "CLI").
- **API key:** create a key in the Console under Settings → API keys, then set it in your terminal:
  - macOS, Linux and Git Bash on Windows: `export ANTHROPIC_API_KEY=...`
  - Windows PowerShell: `$env:ANTHROPIC_API_KEY="..."`

Never put a key in your code or commit it. The repo's `.gitignore` already skips `.env` files.

If you also use Claude Code: when it warns that its own login is expiring or has ended, run `/login` in Claude Code before going on. Otherwise it can switch to the `ant auth login` sign-in without asking, and the conversation is billed to that Console Organization.

## 3. Run the example

Start the mock API in one terminal and the example in another:

```
python mock-api/server.py
python starter/claude_quickstart.py S004
```

The example reads sponsor S004's year from the mock API, asks Claude for a three-sentence summary, and checks that every number in the summary appears in the data. Then it prints the tokens used and roughly what the run cost. That's the pattern most tracks need: get the data, hand Claude only what it needs, and check what comes back.

## Choosing a model

The example uses Claude Opus 5.5 (`claude-opus-5-5`, $4 per million input tokens and $20 per million output tokens). A run like the example costs one to three cents. Claude's thinking counts as output tokens, so the printed token counts are the real ones to watch. Other current models:

- Claude Sonnet 5.5 (`claude-sonnet-5-5`): $2 and $10.
- Claude Haiku 5.5 (`claude-haiku-5-5`): $0.10 and $0.50.

Judges will ask what your idea costs to run every week, so try the cheaper models on your real task and keep whichever one is good enough.

## Using Claude Code

Claude Code works in your terminal with this repo's files. Install steps are at code.claude.com/docs. Then open the repo in it:

```
cd claudeimpactlabATX
claude
```

[`CLAUDE.md`](../CLAUDE.md) at the repo root loads by itself. It gives Claude the folder layout, the guardrails, the commands and where each track's data is, so you don't need to paste `CONTEXT.md` in first. The note in step 2 about `/login` applies here too.

### A first prompt for each track

Each track folder has a `CLAUDE.md` written for the agent. Start with: "Read `tracks/<your track>/CLAUDE.md` and the files it lists. Plan the minimum demo and show me the plan before writing code." Once that works, a first prompt toward the full brief:

- **Modern Organization Operations.** "Read `data/story/README.md`. Build the smallest workflow that takes Alex's web signup, offers a first task with the reason it fits, and changes the plan when Alex's availability drops."
- **Revenue and Community Manager Agents.** "Read `data/fundraising/track2/README.md`. Load both platform exports, keep one row per gift, and show me which rows you treated as duplicates and why."
- **Impact Dashboards.** "Read `data/impact/dashboard/README.md`. Propose a private leadership view and one external view that read the same weekly totals, and give each metric's definition and denominator."
- **Privacy-First by Design.** "Read `data/privacy/recovery/README.md`. Sketch a two-device recovery flow against the mock API, and list exactly which fields the recovery service, the research store and the logs each receive."

Ask for a plan first and read it before Claude writes much code. One evening goes quickly, and a plan that misses a planted case is cheaper to fix than a finished build.

### The mock API and the scenario clock

Start the mock API in a separate terminal (`python mock-api/server.py`) and leave it running. Ask Claude to read `http://127.0.0.1:8787/`, which lists every endpoint, before it writes code against them.

The mock keeps a scenario clock that starts at 9 am Central on November 2, 2026, the morning Alex signs up. Move it forward to replay the weeks that follow, for example a week at a time:

```
curl -s -X POST http://127.0.0.1:8787/clock/advance -H "Content-Type: application/json" -d "{\"days\": 7}"
```

You can also jump straight to a moment in Alex's story, such as `{"to": "availability_drop"}`; the jump names are in [`data/story/clock.json`](../data/story/clock.json), and [`data/story/README.md`](../data/story/README.md) explains the rest. The clock never moves backwards, and `POST /clock/reset` starts over. Drafts posted to `/outbox` are recorded and never sent, and the outbox refuses anything to a person who has paused or opted out of that kind of message. Restart the server to reset the clock, the outbox and any reward codes.

### Answer keys

Some tracks have answer keys in folders named `answer-keys/`. They're for scoring only. `CLAUDE.md` tells Claude not to read them, but check its plan anyway: if it reaches for an answer key, stop it and run the scorer yourself. A prototype tuned on the answers proves nothing to the judges.

## More

- API docs: platform.claude.com/docs
- Tool use, for agents that call your own functions such as the mock API's endpoints: search the docs for "tool use".
- Stuck? Ask a mentor.
