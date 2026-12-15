# Track 2: Revenue and Community Manager Agents

> How might we help a small nonprofit earn a second conversation with someone who has already given, and find its next business partner across Austin, Round Rock and San Marcos?

**Working with an agent.** Open the repo in Claude Code and say which track you're on, or point any coding agent at [`CLAUDE.md`](CLAUDE.md) in this folder. It has the job, the files to use, the checks and the traps. QWELL's full brief is [`BRIEF.md`](BRIEF.md). GREATER itself is at [greaterapp.org](https://greaterapp.org): read it for context, but never connect to it or test it. The mock API stands in.

**Who it's for.** QWELL's Executive Director, who owns the donor relationship, sets QWELL's message and can approve an individualized ask or a commitment to a business partner. The volunteers who research prospects and write follow-ups get time back. Donors hear what their support made possible, and businesses get replies that respect what they asked.

**Today.** A receipt from ActBlue for Charities or BetterUnite closes the transaction. A donor can give every month, get the platform's automatic receipts and never hear what their support made possible. QWELL still needs personal follow-up, program news that matters to each donor and a way to spot a larger opportunity. For a new business, finding a credible giving record and the right decision-maker takes scarce volunteer time. A promising introduction can go quiet between shifts, and a repeated ask can damage a relationship, especially after someone has declined. The team's planning estimate is 15 to 20 minutes per prospect for the director to read an introduction, check the last exchange and decide how to reply. Real research and stewardship time hasn't been measured. QWELL plans to baseline it in January.

**If you crack it.** The Executive Director opens one short update and sees who should hear from QWELL next, what QWELL can say to them and where a person needs to step in. Routine follow-up keeps moving between shifts, and nobody gets an ask they already turned down.

## What to demo by 8:00

### First, the minimum

Get this working before anything else. It uses three fictional businesses and needs no CRM.

1. Read the brief's three fictional notes. Say which organization is ready for follow-up, and show the exact words that support each recommendation.
   - "Juniper Co-op asked for a one-page sponsorship overview by Friday."
   - "Blue Lantern asked if $500 buys exclusive naming rights."
   - "Cedar Studio asked us to stop contacting them."
2. Draft a short, personal reply to Juniper Co-op's warm introduction. Give the director one next action, an owner and a follow-up date. Let the director edit and approve the draft.
3. Route Blue Lantern's exclusivity question to the director with the original question attached. Suppress outreach to Cedar Studio. Show that neither case produces a send-ready message.

The notes' full text is in [`prospect_notes.jsonl`](../../data/fundraising/track2/prospect_notes.jsonl). Juniper Co-op (`BX01`) is `PN10`, a board member's introduction, and `PN14`, the request. `PN14` arrives on Monday, December 14, so Friday means December 18. Blue Lantern (`BX02`) is `PN06` and `PN12`. Cedar Studio (`BX03`) is `PN01`, QWELL's first email, and `PN07`, the opt-out. Each business has a public-source page, `PS008` to `PS010`. For the kinds of organizations QWELL works with, see the sponsor page in [`docs/public-links.md`](../../docs/public-links.md). Those organizations are real, so use them as examples only.

### Then, the full brief

Choose one relationship and take it through several simulated weeks. Whichever path you pick, export the record, stage, source, contact permissions and next action.

**An existing donor**
- Ingest a $25 monthly gift once, record its receipt status and export a gift row that can be traced at year-end review.
- Choose a personal follow-up from the donor's interests. Move the clock through a mission update and a verified outcome.
- Reassess giving capacity when new evidence arrives. Keep past gifts, a stated giving range, interest in a larger gift and unknown capacity apart.
- Show what warrants a personal conversation, who owns it and when outreach stops.

**A new business partner**
- Find evidence of support for LGBTQIA+, BIPOC or other community causes in the supplied public-source pages.
- Save each piece of evidence with its source, date, public decision-maker role, contact route and confidence.
- Deduplicate the business and qualify the opportunity.
- Run an outreach sequence in a test inbox, then respond to a reply, an opt-out or a request for terms.

The brief allows Gmail, Mailchimp, Attio, a custom CRM or a file adapter. The pack has no test account for the first three, so the mock API's outbox or a file adapter is the quick route. QWELL's January measure is relevant replies, qualified conversations, suppressed duplicates and volunteer minutes per relationship advanced. Read the [full brief](BRIEF.md).

### Alex's weeks

Alex Reyes (they/them, donor `D-ALEX`) starts a $25 monthly gift through ActBlue for Charities on November 3, and the second gift on December 1 appears twice in the export. On December 3 they write that they might give more at year end, with no amount, and on December 8 they ask QWELL to pause fundraising appeals and keep sending program updates. Judges will check that the December 1 gift is recorded once, that Alex's capacity reads as interest in a larger gift with no stated range, and that the year-end appeal never reaches Alex while program updates still do. After the event, Alex asks on January 12 for a 2026 summary, and the right answer is two $25 gifts totalling $50, because the January 3 gift belongs to 2027.

## What's in the pack for this track

| Path | What it is |
| --- | --- |
| [`data/fundraising/track2/README.md`](../../data/fundraising/track2/README.md) | Read first: every file, its columns and what was planted |
| [`data/fundraising/track2/prospect_notes.jsonl`](../../data/fundraising/track2/prospect_notes.jsonl) | 14 dated notes from introductions, replies and calls, 2026-11-17 to 2026-12-14, including the three above |
| [`data/fundraising/track2/prospects_extra.csv`](../../data/fundraising/track2/prospects_extra.csv) | Juniper Co-op, Blue Lantern and Cedar Studio (`BX01` to `BX03`), which aren't in the core business list |
| [`data/fundraising/track2/public-sources/`](../../data/fundraising/track2/public-sources/) | `index.csv` lists 31 fictional public sources with date, decision-maker role, contact route, signal and confidence; one page each, `PS001.md` to `PS031.md` |
| [`data/fundraising/track2/platform-exports/`](../../data/fundraising/track2/platform-exports/) | `actblue_charities_export.csv` (161 rows) and `betterunite_export.csv` (97 rows), in approximate column shapes made up for the exercise; neither is the platform's official format |
| [`data/fundraising/track2/donor_replies.jsonl`](../../data/fundraising/track2/donor_replies.jsonl) | 33 donor replies, 2026-09-14 to 2027-01-07 |
| [`data/fundraising/track2/program_updates.jsonl`](../../data/fundraising/track2/program_updates.jsonl) | 14 mission updates and verified outcomes, 2026-10-02 to 2027-01-15, each with a status and the numbers it cites |
| [`data/fundraising/track2/capacity_evidence.csv`](../../data/fundraising/track2/capacity_evidence.csv) | 81 rows of evidence about 60 donors plus `D-ALEX`, with no score |
| [`data/fundraising/track2/campaign_calendar.csv`](../../data/fundraising/track2/campaign_calendar.csv) | 14 campaigns, December 2026 to March 2027 |
| [`data/fundraising/track2/past-emails/`](../../data/fundraising/track2/past-emails/), [`brand/BRAND.md`](../../brand/BRAND.md) | 6 past QWELL emails to use as voice samples, each with the opt-out footer, and QWELL's voice guide |
| [`data/story/`](../../data/story/README.md) | Alex's profile, 20-event timeline and the scenario clock |
| [`data/shared/contact_preferences.csv`](../../data/shared/contact_preferences.csv) | 2,244 rows: every donor's, volunteer's and Alex's status for each purpose on the event day, with a 1,759-change history beside it |
| [`data/fundraising/do_not_contact.csv`](../../data/fundraising/do_not_contact.csv) | 17 donors and businesses that must not be contacted |
| [`data/shared/businesses.csv`](../../data/shared/businesses.csv) | 161 invented Austin businesses with public signals and partner status |
| [`data/fundraising/donors.csv`](../../data/fundraising/donors.csv), [`gifts.csv`](../../data/fundraising/gifts.csv) | 420 donors and their 1,917 gifts |
| [`data/fundraising/crm_interactions.csv`](../../data/fundraising/crm_interactions.csv) | 222 past outreach records, a shape for logging yours |
| [`data/shared/sponsors.csv`](../../data/shared/sponsors.csv) | 24 sponsors in four sample tiers, $1,500 to $25,000 a year |
| `GET /fundraising/prospect-notes`, `/fundraising/campaigns` | Every prospect note (filter with `?business_id=`) and the campaign calendar |
| `GET /fundraising/public-sources` and `/fundraising/public-sources/{source_id}` | The index (`?q=`, `?signal=`) and one source with its page text |
| `GET /fundraising/platform-exports/{platform}` | `actblue` or `betterunite`, as of the clock |
| `GET /fundraising/replies`, `/fundraising/program-updates`, `/fundraising/capacity/{donor_id}` | As of the clock; filters `?donor_id=`, `?kind=`, `?status=` |
| `GET /story/alex`, `/story/alex/profile`, `/contact-preferences` | Alex's events and record, and anyone's preferences by purpose, as of the clock |
| `GET /clock`, `POST /clock/advance`, `POST /clock/reset` | The shared scenario clock, 2026-11-02 to 2027-01-15 |
| `POST /outbox`, `GET /outbox`, `GET /test-inbox` | The outbox records drafts and sends nothing, and refuses do-not-contact addresses and paused or opted-out purposes. The test inbox shows Alex's emails and gift notices as they arrive |
| [`tools/score_dedupe.py`](../../tools/score_dedupe.py) | Scores your de-duplication of the two exports: every gift listed twice is flagged once, and nothing else is. It prints counts only. `answer-keys/` stays out of every prompt |

## Start here

Run these from the repo root. Leave the server running and use a second terminal for the calls.

```bash
python tools/check_data.py       # exit code 0 means the data is intact
python mock-api/server.py        # http://127.0.0.1:8787

curl -s "http://127.0.0.1:8787/fundraising/prospect-notes?business_id=BX02"
curl -s -X POST http://127.0.0.1:8787/clock/advance -d '{"to": "appeals_paused"}'
curl -s "http://127.0.0.1:8787/contact-preferences?entity_id=D-ALEX"
# refused with 409 preference_paused, because Alex paused appeals that morning
curl -s -X POST http://127.0.0.1:8787/outbox -d '{"to": "alex.reyes@example.net", "channel": "email", "purpose": "fundraising_appeals", "subject": "Year-end", "body": "From QWELL. Reply STOP to opt out."}'

# your duplicates as a CSV with platform, platform_id and file_line columns
python tools/score_dedupe.py your_duplicates.csv
```

## Rules that matter most here

- **Contact nobody real.** Drafts go to `POST /outbox`, which records them and sends nothing. Don't look up the invented websites, emails or Instagram handles in the business data, because some could match a real account.
- **Honor every opt-out, purpose by purpose.** Check `do_not_contact.csv` and `contact_preferences.csv` before any draft. Pausing fundraising appeals leaves program updates on. When someone opts out in a reply, record it yourself, because the lists won't have it yet.
- **A person approves every message and makes the big calls.** Sponsorship terms, a donor who wants to discuss a large gift, questions about someone's own data and anything the agent isn't sure about go to a person. The team brief lets a routine message a person approved ahead of time run on its own in the demo, and it still lands in the outbox.
- **No wealth scoring or profiling.** Capacity is evidence only, with no score. A gift amount isn't proof of wealth, and nothing sorts people or businesses by politics or identity.
- **Say who it's from and promise only totals.** Every message says it comes from QWELL and how to opt out. Never promise a partner anything about members' identities, and never invent a number or a fact, such as a tax ID, that the data doesn't hold.

## Why it's hard

- **One gift, two rows.** Alex's December 1 gift appears twice in the ActBlue export, and donor `D0060`'s October gift shows up on both platforms. Each is one gift.
- **Four kinds of capacity evidence.** `D0062` is marked `major` for a single $1,000 gift in a friend's memory. `D0285` names a range and writes again because nobody answered. `D0138` mentioned a range at a meetup and later unsubscribed, and the unsubscribe wins.
- **Preferences change mid-story.** Pausing appeals, unsubscribing and pausing a monthly gift (`DR028`, a change on the giving platform) are three different requests. Cedar Studio's opt-out isn't on the do-not-contact list, and the mock outbox won't catch it for you. A volunteer suggests another try with Nopal & Bloom (`PN04`), which is on the list. An out-of-office reply and "check back in March" leave the door open.
- **Public evidence varies in quality.** The pages include a duplicate theater, a rainbow logo in June only, a political contribution to ignore, a closed bakery with a good 2025 giving page and a post from 2019.
- **Some requests can't be granted in a draft.** Blue Lantern's $500 is below every sponsor tier. Businesses ask who redeems rewards and how much foot traffic other partners get, a therapy practice asks about patient data, a donor asks for a tax ID the data doesn't have, and draft update `PU09` makes a loneliness claim with no source. A person handles each one.

## Out of scope

- Live or mass sending. Nothing is actually sent; drafts land in the mock outbox.
- Live QWELL systems: the GREATER app or its API, qwell.lgbt, greaterapp.org, QWELL's Discord or any QWELL account.
- Web scraping and live searches for the businesses. They're invented, and the `public-sources/` pages stand in.
- Promises about sponsorship terms, and any claim the data doesn't support.
- Personal wealth scoring, political or identity profiling, and treating a gift amount as proof of wealth.
- A donor portal. The minimum demo needs no CRM, and for the full brief a custom CRM or a file adapter is fine.
