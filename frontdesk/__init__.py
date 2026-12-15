"""QWELL volunteer front desk: a small agent that drafts first replies to
volunteer signups for a person to approve. Runs on the Impact Lab pack's
synthetic data and mock API. Nothing is ever sent."""

import sys

MIN_PYTHON = (3, 10)


def python_problem(version_info=None):
    """Return a message if this Python is too old, else None."""
    v = version_info or sys.version_info
    if tuple(v[:2]) < MIN_PYTHON:
        return (f"The front desk needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer "
                f"(the Anthropic SDK's floor). This is Python {v[0]}.{v[1]}. "
                "Install a newer Python from python.org, then run the command again.")
    return None
