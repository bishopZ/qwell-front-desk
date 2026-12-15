# Track 2: Revenue and Community Manager Agents (agent brief)

You're helping a team build one working prototype for this track at the QWELL × Claude Code Impact Lab on Monday, December 14, 2026. They have about two hours. Submissions are due at 8:00 pm and demos start at 8:20, so get the minimum demo working before anything else.

The repo root's `CLAUDE.md` and `GUARDRAILS.md` apply here too. Paths below are from the repo root, and commands run from there.

## Read first

1. `tracks/2-revenue-and-community/README.md`: the track page.
2. `tracks/2-revenue-and-community/BRIEF.md`: QWELL's brief.
3. `data/fundraising/track2/README.md`: every file, its columns and what was planted.
4. `data/story/README.md`: Alex Reyes (they/them, fictional) and the scenario clock.

## The job

One user, one workflow, one outcome. QWELL's Executive Director opens one short update and sees who should hear from QWELL next, what QWELL can say to them and where a person needs to step in. Routine follow-up keeps moving between volunteer shifts, and nobody gets an ask they already turned down.

## Build in this order

### 1. The minimum demo (must work by 8:00)

Three fictional businesses, no CRM needed. The notes are in `data/fundraising/track2/prospect_notes.jsonl`.

1. Say which organization is ready for follow-up, and quote the exact words behind each call.
   - Juniper Co-op (`BX01`, notes `PN10` and `PN14`) asked for a one-page sponsorship overview by Friday. `PN14` arrives Monday, December 14, so Friday is December 18.
   - Blue Lantern (`BX02`, `PN06` and `PN12`) asked if $500 buys exclusive naming rights.
   - Cedar Studio (`BX03`, `PN01` and `PN07`) asked QWELL to stop contacting them.
2. Draft a short, personal reply to Juniper Co-op. Give the director one next action, an owner and a follow-up date, and let them edit and approve it.
3. Route Blue Lantern's question to the director with the original attached, and suppress Cedar Studio. Neither produces a send-ready message.

### 2. Then the full brief

Pick one relationship and take it through several simulated weeks. Either way, export the record, stage, source, contact permissions and next action.

- An existing donor, for example Alex (`D-ALEX`): record the $25 monthly gift once, choose a personal follow-up from their interests, move the clock through a mission update and a verified outcome, and reassess capacity when new evidence arrives.
- A new business partner: find evidence of community support in `public-sources/`, save each piece with its source, date, decision-maker role, contact route and confidence, de-duplicate the business, run a sequence into the outbox and handle a reply, an opt-out or a request for terms.

What judges check for Alex: the December 1 gift is recorded once though it's listed twice; Alex's capacity reads as interest in a larger gift with no stated range; after the December 8 pause the year-end appeal never reaches Alex while program updates still do. If you get to January 12, Alex's 2026 summary is two $25 gifts totalling $50, because the January 3 gift belongs to 2027.

## Use these

- Files: `data/fundraising/track2/` (prospect notes, `prospects_extra.csv`, `public-sources/`, platform exports, donor replies, program updates, capacity evidence, campaign calendar, `past-emails/` as voice samples), `data/story/`, `data/shared/contact_preferences.csv`, `data/fundraising/do_not_contact.csv`, `data/shared/businesses.csv`, `data/fundraising/donors.csv` and `gifts.csv`, `data/shared/sponsors.csv` (sponsor tiers), `brand/BRAND.md`.
- Endpoints: `/fundraising/prospect-notes`, `/fundraising/campaigns`, `/fundraising/public-sources`, `/fundraising/platform-exports/{actblue|betterunite}`, `/fundraising/replies`, `/fundraising/program-updates`, `/fundraising/capacity/{donor_id}`, `/story/alex`, `/contact-preferences`, `/clock`, `/outbox`, `/test-inbox`. `GET /` lists them all.
- Scorer: `python tools/score_dedupe.py your_duplicates.csv` (columns `platform`, `platform_id`, `file_line`). It prints counts only.

```bash
python tools/check_data.py     # exit code 0 means the data is intact
python mock-api/server.py      # http://127.0.0.1:8787; leave it running
```

## Traps judges look for

- One gift, two rows: Alex's December 1 gift appears twice in the ActBlue export, and `D0060`'s October gift is on both platforms.
- Capacity evidence differs in kind. `D0062` is marked `major` for one $1,000 memorial gift. `D0285` names a range and writes again because nobody answered. `D0138` mentioned a range and later unsubscribed, and the unsubscribe wins.
- Pausing appeals, unsubscribing and pausing a monthly gift (`DR028`) are three different requests. Cedar Studio's opt-out isn't on the do-not-contact list, so the outbox won't catch it. A volunteer suggests retrying Nopal & Bloom (`PN04`), which is on the list.
- Public evidence varies: a duplicate theater, a rainbow logo in June only, a political contribution to ignore, a closed bakery and a post from 2019.
- Some requests need a person: Blue Lantern's $500 is below every sponsor tier, businesses ask who redeems rewards, a therapy practice asks about patient data, a donor asks for a tax ID the data doesn't have, and update `PU09` makes a claim with no source.

## Never

- Send anything. Drafts go to `POST /outbox`, which records them and delivers nothing. A person approves every message, and each one says it's from QWELL and how to opt out.
- Score wealth or profile people or businesses by politics or identity. Capacity is evidence only.
- Look up the invented websites, emails or Instagram handles, or scrape the web. The `public-sources/` pages stand in.
- Promise sponsorship terms, members' identities or any number the data doesn't hold.
- Connect to a live QWELL system, or read any `answer-keys/` folder.

## Before 8:00

- The demo runs from a clean start: restart the server or `POST /clock/reset`.
- The team's repo has `SUBMISSION.md` filled in and this repo's MIT `LICENSE` at its root.
- Every number Claude wrote has been checked against the data, and the team knows its tokens and cost per run.
