"""What went wrong, for the owner's Errors page: the kind of error and where in the program. Never a value or a message: it could quote an essay."""
import logging
import traceback

from ..db import SessionLocal
from ..models import ErrorLog

log = logging.getLogger("margin.errors")


def note(where: str, kind: str, detail: str = "") -> None:
    """Never fails: when the database is what went wrong, the server's own log has to do."""
    try:
        with SessionLocal() as db:
            db.add(ErrorLog(where=where[:200], message=kind[:200], detail=detail[-4000:]))
            db.commit()
    except Exception as e:  # noqa: BLE001
        log.warning("%s at %s couldn't be noted (%s)", kind, where, type(e).__name__)


def places(e: BaseException) -> str:
    """The way through the program to the error, without the values on it."""
    return "".join(traceback.format_tb(e.__traceback__))
