"""Keep a bounded cache of public listings, invalidated by each ETL commit."""

from functools import lru_cache

from sqlalchemy import func, select

from folio.domain.matching import rank
from folio.storage.database import catalog, engine, runs, users


@lru_cache(maxsize=2)
def public_snapshot(version):
    with engine.connect() as db:
        return tuple(db.scalars(select(catalog.c.data)))


def recommendations(uid):
    latest = select(func.max(runs.c.id)).scalar_subquery()
    with engine.connect() as db:
        profile, version = db.execute(
            select(users.c.profile, latest).where(users.c.id == uid)
        ).one()
    return rank(profile, public_snapshot(version))
