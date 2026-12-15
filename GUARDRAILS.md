# QWELL guardrails

Every team follows these rules, whatever track you pick. Several of them are the hard part of the problem, so judges will ask how your prototype handles them.

## Data

- Use only the synthetic data in this repo, or data you make up yourself. Nothing here belongs to a real member, donor, sponsor or business, and QWELL won't share real data on the night.
- Don't connect to, scan or load-test any live QWELL system. That includes the GREATER app, its API, the QWELL website, QWELL's Discord and any QWELL account. The mock API in [`mock-api/`](mock-api/) stands in for all of them.
- Public business information is fine to use: a business's own website, its listing and its posted hours. Personal information about owners, staff or customers is off limits, and so is scraping personal social media profiles.
- When your prototype sends data to Claude, send the least it needs. Free-text survey answers go through a redaction step before any model sees them (track 4 has an answer key that shows why).
- `data/privacy/redemptions.csv` carries a random `member_ref` so track 4 can study what a raw log reveals. Treat it as identifying: count or group by it on your own machine, and never send it to Claude or show it on a page.
- Keep API keys and other secrets out of your repo.

## Members stay anonymous

GREATER is built so that QWELL can see how the app is used without knowing who its members are. Your work should keep the same promises the app makes:

- Members sign in with an email address that is used only for signing in. It is never shown to other members, partners or sponsors.
- Partners and sponsors see totals only. In their monthly reports, counts from 1 to 4 (rewards redeemed, check-ins, rewards a sponsor paid for) are withheld.
- Vouch counts are public, as they are in the app. A place's ratings appear only once it has 5 vouches, and a month's average only when that month has 5.
- Stats refresh once a day, so nobody can watch a number change when one person acts. "Real time" in this event means "as of this morning's snapshot".
- Don't try to work out a withheld number from other numbers, for example by subtracting one total from another. If your page shows several numbers side by side, check that it doesn't let a reader do that subtraction.
- Birth month and year are collected to confirm members are adults. They are never displayed.
- Location is used on the phone to sort nearby places and is never saved.
- The app has no advertising, analytics or crash-reporting tools, and it sends no push notifications. Don't add any to a prototype that touches member data.

## Agents that talk to people

- A person approves every message before it goes out. On the night, prototypes draft messages and never send real email, texts or DMs.
- Honor opt-outs and the do-not-contact list ([`data/fundraising/do_not_contact.csv`](data/fundraising/do_not_contact.csv)) everywhere.
- Every message says it comes from QWELL and tells the reader how to opt out.
- Never promise a partner or sponsor anything about members' identities or personal data. The honest answer is that they get totals.
- Hand the conversation to a person when someone may be in danger, a donor wants to discuss a large gift, a reporter writes in, someone asks about their own data (for example "delete my account"), someone complains about how a partner treated them, a message looks like a scam, or the agent isn't sure.

### If someone may be in crisis

A person on the team responds right away. An agent never tries to counsel anyone. These are the resources to share:

- 988 Suicide & Crisis Lifeline: call or text 988 (US).
- The Trevor Project, for LGBTQ+ young people: 1-866-488-7386, or text START to 678-678.
- Trans Lifeline: 877-565-8860.
- In immediate danger: 911.

## Using Claude

- QWELL runs on a nonprofit budget, and the idea that wins has to be affordable to run every week. Keep token use modest and say roughly what one run costs in your demo.
- Make it clear which steps Claude decides and which steps a person decides.
- Check numbers that Claude writes against the data before they reach a reader. A dashboard or a donor email with an invented number is worse than no summary at all.

## Words and brand

- The foundation is **QWELL** (all capitals) and the app is **GREATER**. Both are in [`brand/BRAND.md`](brand/BRAND.md), with colors, type and voice.
- Use "LGBTQIA+" when writing about the community.

## After the night

Everything built at the Impact Lab is open source and donated to QWELL. The event rules give the license.
