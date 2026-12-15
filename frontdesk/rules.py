"""Checks done in plain code, before and after any model call (ADR-D-02)."""

import re

CRISIS_TERMS = ("suicid", "kill myself", "end my life", "end it all", "self-harm", "self harm",
                "hurt myself", "don't want to be alive", "dont want to be alive", "no reason to live",
                "want to die", "not safe at home", "in danger")
ACCESS_TERMS = ("wheelchair", "step-free", "step free", "accessible", "accessibility", "mobility",
                "ramp", "seated task", "disability", "disabled")

PURPOSE = "volunteer_asks"
EXTRA_PURPOSES = ("program_updates", "event_invites")

CRISIS_RESOURCES = [
    "988 Suicide & Crisis Lifeline: call or text 988 (US).",
    "The Trevor Project, for LGBTQ+ young people: 1-866-488-7386, or text START to 678-678.",
    "Trans Lifeline: 877-565-8860.",
    "In immediate danger: 911.",
]


def free_text(signup):
    return " ".join(filter(None, (signup.get("skills_free_text"), signup.get("availability_free_text"),
                                  signup.get("interests_free_text"), signup.get("notes"))))


def norm(text):
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def digits(phone):
    return re.sub(r"\D", "", phone or "")[-10:]


def link_duplicates(signups):
    """Map each signup id to the id of the earliest signup by the same person
    (same phone, or the same email ignoring case)."""
    first_by_key, primary = {}, {}
    for s in sorted(signups, key=lambda s: s["submitted_at"]):
        keys = [k for k in ("p:" + digits(s.get("phone")), "e:" + (s.get("email") or "").strip().lower())
                if len(k) > 4]
        owner = next((first_by_key[k] for k in keys if k in first_by_key), s["signup_id"])
        for k in keys:
            first_by_key.setdefault(k, owner)
        primary[s["signup_id"]] = owner
    return primary


def code_triage(signup):
    """Cases a person must handle, found without a model. Returns (reason, urgent) or None."""
    text = norm(free_text(signup))
    if any(t in text for t in CRISIS_TERMS):
        return ("Words in the signup suggest the person may be in crisis. A person responds right away; "
                "the agent never counsels.", True)
    if "partner my business" in norm(signup.get("how_to_help")):
        return ("Business partnership offer. Belongs with the CRO and revenue, not volunteer placement.", False)
    if any(t in text for t in ACCESS_TERMS):
        return ("Access request. A person must decide what QWELL can promise about a site or task.", False)
    return None


def form_consents(signup):
    return {p for p in (signup.get("ok_to_contact_for") or "").split(";") if p}


def consent(signup, prefs, purpose=PURPOSE):
    """prefs: the /contact-preferences reply for the person's email, or None if
    the mock has no record (then the signup form is the record of consent)."""
    if prefs:
        for ent in prefs.get("entities", []):
            if ent.get("do_not_contact"):
                return False, "On the do-not-contact list."
            for p in ent.get("preferences", []):
                if p["purpose"] == purpose and p["status"] in ("paused", "opted_out"):
                    return False, f"{purpose.replace('_', ' ')} is {p['status'].replace('_', ' ')}."
    if purpose not in form_consents(signup):
        return False, f"Did not tick {purpose.replace('_', ' ')} on the form."
    return True, ""


def consented_extras(signup, prefs):
    return [p for p in EXTRA_PURPOSES if consent(signup, prefs, p)[0]]


def open_opportunities(opps, date):
    return [o for o in opps if o["status"] == "open" and (not o.get("due") or o["due"] >= date)]


def check_fit(opp, minutes_per_week, remote_only, rules):
    if opp is None:
        return False, "the chosen opportunity is not open"
    if rules.get("respect_remote_only", True) and remote_only and not opp["remote_ok"]:
        return False, f"{opp['opp_id']} is in person and the person can only help remotely"
    if minutes_per_week:
        limit = minutes_per_week + rules.get("max_minutes_over_stated_weekly_time", 0)
        if opp["minutes_needed"] > limit:
            return False, f"{opp['opp_id']} needs {opp['minutes_needed']} minutes; the person has about {minutes_per_week} a week"
    return True, ""


def shortlist(signup, opps, fit_rules):
    """Open opportunities whose skills match words in the person's own text,
    using the word list in settings.json (fit_rules.skill_words). Each word
    matches at the start of a word, so "car" does not match "healthcare".
    Remote ones first."""
    words = fit_rules.get("skill_words", {})
    text = norm(" ".join(filter(None, (signup.get("skills_free_text"), signup.get("interests_free_text"),
                                       signup.get("availability_free_text")))))
    picked = []
    for o in opps:
        skills = [k.strip().lower() for k in (o.get("skills") or "").split(";") if k.strip()]
        if any(any(re.search(r"(?<![a-z])" + re.escape(w), text) for w in words.get(k, [k])) for k in skills):
            picked.append(o)
    return sorted(picked, key=lambda o: (not o["remote_ok"], o["minutes_needed"]))


def quote_found(quote, text):
    q = norm(quote).strip(" .\"'")
    return len(q) >= 3 and q in norm(text)
