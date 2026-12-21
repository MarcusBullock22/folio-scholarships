"""Account-scoped workspace reads and optimistic concurrency control."""

import os
import re

from flask import Blueprint, request, session
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from folio.catalog.discovery import recommendations
from folio.domain.matching import dashboard
from folio.domain.validation import valid_state
from folio.storage.applications import InvalidSnapshot, commit
from folio.storage.database import applications, engine, runs, users

api = Blueprint("api", __name__)
dummy = generate_password_hash("no such account")


@api.post("/login")
@api.post("/register")
def login():
    data = request.get_json()
    name = str(data.get("name", "")).lower().strip()
    password = data.get("password", "")
    if (
        not re.fullmatch(r"[a-z0-9_.-]{3,48}", name)
        or not isinstance(password, str)
        or not 12 <= len(password) <= 256
    ):
        return {
            "error": "Use 3–48 letters, numbers, dots, dashes or underscores and a password of 12–256 characters."
        }, 400
    if request.path == "/register":
        digest = generate_password_hash(password)
        try:
            with engine.begin() as db:
                if os.getenv("FOLIO_SINGLE_USER") == "1":
                    # Serialize first registration on the personal SQLite database.
                    if db.dialect.name == "sqlite":
                        db.exec_driver_sql("BEGIN IMMEDIATE")
                    if db.scalar(select(users.c.id).limit(1)):
                        return {
                            "error": "Registration closed. Sign in to the existing account."
                        }, 403
                uid = db.execute(
                    users.insert().values(name=name, password_hash=digest)
                ).inserted_primary_key[0]
        except IntegrityError:
            return {"error": "Choose a different username."}, 409
    else:
        with engine.connect() as db:
            user = db.execute(select(users).where(users.c.name == name)).first()
        if (
            not check_password_hash(user.password_hash if user else dummy, password)
            or not user
        ):
            return {"error": "Incorrect username or password."}, 401
        uid = user.id
    session.clear()
    session.update(uid=uid, name=name)
    return {"ok": True}


@api.post("/logout")
def logout():
    session.clear()
    return {"ok": True}


@api.get("/state")
def state():
    uid = session["uid"]
    with engine.connect() as db:
        row = db.execute(
            select(users.c.profile, users.c.revision)
            .where(users.c.id == uid)
            .with_for_update(read=True)
        ).one()
        items = list(
            db.scalars(
                select(applications.c.details)
                .where(applications.c.owner == uid)
                .order_by(applications.c.position)
            )
        )
    return {
        "uid": uid,
        "revision": row.revision,
        "profile": row.profile,
        "items": items,
        "stats": dashboard(items),
    }


@api.post("/state")
def save_state():
    data = request.get_json()
    uid = session["uid"]
    profile = data.get("profile")
    changes = data.get("changes")
    size = data.get("size")
    if uid != data.get("uid") or type(data.get("revision")) != int:
        return {"error": "Account changed. Reload before continuing."}, 409
    if (
        not isinstance(changes, dict)
        or type(size) != int
        or not 1 <= size <= 300
        or not set(changes).issubset({str(i) for i in range(size)})
        or not valid_state(profile, list(changes.values()))
    ):
        return {
            "error": "Check GPA (0–4), whole dollar amounts, dates and text length."
        }, 400
    revision = data["revision"]
    try:
        result = commit(uid, revision, profile, size, changes)
    except InvalidSnapshot:
        return {"error": "Incomplete saved workspace. Reload before continuing."}, 400
    if result is None:
        return {
            "error": "Another tab saved changes. Export your text before reloading."
        }, 409
    return result


@api.get("/matches")
def matches():
    with engine.connect() as db:
        feeds = dict(
            db.execute(
                select(runs.c.source, func.max(runs.c.timestamp))
                .where(runs.c.source != "sample")
                .group_by(runs.c.source)
            ).all()
        )
    return {"listings": recommendations(session["uid"]), "feeds": feeds}
