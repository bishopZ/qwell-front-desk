# Submission: QWELL volunteer front desk

Track 1, Modern Organization Operations. Everything here runs on the Impact Lab pack's synthetic data and mock API. Nothing is ever sent.

## 1. Team and track

- Team name: QWELL front desk
- Team members: Bishop (GitHub: bishopZ)
- Track: Modern Organization Operations
- How far we got: the track's minimum demo (gift notice to a checked row, one thank-you, duplicate flagged, CSV), plus the full brief's first step for every signup: a proposed outcome, a reason in the person's own words, and a drafted reply that waits for a person. Duplicates, pauses, consent per purpose, crisis, business and access requests are handled. After the event (December 15): the onboarding journey after a yes (agreement, one reminder, first task, check-in, Stuck and promises kept) and Alex's later weeks read from email. Later in December: the weekly digest and the Pulse view of work, cost and the January measures.
- The QWELL user named in the brief: the General Operations Lead (today the person acting as volunteer manager), with the Executive Director reading the dashboard.

**Summary.** QWELL screens people who offer to volunteer and reaches out by hand to the ones it wants; everyone else never hears back. The front desk reads every signup, proposes one of three outcomes (move forward, not a fit right now, or needs a person) with a reason quoted from the person's own words, and drafts the reply in QWELL's voice and the person's language. A person approves, edits or rejects each draft on a local dashboard laid out like an approval queue: Needs you first, then a Board of everyone by stage, then the counts. People who are not a fit right now still get a kind reply. Approving records the message in the mock outbox.

## 2. The demo judges see by 8:00

- **Starting point:** mock API on `http://127.0.0.1:8787`, front desk on `http://127.0.0.1:8788`, scenario clock moved to `event_day` (Counts tab). Files: `data/org-ops/volunteer-journey/`, `data/shared/contact_preferences.csv`. Endpoints: `/org/signups`, `/org/opportunities`, `/org/activation`, `/contact-preferences`, `/outbox`, `/org/assignments`, `/clock`.
- **Steps:**
  1. Gifts tab: paste the track's notice, approve the row, read the thank-you draft, approve it, paste the notice again (flagged as a duplicate), download the CSV ($250, one row).
  2. Needs you tab: press Run. About a minute later every signup has a decision.
  3. Open the drafts: Alex-style editing offers, a Spanish reply to `SU-0047`, a "not a fit right now" reply, the duplicate pair `SU-0009`/`SU-0038` answered once with an apology for the wait.
  4. Show the items with no draft: `SU-0044` (business offer, belongs with the CRO), `SU-0031` (access request), and why each went to a person.
  5. Approve one draft, edit and approve another, reject a third. Check the mock outbox: `recorded_not_sent`.
  6. Board tab: everyone in exactly one column; `SU-0023` held as paused with the reason. Counts tab: numbers straight from `/org/activation`.
  7. Press Pause, then Run: nothing is drafted. Resume and Run again: nothing is drafted twice.
  8. Board tab, Stuck column: `SU-0045` signed the agreement on November 18 and never got the workspace invite; it is flagged for the CTO, not drafted, because the invite is automatic. Alex never got the agreement either, so an agreement draft waits in Needs you.
  9. Alex's weeks (start the demo over first): Run at the start, approve Alex's welcome, then move the clock to `availability_drop` and Run. The front desk reads Alex's November 24 email, records about 15 minutes a week, and drafts a 15-minute task. Move to `appeals_paused` and Run: Alex's December 8 email pauses fundraising appeals, so an appeal to Alex is blocked while a program update still goes through (`test_alex`). At `event_day` the survey email is read and nothing from it is kept.
  10. Digest tab at `event_day`, after a Run: the weekly digest in the pack's sample format. Press "Write a short summary" for the opening sentences.
  11. Pulse tab: work and cost by job, how many drafts were approved as written, and the January measures.
- **The four things QWELL asked every team to show:**
  - A routine case without the director approving every step: the agent decides, drafts and routes; the person only reads and approves.
  - A duplicate, a changed preference or an exception, remembered: the duplicate pair gets one reply, a paused person gets no ask, and a rerun adds nothing because decisions are kept.
  - A short update for the director: the header line (waiting on a reply, needs you, stuck) and the Board.
  - Research kept apart: the front desk never reads survey or wellbeing data.
- **Planted cases handled:** `SU-0009`/`SU-0038` duplicate, `SU-0023` paused, `SU-0044` business in the volunteer queue, `SU-0031` access request, `SU-0047` Spanish signup, `SU-0042` remote only, the gift notice duplicate, a crisis fixture (tests), a signup that tries to give the agent orders (tests).
- **Scorer output:** Track 1 has no scorer. Counts are checked against `/org/activation` by a test.
- **What is simulated:** sending (the mock outbox records and never delivers), time (the scenario clock), and all data.

## 3. How another volunteer runs it

- **What they need:** Python 3.10 or newer, the `anthropic` package, and a Claude API key. On a Mac, the built-in `python3` is 3.9: install 3.12 or newer from python.org (or `brew install python@3.12`) and run the commands below with `python3.12` in place of `python3`.
- **Setup from a fresh clone:**
  ```
  git clone https://github.com/bishopZ/qwell-front-desk.git
  cd qwell-front-desk
  python3 --version                       # 3.10 or newer
  python3 -m pip install -r frontdesk/requirements.txt
  echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
  # Only if the key is not scoped to a workspace:
  echo "ANTHROPIC_WORKSPACE_ID=wrkspc_..." >> .env
  python3 mock-api/server.py              # terminal 1
  python3 -m frontdesk serve              # terminal 2, then open http://127.0.0.1:8788
  ```
- **Where settings live:** `frontdesk/settings.json`. A volunteer may change `model`, `paused`, `fit_rules` (including `skill_words`, the words that match a person to a task) and `example_monthly_volume`. Message wording lives in `frontdesk/messages.py` (the footer) and the instructions in `frontdesk/jobs/intake.py`.
- **How long setup takes:** about 10 minutes (estimate).
- **Test cases:** `python3 -m unittest discover -s frontdesk/tests -t .` runs 87 tests with a stand-in model and prints `OK`. `python3 -m frontdesk.tests.live_intake` runs the planted cases on the real model and prints a `PASS` line for each.
- **How to pause it:** press Pause on the Needs you tab, or set `"paused": true` in `frontdesk/settings.json`. Runs then draft nothing. Drafts already waiting stay in Needs you, and nothing is ever sent without a person. Resume with the same button; decisions are kept, so nothing is drafted twice.

## 4. What it costs after the free credits

- **Example monthly volume:** 40 signups, 60 gift thank-yous.
- **Model:** Claude Haiku 5.5 (`claude-haiku-5-5`), the cheapest current model. It passed every check once code shortlists matching tasks for it. Sonnet 5.5 is one line away in `settings.json`.
- **Tokens per run, measured:** a full event-day run decided 70 signups with 56 model calls: 251,444 input and 27,683 output tokens, $0.039. That is about 4,500 input and 500 output tokens per signup. One thank-you used about 1,400 input and 540 output tokens (measured on a similar call).
- **AI cost per month:** about $0.03 for 40 signups and about $0.03 for 60 thank-yous, so under $0.10 a month (estimate from the measured runs, at the pack's list prices).
- **Hosting and software per month:** $0. It runs on a laptop with Python's standard library.
- **Volunteer minutes per month:** about 1 to 2 minutes to read and approve each draft, so roughly 40 to 80 minutes for 40 signups (estimate, to measure in January).
- **What still works if the AI budget is zero:** the Board, the counts, duplicate and consent checks, the gift notice row and CSV (only the thank-you draft needs a model). Pause the agent and write replies by hand from Needs you.

## 5. Decisions that stay with a person

- Sending any message / the volunteer manager / a draft beside the person's own words, the reason, the offered task, and any outbox warning.
- Whether someone is a fit / the volunteer manager / a proposed outcome, a quoted reason, and a shortlist hint when a remote match existed.
- Someone who may be in danger / the volunteer manager, right away / an urgent item with no draft and the four crisis resources from `GUARDRAILS.md`. The agent never counsels.
- A business or sponsorship offer in the volunteer queue / the CRO / the item, no draft.
- An accessibility request / the volunteer manager / the item, no draft, so no promise is made about a site.
- A complaint, a question about someone's own data, a message that tries to give the agent orders, anything unclear / the volunteer manager / the item with the agent's note.
- A thank-you to a donor / the volunteer manager or ED / an editable draft that names the stated purpose.

## 6. Owner and backup

- **Proposed owner at QWELL:** the volunteer manager (the General Operations Lead role).
- **Backup:** the Executive Director.
- **Questions in January:** GitHub `bishopZ`, through issues on this repo.
- **Each week:** start the mock (or, later, the real data adapter) and the front desk, press Run, clear Needs you, glance at the Board.

## 7. Portable export

- **Format:** JSON and CSV.
- **What it contains:** `frontdesk/state/state.json` holds every decision (outcome, reason, quoted words, language, offered task, board column), every draft with its status and outbox id, gifts and run costs. No emails or phone numbers are stored there. The Gifts tab's CSV holds approved gifts with their thank-yous.
- **Command or button:** copy `frontdesk/state/state.json`; Gifts tab, "Download approved gifts (CSV)".
- **Loading elsewhere:** the CSV opens in any spreadsheet; the JSON loads in any tool that reads JSON.
- **Inside a paid or third-party service:** nothing except the Claude API calls.

## 8. The January measure

- **Measure:** share of signups with an approved first reply within 2 days (including "not a fit right now"), plus the track's measures: share completing a first task within seven days, unassigned signups, and how often the lead had to step in.
- **Collected without extra work:** the store records when each decision was made and each draft approved; the counts come from the same data the dashboard reads. The Pulse tab shows all of them.
- **Baseline:** in the pack's synthetic data, 14 signups never got a reply and 5 of 77 people finished a first task within seven days. QWELL's planning estimate is 25 minutes of staff time per signup, not yet timed.
- **Success after four weeks:** every signup has an approved reply within 2 days, and lead time per 10 signups is clearly below the 150-minute planning estimate.

## 9. Data and privacy

- **Pack files and endpoints used:** `data/org-ops/volunteer-journey/` through `/org/signups`, `/org/opportunities`, `/org/activation`, `/org/assignments`; `data/shared/contact_preferences.csv` through `/contact-preferences`; `/outbox`; `/clock`. No answer keys.
- **Sent to Claude:** a first name, how the person wants to help, their status, the first-reply date, days since signup, the purposes they consented to, the open tasks, and their own words about skills, availability and interests (with any email address or phone number removed first). A final check refuses any request that still holds an email, a phone number or `member_ref`. Last names, emails and phone numbers stay on the machine.
- **Contact preferences:** checked for each purpose before any draft: the mock's record first, otherwise the purposes ticked on the signup form. Fundraising appeals and program updates are separate. The outbox refuses paused or opted-out purposes, and the front desk shows the refusal.
- **Research kept apart:** the front desk never reads survey or wellbeing data, and stores nothing from it.
- **Answer keys:** no answer-key file is read or sent to a model. Track 1 has no scorer.
- **Before real data:** a review of what the model receives, a data-processing agreement for the API, a real outbox adapter with sending still behind approval, and a check of the instructions on QWELL's real signups.

## 10. Repo

- **Repo URL:** https://github.com/bishopZ/qwell-front-desk
- **MIT License in the root:** yes
- **Commit to judge:** the latest commit on `main`.
- **Screenshots or video:** none yet.
