"""Write a batch of application edits and its revision in a single transaction."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as lite_insert

from database import applications, engine, users
from matching import dashboard


class InvalidSnapshot(ValueError):
    pass


def save_changes(db, uid, size, changes):
    owner = applications.c.owner == uid
    existing = set(db.scalars(select(applications.c.position).where(owner)))
    if not set(range(size)).issubset(existing | {int(k) for k in changes}):
        raise InvalidSnapshot("Incomplete workspace")
    if len(existing) > size:
        db.execute(applications.delete().where(owner, applications.c.position >= size))
    if changes:
        insert = pg_insert if db.dialect.name == "postgresql" else lite_insert
        rows = [
            {"owner": uid, "position": int(k), "details": v} for k, v in changes.items()
        ]
        stmt = insert(applications).values(rows)
        db.execute(
            stmt.on_conflict_do_update(
                index_elements=["owner", "position"],
                set_={"details": stmt.excluded.details},
            )
        )


def commit(uid, revision, profile, size, changes):
    with engine.begin() as db:
        updated = db.execute(
            users.update()
            .where(users.c.id == uid, users.c.revision == revision)
            .values(revision=revision + 1, profile=profile)
        )
        if not updated.rowcount:
            return None
        save_changes(db, uid, size, changes)
        # Aggregate without sending draft bodies from Postgres to the web server.
        fields = [
            applications.c.details[k].as_string().label(k)
            for k in ("title", "source", "status", "amount")
        ]
        items = (
            db.execute(select(*fields).where(applications.c.owner == uid))
            .mappings()
            .all()
        )
        return {"revision": revision + 1, "stats": dashboard(items)}
