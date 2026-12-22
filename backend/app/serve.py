"""Starts the API in a container (deploy/start-container.sh): waits for the database, brings its tables up to date, finds the signing key, and serves.

One process does it all: on a small server nearly all of a start is Python loading its libraries, and every step of its own would load them again.
A free server falls asleep and starts again many times a day, and someone is always waiting for it."""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
# Docker's own network: without it every visitor would seem to come from the web server's address and share one request limit.
TRUSTED = "127.0.0.1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"


def newest() -> str:
    """The last migration, read from the files: loading Alembic takes longer than everything it finds out."""
    before = {}
    for f in (HERE / "alembic" / "versions").glob("*.py"):
        said = dict(re.findall(r"^(revision|down_revision)\b[^=\n]*= *(?:['\"](\w+)['\"]|None)", f.read_text(encoding="utf-8"), re.M))
        before[said["revision"]] = said["down_revision"]
    last = before.keys() - before.values()
    return last.pop() if len(last) == 1 else ""


def update_tables() -> bool:
    """True if there was something to do."""
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    from .db import engine
    try:
        with engine.connect() as c:
            if list(c.scalars(text("SELECT version_num FROM alembic_version"))) == [newest()]:
                return False
    except DBAPIError:  # a new database
        pass
    from alembic import command
    from alembic.config import Config
    command.upgrade(Config(str(HERE / "alembic.ini")), "head")
    return True


def prepare() -> bool:
    from .config import get_settings
    from .services import database_ready, signing_key
    env = os.environ.get("MARGIN_ENV", "production")
    os.environ["MARGIN_ENV"] = "setup"  # none of this signs anything, so it may run before there is a signing key
    if database_ready.main():
        return False
    try:
        update_tables()
    except Exception:
        print("The database's tables could not be updated.", flush=True)
        raise
    if not os.environ.get("MARGIN_SECRET_KEY"):  # made the first time, and kept in the database
        os.environ["MARGIN_SECRET_KEY"] = signing_key.signing_key()
    os.environ["MARGIN_ENV"] = env
    get_settings.cache_clear()  # from here on without a key nothing starts
    return True


def main() -> int:
    if not prepare():
        return 1
    import uvicorn

    # One process on purpose: the review queue and the reading worker live inside it. (Another port is for the tests.)
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.environ.get("MARGIN_API_PORT", 8000)), access_log=False, ws="none", forwarded_allow_ips=TRUSTED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
