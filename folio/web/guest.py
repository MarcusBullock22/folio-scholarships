"""Read-only public catalog access. No account or application data."""

from datetime import date
from functools import lru_cache

from flask import Blueprint, render_template, request
from sqlalchemy import func, select

from folio.catalog.discovery import public_snapshot
from folio.catalog.ingest import normalize, samples
from folio.domain.matching import rank
from folio.storage.database import engine, runs

guest = Blueprint("guest", __name__)


@guest.get("/demo")
def demo():
    return render_template("index.html", guest=True, enabled=False)


@lru_cache(maxsize=2)
def examples(day):
    # Keep fictional deadlines relative to today even on long-running servers.
    return tuple(normalize(row, "sample") for row in samples())


@guest.post("/demo/matches")
def matches():
    profile = request.get_json()
    text = profile.get("interests", "")
    level = profile.get("level", "")
    gpa = profile.get("gpa", "")
    if (
        not isinstance(text, str)
        or len(text) > 1000
        or level not in ("", "High school", "Undergraduate", "Graduate")
    ):
        return {"error": "Check your study level and interests."}, 400
    try:
        if not isinstance(gpa, str) or (gpa and not 0 <= float(gpa) <= 4):
            raise ValueError
    except ValueError:
        return {"error": "Use a GPA between 0 and 4."}, 400
    with engine.connect() as db:
        version = db.scalar(select(func.max(runs.c.id)))
    leads = [row for row in public_snapshot(version) if row["source"] != "sample"]
    return {"listings": rank(profile, leads + list(examples(date.today())))}
