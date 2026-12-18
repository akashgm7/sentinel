import hashlib
import os
import secrets
import time

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from argon2 import PasswordHasher

database_url = os.getenv("DATABASE_URL", "sqlite:///sentinel.db")
if database_url.startswith(("postgres://", "postgresql://")):
    database_url = "postgresql+psycopg://" + database_url.split("://", 1)[1]
engine = sa.create_engine(database_url, pool_pre_ping=True)
meta = sa.MetaData()
items = sa.Table(
    "records",
    meta,
    sa.Column("key", sa.String(150), primary_key=True),
    sa.Column("kind", sa.String(32), index=True),
    sa.Column("ts", sa.Float, index=True),
    sa.Column("payload", sa.JSON),
)
now = time.time
hasher = PasswordHasher()


def migrate():
    with engine.begin() as c:
        op = Operations(MigrationContext.configure(c))
        if not sa.inspect(c).has_table("records"):
            op.create_table("records", *(col._copy() for col in items.columns))
        if engine.dialect.name == "postgresql":
            c.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))
            c.execute(
                sa.text(
                    "CREATE TABLE IF NOT EXISTS embeddings (id text primary key, embedding vector(256))"
                )
            )
    for role in ["Administrator", "Engineer", "Viewer"]:
        if not get("user", role):
            put(
                "user",
                dict(
                    id=role,
                    password=hasher.hash(
                        os.getenv(role.upper() + "_PASSWORD")
                        or secrets.token_urlsafe(32)
                    ),
                ),
            )


def put(kind, d):
    d.setdefault("id", secrets.token_hex(6))
    d.setdefault("ts", now())
    key = kind + ":" + d["id"]
    with engine.begin() as c:
        if not c.execute(
            items.update().where(items.c.key == key).values(payload=d)
        ).rowcount:
            c.execute(items.insert().values(key=key, kind=kind, ts=d["ts"], payload=d))
    return d


def get(kind, id):
    with engine.connect() as c:
        return c.scalar(
            sa.select(items.c.payload).where(items.c.key == kind + ":" + id)
        )


def rows(kind, n=500):
    with engine.connect() as c:
        return list(
            c.scalars(
                sa.select(items.c.payload)
                .where(items.c.kind == kind)
                .order_by(items.c.ts.desc())
                .limit(n)
            )
        )


def delete(kind, id):
    with engine.begin() as c:
        c.execute(items.delete().where(items.c.key == kind + ":" + id))


def audit(actor, event, incident="", **data):
    return put("audit", dict(actor=actor, event=event, incident=incident, **data))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()
