"""Whose the books in the library are: the copyright line that each of them prints about itself. What a book doesn't say is left out, not guessed."""
import re

from sqlalchemy import func, or_, select

from ..models import KnowledgeChunk, KnowledgeSource
from .retrieve import visible_source_ids

# "Copyright © 1987, 2012 by Ada N. Berg. All rights reserved." Some files hold the sign as another letter, and in most of them the next line follows without a break.
_UPPER = r"[^\W\d_a-z]"
_NEXT = r"(?:All|Cover|Interior|Text|Design|Designed|Illustrations?|Printed|Published|First|ISBN|No|Library|Edited|This|For|Any|Second|Third|Revised|Edition)\b"
_WORD = rf"(?!{_NEXT})(?:{_UPPER}\.|(?:Inc|Ltd|Co|Corp|Jr|Sr|St|Dr)\.|{_UPPER}[\w’'-]*|&)"
LINE = re.compile(r"(?:(?i:copyright)\s*(?:\([cC]\)|[^\w\s]|Ó|ã)?|©)\s*((?:19|20)\d\d(?:\s*[,–-]\s*(?:19|20)\d\d)*),?\s+(?i:by\s+)?"
                  rf"((?:[Tt]he[ \t]+)?{_WORD}(?:,?[ \t]+(?:(?:and|of|for|the|de|van|von)[ \t]+)*{_WORD})*)")


def own_line(text: str) -> str:
    """"© 1987, 2012 Ada N. Berg", or "" where no year and name stand beside the word."""
    m = LINE.search(text)
    return " ".join(["©", re.sub(r"\s*,\s*", ", ", m[1]), *m[2].split()]) if m else ""


def owners(db) -> list[dict]:
    """The books and articles that students are helped with, by title. A line that the administrator has typed in goes before the printed one."""
    shown = list(db.scalars(select(KnowledgeSource).where(KnowledgeSource.id.in_(visible_source_ids(db, False))).order_by(KnowledgeSource.title)))
    ids, found = [s.id for s in shown], {}
    last = dict(db.execute(select(KnowledgeChunk.source_id, func.max(KnowledgeChunk.idx)).where(KnowledgeChunk.source_id.in_(ids)).group_by(KnowledgeChunk.source_id)).all())
    for sid, idx, text in db.execute(select(KnowledgeChunk.source_id, KnowledgeChunk.idx, KnowledgeChunk.text)
                                     .where(KnowledgeChunk.source_id.in_(ids), or_(KnowledgeChunk.text.ilike("%copyright%"), KnowledgeChunk.text.contains("©")))):
        if line := own_line(text):
            # About itself a book speaks on its first or last pages, where all rights are reserved. In between it names the owners of what it quotes.
            place = ("all rights reserved" not in text.lower(), min(idx, last[sid] - idx), line)
            found[sid] = min(place, found.get(sid, place))
    return [{"id": s.id, "title": s.title, "author": s.author, "line": s.publication or (found[s.id][2] if s.id in found else "")} for s in shown]
