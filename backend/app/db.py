from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
# Hosted databases allow few connections (Supabase's free pooler: 15), so stay under that.
pool = {"pool_size": 5, "max_overflow": 7} if settings.is_postgres else {}
# hide_parameters: the text of a failed save must not end up in the server's log.
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True, hide_parameters=True, **pool)

if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.close()


def use_schema(target) -> None:
    """Keep MARGIN's tables in their own schema, away from what else the database serves."""
    if not (settings.is_postgres and settings.schema):
        return

    @event.listens_for(target, "connect")
    def _path(dbapi_conn, _):
        auto, dbapi_conn.autocommit = dbapi_conn.autocommit, True
        # Asked first, because a database user of MARGIN's own may not be allowed to create schemas, not even one that is there.
        if not dbapi_conn.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (settings.schema,)).fetchone():
            dbapi_conn.execute(f"CREATE SCHEMA IF NOT EXISTS {settings.schema}")
        dbapi_conn.execute(f"SET search_path TO {settings.schema}, extensions, public")
        dbapi_conn.autocommit = auto


use_schema(engine)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
