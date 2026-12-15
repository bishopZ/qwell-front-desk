"""The fixed forms Claude answers through. Claude can only reply by filling
one of these, so it has no way to send, approve or change settings."""

INTAKE_DECISION = {
    "name": "intake_decision",
    "description": "Record a proposed outcome and first-reply draft for one volunteer signup. A person reviews it.",
    "input_schema": {
        "type": "object",
        "properties": {
            "outcome": {"type": "string", "enum": ["move_forward", "not_a_fit_right_now", "needs_a_person"]},
            "reason_quote": {"type": "string", "description": "Exact words copied from the signup text that the outcome rests on."},
            "reason": {"type": "string", "description": "One plain sentence for the volunteer manager."},
            "opp_id": {"type": "string", "description": "One of the candidate opportunity ids, or empty."},
            "language": {"type": "string", "description": "Language the person wrote in, as a code such as en or es."},
            "person_minutes_per_week": {"type": ["integer", "null"], "description": "Weekly minutes the person says they have, or null if they don't say."},
            "remote_only": {"type": "boolean", "description": "True if the person can only help remotely."},
            "needs_person_reason": {"type": "string", "description": "Why a person must handle this, or empty."},
            "draft_subject": {"type": "string"},
            "draft_body": {"type": "string"},
        },
        "required": ["outcome", "reason_quote", "reason", "opp_id", "language", "person_minutes_per_week",
                     "remote_only", "needs_person_reason", "draft_subject", "draft_body"],
    },
}

READ_EMAIL = {
    "name": "read_email",
    "description": "Record what a message from a known volunteer changes. A person reviews anything unusual.",
    "input_schema": {
        "type": "object",
        "properties": {
            "minutes_per_week": {"type": ["integer", "null"], "description": "New weekly time if the message states one, else null."},
            "pause_purposes": {"type": "array", "items": {"type": "string",
                               "enum": ["volunteer_asks", "program_updates", "event_invites", "fundraising_appeals"]}},
            "resume_purposes": {"type": "array", "items": {"type": "string",
                                "enum": ["volunteer_asks", "program_updates", "event_invites", "fundraising_appeals"]}},
            "needs_person_reason": {"type": "string", "description": "Crisis, complaint, a request about their own data, or unsure. Else empty."},
            "summary": {"type": "string", "description": "One sentence for the volunteer manager, with no survey or health details."},
        },
        "required": ["minutes_per_week", "pause_purposes", "resume_purposes", "needs_person_reason", "summary"],
    },
}

DRAFT_MESSAGE = {
    "name": "draft_message",
    "description": "Record a short draft message for a person to approve.",
    "input_schema": {
        "type": "object",
        "properties": {"subject": {"type": "string"}, "body": {"type": "string"}},
        "required": ["subject", "body"],
    },
}

DIGEST_PROSE = {
    "name": "digest_prose",
    "description": "Record two or three plain sentences framing the weekly numbers. Use only numbers given.",
    "input_schema": {
        "type": "object",
        "properties": {"prose": {"type": "string"}},
        "required": ["prose"],
    },
}

ALL = {f["name"]: f for f in (INTAKE_DECISION, READ_EMAIL, DRAFT_MESSAGE, DIGEST_PROSE)}
