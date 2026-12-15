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
- **Board:** every signup in one of To reply, Waiting on them, Needs you, Stuck, Done.
- **Counts:** active, inactive, never activated, paused and withdrawn, straight from the data. Move the scenario clock or start the demo over here.
- **Gifts:** the track's minimum demo. Paste a gift notice, check the row, approve one thank-you, export CSV.

## How it works

- Code does every number and every rule: duplicates, consent for each purpose, crisis, business and access triage, the shortlist of matching tasks, the counts. Claude does judgment and wording only, through fixed forms that code checks.
- Text from the public is wrapped as untrusted, emails and phone numbers are removed before anything reaches the model, and the footer with the opt-out line is added by code.
- Decisions are kept in `frontdesk/state/state.json` (ignored by git), so a rerun never drafts twice.

## Tests

```
python3 -m unittest discover -s frontdesk/tests -t .    # stand-in model, no key needed
python3 -m frontdesk.tests.live_intake                  # the planted cases on the real model, a few cents
```

## License

MIT, as the pack. See [`LICENSE`](LICENSE).
