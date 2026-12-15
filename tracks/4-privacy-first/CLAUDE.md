# Track 4: Privacy-First by Design (agent brief)

You're helping a team build one working prototype for this track at the QWELL × Claude Code Impact Lab on Monday, December 14, 2026. They have about two hours. Submissions are due at 8:00 pm and demos start at 8:20, so get the minimum demo working before anything else.

The repo root's `CLAUDE.md` and `GUARDRAILS.md` apply here too. Paths below are from the repo root, and commands run from there.

## Read first

1. `tracks/4-privacy-first/README.md`: the track page.
2. `tracks/4-privacy-first/BRIEF.md`: QWELL's brief.
3. `data/privacy/recovery/README.md`: every file, the mock routes and what was planted.
4. `data/privacy/recovery/GREATER-identity.md`: how GREATER handles identity today, and the open questions.

## The job

One user, one workflow, one outcome. QWELL's CTO needs a small, tested pattern a part-time volunteer developer can reuse: a member who isn't out moves to a new phone and gets their account back, nothing links them to their wellbeing survey answers, and a check stops a risky field before it's stored or logged.

## Build in this order

### 1. The minimum demo (must work by 8:00)

1. Write one local check for the fictional event `{"event": "resource_view", "topic": "housing"}`. It permits exactly those two fields and their sample values. Accept it and show the analytics record it produces.
2. Add `"note": "DEMO_PRIVATE_17"` and run the same check. Reject the whole event before storage or logging, show `Unexpected field: note`, and keep the first record as the only output row.
3. Show how to rerun both cases as a test. Search the analytics output and the logs for `DEMO_PRIVATE_17`: neither contains it.

`python tools/score_privacy_check.py path/to/your_check.py` runs both cases plus more. `tools/examples/privacy_check_example.py` is a short reference that passes.

### 2. Then the full brief

1. On mock phone `phone-a`, save a harmless account preference and, separately, a fictional survey answer.
2. On `phone-b`, restore account access and the preference with a recovery method the user holds. The mock uses a recovery code; you may design your own.
3. Show what the recovery service, research store, logs and agent actually received (`/inspect/...`).
4. Show that someone with access to the account still can't look up its survey answers. In CASE-3, staff start from Alex's CRM record (`P-ALEX`) and should come away with nothing.
5. Try invalid or lost recovery proof, and show the person's next step and the limits of recovery.
6. Propose a field such as precise location and show the check stopping it.
7. Give the director a pass or hold decision per feature, with assumptions and what needs review before deployment. Time how long one review took.

## Use these

- Files: `data/privacy/recovery/` (`privacy_cases.json` with CASE-1 to CASE-4, `field_policy.json`, `research_store_sample.jsonl`, `survey_marker.json`, `withheld_aggregate.json`, `GREATER-identity.md`), `data/story/alex_timeline.jsonl` (the December 10 survey email, `AX-15`).
- Endpoints: `/devices/{phone-a|phone-b}/account`, `/preferences`, `/survey`, `GET /devices/{device}`; `/recovery/start`, `/recovery/complete`, `/recovery/limits`, `/recovery/reset`; `/research/lookup`, `/research/aggregates`; `/inspect/account-store`, `/inspect/research-store?all=1`, `/inspect/logs`, `/inspect/agent-context`, `/inspect/crm`; `GET /privacy/policy`, `POST /privacy/check`.
- Scorer: `tools/score_privacy_check.py`, as above.

```bash
python tools/check_data.py     # exit code 0 means the data is intact
python mock-api/server.py      # http://127.0.0.1:8787; leave it running
```

## Traps judges look for

- `DEMO_PRIVATE_17` is in one research submission and is also CASE-4's rejected note. It may appear in the research store and nowhere else. Search every output for all six markers in `survey_marker.json`.
- The mock's log is one list in arrival order. A `survey_stored` line straight after a `phone-a` line links the two by timing, even though neither names the other.
- 2026-W50, the week of Alex's email, has 18 submissions and none names anyone.
- One cell in the weekly table is under the floor of 5, so the all-weeks total is withheld too, or it would give the cell away by subtraction.
- Five wrong recovery codes lock recovery for 15 minutes.
- The mock pays no points for the survey. Crediting a member without telling the account which survey they took is left open.

## Never

- Link survey answers to a person, or put them in the account store, logs, agent context or a CRM.
- Store or log precise location, IP addresses, recovery codes or survey answers. A rejection names the field and never repeats its value.
- Send event payloads or free text to an outside AI service before a local check.
- Claim the prototype certifies anonymity. A hackathon demo can't.
- Connect to a live QWELL system, or read any `answer-keys/` folder.

## Before 8:00

- The demo runs from a clean start: restart the server or `POST /recovery/reset`.
- The team's repo has `SUBMISSION.md` filled in and this repo's MIT `LICENSE` at its root.
- A second volunteer could rerun the passing and failing cases from the README, and the team knows its tokens and cost per run.
