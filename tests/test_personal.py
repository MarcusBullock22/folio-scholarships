import os
import unittest
from unittest.mock import patch
from uuid import uuid4

if os.getenv("FOLIO_TESTING") != "1":
    raise RuntimeError("Use test_suite.py")
from folio.web.app import app


class Personal(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.headers = {"Origin": "http://localhost", "X-Workspace": "1"}
        self.creds = {"name": uuid4().hex, "password": "temporary test password"}
        assert (
            self.client.post(
                "/register", headers=self.headers, json=self.creds
            ).status_code
            == 200
        )
        with self.client.session_transaction() as session:
            self.headers["X-Account"] = str(session["uid"])

    def test_profile(self):
        profile = {
            "major": "Analytics",
            "background": "My work",
            "achievements": "Award",
        }
        data = {
            "profile": profile,
            "uid": int(self.headers["X-Account"]),
            "revision": 0,
            "size": 1,
            "changes": {"0": {"title": "Test", "status": "Drafting", "amount": ""}},
        }
        r = self.client.post("/state", json=data, headers=self.headers)
        assert r.status_code == 200, (r.status_code, r.data)
        assert (
            self.client.get("/state", headers=self.headers).json["profile"] == profile
        )
        assert b"profileFile" not in self.client.get("/demo").data
        with patch.dict(os.environ, FOLIO_SINGLE_USER="1"):
            assert (
                self.client.post(
                    "/register", json=self.creds, headers=self.headers
                ).status_code
                == 403
            )

    def test_sources(self):
        from folio.catalog.feeds import parse_feed
        from folio.domain.links import identity

        url = "https://sites.uw.edu/gfis/award"
        rss = f"<rss><channel><item><title>Study</title><link>{url}</link><description>Deadline: Friday, January 1, 2027</description></item></channel></rss>"
        row = next(parse_feed(rss, "UW Graduate Funding"))
        assert row["date"] == "2027-01-01"
        assert identity(url) == identity(url + "/?utm_source=test#page")
        with self.assertRaises(ValueError):
            list(parse_feed(rss, "Scholarship Region"))

    def test_criteria(self):
        from folio.catalog.ingest import normalize
        from folio.domain.matching import rank

        source = {
            "title": "SQL fellowship",
            "url": "https://example.org/test",
            "date": "2099-01-01",
            "region": "NC|VA",
            "citizenship": "US",
            "gpa": "3.2",
        }
        award = normalize(source, "Partner")
        duplicate = normalize(
            dict(source, url=source["url"] + "?utm_source=example"), "Other"
        )
        assert not rank({"region": "TX"}, [award])
        assert not rank({"citizenship": "CA"}, [award])
        assert rank({}, [award])[0]["missing"]
        matches = rank(
            {"region": "VA", "citizenship": "US", "gpa": "3.9", "major": "data"},
            [duplicate, award],
        )
        assert len(matches) == 1 and not matches[0]["missing"] and matches[0]["overlap"]
