"""Coordinate publisher requests across processes without holding a lock during I/O."""

from folio.storage.database import engine, insert_for, refreshes

COOLDOWN_SECONDS = 24 * 60 * 60


def claim_refresh(source: str, now: int) -> bool:
    """Only a new source or an expired lease may advance the next request time."""
    next_allowed = now + COOLDOWN_SECONDS
    with engine.begin() as db:
        claim = insert_for(db, refreshes).values(
            source=source, next_allowed=next_allowed
        )
        result = db.execute(
            claim.on_conflict_do_update(
                index_elements=[refreshes.c.source],
                set_={"next_allowed": next_allowed},
                where=refreshes.c.next_allowed <= now,
            ).returning(refreshes.c.source)
        )
        # psycopg may report an unknown rowcount for an upsert.
        return result.scalar_one_or_none() is not None
