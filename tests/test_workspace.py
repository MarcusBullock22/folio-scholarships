import os

if os.getenv("FOLIO_TESTING") != "1":
    raise RuntimeError("Use python -m tests.run with an isolated database")
import unittest
from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

from docx import Document

from folio.web.app import app

HEADERS = {"Origin": "http://localhost", "X-Workspace": "1"}


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.client.post(
            "/register",
            headers=HEADERS,
            json={"name": uuid4().hex, "password": "a temporary test password"},
        )
        with self.client.session_transaction() as session:
            HEADERS["X-Account"] = str(session["uid"])

    def test_document_roundtrip(self):
        response = self.client.post(
            "/export", headers=HEADERS, json={"essay": "Résumé\nMy project"}
        )
        file = BytesIO(response.data)
        self.assertEqual(Document(file).paragraphs[1].text, "My project")
        file.seek(0)
        result = self.client.post(
            "/resume", headers=HEADERS, data={"resume": (file, "sample.docx")}
        )
        self.assertEqual(result.json["text"], "Résumé\nMy project")

    def test_bad_document(self):
        self.assertEqual(
            self.client.post(
                "/resume",
                headers=HEADERS,
                data={"resume": (BytesIO(b"bad"), "fake.docx")},
            ).status_code,
            400,
        )

    def test_cross_origin(self):
        self.assertEqual(
            self.client.post(
                "/draft", headers={**HEADERS, "Origin": "https://example.org"}, json={}
            ).status_code,
            403,
        )

    @patch.dict(os.environ, {"OPENAI_API_KEY": "mock"})
    @patch("folio.web.documents.generate_essay", return_value="Sample")
    def test_draft(self, generate):
        payload = {
            "title": "Grant",
            "prompt": "Why?",
            "story": "Tutoring",
            "limit": 300,
            "essay": "Private",
        }
        self.assertEqual(
            self.client.post("/draft", headers=HEADERS, json=payload).status_code, 403
        )
        generate.assert_not_called()
        payload["consent"] = True
        result = self.client.post("/draft", headers=HEADERS, json=payload)
        self.assertEqual(result.json["text"], "Sample")
        generate.assert_called_once_with("Grant", "Why?", "", "", "Tutoring", 300)

    @patch.dict(os.environ, {"OPENAI_API_KEY": ""})
    def test_offline(self):
        self.assertNotIn(b'id="generate"', self.client.get("/").data)
