"""Wait until the database answers, or say in plain words why it won't. Run by the container before anything else."""
import sys
import time

from sqlalchemy import create_engine
from sqlalchemy.exc import ArgumentError, SQLAlchemyError

from ..config import get_settings

REFUSED = ("password authentication failed", "wrong password", "sasl authentication failed")
UNKNOWN = ("tenant or user not found", "tenant/user")


def why_not(url: str) -> tuple[str, bool]:
    """(what went wrong, whether trying again can help). Never contains the address or the password."""
    try:
        engine = create_engine(url, connect_args={"connect_timeout": 10} if url.startswith("postgresql") else {})
        with engine.connect():
            return "", False
    except (ArgumentError, ValueError):
        return "MARGIN_DATABASE_URL isn't a database address. It should start with postgresql://", False
    except SQLAlchemyError as e:
        text = str(getattr(e, "orig", None) or "").lower()
        if any(r in text for r in REFUSED):
            return "The database refused the name or the password. Copy the address again and check MARGIN_DATABASE_PASSWORD.", False
        if any(r in text for r in UNKNOWN):
            return "The database refused the address: Supabase knows no such project or user there. Copy it again from Connect > Session pooler; some begin with aws-0, others with aws-1.", False
        return "The database doesn't answer yet.", True


def main(tries: int = 30, pause: float = 2, rest: float = 60) -> int:
    settings = get_settings()
    problem, again = settings.database_problem, False
    for i in range(1, tries + 1):
        if not problem or again:
            problem, again = why_not(settings.database_url)
        if not problem:
            return 0
        print(f"{problem}{f' ({i}/{tries})' if again else ''}", flush=True)
        if not again:  # a wrong password stays wrong, and Supabase blocks addresses that keep trying one
            time.sleep(rest if "refused" in problem else 0)  # hosts start a stopped container again at once
            return 1
        time.sleep(pause)
    print("The database could not be reached. Check MARGIN_DATABASE_URL, and that the database isn't paused.", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
