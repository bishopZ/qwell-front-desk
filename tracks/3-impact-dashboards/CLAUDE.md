# Track 3: Impact Dashboards (agent brief)

You're helping a team build one working prototype for this track at the QWELL × Claude Code Impact Lab on Monday, December 14, 2026. They have about two hours. Submissions are due at 8:00 pm and demos start at 8:20, so get the minimum demo working before anything else.

The repo root's `CLAUDE.md` and `GUARDRAILS.md` apply here too. Paths below are from the repo root, and commands run from there.

## Read first

1. `tracks/3-impact-dashboards/README.md`: the track page.
2. `tracks/3-impact-dashboards/BRIEF.md`: QWELL's brief.
3. `data/impact/dashboard/README.md`: every file, its columns, what was planted and the caveats worth showing.

## The job

One user, one workflow, one outcome. New numbers come in once, and both a private leadership view for Executive Director Clayton Gibson and one external view (civic partner, business partner, donor or public) update from them. Every number shows its date, definition and denominator. Clayton sees the exception that needs a decision.

## Build in this order

### 1. The minimum demo (must work by 8:00)

One sponsor question: how many requests for a resource connection did this program fulfill? These rows are fictional and aren't in a data file. Label them as fictional.

1. Load Dec 7, 2026 (12 received, 9 fulfilled) and Dec 8, 2026 (8 received, 6 fulfilled). One sponsor-facing view shows the program, reporting period, requests received, requests fulfilled and the rate, which is total fulfilled divided by total received: 15 of 20, 75%.
2. Add Dec 9, 2026 (5 received, 3 fulfilled) live. The view updates to 18 of 25, 72%, and shows the latest included date. A period with zero requests shows "No requests".
3. Write a one-sentence sponsor update from the displayed totals, with the same period and denominator.

### 2. Then the full brief

1. Ingest one change once: `POST /dashboard/live-drop` brings in the week of 2026-11-30. A second POST returns 409, and a pipeline that appends files should notice a repeated `week_start`.
2. Refresh a leadership view and one external view from that change.
3. For each number, show its last source update, reporting period, definition and denominator.
4. Flag one exception against a goal, and name the decision Clayton should take and who owns it.
5. Show the withheld survey cell can't be recovered from the external view's totals or filters, and check it with the scorer.
6. Keep a service delivered apart from a wellbeing outcome.

## Use these

- Files: `data/impact/dashboard/` (weekly totals, channel reach, service requests, volunteer activity, goals, metric dictionary, release labels, survey aggregates, population reach, `live-drop/`), `data/org-ops/grants.csv`, and for a business-facing view `data/impact/sponsor_monthly.csv`, `sponsor_funded_rewards.csv` and `events.csv`.
- Endpoints: `/dashboard` (lists the rest), `/dashboard/weekly`, `/dashboard/channels`, `/dashboard/volunteer-activity`, `/dashboard/service-requests`, `/dashboard/population`, `/dashboard/goals`, `/dashboard/metrics`, `/dashboard/release-labels`, `/dashboard/survey-aggregates?audience=...`, `POST /dashboard/live-drop`, `POST /dashboard/reset`. Without `?audience=` a table returns the leadership view; other audiences are `civic_partner`, `business_partner`, `donor` and `public`.
- Scorer: `python tools/score_disclosure.py your_external_view.csv` (exit code 0 is PASS). Run on the raw public survey view, it fails, because the published totals give the cell away.

```bash
python tools/check_data.py     # exit code 0 means the data is intact
python mock-api/server.py      # http://127.0.0.1:8787; leave it running
```

## Traps judges look for

- The withheld cell (FY2026-Q1, Southeast, housing_insecure) can be worked out from `All areas` minus the other five areas, or from FY2026 minus the other three quarters. Hiding `n` under one measure doesn't help, because `n` is the same for all five measures.
- Over several weeks, divide total fulfilled by total received. Averaging weekly rates is wrong. The week of 2025-12-29 had no requests.
- G07 (requests fulfilled) is on track at 81.1% and drops to at risk at 68.6% when the live drop arrives. G04 is off track (5 of 18 new volunteers worked a first shift within 7 days). G05 is at risk: the Capitol Arts Fund letter of intent (`GR002`) is due 2026-12-17.
- Facebook loses followers every week while the other channels grow. The Northern suburbs have members and survey respondents but no events.
- Sources don't refresh together. After 2026-11-30 app counts are simulated, the shift log stops, and Giving Tuesday brings 64 gifts ($23,345) on 2026-12-01. Release labels are approved, pending or internal only.

## Never

- Show a count under the threshold, or let anyone recover one by subtracting or filtering. Show a hidden count as hidden to protect people, never as zero.
- Link survey answers to a person, show sponsor contact details, or claim a cause the data doesn't support.
- Use QWELL's real figures. Every number in the pack is invented.
- Connect to a live QWELL system, or read any `answer-keys/` folder (the disclosure scorer reads its own).

## Before 8:00

- The demo runs from a clean start: restart the server or `POST /dashboard/reset`.
- The team's repo has `SUBMISSION.md` filled in and this repo's MIT `LICENSE` at its root.
- Every number Claude wrote, including the sponsor sentence, has been checked against the data, and the team knows its tokens and cost per run.
