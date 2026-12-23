"""The Academy: 38 lessons, each with one writing prompt that is answered on the page.

A lesson that nobody has changed is brought up to date when the server starts. One that the owner has changed stays as it is."""
import hashlib
import json

from sqlalchemy import select

from ...models import AcademyModule
from . import personal, revising, supplements, techniques

TRACKS = ["Personal Statement", "Supplemental Essays", "Writing Techniques", "Revision"]
LESSONS = [m | {"track": track, "order": n} for n, (track, m) in enumerate((t, m) for t, part in zip(TRACKS, (personal, supplements, techniques, revising)) for m in part.LESSONS)]
BY_SLUG = {m["slug"]: m for m in LESSONS}
KEPT = ("track", "title", "summary", "body_md", "examples", "mistakes", "exercises", "quiz", "reading", "practice")
# The marks of the short lessons that were here before the long ones.
EARLIER = frozenset((
    "c485ed46f0cd 1430d759202e 8ea7dc4fd3a0 9a60a17b6653 b885afa6c71e 530594994e55 d2359d223411 7db87c6ccfbf 8987298f035e accc75fc68fd 7511ecf0ca2d 1f92f7d8c096 "
    "0c99f974aa30 141de03fb5b2 b659d0c258cd a5329cbefad1 ef974ec5fd3d 2b67a49ea579 163d080cc709 eff9eea457ca 31b97a5d287e 651f7f9ebc16 a0b6cfee960d 6fe19fecf414 "
    "d958cc98e748 9f4d25cff31a 3ba3d61f180c 33ac15e9bd8e 88919ccd3851 fe781ed552da bae62bce8649 7eb69e5babf7 6df0fe1c4e64 3221b400e1f0 707b9b32e349 8e51c64c556a "
    "fe43f48559fb 6446f732f58e "
).split())


def mark(m) -> str:
    """Tells whether two versions of a lesson are the same. `m`: a lesson from here, or a row of the database."""
    of = m.get if isinstance(m, dict) else lambda k: getattr(m, k)
    return hashlib.sha256(json.dumps([of(k) for k in KEPT], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write(row: AcademyModule, m: dict) -> None:
    """MARGIN's own text into a row."""
    for k in KEPT:
        setattr(row, k, m[k])
    row.seeded = mark(m)


def refresh(db) -> None:
    there = dict(db.execute(select(AcademyModule.slug, AcademyModule.seeded)).tuples().all())
    for m in LESSONS:
        if m["slug"] not in there:
            db.add(AcademyModule(**m, seeded=mark(m)))
        elif there[m["slug"]] != mark(m):
            row = db.scalar(select(AcademyModule).where(AcademyModule.slug == m["slug"]))
            if (now := mark(row)) == row.seeded or now[:12] in EARLIER:
                write(row, m)
