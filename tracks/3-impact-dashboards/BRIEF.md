*QWELL's brief for this track, from the QWELL team's Planning Doc. The track page, [`README.md`](README.md), has the minimum demo and the data; [`CLAUDE.md`](CLAUDE.md) is the agent's version.*

# Impact Dashboards

**Can Clayton see what is changing today, while a civic leader, a business sponsor and a donor each get a useful, accurate account of the work they support?**

**User:** QWELL’s App Partnerships Lead, who needs to translate program evidence into decisions for leadership and useful updates for partners.

## The problem today

A year-end report is too late to catch a missed grant milestone, a wave of unactivated volunteers or a decline in service coverage. QWELL reports more than 9,000 Greater Austin research responses. Teams receive fictional aggregates. Real research releases require QWELL approval. Measure the lag from a source update to a usable view.

## One workflow to demo by 8:00

Choose a meaningful change in the data. Ingest it once and refresh a private leadership view and one selected external view. Show the last source update, reporting period, definition and denominator. Explain one decision Clayton should take, who owns it and what changed for the partner. Replay a withheld research row and demonstrate that external viewers cannot recover its count from totals or filters.

## Give each audience a reason to look

**Private leadership view:** Choose signals across population reached, service use and outcomes, volunteer activity, giving by source or platform, grant deadlines, marketing growth or attrition, and progress toward goals. Flag one exception against a stated goal.

**External view:** A civic partner can prioritize an unmet need using release-approved health or service data. A business can see aggregate consideration and use, or the funded activity its support bought. A donor or public viewer can see progress toward a program goal. Make the distinction between a service delivered and a wellbeing outcome clear.

**Available:** Weekly operating totals, platform/channel figures, goals, grants, fictional survey measures and audience-release labels. Use the same approved number to generate an update the donor agent can reuse.

**Out of scope:** A portal, identifiable respondents, small-group disclosure or causal claims unsupported by the source. Label simulated live updates and their freshness.

[QWELL research and program goals](../../docs/public-links.md)

---

The two sections below were added with the pack to connect this brief to its data. They are not part of the team's draft.

## Data in this repo for this brief

Start with [`data/impact/dashboard/README.md`](../../data/impact/dashboard/README.md). Every number in these files is invented, including the survey measures.

- **Weekly operating totals:** [`data/impact/dashboard/weekly_operating_totals.csv`](../../data/impact/dashboard/weekly_operating_totals.csv).
- **Platform/channel figures:** [`data/impact/dashboard/channel_reach_weekly.csv`](../../data/impact/dashboard/channel_reach_weekly.csv). Gift-level rows by donation platform are in track 2's [`data/fundraising/track2/platform-exports/`](../../data/fundraising/track2/platform-exports/).
- **Goals:** [`data/impact/dashboard/goals.csv`](../../data/impact/dashboard/goals.csv).
- **Grants (core):** [`data/org-ops/grants.csv`](../../data/org-ops/grants.csv), the grants pipeline with deadlines and fit notes.
- **Fictional survey measures:** [`data/impact/dashboard/survey_aggregates.csv`](../../data/impact/dashboard/survey_aggregates.csv), and population size against reach in [`population_reach.csv`](../../data/impact/dashboard/population_reach.csv). The brief gives teams aggregates. The row-level survey file `data/privacy/survey_responses.csv` belongs to the pack's original track 4 brief.
- **Audience-release labels:** [`data/impact/dashboard/release_labels.csv`](../../data/impact/dashboard/release_labels.csv).
- **Definitions and denominators:** [`data/impact/dashboard/metric_dictionary.csv`](../../data/impact/dashboard/metric_dictionary.csv).
- **Volunteer activity:** [`data/impact/dashboard/volunteer_activity_weekly.csv`](../../data/impact/dashboard/volunteer_activity_weekly.csv).
- **Service use:** [`data/impact/dashboard/service_requests_weekly.csv`](../../data/impact/dashboard/service_requests_weekly.csv).
- **A change in the data to ingest:** [`data/impact/dashboard/live-drop/`](../../data/impact/dashboard/live-drop/) holds the next week's files, described in its [README](../../data/impact/dashboard/live-drop/README.md).
- **A withheld research row:** [`data/impact/dashboard/answer-keys/withheld_cell.json`](../../data/impact/dashboard/answer-keys/withheld_cell.json), scored with `tools/score_disclosure.py`. Keep the answer key out of your prompts, as with the pack's other answer keys.
- **An update the donor agent can reuse:** track 2's donor agent works from [`data/fundraising/track2/program_updates.jsonl`](../../data/fundraising/track2/program_updates.jsonl).

Core files from the pack's original track 3 that also fit this brief:

- [`data/impact/org_metrics_daily.csv`](../../data/impact/org_metrics_daily.csv): community-wide daily totals for the simulated app year.
- [`data/impact/sponsor_monthly.csv`](../../data/impact/sponsor_monthly.csv), [`sponsor_funded_rewards.csv`](../../data/impact/sponsor_funded_rewards.csv) and [`events.csv`](../../data/impact/events.csv): what each sponsor's support reached, for a business-facing view.
- [`data/impact/partner_monthly.csv`](../../data/impact/partner_monthly.csv): each partner's monthly report, with counts from 1 to 4 withheld.

### Not covered yet

Nothing. Each item in the Available line maps to a file above.

## Mock API

Start the server with `python mock-api/server.py` (http://127.0.0.1:8787). `GET /` lists every endpoint, including the ones below.

- `/dashboard/...`: this track's endpoints, from `mock-api/ext/dashboard.py`.
- Core aggregate endpoints that also fit: `/impact/org/daily`, `/impact/sponsors`, `/impact/sponsors/{sponsor_id}/monthly` and `/impact/places/{place_id}/monthly`. They are described in [`mock-api/README.md`](../../mock-api/README.md).
- `/clock`: the shared scenario clock, in America/Chicago time.
- `/outbox`: records each message an agent would send. Nothing is sent.
