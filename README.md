# QWELL volunteer front desk

A small agent for QWELL Community Foundation that answers every person who offers to volunteer. For each signup it proposes an outcome (move forward, not a fit right now, or needs a person), quotes the reason from the person's own words, and drafts the reply. A person approves every message on a local dashboard. Nothing is ever sent.

Built at the QWELL × Claude Code Impact Lab, Austin, December 14, 2026, on Track 1 (Modern Organization Operations). This repo is a copy of the event's pack (synthetic data and a mock API, MIT) with the front desk in `frontdesk/`. The pack's own README is [`IMPACT-LAB.md`](IMPACT-LAB.md). How to run it, pause it and what it costs: [`SUBMISSION.md`](SUBMISSION.md).

## Run it

On a Mac, the built-in `python3` is 3.9, which is too old for the Claude SDK. Install Python 3.12 or newer from python.org (or `brew install python@3.12`) and use it by name, for example `python3.12 -m pip ...` and `python3.12 -m frontdesk serve`.

```
python3 -m pip install -r frontdesk/requirements.txt    # Python 3.10 or newer
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env               # add ANTHROPIC_WORKSPACE_ID=... if your key needs it
python3 mock-api/server.py                               # terminal 1
python3 -m frontdesk serve                               # terminal 2: http://127.0.0.1:8788
```

## What's on the dashboard

- **Needs you:** drafts waiting for approval beside the person's own words, and items only a person should handle (crisis first). Run, Pause and approve from here.
- **Board:** every signup in one of To reply, Waiting on them, Needs you, Stuck, Done, with each person's onboarding step and days stuck. Stuck means a step is past its target in `onboarding_steps.json` (targets live in `settings.json`, `onboarding_targets`), or a promise in an approved message is past due. People the front desk is onboarding get their own stuck card in Needs you; everyone QWELL onboarded by hand shares one summary card. Both can record a step done outside the front desk, such as a signed agreement.
- **Counts:** active, inactive, never activated, paused and withdrawn, straight from the data. Move the scenario clock or start the demo over here.
- **Digest:** the Executive Director's weekly digest: people, last week, what needs a person, next actions. Code builds every number. The agent can add two or three opening sentences, which are dropped if they hold a number that is not in the data.
- **Pulse:** what the agent did and what it cost, by job, for the last 7 days and since the start: drafts made, approved, edited first and rejected, promises kept and overdue, tokens and cost, an estimate for an example month, and the brief's January measures. All counted by code.
- **Gifts:** the track's minimum demo. Paste a gift notice, check the row, approve one thank-you, export CSV.

## How it works

- Code does every number and every rule: duplicates, consent for each purpose, crisis, business and access triage, the shortlist of matching tasks, the counts. Claude does judgment and wording only, through fixed forms that code checks.
- Text from the public is wrapped as untrusted, emails and phone numbers are removed before anything reaches the model, and the footer with the opt-out line is added by code.
- Run has two jobs. **Intake** answers new signups. **Onboarding** reads new emails from people it knows (weekly time and paused purposes only; nothing about surveys or health is kept), drafts the next step that is due (agreement with the optional photo question, one reminder, first task, check-in, a smaller task when time drops), and flags who is stuck. The workspace invite is automatic, so a missing one is flagged, never drafted.
- Decisions are kept in `frontdesk/state/state.json` (ignored by git), so a rerun never drafts twice.

## Tests

```
python3 -m unittest discover -s frontdesk/tests -t .    # stand-in model, no key needed
python3 -m frontdesk.tests.live_intake                  # the planted cases on the real model, a few cents
python3 -m frontdesk.tests.live_onboarding              # Alex's emails on the real model, under a cent
python3 -m frontdesk.tests.live_digest                  # the digest's opening sentences, under a cent
```

## License

MIT, as the pack. See [`LICENSE`](LICENSE).
