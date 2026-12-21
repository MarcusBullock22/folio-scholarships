import os

if os.getenv("FOLIO_TESTING") != "1":
    raise RuntimeError("Use python -m tests.run with an isolated database")
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from unittest.mock import Mock, patch
from uuid import uuid4

from sqlalchemy import select

from folio.catalog.ingest import load, normalize, refresh, samples
from folio.domain.matching import dashboard, rank
from folio.storage.database import catalog, engine, refreshes
from folio.web.app import app

ORIGIN = {"Origin": "http://localhost", "X-Workspace": "1"}
FEED = b"<rss><channel><item><title>Science</title><link>https://www.scholars4dev.com/example/</link></item></channel></rss>"


def account():
    client = app.test_client()
    credentials = {"name": uuid4().hex, "password": "a test-only password!"}
    assert client.post("/register", headers=ORIGIN, json=credentials).status_code == 200
    with client.session_transaction() as session:
        uid = session["uid"]
    return client, {**ORIGIN, "X-Account": str(uid)}, uid


class Platform(unittest.TestCase):
    def test_anonymous(self):
        for path in ("/state", "/matches"):
            self.assertEqual(app.test_client().get(path).status_code, 401)

    def test_isolation_and_conflict(self):
        first, h, uid = account()
        second, other, uid2 = account()
        change = {
            "uid": uid,
            "revision": 0,
            "size": 1,
            "changes": {
                "0": {
                    "title": "A",
                    "status": "Awarded",
                    "amount": "2500",
                    "essay": "Private draft",
                }
            },
            "profile": {},
        }
        result = first.post("/state", json=change, headers=h)
        self.assertEqual(result.json["stats"]["awarded"], 2500)
        self.assertEqual(first.post("/state", json=change, headers=h).status_code, 409)
        self.assertEqual(
            second.post("/state", json=change, headers=other).status_code, 409
        )
        self.assertEqual(second.get("/state", headers=other).json["items"], [])
        self.assertNotEqual(uid, uid2)
        self.assertEqual(
            first.get("/state", headers=h).json["items"][0]["essay"], "Private draft"
        )

    def test_local_matches(self):
        client, h, _ = account()
        with patch(
            "folio.catalog.ingest.download", side_effect=AssertionError("network")
        ):
            for _ in range(4):
                self.assertEqual(client.get("/matches", headers=h).status_code, 200)

    def test_ranking(self):
        rows = [normalize(row, "sample") for row in samples()]
        results = rank({"gpa": "3.1", "level": "Graduate", "interests": "SQL"}, rows)
        self.assertTrue(any("data" in r["overlap"] for r in results))
        self.assertFalse(
            any(r["level"] == "Undergraduate" or (r["gpa"] or 0) > 3.1 for r in results)
        )
        self.assertEqual(rank({}, rows, today=date.max), [])

    def test_metrics(self):
        rows = [
            {"title": "One", "amount": "1000", "status": s}
            for s in ("Awarded", "Submitted", "Declined")
        ]
        rows.append(dict(rows[0], source="sample"))
        result = dashboard(rows)
        self.assertEqual(
            (result["rate"], result["awarded"], result["potential"]), (50, 1000, 1000)
        )


class Ingestion(unittest.TestCase):
    def setUp(self):
        with engine.begin() as db:
            db.execute(refreshes.delete())

    def test_overlap_and_dedup(self):
        fetch = Mock(return_value=FEED)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: refresh(fetch), range(4)))
        self.assertEqual(results.count(1), 1)
        self.assertIsNone(refresh(fetch))
        fetch.assert_called_once()

    def test_failure_retains_snapshot_and_cooldown(self):
        row = {"title": "Existing", "url": "https://example.org/s"}
        self.assertEqual(load("Scholars4Dev", [row, row]), 1)
        fetch = Mock(return_value=b"<rss/>")
        with self.assertRaises(ValueError):
            refresh(fetch)
        self.assertIsNone(refresh(fetch))
        fetch.assert_called_once()
        with engine.connect() as db:
            self.assertEqual(
                db.scalar(
                    select(catalog.c.data).where(catalog.c.source == "Scholars4Dev")
                )["title"],
                "Existing",
            )
