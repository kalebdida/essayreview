from ..models import FeatureFlag

DEFAULT_FLAGS = {
    "rag": (True, "Use the knowledge base and approved Principle Cards during reviews"),
    "registration_open": (True, "Allow new users to register"),
    "writing_profile": (True, "Allow consenting users to build a personalised writing profile"),
    "application_map": (True, "Enable the Application Essay Map analysis"),
    "auto_cards": (True, "Cards read from supplied sources go live once they pass the automatic checks (off: they wait as drafts)"),
    "example_library": (True, "Show published example essays to students"),
}


def flag_enabled(db, key: str) -> bool:
    row = db.get(FeatureFlag, key)
    return row.enabled if row else DEFAULT_FLAGS.get(key, (False,))[0]


def ensure_flags(db):
    for k, (v, d) in DEFAULT_FLAGS.items():
        if not db.get(FeatureFlag, k):
            db.add(FeatureFlag(key=k, enabled=v, description=d))
    db.commit()
