"""Prints the key that signs sign-ins, made once and kept in the database. For hosts where MARGIN_SECRET_KEY isn't set (deploy/start-container.sh).

Whoever can read the database can already read what the key protects. No page or API returns it."""
import secrets

NAME = "signing_key"


def signing_key() -> str:
    from sqlalchemy.exc import IntegrityError

    from ..db import SessionLocal
    from ..models import AppSetting
    with SessionLocal() as db:
        row = db.get(AppSetting, NAME)
        if not row:
            row = AppSetting(key=NAME, value={"key": secrets.token_urlsafe(48)})
            db.add(row)
            try:
                db.commit()
            except IntegrityError:  # another start was a moment earlier
                db.rollback()
                row = db.get(AppSetting, NAME)
        return row.value["key"]


if __name__ == "__main__":
    print(signing_key())
