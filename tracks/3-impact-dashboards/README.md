# Track 3: Impact Dashboards

> How might we show Clayton what is changing today, while a civic leader, a business sponsor and a donor each get a useful, accurate account of the work they support?

**Working with an agent.** Open the repo in Claude Code and say which track you're on, or point any coding agent at [`CLAUDE.md`](CLAUDE.md) in this folder. It has the job, the files to use, the checks and the traps. QWELL's full brief is [`BRIEF.md`](BRIEF.md). GREATER itself is at [greaterapp.org](https://greaterapp.org): read it for context, but never connect to it or test it. The mock API stands in.

**Who it's for.** QWELL's App Partnerships Lead, who turns program evidence into decisions for leadership and useful updates for partners. Clayton Gibson, QWELL's Executive Director, gets a private view to act on. Civic partners, business sponsors and donors each get a view of the work they support.

**Today.** A year-end report comes too late to catch a missed grant milestone, a wave of volunteers who were never activated or a drop in service coverage. A single sponsor update means someone gathers tallies, checks what each count means and writes an explanation. The team's planning estimate is 30 to 45 minutes per update, and the brief asks you to measure the lag from a source update to a usable view. Request counts are easy to mistake for unique people or for better wellbeing. QWELL's real research has more than 9,000 Greater Austin responses, and any real release needs QWELL's approval, so teams work from fictional aggregates.

**If you crack it.** New numbers come in once, and the leadership view and a partner's view both update, with every number showing its date, definition and denominator. Clayton sees the exception that needs a decision, and partners get a number they can explain accurately.

## What to demo by 8:00

### First, the minimum

Get this working first. It answers one sponsor question: how many requests for a resource connection did this program fulfill? The rows are fictional aggregates for one sponsor-supported resource referral program. They come from the brief and aren't in a data file. Each row counts requests opened that day and fulfilled by the reporting cutoff.

1. Load two rows: Dec 7, 2026 (12 received, 9 fulfilled) and Dec 8, 2026 (8 received, 6 fulfilled). On one sponsor-facing view, show the program, reporting period, requests received, requests fulfilled and fulfillment rate. The rate is total fulfilled divided by total received.
2. Add Dec 9, 2026 (5 received, 3 fulfilled) while the judges watch. The view updates from 15 of 20 (75%) to 18 of 25 (72%) and shows the latest included date. A period with zero requests displays "No requests".
3. Generate a one-sentence sponsor update from the displayed totals. It describes fulfilled requests and keeps the same period and denominator as the view.

Label the figures as fictional. The pack's weekly data for the same kind of program is `service_requests_weekly.csv`, where the week of 2025-12-29 has zero requests.

### Then, the full brief

- Pick one meaningful change in the data and ingest it once. [`live-drop/`](../../data/impact/dashboard/live-drop/) holds the next week, 2026-11-30 to 2026-12-06, and `POST /dashboard/live-drop` brings it in through the mock API. Bring it in once: a second POST returns 409, and a pipeline that appends files should notice a repeated `week_start`.
- Refresh a private leadership view and one external view (civic partner, business partner, donor or public) from that one change.
- For each number, show its last source update, reporting period, definition and denominator. Label simulated live updates with their freshness.
- In the leadership view, choose signals across population reached, service use and outcomes, volunteer activity, giving by source or platform, grant deadlines, marketing growth or attrition, and progress toward goals. Flag one exception against a stated goal.
- Name one decision Clayton should take, who owns it and what changed for the partner.
- Replay the withheld research row and show that external viewers can't recover its count from totals or filters.
- Keep a service delivered apart from a wellbeing outcome, and turn the same approved number into an update track 2's donor agent can reuse.

Read the [full brief](BRIEF.md) for what each audience should get.

### Alex's weeks

Alex barely touches this track. Their $25 monthly gifts are in track 2's platform exports and not in `gifts.csv`, so they aren't in these totals. The link is downstream: on 2026-12-08 Alex asks QWELL to pause fundraising appeals and keep sending program updates, and an approved number from your view is the kind of thing that update can carry.

## What's in the pack for this track

| Path | What it is |
|---|---|
| [`data/impact/dashboard/README.md`](../../data/impact/dashboard/README.md) | Start here. Every file, its columns, what was planted and the caveats worth showing |
| [`data/impact/dashboard/weekly_operating_totals.csv`](../../data/impact/dashboard/weekly_operating_totals.csv) | 52 weeks (2025-12-01 to 2026-11-29) of app activity, volunteer shifts, event headcount and giving |
| [`data/impact/dashboard/channel_reach_weekly.csv`](../../data/impact/dashboard/channel_reach_weekly.csv) | 260 rows: weekly audience, gains, losses and engagement for Instagram, LinkedIn, Facebook, the email list and the website |
| [`data/impact/dashboard/service_requests_weekly.csv`](../../data/impact/dashboard/service_requests_weekly.csv) | 52 weeks of resource navigation requests (program P5): received, fulfilled, rate and unique requesters |
| [`data/impact/dashboard/volunteer_activity_weekly.csv`](../../data/impact/dashboard/volunteer_activity_weekly.csv) | 52 weeks of the volunteer roster split into active, inactive and never activated |
| [`data/impact/dashboard/goals.csv`](../../data/impact/dashboard/goals.csv) | 10 goals as of 2026-11-29, each with an owner role, current value, status and the rule behind the status |
| [`data/impact/dashboard/metric_dictionary.csv`](../../data/impact/dashboard/metric_dictionary.csv) | 56 metrics with definition, numerator, denominator, source and caveats |
| [`data/impact/dashboard/release_labels.csv`](../../data/impact/dashboard/release_labels.csv) | One row per metric (56): which audiences may see it, the smallest count an external view may show and its approval status |
| [`data/impact/dashboard/survey_aggregates.csv`](../../data/impact/dashboard/survey_aggregates.csv) | 350 rows of fictional survey results by period, area, segment and measure, with one withheld cell |
| [`data/impact/dashboard/population_reach.csv`](../../data/impact/dashboard/population_reach.csv) | Six areas plus `All areas`: an illustrative population estimate, members and event attendance |
| [`data/impact/dashboard/live-drop/`](../../data/impact/dashboard/live-drop/) | The week of 2026-11-30: 1 weekly row, 5 channel rows, 1 volunteer row, 1 service request row, 10 recomputed goals and `drop.json` |
| [`data/org-ops/grants.csv`](../../data/org-ops/grants.csv) | The grants pipeline with deadlines and fit notes |
| [`data/impact/org_metrics_daily.csv`](../../data/impact/org_metrics_daily.csv) | Community-wide daily totals, 365 days from 2025-12-01 to 2026-11-30 |
| [`sponsor_monthly.csv`](../../data/impact/sponsor_monthly.csv), [`sponsor_funded_rewards.csv`](../../data/impact/sponsor_funded_rewards.csv), [`events.csv`](../../data/impact/events.csv) in `data/impact/` | What each sponsor's support reached (240 sponsor-month rows, 11 funded rewards, 35 events), for a business-facing view |
| [`data/impact/partner_monthly.csv`](../../data/impact/partner_monthly.csv) | Each partner's monthly report (480 rows), with counts from 1 to 4 withheld |
| [`data/fundraising/track2/program_updates.jsonl`](../../data/fundraising/track2/program_updates.jsonl) | The program updates track 2's donor agent works from |
| `GET /dashboard` | Lists the dashboard endpoints and the five audiences |
| `GET /dashboard/weekly`, `/dashboard/channels`, `/dashboard/volunteer-activity`, `/dashboard/service-requests`, `/dashboard/population` | The tables. Optional `from` and `to` (on `week_start`), `channel` and `area` filters, and `?audience=` |
| `GET /dashboard/goals`, `GET /dashboard/goals/{goal_id}` | Goals, with an optional `status` filter |
| `GET /dashboard/metrics`, `GET /dashboard/metrics/{metric_key}`, `GET /dashboard/release-labels` | Definitions, and who may see each metric |
| `GET /dashboard/survey-aggregates?audience=...` | Survey cells approved for one audience. Withheld cells come back with `n` and `value` null |
| `POST /dashboard/live-drop`, `POST /dashboard/reset` | Bring in the live-drop week, and take it back out |
| `GET /impact/org/daily`, `/impact/sponsors`, `/impact/sponsors/{sponsor_id}/monthly`, `/impact/places/{place_id}/monthly` | Core aggregate endpoints that also fit, described in [`mock-api/README.md`](../../mock-api/README.md) |
| [`tools/score_disclosure.py`](../../tools/score_disclosure.py) | Checks the survey numbers your external view shows for a withheld cell that appears or can be worked out |

Every table endpoint returns the leadership view when `audience` is left out. For other audiences (`civic_partner`, `business_partner`, `donor`, `public`), unapproved columns are dropped and counts under `min_cell` come back null.

## Start here

```bash
python tools/check_data.py        # checks the data is intact; exit code 0 means pass
python mock-api/server.py         # mock API on http://127.0.0.1:8787

# in a second terminal
curl "http://127.0.0.1:8787/dashboard/service-requests?audience=business_partner&from=2026-11-02"
curl "http://127.0.0.1:8787/dashboard/goals?status=off_track"
curl -X POST http://127.0.0.1:8787/dashboard/live-drop
curl "http://127.0.0.1:8787/dashboard/survey-aggregates?audience=public" -o public_view.json

python tools/score_disclosure.py public_view.json        # fails: the published totals still give the cell away
python tools/score_disclosure.py my_external_view.csv    # your view; exit code 0 is PASS, 1 is FAIL
```

## Rules that matter most here

- Small numbers stay withheld. External views get null for counts under a metric's `min_cell`, and survey cells with `n` under 10 are withheld for every audience, leadership included. Show a hidden count as hidden to protect people, so nobody reads it as zero.
- Nobody can recover a withheld number by subtracting totals or combining filters. The API applies the threshold, but the complementary suppression is yours to build. The scorer's answer key (`answer-keys/withheld_cell.json`) never goes in a prompt or on a page.
- Survey answers are never linked to a person. Work from the aggregates.
- Impact views never show sponsor contact details.
- Check every number Claude writes against the data before it reaches a reader, including the one-sentence sponsor update.

## Why it's hard

- One withheld survey cell (FY2026-Q1, Southeast, housing_insecure) can be worked out from the published totals: the `All areas` row minus the other five areas, or the FY2026 row minus the other three quarters. Hiding `n` under one measure doesn't help, because `n` is the same for all five measures.
- G07, resource requests fulfilled, is on track at 81.1% against a 75% target and drops to at risk at 68.6% when the live drop arrives. Over several weeks, divide total fulfilled by total received, because averaging weekly rates gives a wrong answer. The week of 2025-12-29 had no requests at all.
- G04 is off track: of the 18 volunteers who joined 7 to 90 days before 2026-11-29, 5 worked a first shift within 7 days (27.8%, against a goal of half). G05 is at risk: the Capitol Arts Fund letter of intent (`GR002`) is due 2026-12-17 and is still being drafted.
- Facebook loses followers every week while the other channels grow. The Northern suburbs have members and survey respondents but no events.
- Sources don't refresh together. In the live drop, app counts after 2026-11-30 are simulated, the shift log stops at 2026-11-30, and Giving Tuesday brings 64 gifts ($23,345) on 2026-12-01. Release labels sit at every stage: approved, pending and internal only.

## Out of scope

- A sponsor or partner portal.
- Live GREATER integration, or any connection to a live QWELL system. The mock API stands in.
- Identifiable respondents, participant-level data or small-group disclosure.
- Causal claims the source doesn't support, such as saying a referral improved someone's health.
- QWELL's real figures. Every number in the pack is invented, so label your demo figures as fictional.
