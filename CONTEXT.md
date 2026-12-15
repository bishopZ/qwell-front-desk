# About QWELL and GREATER

This page is written to be pasted into Claude as context at the start of your build. It covers what the organization does, how the app works and the words people use for things.

## QWELL Community Foundation

QWELL is an LGBTQIA+ community organization based in Austin, Texas. Its tagline is "LGBTQIA+ solutions at the scale of our problems." It works to improve wellbeing through data-driven programs that increase access to intergenerational support, affirming healthcare, affordable housing and anti-racist community.

QWELL has run a community wellbeing study since 2018. Its surveys keep finding that many LGBTQIA+ people feel isolated and don't feel like valued members of the community. Isolation is linked to poorer health, so QWELL treats connection as a health issue.

The organization is led by a small group of volunteers. The target shape for this event is a community center run by five people with AI doing much of the routine work:

- CEO (Executive Director): strategy, the board, city and coalition partners, public statements.
- CTO: the GREATER app, data, privacy and security, volunteer developers.
- CMO: brand, social media, the newsletter, event promotion.
- CRO: sponsors, partner businesses, donors, the grants pipeline.
- CFO: budget, bookkeeping, gift receipts, grant reporting.

## The GREATER app

GREATER is QWELL's free app, a virtual LGBTQIA+ community center in your pocket. It is anonymous: members sign in with an email that is used only for signing in. A beta is planned for January, with a pilot across greater Austin after that.

What members do in the app:

- **Places.** Find businesses, healthcare providers and nonprofits that are good to the community. The app sorts places near you without saving your location, and directions open in your phone's own maps app.
- **Vouching.** After visiting a place, a member answers a few questions about it. The questions cover Impact (partnerships and giving back), Inclusivity (facilities and how welcome they felt) and Integrity (politics and service), plus whether they'd recommend it. A place's VouchCard shows the averages once at least 5 members have vouched.
- **Points.** Members earn points for signing up (+100), vouching for a place (+350), adding a missing place (+350) and answering short question sets called quests (+100 a step, with a bonus at the end).
- **Rewards.** Partner businesses offer rewards, such as a free coffee for 500 points or a day pass for 1,500. To redeem, a member confirms on their phone and gets a short code like `QW-7F3K` that lasts 15 minutes. Today staff check the code, tap "Mark redeemed" on the member's phone and hand over the reward.
- **Research.** Some quests are part of QWELL's anonymous wellbeing research. Answers are studied in aggregate and can't be linked to a real-world identity.
- **Meetups** (planned). Members will be able to host small anonymous meetups at public places such as cafés.

The money and goodwill loop: members earn points by taking part, partner businesses get new customers who already trust them, sponsors fund the program and get recognition, and QWELL learns what helps people feel less alone.

## Partners and sponsors

- **Partner businesses** join for free. They're listed in the app and offer one or more rewards. They see totals, such as how many rewards were redeemed at their place this month, and never see who redeemed.
- **Sponsors** fund QWELL. Depending on the tier, they get things like a sponsor video on GREATER listing backgrounds, a logo on QWELL's website, newsletter features and a table at events. Sponsors also see totals only.
- **Nonprofits and researchers** are part of the same picture: nonprofits get listed and can share volunteers, and researchers get anonymous, aggregate findings.

## Words

- **Vouch:** a member's rating of a place. One per member per place.
- **VouchCard:** a place's summary of vouches, shown once it has at least 5.
- **Privacy floor:** the rule that hides small numbers (1 to 4) so nobody can be singled out.
- **Quest:** a short set of questions that earns points. "Getting to know you" is the first one.
- **Redemption code:** the `QW-` code a member shows at the counter. It works once and expires after 15 minutes.
- **Partner:** a business that offers rewards. **Sponsor:** an organization that funds QWELL.

## What's in this repo for you

- [`GUARDRAILS.md`](GUARDRAILS.md): the rules every team follows.
- [`tracks/`](tracks/): one folder per challenge track, with the track page, QWELL's brief and a `CLAUDE.md` for your agent.
- [`data/`](data/): synthetic data for every track, described in [`data/README.md`](data/README.md).
- [`mock-api/`](mock-api/): a local API that serves the data with the same field names as the real app.
- [`brand/BRAND.md`](brand/BRAND.md): colors, type, voice and logos.
