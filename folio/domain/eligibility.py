"""Separate hard exclusions from unknown criteria and topical similarity."""

from folio.domain.links import identity

LABELS = {
    "level": "Study level",
    "region": "State",
    "citizenship": "Citizenship",
    "degree": "Degree",
    "school": "School",
    "major": "Field of study",
}


def assess(row, profile):
    passed, missing = [], []
    for field, label in LABELS.items():
        requirement = row.get(field, "")
        if not requirement:
            continue
        supplied = profile.get(field, "").strip().casefold()
        options = {v.strip().casefold() for v in requirement.split("|")}
        if not supplied:
            missing.append(f"{label} required: {requirement}")
        elif supplied in options:
            passed.append(f"{label}: {requirement}")
        elif field in ("level", "region", "citizenship"):
            return None
        else:
            # Spelling, degree variants and school aliases require human review.
            missing.append(f"Compare {label.lower()}: {requirement}")
    if row["gpa"] is not None:
        label = f"{row['gpa']}+ GPA"
        if not profile.get("gpa"):
            missing.append(label)
        elif float(profile["gpa"]) < row["gpa"]:
            return None
        else:
            passed.append(label)
    if not row["date"]:
        missing.append("Deadline unavailable")
    if row["source"] not in ("sample", "Partner") or not passed:
        missing.append("Full sponsor rules unavailable")
    return passed, missing


def unique_listings(rows):
    # Prefer structured partner records when a publisher URL appears twice.
    by_url = {}
    for row in sorted(rows, key=lambda r: (r["source"] != "Partner", r["key"])):
        key = identity(row["url"]) if row.get("url") else row["key"]
        by_url.setdefault(key, row)
    return by_url.values()
