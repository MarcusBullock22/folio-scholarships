import os

if os.getenv("FOLIO_TESTING") != "1":
    raise RuntimeError("Use python -m tests.run with an isolated database")

import unittest
from unittest.mock import patch

from folio.web.app import app


class GuestTests(unittest.TestCase):
    def setUp(self):
        config = patch.dict(app.config, PUBLIC_DEMO=True)
        config.start()
        self.addCleanup(config.stop)
        self.client = app.test_client()
        self.headers = {"X-Workspace": "1", "Origin": "https://localhost"}

    def test_catalog(self):
        page = self.client.get("/")
        self.assertIn(b"Reset demo", page.data)
        self.assertNotIn("Set-Cookie", page.headers)
        result = self.client.post(
            "/demo/matches",
            headers=self.headers,
            json={"level": "Graduate", "gpa": "3.6", "interests": "computing"},
        )
        self.assertTrue(any(r["source"] == "sample" for r in result.json["listings"]))
        self.assertNotIn("Set-Cookie", result.headers)

    def test_block_private_endpoints(self):
        for path in ("/register", "/login", "/draft", "/export", "/resume", "/state"):
            self.assertEqual(
                self.client.post(path, headers=self.headers, json={}).status_code, 404
            )
        for path in ("/state", "/matches"):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_origin_and_health(self):
        self.assertEqual(
            self.client.post(
                "/demo/matches",
                json={},
                headers={"X-Workspace": "1", "Origin": "https://example.org"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/healthz", base_url="http://healthcheck.railway.app"
            ).status_code,
            200,
        )
