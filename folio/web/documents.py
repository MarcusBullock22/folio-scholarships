"""Account-only document import, export and optional drafting."""

import os
from io import BytesIO

from docx import Document
from flask import Blueprint, abort, request, send_file

from folio.writing.documents import generate_essay, load_resume_from_docx

documents = Blueprint("documents", __name__)


@documents.post("/resume")
def resume():
    try:
        text = load_resume_from_docx(request.files["resume"].stream)
    except Exception:  # noqa: BLE001 - avoid exposing private document or provider details
        return {"error": "Choose a readable, unencrypted DOCX under 5 MB."}, 400
    if not text:
        return {"error": "No readable paragraphs or table cells found."}, 400
    return {"text": text}


@documents.post("/export")
def export():
    data = request.get_json()
    doc = Document()
    for line in data["essay"].splitlines():
        doc.add_paragraph(line)
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="essay.docx")


@documents.post("/draft")
def draft():
    data = request.get_json()
    if data.get("consent") is not True or not os.getenv("OPENAI_API_KEY"):
        abort(403)
    fields = [data.get(k, "") for k in ["title", "prompt", "resume", "goals", "story"]]
    limit = data.get("limit")
    if (
        not all(isinstance(x, str) and len(x) <= 30000 for x in fields)
        or not all(x.strip() for x in fields[:2])
        or not any(x.strip() for x in fields[2:])
        or type(limit) != int
        or not 1 <= limit <= 3000
    ):
        return {
            "error": "Enter a title, prompt, background and word limit (1–3,000). Keep each field under 30,000 characters."
        }, 400
    try:
        return {"text": generate_essay(*fields, limit)}
    except Exception:  # noqa: BLE001 - avoid exposing private document or provider details
        return {
            "error": "Draft unavailable. Check your API key, model and connectivity. Your essay is unchanged."
        }, 502
