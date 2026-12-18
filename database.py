import os
from pathlib import Path

from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
)

base = Path(__file__).resolve().parent / "instance"
base.mkdir(exist_ok=True)
url = os.getenv("DATABASE_URL", f"sqlite:///{base / 'folio.sqlite3'}").replace(
    "postgresql://", "postgresql+psycopg://", 1
)
engine = create_engine(url, pool_pre_ping=True)
schema = MetaData()
users = Table(
    "users",
    schema,
    Column("id", Integer, primary_key=True),
    Column("name", String(64), nullable=False, unique=True),
    Column("password_hash", String, nullable=False),
    Column("profile", JSON, nullable=False, default=dict),
    Column("revision", Integer, default=0, nullable=False),
)
applications = Table(
    "applications",
    schema,
    Column("owner", ForeignKey("users.id"), primary_key=True),
    Column("position", Integer, primary_key=True),
    Column("details", JSON, nullable=False),
)
catalog = Table(
    "catalog",
    schema,
    Column("source", String, primary_key=True),
    Column("key", String, primary_key=True),
    Column("data", JSON, nullable=False),
)
runs = Table(
    "imports",
    schema,
    Column("id", Integer, primary_key=True),
    Column("source", String),
    Column("loaded", Integer),
    Column("timestamp", String),
)

refreshes = Table(
    "refreshes",
    schema,
    Column("source", String, primary_key=True),
    Column("next_allowed", Integer, nullable=False),
)
