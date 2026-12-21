"""Explainable local concept matching. No inference service or per-result I/O."""

import re
from datetime import date
from functools import lru_cache
from math import sqrt

from folio.domain.eligibility import assess, unique_listings

CONCEPTS = {
    "computing": "computing code coding software programming developer python computer",
    "data": "analytics data analysis databases sql statistics machine ai",
    "health": "nursing health healthcare medicine medical clinical",
    "community": "community volunteering volunteer service nonprofit civic",
    "education": "teacher education mentoring teaching tutoring",
    "arts": "art artistic design illustration creative media",
    "engineering": "robotics stem engineering electronics mechanics",
    "security": "cybersecurity infosec security encryption",
}
LOOKUP = {
    word: concept for concept, words in CONCEPTS.items() for word in words.split()
}


def concepts(text):
    return {
        LOOKUP.get(w, w)
        for w in re.findall(r"[a-z]{3,}", text.lower())
        if w
        not in {
            "and",
            "the",
            "with",
            "for",
            "are",
            "from",
            "scholarships",
            "scholarship",
            "students",
            "that",
            "this",
            "your",
            "want",
            "have",
            "will",
        }
    }


@lru_cache(maxsize=8192)
def listing_terms(title, tags):
    return concepts(title + " " + tags)


def rank(profile, rows, today=None):
    today = today or date.today()
    interests = concepts(
        " ".join(
            profile.get(k, "")
            for k in ("interests", "major", "degree", "objective", "achievements")
            if isinstance(profile.get(k), str)
        )
    )
    results = []
    for row in unique_listings(rows):
        deadline = date.fromisoformat(row["date"]) if row["date"] else None
        if deadline and deadline < today:
            continue
        decision = assess(row, profile)
        if decision is None:
            continue
        checks, missing = decision
        terms = listing_terms(row["title"], row["tags"])
        overlap = sorted(interests & terms)
        similarity = len(overlap) / sqrt(max(1, len(interests) * len(terms)))
        # Separate priority from eligibility. Unknown dates and amounts earn no bonus.
        urgency = max(0, 1 - (deadline - today).days / 60) if deadline else 0
        value = min(1, (row["amount"] or 0) / 10000)
        points = round(65 * similarity + 20 * urgency + 15 * value)
        results.append(
            {k: v for k, v in row.items() if k != "tags"}
            | {
                "score": points,
                "overlap": overlap,
                "checks": checks,
                "missing": missing,
                "fit": "Needs details" if missing else "Listed criteria met",
            }
        )
    return sorted(results, key=lambda r: (-r["score"], r["date"] or "9999", r["title"]))


def dashboard(items):
    actual = [
        a
        for a in items
        if a.get("source") != "sample" and (a.get("title") or "").strip()
    ]
    totals = {
        s: 0 for s in ["Researching", "Drafting", "Submitted", "Awarded", "Declined"]
    }
    potential = awarded = 0
    for item in actual:
        status = item["status"]
        totals[status] += 1
        amount = int(item.get("amount") or 0)
        if status == "Awarded":
            awarded += amount
        elif status != "Declined":
            potential += amount
    decisions = totals["Awarded"] + totals["Declined"]
    return {
        "counts": totals,
        "potential": potential,
        "awarded": awarded,
        "rate": round(100 * totals["Awarded"] / decisions, 1) if decisions else None,
    }
