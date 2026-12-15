*QWELL's brief for this track, from the QWELL team's Planning Doc. The track page, [`README.md`](README.md), has the minimum demo and the data; [`CLAUDE.md`](CLAUDE.md) is the agent's version.*

# Privacy-First by Design

**A closeted person should be able to seek an affirming resource, answer a wellbeing survey and change devices without exposing their identity or linking them to their answers.**

**User:** QWELL’s CTO / Lead Designer, who needs a testable pattern that a part-time volunteer developer can reuse in GREATER.

## The problem today

QWELL must preserve research anonymity while allowing account recovery. Analytics, support logs or an AI tool could accidentally join records the product keeps separate. A busy reviewer needs a quick way to verify what is collected and retained. Measure the review time for one proposed collection change.

## One workflow to demo by 8:00

Use two mock devices. On the first, save a harmless account preference and submit a fictional survey answer separately. On the second, restore account access and the preference with a user-held recovery method of your choice. Inspect what the recovery service, research store, logs and agent actually received. Show how a person with access to the account still cannot look up its survey answers in your prototype.

## Prove what happens when it goes wrong

Test invalid or lost recovery proof. Show the person’s next step and the limits of recovery. Introduce a proposed field such as precise location and show the check stopping it before storage or logging. Give the director a feature-level pass or hold decision. Explain the assumptions behind the result and what needs review before deployment.

**Available:** Four fictional privacy cases, a synthetic survey marker and a withheld aggregate. Teams may design a different recovery experience or a reusable privacy check if they demonstrate both research separation and its effect on account recovery.

**Out of scope:** Real health or donor records, storing identifiers in survey responses, persistent IP addresses, precise location, third-party tracking, and copying answers or secrets into agents, logs or the CRM. A hackathon demo cannot certify a production system.

**January measure:** Can a second volunteer rerun the passing and failing cases and explain exactly what moves to a new device?

[QWELL’s anonymous wellbeing research](../../docs/public-links.md)

---

The two sections below were added with the pack to connect this brief to its data. They are not part of the team's draft.

## Data in this repo for this brief

Start with [`data/privacy/recovery/README.md`](../../data/privacy/recovery/README.md) and [`data/privacy/recovery/GREATER-identity.md`](../../data/privacy/recovery/GREATER-identity.md), which gives the background on GREATER accounts for this brief.

- **Four fictional privacy cases:** [`data/privacy/recovery/privacy_cases.json`](../../data/privacy/recovery/privacy_cases.json).
- **A synthetic survey marker:** [`data/privacy/recovery/survey_marker.json`](../../data/privacy/recovery/survey_marker.json).
- **A withheld aggregate:** [`data/privacy/recovery/withheld_aggregate.json`](../../data/privacy/recovery/withheld_aggregate.json).
- **What the research store holds:** [`data/privacy/recovery/research_store_sample.jsonl`](../../data/privacy/recovery/research_store_sample.jsonl).
- **The check that stops a proposed field such as precise location:** [`data/privacy/recovery/field_policy.json`](../../data/privacy/recovery/field_policy.json), scored with `tools/score_privacy_check.py`. A starter example is in `tools/examples/privacy_check_example.py`.
- **Alex and the survey:** [`data/story/alex_timeline.jsonl`](../../data/story/alex_timeline.jsonl) has Alex's 2026-12-10 email saying they filled out the GREATER wellbeing survey. Nothing in the pack links Alex to a survey response.
- **The privacy promises GREATER already makes:** the "Members stay anonymous" section of [`GUARDRAILS.md`](../../GUARDRAILS.md).

### Not covered yet

Nothing. Each item in the Available line maps to a file above.

## Mock API

Start the server with `python mock-api/server.py` (http://127.0.0.1:8787). `GET /` lists every endpoint, including the ones below. This track's routes come from `mock-api/ext/recovery.py`:

- `/devices`: the two mock devices.
- `/recovery`: the recovery service.
- `/research`: the research store.
- `/inspect`: what each service, log and agent received.
- `/privacy`: the privacy check.

Shared routes:

- `/clock`: the shared scenario clock, in America/Chicago time.
- `/outbox`: records each message an agent would send. Nothing is sent.
