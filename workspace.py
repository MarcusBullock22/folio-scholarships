"""Folio application entry point and document endpoints."""

import os
import secrets
from io import BytesIO

from docx import Document
from flask import Flask, abort, render_template, request, send_file, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from accounts import api
from applicant import LIMITS
from database import engine, users
from generate_essay import generate_essay, load_resume_from_docx
from guest import guest
from ingest import initialize

app = Flask(__name__)
railway = bool(os.getenv("RAILWAY_ENVIRONMENT_ID"))
public = railway or os.getenv("FOLIO_PUBLIC") == "1"
domain = os.getenv("FOLIO_HOST") or os.getenv("RAILWAY_PUBLIC_DOMAIN", "localhost")
if public and engine.dialect.name != "postgresql":
    raise RuntimeError("Public demo requires a PostgreSQL DATABASE_URL")
app.config["PUBLIC_DEMO"] = public
app.secret_key = os.getenv("FOLIO_SECRET") or secrets.token_hex(32)
app.config.update(
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    SESSION_COOKIE_SAMESITE="Strict",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=public or os.getenv("COOKIE_SECURE") == "1",
    TRUSTED_HOSTS=["127.0.0.1", "localhost", domain, "healthcheck.railway.app"],
)
initialize()
app.register_blueprint(api)
app.register_blueprint(guest)
limiter = Limiter(key_func=get_remote_address, app=app, storage_uri="memory://")
app.view_functions["api.login"] = limiter.limit("15 per minute")(
    app.view_functions["api.login"]
)


@app.get("/healthz")
def health():
    try:
        with engine.connect() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return {"ready": False}, 503
    return {"ready": True}


@app.before_request
def require_same_origin_and_account():
    public_mode = app.config["PUBLIC_DEMO"]
    if request.endpoint == "health":
        return None
    if public_mode and request.endpoint not in {
        "home",
        "guest.demo",
        "guest.matches",
        "static",
    }:
        abort(404)
    if public_mode and request.host.split(":")[0] != domain:
        abort(400)
    origin = f"https://{domain}" if public_mode else request.host_url.rstrip("/")
    if request.method == "POST" and (
        request.headers.get("X-Workspace") != "1"
        or request.headers.get("Origin") != origin
    ):
        abort(403)

    if request.is_json and not isinstance(request.get_json(), dict):
        abort(400)
    if request.endpoint in {"guest.demo", "guest.matches"}:
        return None
    if request.endpoint not in ("home", "static", "api.login") and "uid" not in session:
        return {"error": "Please sign in again."}, 401
    if request.endpoint in (
        "draft",
        "resume",
        "export",
        "api.logout",
        "api.matches",
        "api.state",
    ) and request.headers.get("X-Account") != str(session["uid"]):
        return {"error": "Session changed. Reload this page."}, 409


@app.after_request
def protect(response):
    response.headers["Cache-Control"] = (
        "public, max-age=300" if request.endpoint == "static" else "no-store"
    )
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


@app.get("/")
def home():
    if app.config["PUBLIC_DEMO"]:
        return render_template("index.html", guest=True, enabled=False)
    if "uid" not in session:
        with engine.connect() as db:
            closed = os.getenv("FOLIO_SINGLE_USER") == "1" and bool(
                db.scalar(users.select().limit(1))
            )
        return render_template("login.html", closed=closed)
    return render_template(
        "index.html", limits=LIMITS, enabled=bool(os.getenv("OPENAI_API_KEY"))
    )


@app.post("/resume")
def resume():
    try:
        text = load_resume_from_docx(request.files["resume"].stream)
    except Exception:  # noqa: BLE001 - avoid exposing private document or provider details
        return {"error": "Choose a readable, unencrypted DOCX under 5 MB."}, 400
    if not text:
        return {"error": "No readable paragraphs or table cells found."}, 400
    return {"text": text}


@app.post("/export")
def export():
    data = request.get_json()
    doc = Document()
    for line in data["essay"].splitlines():
        doc.add_paragraph(line)
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="essay.docx")


@app.post("/draft")
@limiter.limit("4 per minute", key_func=lambda: str(session.get("uid")))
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


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5055)
