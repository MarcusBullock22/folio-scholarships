"""Validation shared by saved application snapshots."""

import re
from datetime import date
from urllib.parse import urlsplit

from folio.domain.applicant import valid_profile


def valid_item(a):
    if not isinstance(a, dict) or set(a) - {
        "title",
        "amount",
        "status",
        "date",
        "limit",
        "prompt",
        "story",
        "goals",
        "essay",
        "previous",
        "portal",
        "receipt",
        "url",
        "key",
        "source",
    }:
        return False
    if not isinstance(a, dict) or a.get("status") not in (
        "Researching",
        "Drafting",
        "Submitted",
        "Awarded",
        "Declined",
    ):
        return False
    if not all(
        isinstance(v, str) and len(v) <= 60000 and "\x00" not in v
        for k, v in a.items()
        if not (k == "previous" and v is None)
    ):
        return False
    if a.get("date"):
        date.fromisoformat(a["date"])
    if a.get("url") and urlsplit(a["url"]).scheme != "https":
        return False
    return bool(re.fullmatch(r"[0-9]{0,8}", a.get("amount", "")))


def valid_state(profile, items):
    if not valid_profile(profile):
        return False
    try:
        gpa = profile.get("gpa", "")
        return (
            profile.get("level", "") in ("", "High school", "Undergraduate", "Graduate")
            and isinstance(gpa, str)
            and (not gpa or 0 <= float(gpa) <= 4)
            and isinstance(profile.get("interests", ""), str)
            and len(profile.get("interests", "")) <= 1000
            and isinstance(items, list)
            and len(items) <= 300
            and all(valid_item(a) for a in items)
        )
    except (AttributeError, ValueError, TypeError):
        return False
