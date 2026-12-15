*QWELL's brief for this track, from the QWELL team's Planning Doc. The track page, [`README.md`](README.md), has the minimum demo and the data; [`CLAUDE.md`](CLAUDE.md) is the agent's version.*

# Modern Organization Operations

**How can someone who offers to help get a personal welcome, a suitable first assignment and a reason to return, even when the operations lead is off shift?**

**User:** QWELL’s General Operations Lead, working with the Executive Director and a volunteer-run team.

## The problem today

Website signups can go unanswered because nobody owns volunteer placement full-time. Donation platforms already send receipts, but the people who give also need a relationship with QWELL. The director has little visibility into who is waiting or contributing. Capture time to first useful action and leadership minutes per ten signups.

## Design for a relationship that continues

Create your own opening and signup fields. Explain which decisions depend on skills, interests, availability and contact preferences. Design how the system reconnects with someone after an assignment. If a volunteer also donates, honor their preferences for each purpose and avoid duplicate messages. Keep gift records accessible to finance and research answers outside the relationship record.

## One workflow to demo by 8:00

Start with Alex’s web signup. Have the agent offer a task and explain the fit. Advance time: Alex’s availability changes. Show how the agent adjusts, follows up at the agreed time, records completion, thanks Alex and proposes an appropriate next step. Give Clayton a digest of active, inactive and never-activated people, progress and exceptions. Let him see exactly where his intervention would help.

**Available:** Fictional signup notes, dated replies, a paused signup and a linked $25 gift. The program notes supply needs and voice cues. Teams write their own task descriptions and decide when a prompt would be welcome.

**Out of scope:** A signup portal alone, repeated nudges after a pause, rebuilding donation receipts or assuming an extra volunteer manager.

**January measure:** Share completing a first task within seven days, repeat contributions, unassigned signups, and how often the lead had to intervene.

[QWELL’s mission and invitations to participate](../../docs/public-links.md)

---

The two sections below were added with the pack to connect this brief to its data. They are not part of the team's draft.

## Data in this repo for this brief

Start with [`data/org-ops/volunteer-journey/README.md`](../../data/org-ops/volunteer-journey/README.md) and [`data/story/README.md`](../../data/story/README.md).

- **Fictional signup notes:** [`data/org-ops/volunteer-journey/signups.csv`](../../data/org-ops/volunteer-journey/signups.csv). Alex's web signup is `SU-ALEX`, dated 2026-11-02.
- **Dated replies:** [`data/story/alex_timeline.jsonl`](../../data/story/alex_timeline.jsonl) has Alex's dated events, including the 2026-11-24 message that a new job cuts their time from about 40 minutes a week to about 15. Alex's profile and IDs are in [`data/story/alex_profile.json`](../../data/story/alex_profile.json).
- **A paused signup:** [`data/org-ops/volunteer-journey/signups.csv`](../../data/org-ops/volunteer-journey/signups.csv) with each person's status in [`activation_status.csv`](../../data/org-ops/volunteer-journey/activation_status.csv). The folder README names the planted case.
- **A linked $25 gift:** the platform exports in [`data/fundraising/track2/platform-exports/`](../../data/fundraising/track2/platform-exports/) (`actblue_charities_export.csv` and `betterunite_export.csv`). Alex's monthly gifts have the references `DEMO-AX-1103` and `DEMO-AX-1201`, and Alex's donor ID is `D-ALEX`.
- **Program notes (needs and voice cues):** [`data/org-ops/volunteer-journey/program_notes.md`](../../data/org-ops/volunteer-journey/program_notes.md). QWELL's voice is also described in [`brand/BRAND.md`](../../brand/BRAND.md).
- **Openings to offer:** [`data/org-ops/volunteer-journey/opportunities.csv`](../../data/org-ops/volunteer-journey/opportunities.csv). The brief asks teams to write their own task descriptions, so treat these as a starting point.
- **Onboarding steps and progress:** [`onboarding_steps.json`](../../data/org-ops/volunteer-journey/onboarding_steps.json) and [`onboarding_status.csv`](../../data/org-ops/volunteer-journey/onboarding_status.csv) in the same folder.
- **Digest of active, inactive and never-activated people:** [`activation_status.csv`](../../data/org-ops/volunteer-journey/activation_status.csv), with a sample digest in [`examples/weekly-digest-sample.md`](../../data/org-ops/volunteer-journey/examples/weekly-digest-sample.md).
- **Preferences for each purpose, for a volunteer who also donates:** [`data/shared/contact_preferences.csv`](../../data/shared/contact_preferences.csv). Alex's 2026-12-08 request to pause fundraising appeals and keep program updates is recorded there.
- **Time to first useful action and leadership minutes per ten signups:** [`data/org-ops/volunteer-journey/baseline.json`](../../data/org-ops/volunteer-journey/baseline.json). The team's draft notes that baseline staff time is unverified.
- **Advancing time:** [`data/story/clock.json`](../../data/story/clock.json) and the `/clock` endpoint below.

Core files from the pack's original track 1 that also fit this brief:

- [`data/org-ops/volunteers.csv`](../../data/org-ops/volunteers.csv) and [`volunteer_shifts.csv`](../../data/org-ops/volunteer_shifts.csv): 140 volunteers with skills, availability and languages, and their shifts over the year.
- [`data/org-ops/team.json`](../../data/org-ops/team.json): the five lead roles and what each owns, if a team wants a starting point for its own roles.

### Not covered yet

Nothing. Each item in the Available line maps to a file above.

## Mock API

Start the server with `python mock-api/server.py` (http://127.0.0.1:8787). `GET /` lists every endpoint, including the ones below.

- `/org/...`: this track's endpoints, from `mock-api/ext/org_ops.py`.
- `/story` and `/contact-preferences`: Alex's story and the contact preferences for each purpose, from `mock-api/ext/story.py`.
- `/clock`: the shared scenario clock, in America/Chicago time. It starts on 2026-11-02, the day of Alex's signup, and moves forward so a demo can play through later weeks.
- `/outbox`: records each message an agent would send. Nothing is sent.
