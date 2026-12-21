"""Schema v1. Append-only snapshots, serialised per visitor until TTL cleanup."""

import os
import secrets
import time

from fastapi import HTTPException
from sqlalchemy import (
    JSON,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    select,
    update,
)

url = os.getenv("DATABASE_URL", "sqlite:///nexus.db")
engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://"))
schema = MetaData()
visits = Table(
    "visits",
    schema,
    Column("sid", String, primary_key=True),
    Column("expires", Integer),
    Column("current", String),
)
snaps = Table(
    "snapshots",
    schema,
    Column("revision", String, primary_key=True),
    Column("sid", String, index=True),
    Column("state", JSON),
)
events = Table(
    "events",
    schema,
    Column("id", Integer, primary_key=True),
    Column("sid", String, index=True),
    Column("entry", JSON),
)


def token():
    return secrets.token_hex(24)


def cleanup(db):
    expired = select(visits.c.sid).where(visits.c.expires < int(time.time()))
    for table in (events, snaps, visits):
        db.execute(delete(table).where(table.c.sid.in_(expired)))


def log(db, sid, event, **details):
    db.execute(
        events.insert().values(
            sid=sid, entry=dict(at=int(time.time()), event=event, **details)
        )
    )


def save(db, sid, state, previous=None):
    revision = token()
    if previous is None:
        db.execute(
            visits.insert().values(
                sid=sid, expires=int(time.time()) + 3600, current=revision
            )
        )
    elif (
        db.execute(
            update(visits)
            .where(
                visits.c.sid == sid,
                visits.c.current == previous,
                visits.c.expires >= int(time.time()),
            )
            .values(current=revision)
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Board changed or expired. Reload to continue.")
    db.execute(snaps.insert().values(sid=sid, revision=revision, state=state))
    return revision


def read(db, sid):
    return db.execute(
        select(snaps.c.revision, snaps.c.state)
        .join(visits, visits.c.current == snaps.c.revision)
        .where(visits.c.sid == sid, visits.c.expires >= int(time.time()))
    ).first()


def history(db, sid):
    return db.scalars(
        select(events.c.entry)
        .where(events.c.sid == sid)
        .order_by(events.c.id.desc())
        .limit(50)
    ).all()
