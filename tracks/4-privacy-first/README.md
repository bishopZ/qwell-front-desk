# Track 4: Privacy-First by Design

> How might we let a member who isn't out move to a new phone and get their account back, without anyone being able to link them to their wellbeing survey answers?

**Working with an agent.** Open the repo in Claude Code and say which track you're on, or point any coding agent at [`CLAUDE.md`](CLAUDE.md) in this folder. It has the job, the files to use, the checks and the traps. QWELL's full brief is [`BRIEF.md`](BRIEF.md). GREATER itself is at [greaterapp.org](https://greaterapp.org): read it for context, but never connect to it or test it. The mock API stands in.

**Who it's for.** QWELL's CTO / Lead Designer. They guide volunteer app developers, have limited time for technical review, and need a testable pattern that a part-time volunteer developer can reuse in GREATER. The member gains the most: someone who isn't out, who answers the wellbeing survey and later changes phones. The Executive Director gets a clear pass or hold decision for each proposed feature.

**Today.** GREATER is QWELL's anonymous app for wellbeing research, and its beta is planned for January. QWELL has to keep research answers anonymous and still let people recover their accounts. Analytics, support logs or an AI tool could join records the product keeps apart. When a developer proposes a new event, the CTO reads its definition and traces by hand what gets logged. The team's planning estimate is 20 to 30 minutes per proposed event. One overlooked notes field could expose something a member shared in confidence.

**If you crack it.** The CTO gets a small, tested pattern volunteers can rerun: recovery on a new phone that never touches survey answers, and a check that stops a risky field before it is stored or logged. The team's January measure is whether a second volunteer can rerun the passing and failing cases and explain exactly what moves to a new device.

## What to demo by 8:00

### First, the minimum

1. Write one local check for the fictional event `{"event": "resource_view", "topic": "housing"}`. Permit exactly the two named fields and their sample values. Accept the approved event and show the analytics record it produces.
2. Add `"note": "DEMO_PRIVATE_17"` to the same event and run the same check. Reject the whole event before storage or logging. Show `Unexpected field: note`, and keep the first accepted record as the only output row.
3. Show a junior developer how to rerun both cases as a test. Search the mock analytics output and the application logs for `DEMO_PRIVATE_17`. Neither should contain it.

The event is a challenge fixture with no GREATER production schema behind it. `tools/score_privacy_check.py` runs both cases plus four more.

### Then, the full brief

- Use two mock devices. On the first, save a harmless account preference and submit a fictional survey answer separately.
- On the second, restore account access and the preference with a recovery method the user holds. The mock uses a recovery code, and you may design your own.
- Show what the recovery service, research store, logs and agent actually received.
- Show that a person with access to the account still can't look up its survey answers.
- Try invalid or lost recovery proof. Show the person's next step and the limits of recovery.
- Propose a field such as precise location and show the check stopping it before storage or logging.
- Give the director a feature-level pass or hold decision, the assumptions behind it, and what needs review before deployment.
- Measure the review time for one proposed collection change.

Read the [full brief](BRIEF.md).

### Alex's weeks

Alex's storyline touches this track once. On 2026-12-10 Alex emails QWELL to say they filled out the GREATER wellbeing survey (`AX-15` in Alex's timeline). In CASE-3, staff start from Alex's CRM record (`P-ALEX`) and try to find which answers are Alex's. Your prototype should show they can't, because nothing in the pack links Alex to a response.

## What's in the pack for this track

| Path | What it is |
| --- | --- |
| [`data/privacy/recovery/README.md`](../../data/privacy/recovery/README.md) | Read this first: every file, the mock routes and what was planted. |
| [`data/privacy/recovery/GREATER-identity.md`](../../data/privacy/recovery/GREATER-identity.md) | How GREATER handles identity today, and the open questions. |
| [`data/privacy/recovery/privacy_cases.json`](../../data/privacy/recovery/privacy_cases.json) | 4 fictional cases (CASE-1 to CASE-4), each with steps, mock calls, what each component may and must not receive, and pass or hold criteria. |
| [`data/privacy/recovery/field_policy.json`](../../data/privacy/recovery/field_policy.json) | The allowlist for 6 components (`analytics`, `account_store`, `research_store`, `logs`, `agent_context`, `crm`) and 10 general rules. |
| [`data/privacy/recovery/research_store_sample.jsonl`](../../data/privacy/recovery/research_store_sample.jsonl) | 120 synthetic survey submissions, 2026-W45 to 2026-W50, with no account id, device or exact time. |
| [`data/privacy/recovery/survey_marker.json`](../../data/privacy/recovery/survey_marker.json) | 6 marker strings that may appear in a research store and nowhere else. |
| [`data/privacy/recovery/withheld_aggregate.json`](../../data/privacy/recovery/withheld_aggregate.json) | A weekly table for 6 weeks with one cell under the floor of 5 withheld. |
| [`data/story/alex_timeline.jsonl`](../../data/story/alex_timeline.jsonl) | Alex's dated events, including the 2026-12-10 survey email. |
| `POST /devices/{device}/account`, `/preferences`, `/survey`, `GET /devices/{device}` | The two mock phones, `phone-a` and `phone-b`. |
| `POST /recovery/start`, `POST /recovery/complete`, `GET /recovery/limits`, `POST /recovery/reset` | The recovery service. Five wrong codes lock recovery for 15 minutes. |
| `GET /research/lookup?anonymous_id=...`, `GET /research/aggregates` | The research store. The lookup always returns no matches. |
| `GET /inspect/account-store`, `/inspect/research-store?all=1`, `/inspect/logs`, `/inspect/agent-context`, `/inspect/crm` | Exactly what each component received. |
| `GET /privacy/policy`, `POST /privacy/check` | The field policy, and a check that returns pass or hold with reasons. |
| [`tools/score_privacy_check.py`](../../tools/score_privacy_check.py) | Scores your `check(event)` on 7 cases, then searches its output and logs for rejected values. |
| [`tools/examples/privacy_check_example.py`](../../tools/examples/privacy_check_example.py) | A short reference check that passes the scorer. |

## Start here

Run these from the top of the repo.

```bash
python tools/check_data.py     # checks the data is intact and fake-only (exit code 0 = pass)
python mock-api/server.py      # mock GREATER API on http://127.0.0.1:8787; leave it running

# in a second terminal
curl -s -X POST http://127.0.0.1:8787/privacy/check \
  -d '{"component": "analytics", "record": {"event": "resource_view", "topic": "housing"}}'
curl -s -X POST http://127.0.0.1:8787/privacy/check \
  -d '{"component": "analytics", "record": {"event": "resource_view", "topic": "housing", "note": "DEMO_PRIVATE_17"}}'
curl -s -X POST http://127.0.0.1:8787/devices/phone-a/account
curl -s http://127.0.0.1:8787/inspect/logs

python tools/examples/privacy_check_example.py                       # runs the brief's two cases
python tools/score_privacy_check.py tools/examples/privacy_check_example.py
python tools/score_privacy_check.py path/to/your_check.py
```

## Rules that matter most here

- Survey answers are never linked to a person. Keep them out of the account store, logs, agent context and any CRM.
- Identifying fields stay local. Precise location and IP addresses never get stored or logged.
- Free text goes through a local check before any model sees it. Never put a file from an `answer-keys/` folder in a prompt.
- Recovery codes and survey answers never appear in a log. A rejection message names the field and never repeats its value.
- No secrets in the repo. Read API keys from environment variables.

## Why it's hard

- `DEMO_PRIVATE_17` sits in one research submission and is also CASE-4's rejected note. It may appear in a research store and nowhere else. Search every output for all six markers.
- The mock's log is one list in arrival order. A `survey_stored` line straight after a `phone-a` line links the two by timing, even though neither names the other.
- 2026-W50, the week of Alex's email, has 18 submissions and none names anyone. Staff starting from `P-ALEX` should come away with nothing.
- One cell in the weekly table is under the floor of 5. The all-weeks total is withheld with it, because it would reveal the hidden cell by subtraction.
- The mock pays no points for the survey. Crediting a member for answering without telling the account which survey they took is left open for you.

## Out of scope

- Real health or donor records, and live participant data.
- Identifiers in survey responses, persistent IP addresses, precise location and third-party tracking.
- Copying answers or secrets into agents, logs or the CRM, and external AI calls with event payloads.
- An app rewrite or a privacy portal. Keep the check small enough to reuse in a second feature.
- Certifying anonymity. A hackathon demo can't certify a production system.
- Any live QWELL system (the GREATER app or its API, qwell.lgbt, greaterapp.org) and any real member data.
