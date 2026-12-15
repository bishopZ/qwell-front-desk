*The overall challenge, from the QWELL team's Planning Doc. Each track's own brief is in its folder under [`tracks/`](../tracks/).*

# QWELL Community Foundation / Austin Claude Code Impact Lab

**How can three to five human volunteers run a nonprofit where every offer to help receives thoughtful follow-through, every donor can see what their support makes possible, and the Executive Director knows where a person’s judgment is needed?**

| Track | What participants now design |
| --- | --- |
| [Modern Organization Operations](../tracks/1-organization-operations/BRIEF.md) | A volunteer’s journey from signup to a first contribution and a reason to return. Teams design the openings, intake fields, matching, reminders and progress reporting. Clayton sees who is active, who was never activated and who needs help. |
| [Revenue and Community Manager Agents](../tracks/2-revenue-and-community/BRIEF.md) | Two paths into a lasting relationship. Teams can nurture an existing donor beyond the automatic receipt, or discover and qualify Austin-area businesses using evidence of community support. Both paths include personalized outreach, contact preferences and a human handoff when warranted. |
| [Impact Dashboards](../tracks/3-impact-dashboards/BRIEF.md) | A private leadership view and a selectively shared external view that update from the same evidence. Teams choose a decision that matters to a civic leader, business partner or donor and demonstrate what changes when new data arrives. |
| [Privacy-First by Design](../tracks/4-privacy-first/BRIEF.md) | A GREATER App user regains account access on a new device. The team demonstrates what can be recovered and checks whether the account, research records, logs or agents could link that person to their wellbeing answers. |

The starter kit now follows one fictional community member across several weeks. Alex offers editing help and gives $25 monthly. Their availability drops from 40 minutes to 15. Later, they express interest in giving more, then ask to pause fundraising appeals while continuing program updates. That gives judges a concrete test: Does the system remember what Alex said, change its behavior, and spare Clayton from managing every interaction?

For January adoption, teams retain the freedom to choose the human roles, forms, agents and CRM. Each team must explain how another volunteer can run its prototype, what it costs after free AI credits expire, and which decisions still belong to a person.

---

## Who needs to hear from QWELL next?

“Someone signs up on QWELL’s website to volunteer,” writes Executive Director Clayton Gibson. Without anyone dedicated to placing them, “that generous person is never activated.” A donor can likewise give every month, receive receipts, and never learn what their support made possible.

### The challenge

Design an organization that remembers why people came, acts on what they offered, and follows through over time. Three to five human volunteers run the nonprofit. They serve a wider community of contributors, donors and partners. The director should see who is doing what, what has changed and which decisions genuinely need a person.

### Design the whole operating model

Choose the three to five roles. For each, show what the person decides, what agents may do between shifts, and who handles exceptions. Cover volunteer management, marketing in QWELL’s voice, gift records for finance, and IT upkeep. Name the smallest set of tools these people can maintain. Aim for a $0 recurring software pilot and show what still runs when AI credits run out.

### Build through one of four tracks

Choose your entry point. Demonstrate one complete relationship or research workflow across several simulated weeks. Show the triggering event, the agent’s decision and action, a response that changes the plan, and the next person or system that uses the result. Teams design the forms, openings, messages and CRM. For example, the gift log feeds finance, approved outcomes feed donor updates, and outstanding decisions feed Clayton’s weekly digest. A file exchange can demonstrate any of those handoffs.

### What Clayton should see at 8:00

Run a routine case without the director clicking “approve” at every step. Then replay a duplicate, a changed preference or an exception. Show how the system remembers its decision. Give the director a short update with progress, the next action and anything that needs judgment. Keep anonymous research separate from identifiable community relationships.

### January handoff

Leave runnable code or editable automation, fictional test cases, setup and pause instructions, a portable export, an owner and a backup. State volunteer minutes and software, hosting and AI costs at an example monthly volume. Baseline staff time is unverified. Measure it in a pilot.

---

The section below was added with the pack to point to Alex's data. It is not part of the team's text.

## Data in this repo for Alex

Alex Reyes (they/them) is fictional. Their IDs are `P-ALEX` (person), `SU-ALEX` (web signup), `V-ALEX` (volunteer) and `D-ALEX` (donor).

- [`data/story/README.md`](../data/story/README.md) describes Alex's files and the scenario clock.
- [`data/story/alex_profile.json`](../data/story/alex_profile.json) holds Alex's profile and IDs.
- [`data/story/alex_timeline.jsonl`](../data/story/alex_timeline.jsonl) holds Alex's dated events, from the 2026-11-02 signup to items dated after the event.
- [`data/story/clock.json`](../data/story/clock.json) is the scenario clock's setup.
- [`data/shared/contact_preferences.csv`](../data/shared/contact_preferences.csv) records contact preferences for each purpose, including Alex's 2026-12-08 request to pause fundraising appeals and keep program updates.

The mock API (`python mock-api/server.py`) serves Alex's story under `/story` and the preferences under `/contact-preferences`. The shared clock is at `/clock`, and `/outbox` records the messages an agent would send without sending them. Each track brief lists the rest of its data.
