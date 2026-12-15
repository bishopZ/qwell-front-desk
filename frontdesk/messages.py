"""The fixed lines every draft carries, added by code so a model can never
leave them out (PRD AC-12). Wording follows QWELL's past emails in
data/fundraising/track2/past-emails/."""

SIGN_OFF = {"en": "The QWELL team", "es": "El equipo de QWELL"}

FOOTER = {
    "en": ("You're getting this because you {why}. To get fewer emails or none, reply \"stop\".\n"
           "QWELL Community Foundation, Austin, Texas. team@qwell.example"),
    "es": ("Recibes este mensaje porque {why}. Para recibir menos correos o ninguno, responde \"stop\".\n"
           "QWELL Community Foundation, Austin, Texas. team@qwell.example"),
}

WHY = {
    "volunteer": {"en": "offered to help QWELL", "es": "te ofreciste como voluntario o voluntaria de QWELL"},
    "gift": {"en": "gave to QWELL", "es": "hiciste un donativo a QWELL"},
}

FOOTER_MARK = "QWELL Community Foundation, Austin, Texas."


def with_footer(body, kind="volunteer", language="en"):
    lang = language if language in FOOTER else "en"
    body = (body or "").rstrip()
    if FOOTER_MARK in body:
        return body
    return f"{body}\n\n---\n\n" + FOOTER[lang].format(why=WHY[kind][lang])


def has_required_lines(body):
    """AC-12: says it is from QWELL and how to opt out."""
    return "QWELL" in body and FOOTER_MARK in body and '"stop"' in body
