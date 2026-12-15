# Track 1: Modern Organization Operations (agent brief)

You're helping a team build one working prototype for this track at the QWELL × Claude Code Impact Lab on Monday, December 14, 2026. They have about two hours. Submissions are due at 8:00 pm and demos start at 8:20, so get the minimum demo working before anything else.

The repo root's `CLAUDE.md` and `GUARDRAILS.md` apply here too. Paths below are from the repo root, and commands run from there.

## Read first

1. `tracks/1-organization-operations/README.md`: the track page.
2. `tracks/1-organization-operations/BRIEF.md`: QWELL's brief.
3. `data/org-ops/volunteer-journey/README.md`: every file, the status rules and what was planted.
4. `data/story/README.md`: Alex Reyes (they/them, fictional) and the scenario clock.

## The job

One user, one workflow, one outcome. QWELL's General Operations Lead can't place every volunteer by hand, so signups go unanswered. Build the agent that gives each new volunteer a quick, personal reply, a first task that fits and a follow-up, and gives Executive Director Clayton Gibson one short digest that shows where a person needs to step in.

## Build in this order

### 1. The minimum demo (must work by 8:00)

Use this fictional gift notice exactly as written. It isn't in the data files.

```text
Dec 10, 2026. Juniper Circle gave $250 for volunteer training. Gift reference DEMO-017.
```

1. Paste the notice. Pull the date, donor label, amount, stated purpose and source reference into an editable row, with the source shown beside it.
2. A volunteer approves the row. Export it to CSV with a short, editable thank-you in QWELL's voice, keeping the donor's stated purpose.
3. Paste the same notice again. It's flagged as a duplicate, the export still totals $250, and there's still only one thank-you draft.

### 2. Then the full brief

1. Alex's web signup (`GET /org/signups/SU-ALEX`) gets a first task from the open openings, with a stated reason it fits (about 40 minutes a week, editing).
2. Advance the clock to `availability_drop`. Alex's November 24 email (`AX-08`) cuts their time to about 15 minutes a week, and the plan changes.
3. Follow up at the agreed time, record completion, thank Alex and propose a next step that suits them (`POST /org/assignments`).
4. Clayton's digest: active, inactive and never-activated people, progress and the exceptions that need a person. Its counts must match `GET /org/activation` for the same date.
5. Someone who both volunteers and donates gets no duplicate messages, and preferences hold for each purpose.
6. Report time to first useful action and leadership minutes per ten signups.

## Use these

- Files: `data/org-ops/volunteer-journey/` (signups, activation status, onboarding steps and status, opportunities, task completions, program notes, sample digest, baseline), `data/story/`, `data/shared/contact_preferences.csv`, `data/fundraising/track2/platform-exports/actblue_charities_export.csv` (Alex's gifts), `data/org-ops/volunteers.csv`, `brand/BRAND.md`.
- Endpoints: `/org/signups`, `/org/activation`, `/org/opportunities`, `/org/onboarding/steps`, `/org/onboarding/status`, `/org/assignments`, `/clock` (`/clock/advance`, `/clock/reset`), `/story/alex`, `/contact-preferences`, `/outbox`, `/test-inbox`. `GET /` lists them all. Jump names for the clock are in `data/story/clock.json`.
- No scorer for this track. Check numbers against the API instead.

```bash
python tools/check_data.py     # exit code 0 means the data is intact
python mock-api/server.py      # http://127.0.0.1:8787; leave it running
```

## Traps judges look for

- Alex's drop in time is only in an email (`AX-08`), written the way a person writes. Alex says it again in January.
- `SU-0009` and `SU-0038` are the same person (emails differ only in capital letters). Alex's December 1 gift (`DEMO-AX-1201`) appears twice in the export.
- `SU-0023` paused volunteer asks until January. `SU-0024` asked for no extra donation emails, though `donors.csv` still says opted in. Alex paused fundraising appeals on December 8 and still wants program updates.
- `SU-0044` is a business owner who belongs with the CRO. `SU-0031` needs a step-free site or remote work. `SU-0047` wrote in Spanish and got an English reply. `SU-0042` can only work remotely and was offered an in-person shift.
- Quiet stalls the digest should catch: six people from September and October who never heard back, two placed volunteers (`SU-0022`, `SU-0043`) with no follow-up, `SU-0045` who never got the workspace invite, and agreements unsigned for 12 days or more.

## Never

- Send anything. Messages go to `POST /outbox`, which records them and delivers nothing. A person approves every message, and each one says it's from QWELL and how to opt out.
- Counsel anyone. A message that suggests someone may be in crisis goes to a person right away, with the resources in `GUARDRAILS.md`.
- Link Alex to a survey answer. Alex mentions the GREATER survey on December 10, and nothing should connect them to a response.
- Connect to a live QWELL system, or read any `answer-keys/` folder.

## Before 8:00

- The demo runs from a clean start: restart the server or `POST /clock/reset`.
- The team's repo has `SUBMISSION.md` filled in and this repo's MIT `LICENSE` at its root.
- Every number Claude wrote has been checked against the data, and the team knows its tokens and cost per run.
