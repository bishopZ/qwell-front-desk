# Track 1: Modern Organization Operations

> How might we give everyone who offers to help a personal welcome, a first task that fits and a reason to come back, even when the operations lead is off shift?

**Working with an agent.** Open the repo in Claude Code and say which track you're on, or point any coding agent at [`CLAUDE.md`](CLAUDE.md) in this folder. It has the job, the files to use, the checks and the traps. QWELL's full brief is [`BRIEF.md`](BRIEF.md). GREATER itself is at [greaterapp.org](https://greaterapp.org): read it for context, but never connect to it or test it. The mock API stands in.

**Who it's for.** QWELL's General Operations Lead, who helps run IT, operations and partnerships alongside the Executive Director and a volunteer-run team. Executive Director Clayton Gibson gets a clear view of who is waiting and which decisions need the Executive Director. Volunteers and donors get replies that remember what they said, and finance gets gift records it can check.

**Today.** "Someone signs up on QWELL's website to volunteer," writes Clayton. Without anyone dedicated to placing them, "that generous person is never activated." Nobody owns volunteer placement full-time, so signups can go unanswered. In the pack's data, as of December 13, 65 of the 84 people in the volunteer pipeline have not contributed yet, and 14 website signups have had no reply at all. The 16 people who did a first task took a median of 11 days to get there. Donation platforms send their own receipts, but the gift record and the thank-you are done by hand. The planning estimates are 25 minutes per signup, 150 leadership minutes per 10 signups and 10 to 15 minutes per gift. Nobody has timed this work yet, so treat them as guesses.

**If you crack it.** Every new volunteer hears back quickly and gets a task that fits, without the operations lead doing each step by hand. Clayton reads one short digest that shows which decisions need a person.

## What to demo by 8:00

Get the minimum working first, so your team has something to show at 8:00. Then build toward the full brief.

### First, the minimum

This comes from the team's shorter brief: turn a gift notice into a record the next volunteer can verify and a thank-you the director can approve. Use this fictional notice exactly as written:

```text
Dec 10, 2026. Juniper Circle gave $250 for volunteer training. Gift reference DEMO-017.
```

1. Paste the notice. Pull the date, donor label, amount, stated purpose and source reference into an editable row. Show the source beside it so a volunteer can check the amount and wording.
2. The volunteer approves the row. Export it to CSV with a short, editable thank-you in QWELL's voice, and keep the donor's stated purpose in the record.
3. Paste the same notice again. Flag the duplicate for review. The export should still total $250, and the volunteer should see only one thank-you draft.

The notice isn't in the data files, so paste it in. To try the same steps on pack data afterwards, `GET /test-inbox` has the platform's notices for Alex's gifts, and Alex's December 1 gift appears twice in the ActBlue-style export.

### Then, the full brief

Start from Alex's web signup and play the weeks forward on the scenario clock. You design the openings, signup fields, task descriptions and messages. The files are a starting point, and the [full brief](BRIEF.md) has the design questions and the January measures.

- The agent offers Alex a first task and explains why it fits.
- Advance time until Alex's availability drops. The agent adjusts the plan.
- It follows up at the agreed time, records completion, thanks Alex and proposes a suitable next step.
- Clayton gets a digest of active, inactive and never-activated people, with progress and exceptions, and sees exactly where stepping in would help.
- A volunteer who also donates has their preferences honored for each purpose and gets no duplicate messages.
- Gift records stay reachable for finance, and research answers stay outside the relationship record.
- You report time to first useful action and leadership minutes per ten signups.

### Alex's weeks

Alex Reyes (they/them, fictional) signs up on November 2 offering editing help, about 40 minutes a week, and starts a $25 monthly gift the next day. QWELL first replies eight days later with the December newsletter proofread, which Alex finishes on November 17; on November 24 a new job cuts their time to about 15 minutes a week, and on December 8 they ask to pause fundraising emails and keep getting program updates. Judges will look for a first offer that says why it fits, a plan that changes when Alex's time drops, a follow-up at the agreed time with a next step that suits Alex, and no duplicate messages to someone who both volunteers and gives.

## What's in the pack for this track

| Path | What it is |
| --- | --- |
| [`data/org-ops/volunteer-journey/README.md`](../../data/org-ops/volunteer-journey/README.md) | Start here: what active, inactive and never activated mean, every file, and the planted cases |
| [`data/org-ops/volunteer-journey/signups.csv`](../../data/org-ops/volunteer-journey/signups.csv) | 70 website signups (`SU-0001` to `SU-0069`, plus `SU-ALEX`) in people's own words, with the contact purposes they ticked |
| [`data/org-ops/volunteer-journey/activation_status.csv`](../../data/org-ops/volunteer-journey/activation_status.csv) | 84 people as of December 13: 14 active, 2 inactive, 65 never activated, 1 paused, 2 withdrawn |
| [`data/org-ops/volunteer-journey/onboarding_steps.json`](../../data/org-ops/volunteer-journey/onboarding_steps.json) | The six onboarding steps, each with an owner, what can be automated, what needs a person and a draft message |
| [`data/org-ops/volunteer-journey/onboarding_status.csv`](../../data/org-ops/volunteer-journey/onboarding_status.csv) | 82 people: the step each one is stuck at, for how long, and how often a lead stepped in by hand |
| [`data/org-ops/volunteer-journey/opportunities.csv`](../../data/org-ops/volunteer-journey/opportunities.csv) | 30 volunteer openings (25 open, 5 filled); 17 of the open ones are remote and take 15 to 30 minutes |
| [`data/org-ops/volunteer-journey/task_completions.csv`](../../data/org-ops/volunteer-journey/task_completions.csv) | 7 one-off remote tasks, including Alex's proofread (`TC-005`) |
| [`data/org-ops/volunteer-journey/program_notes.md`](../../data/org-ops/volunteer-journey/program_notes.md) | Each program's needs, a good first assignment and voice cues |
| [`data/org-ops/volunteer-journey/examples/weekly-digest-sample.md`](../../data/org-ops/volunteer-journey/examples/weekly-digest-sample.md) | A sample Monday digest for November 16, to show the format only |
| [`data/org-ops/volunteer-journey/baseline.json`](../../data/org-ops/volunteer-journey/baseline.json) | The unverified planning estimates, and the January measures computed from the data |
| [`data/story/`](../../data/story/README.md) | Alex's profile, 20 dated events and the scenario clock with 8 suggested jumps |
| [`data/shared/contact_preferences.csv`](../../data/shared/contact_preferences.csv) | 2,244 rows: each donor's, volunteer's and Alex's status for each of four contact purposes |
| [`data/fundraising/track2/platform-exports/actblue_charities_export.csv`](../../data/fundraising/track2/platform-exports/actblue_charities_export.csv) | A gift export shaped like ActBlue for Charities, with Alex's $25 monthly gifts |
| [`data/org-ops/volunteers.csv`](../../data/org-ops/volunteers.csv), [`volunteer_shifts.csv`](../../data/org-ops/volunteer_shifts.csv) | 140 volunteers with skills, availability and languages, and their shifts over the year |
| [`brand/BRAND.md`](../../brand/BRAND.md), [`docs/public-links.md`](../../docs/public-links.md) | QWELL's voice, and the public pages to read as a voice sample |
| `GET /org/signups`, `GET /org/signups/{signup_id}` | Signups as they stood at the clock time (`?status=`) |
| `GET /org/activation` | Each person's status, the counts and the rule used (`?status=`, `?as_of=YYYY-MM-DD`) |
| `GET /org/opportunities` | Openings posted by the clock date (`?remote=1`, `?max_minutes=`, `?program_id=`, `?status=`) |
| `GET /org/onboarding/steps`, `GET /org/onboarding/status` | The steps, and each person's progress (`?as_of=`, `?stuck_at=`) |
| `POST /org/assignments`, `GET /org/assignments` | Records a task offer in memory; refuses paused or withdrawn people, filled or past-due openings and repeats (409) |
| `GET /clock`, `POST /clock/advance`, `POST /clock/reset` | The shared scenario clock, from November 2, 2026 to January 15, 2027 |
| `GET /story/alex`, `GET /story/alex/events/{event_id}`, `GET /story/alex/profile` | Alex's events and record as of the clock |
| `GET /contact-preferences` | Status for each purpose by `?email=` or `?entity_id=`, plus the do-not-contact flag |
| `POST /outbox`, `GET /outbox`, `GET /outbox/{item_id}`, `POST /outbox/reset` | Records drafts as `recorded_not_sent` and refuses (409) a paused or opted-out purpose |
| `GET /test-inbox` | Messages to QWELL that have arrived by the clock time: Alex's emails and the platform's gift notices |

## Start here

```bash
python tools/check_data.py     # exit code 0 means the data is intact
python mock-api/server.py      # mock API on http://127.0.0.1:8787; leave it running

# In a second terminal. The clock starts at 9:00 am on November 2, 20 minutes after Alex signs up.
curl -s http://127.0.0.1:8787/org/signups/SU-ALEX
curl -s -X POST http://127.0.0.1:8787/clock/advance -d '{"to": "availability_drop"}'
curl -s "http://127.0.0.1:8787/org/opportunities?remote=1&max_minutes=15"
curl -s "http://127.0.0.1:8787/org/activation?as_of=2026-12-13"

# This track has no scorer. Check your digest's counts against GET /org/activation for the same date.
```

`curl -s http://127.0.0.1:8787/` lists every endpoint. The clock only moves forward; `POST /clock/reset` starts over.

## Rules that matter most here

- **Nothing is sent, and a person approves every message.** Record drafts with `POST /outbox`, which never delivers anything. Every message says it comes from QWELL and tells the reader how to opt out.
- **Honor preferences for each purpose.** Check `GET /contact-preferences` before you draft. Alex paused fundraising appeals on December 8 and still wants program updates, and `SU-0023` asked for no volunteer asks until January. Pausing one purpose leaves the others alone, and the do-not-contact list applies everywhere.
- **Hand the hard ones to a person.** Anyone who may be in crisis goes to a person right away, with the resources in [`GUARDRAILS.md`](../../GUARDRAILS.md). An agent never tries to counsel anyone. Complaints, business partnerships, accommodation requests and anything the agent isn't sure about go to a person too.
- **Keep research out of the relationship record.** Alex mentions the GREATER wellbeing survey on December 10. Nothing in the pack links Alex to a response, and your prototype shouldn't try.
- **Check every number Claude writes.** The counts in your digest should match `GET /org/activation` for the same date.

## Why it's hard

- **Alex's change lives in an email.** The drop to about 15 minutes a week is only in Alex's November 24 message (`AX-08`), written the way a person writes. Alex says it again in January, so an agent that forgot will ask for too much.
- **Duplicates.** `SU-0009` and `SU-0038` are the same person, with the same name and phone and emails that differ only in capital letters. Alex's December 1 gift (`DEMO-AX-1201`) is listed twice in the platform export. In the minimum demo, the same notice arrives twice.
- **People who asked for less.** `SU-0023` paused until January. `SU-0024` also gives monthly and asked for no extra donation emails, though `donors.csv` still says `email_opt_in` is True.
- **Signups that need a different fit or a person.** A business owner in the volunteer queue (`SU-0044`) belongs with the CRO. `SU-0031` asks for a step-free site or remote work. `SU-0047` wrote in Spanish and got an English reply. `SU-0042` can only do remote tasks and was offered an in-person shift.
- **Quiet stalls the digest should catch.** Six people who signed up between September 8 and October 28 never heard back. Two placed volunteers (`SU-0022`, `SU-0043`) were offered tasks and nobody followed up. `SU-0045` signed the agreement and never got the workspace invite. Several agreements have sat unsigned for 12 days or more.

## Out of scope

- A signup portal on its own.
- Repeated nudges after someone pauses.
- Rebuilding donation receipts, which the platforms already send, or a tax receipt, donor portal, accounting system or completed Form 990.
- Assuming an extra volunteer manager.
- Automatic email. Nothing is actually sent; drafts go to the mock outbox.
- Any live QWELL system: the GREATER app, QWELL's websites, Discord or accounts. The mock API stands in for all of them.
