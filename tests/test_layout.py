"""Regression coverage for the entry points used outside the Python package."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

if os.getenv("FOLIO_TESTING") != "1":
    raise RuntimeError("Use python -m tests.run")

from folio.catalog.feeds import parse_feed
from folio.storage.database import base
from folio.web.app import app

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def test_demo_module_graph(self):
        client = app.test_client()
        html = client.get("/demo").get_data(as_text=True)
        pending = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
        visited = set()
        while pending:
            path = pending.pop()
            if path in visited:
                continue
            visited.add(path)
            with client.get(path) as response:
                self.assertEqual(response.status_code, 200, path)
                if path.endswith(".js"):
                    from urllib.parse import urljoin

                    pending.extend(
                        urljoin(path, dep)
                        for dep in re.findall(
                            r'from "([^"]+\.js)"', response.get_data(as_text=True)
                        )
                    )
        self.assertIn("/static/editor/documents.js", visited)
        self.assertIn("/static/dashboard/deadlines.js", visited)

    def test_storage_stays_at_repo_root(self):
        self.assertEqual(base, ROOT / "instance")

    def test_sample_command_outside_repo(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, DATABASE_URL=f"sqlite:///{folder}/sample.sqlite")
            result = subprocess.run(
                [sys.executable, str(ROOT / "ingest.py"), "sample"],
                cwd=folder,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Imported 8 unique listings", result.stdout)

    def test_private_launcher_uses_loopback(self):
        from folio import personal

        with (
            patch.dict(os.environ, {}, clear=True),
            patch("werkzeug.serving.make_server") as server,
            patch("threading.Thread.start"),
            patch("threading.Timer.start"),
        ):
            personal.main()
            server.assert_called_once_with("127.0.0.1", 5055, app, threaded=True)
            self.assertEqual(os.environ["FOLIO_SINGLE_USER"], "1")

    def test_publisher_filters(self):
        def feed(title):
            return f"<rss><channel><item><title>{title}</title><link>https://www.scholarshipregion.com/a</link></item></channel></rss>"

        self.assertFalse(list(parse_feed(feed("Event"), "Scholarship Region")))
        row = next(parse_feed(feed("Undergraduate Scholarship"), "Scholarship Region"))
        self.assertEqual(row["level"], "Undergraduate")
        with self.assertRaises(ValueError):
            list(parse_feed(feed("Award"), "UW Graduate Funding"))

    def test_lease_boundary_and_source_independence(self):
        from folio.storage.refreshes import claim_refresh

        source = uuid4().hex

        self.assertTrue(claim_refresh(source, 100))
        self.assertFalse(claim_refresh(source, 100 + 86399))
        self.assertTrue(claim_refresh(uuid4().hex, 100))
        self.assertTrue(claim_refresh(source, 100 + 86400))
