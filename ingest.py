"""Import a complete source snapshot atomically. Run outside web requests."""

import argparse
import csv
import hashlib
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database import catalog, engine, refreshes, runs, schema
from feeds import download, parse_feed, refresh_all


def normalize(row, source):
    title = row["title"].strip()
    link = row.get("url", "").strip()
    if (
        not title
        or len(title) > 250
        or (
            source != "sample"
            and (urlsplit(link).scheme != "https" or not urlsplit(link).hostname)
        )
    ):
        raise ValueError("A title and HTTPS listing URL are required")
    deadline = row.get("date", "").strip()
    if deadline:
        deadline = date.fromisoformat(deadline).isoformat()
    amount = int(row["amount"]) if row.get("amount") else None
    gpa = float(row["gpa"]) if row.get("gpa") else None
    level = row.get("level", "").strip()
    if (
        (amount is not None and not 0 < amount <= 10000000)
        or (gpa is not None and not 0 <= gpa <= 4)
        or level not in ("", "High school", "Undergraduate", "Graduate")
    ):
        raise ValueError("Invalid award, GPA or study level")
    key = hashlib.sha256((source + "|" + (link or title)).encode()).hexdigest()
    return {
        "key": key,
        "source": source,
        "title": title,
        "url": link,
        "date": deadline,
        "amount": amount,
        "gpa": gpa,
        "level": level,
        "tags": row.get("tags", "").strip(),
        "prompt": row.get("prompt", "").strip(),
        **{
            k: (row.get(k) or "").strip()
            for k in ("school", "major", "degree", "region", "citizenship")
        },
    }


def load(source, rows):
    snapshot = {}
    for row in rows:
        data = normalize(row, source)
        if data["key"] in snapshot and snapshot[data["key"]] != data:
            raise ValueError("Conflicting entries for the same URL")
        snapshot[data["key"]] = data
    if not snapshot:
        raise ValueError("Empty snapshot. Existing catalog preserved.")
    with engine.begin() as db:
        db.execute(catalog.delete().where(catalog.c.source == source))
        db.execute(
            catalog.insert(),
            [{"source": source, "key": k, "data": v} for k, v in snapshot.items()],
        )
        db.execute(
            runs.insert().values(
                source=source,
                loaded=len(snapshot),
                timestamp=datetime.now(UTC).isoformat(),
            )
        )
    return len(snapshot)


def samples():
    with Path(__file__).with_name("examples.csv").open(encoding="utf8") as file:
        for row in csv.DictReader(file):
            row["date"] = (
                date.today() + timedelta(days=int(row.pop("days")))
            ).isoformat()
            yield row


def initialize():
    schema.create_all(engine)
    with engine.connect() as db:
        seeded = db.scalar(
            select(catalog.c.key).where(catalog.c.source == "sample").limit(1)
        )
    if not seeded:
        load("sample", samples())


def refresh(fetch=None, source="Scholars4Dev"):
    """Claim a durable cooldown before I/O, including failed attempts."""
    now = int(time.time())
    try:
        with engine.begin() as db:
            claim = db.execute(
                refreshes.update()
                .where(refreshes.c.source == source, refreshes.c.next_allowed <= now)
                .values(next_allowed=now + 86400)
            )
            if not claim.rowcount:
                db.execute(
                    refreshes.insert().values(source=source, next_allowed=now + 86400)
                )
    except IntegrityError:
        return None
    if fetch is None:
        fetch = fetch_feed if source == "Scholars4Dev" else lambda: download(source)
    return load(source, parse_feed(fetch(), source))


def fetch_feed():
    return download("Scholars4Dev")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["rss", "csv", "sample", "all"])
    parser.add_argument("--file")
    args = parser.parse_args()
    schema.create_all(engine)
    if args.source == "all":
        print(refresh_all())
        raise SystemExit(0)
    if args.source == "rss":
        count = refresh()
        if count is None:
            print("Refresh skipped. A request was attempted in the last 24 hours.")
            raise SystemExit(0)
    elif args.source == "csv":
        if not args.file:
            parser.error("Supply --file")
        with open(args.file, encoding="utf-8-sig") as file:
            count = load("Partner", csv.DictReader(file))
    else:
        count = load("sample", samples())
    print(f"Imported {count} unique listings")
