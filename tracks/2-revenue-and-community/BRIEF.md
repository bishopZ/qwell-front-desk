*QWELL's brief for this track, from the QWELL team's Planning Doc. The track page, [`README.md`](README.md), has the minimum demo and the data; [`CLAUDE.md`](CLAUDE.md) is the agent's version.*

# Revenue and Community Manager Agents

**How can a small nonprofit earn a second conversation with someone who has already given, and find the next business partner across Austin, Round Rock and San Marcos?**

**User:** QWELL’s Executive Director, who owns the donor relationship and can approve an individualized ask or partnership commitment.

## The problem today

An ActBlue for Charities or BetterUnite receipt closes a transaction. QWELL still needs personal follow-up, relevant program news and a way to recognize larger opportunities. For new prospects, finding a credible giving record and the right decision-maker takes scarce volunteer time. Baseline both research and stewardship time in January.

## Choose one relationship to demo by 8:00

**Existing donor:** Ingest a $25 monthly gift once, record the receipt status and export a traceable gift row for year-end review. Choose a personal follow-up from the donor’s interests, then advance time through a mission update and a verified outcome. Reassess giving capacity when new evidence arrives. Distinguish past gifts, an explicitly stated giving range, interest in a larger gift, and unknown capacity. Show what warrants a personal conversation, who owns it and when outreach stops.

**New business partner:** Search public giving pages, organizational social posts or the supplied offline examples. Find evidence of support for LGBTQIA+, BIPOC or other community causes. Save the source, date, public decision-maker role/contact route and confidence. Deduplicate the business, qualify the opportunity, run an outreach sequence in a test inbox, then respond to a reply, opt-out or request for terms.

**Available:** Simulated platform exports, dated donor replies, program updates, public-source examples and an opted-out business. Use Gmail, Mailchimp, Attio, a custom CRM or a file adapter. Export the record, stage, source, contact permissions and next action.

**Out of scope:** Live mass sending, unsupported claims or promises, political or identity profiling and treating a gift amount as proof of wealth. Preapproved routine messages can run automatically in the demo.

**January measure:** Relevant replies, qualified conversations, suppressed duplicates and volunteer minutes per relationship advanced.

[Examples of organizations QWELL publicly acknowledges](../../docs/public-links.md)

---

The two sections below were added with the pack to connect this brief to its data. They are not part of the team's draft.

## Data in this repo for this brief

Start with [`data/fundraising/track2/README.md`](../../data/fundraising/track2/README.md) and [`data/story/README.md`](../../data/story/README.md).

### Existing donor

- **Simulated platform exports:** [`data/fundraising/track2/platform-exports/actblue_charities_export.csv`](../../data/fundraising/track2/platform-exports/actblue_charities_export.csv) and [`betterunite_export.csv`](../../data/fundraising/track2/platform-exports/betterunite_export.csv). Alex (donor `D-ALEX`) gives monthly: `DEMO-AX-1103` on 2026-11-03 and `DEMO-AX-1201` on 2026-12-01. `DEMO-AX-1201` appears a second time in an export, as a duplicate to catch. A third gift, `DEMO-AX-0103`, is dated 2027-01-03 for teams that advance the clock past the event.
- **Dated donor replies:** [`data/fundraising/track2/donor_replies.jsonl`](../../data/fundraising/track2/donor_replies.jsonl). Alex's side is also in [`data/story/alex_timeline.jsonl`](../../data/story/alex_timeline.jsonl): on 2026-12-03 they write that they might give more at year end, with no amount stated, and on 2026-12-08 they ask QWELL to pause fundraising appeals and keep sending program updates.
- **The donor's interests:** [`data/story/alex_profile.json`](../../data/story/alex_profile.json). Alex offered editing help with newsletter and grant copy, and asked for program updates by email.
- **Program updates (a mission update and a verified outcome):** [`data/fundraising/track2/program_updates.jsonl`](../../data/fundraising/track2/program_updates.jsonl).
- **Evidence of giving capacity:** [`data/fundraising/track2/capacity_evidence.csv`](../../data/fundraising/track2/capacity_evidence.csv), for telling past gifts, a stated range, interest in a larger gift and unknown capacity apart.
- **Contact permissions and when outreach stops:** [`data/shared/contact_preferences.csv`](../../data/shared/contact_preferences.csv) and the core [`data/fundraising/do_not_contact.csv`](../../data/fundraising/do_not_contact.csv).
- **Campaign timing:** [`data/fundraising/track2/campaign_calendar.csv`](../../data/fundraising/track2/campaign_calendar.csv).
- **QWELL's voice in past appeals:** [`data/fundraising/track2/past-emails/`](../../data/fundraising/track2/past-emails/), one markdown file per email, and [`brand/BRAND.md`](../../brand/BRAND.md).
- **A wider donor base to test against (core):** [`data/fundraising/donors.csv`](../../data/fundraising/donors.csv) and [`gifts.csv`](../../data/fundraising/gifts.csv).

### New business partner

- **Public-source examples (the supplied offline examples):** [`data/fundraising/track2/public-sources/index.csv`](../../data/fundraising/track2/public-sources/index.csv), with one markdown page per source in the same folder.
- **Businesses to deduplicate and qualify (core):** [`data/shared/businesses.csv`](../../data/shared/businesses.csv), 161 invented Austin businesses. It includes a business that has closed, a duplicate entry with a slightly different name and the same website, and three businesses whose public record should make a person look before anyone reaches out.
- **Prospect notes, replies and requests for terms:** [`data/fundraising/track2/prospect_notes.jsonl`](../../data/fundraising/track2/prospect_notes.jsonl).
- **An opted-out business:** the core [`data/fundraising/do_not_contact.csv`](../../data/fundraising/do_not_contact.csv) lists donors and businesses that must not be contacted, and [`data/shared/contact_preferences.csv`](../../data/shared/contact_preferences.csv) records opt-outs by purpose. The track 2 README names the planted opt-out.
- **A record shape for logging outreach (core):** [`data/fundraising/crm_interactions.csv`](../../data/fundraising/crm_interactions.csv).

### Not covered yet

- The pack has no Gmail, Mailchimp or Attio test account. The mock API's `/test-inbox` and `/outbox` stand in for them, or a team can use a file adapter, which the brief allows.
- The businesses in the pack are invented, so a live web search won't find them. The pages in `public-sources/` stand in for public giving pages and social posts.

## Mock API

Start the server with `python mock-api/server.py` (http://127.0.0.1:8787). `GET /` lists every endpoint, including the ones below.

- `/fundraising/...`: this track's endpoints, from `mock-api/ext/fundraising.py`.
- `/test-inbox`: the test inbox for an outreach sequence, from `mock-api/ext/story.py`.
- `/story` and `/contact-preferences`: Alex's story and the contact preferences for each purpose, from `mock-api/ext/story.py`.
- `/clock`: the shared scenario clock, in America/Chicago time. It starts on 2026-11-02 and moves forward so a demo can advance through Alex's later gifts and replies.
- `/outbox`: records each message an agent would send. Nothing is sent.
