"""Application organizer and the Application Essay Map (cross-essay overlap analysis)."""
import re
from collections import Counter
from itertools import combinations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.text_stats import STOPWORDS, WORD_RE, sentences, word_count
from ..db import get_db
from ..deps import get_current_user
from ..inputs import Input
from ..models import Essay, Project, User

router = APIRouter(prefix="/api/projects", tags=["projects"])


class ProjectIn(Input):
    name: str = Field(min_length=1, max_length=200)
    cycle: str = Field(default="", max_length=50)
    notes: str = Field(default="", max_length=5000)


def own_project(db, user, pid) -> Project:
    p = db.get(Project, pid)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Project not found")
    return p


def project_out(db, p: Project) -> dict:
    essays = list(db.scalars(select(Essay).where(Essay.project_id == p.id).order_by(Essay.deadline.is_(None), Essay.deadline)))
    return {"id": p.id, "name": p.name, "cycle": p.cycle, "notes": p.notes, "created_at": p.created_at, "map_result": p.map_result,
            "essays": [{"id": e.id, "title": e.title, "institution": e.institution, "category": e.category, "word_limit": e.word_limit, "deadline": e.deadline,
                        "status": e.status, "word_count": word_count(e.content_text), "prompt": e.prompt} for e in essays],
            "institutions": sorted({e.institution for e in essays if e.institution})}


@router.get("")
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [project_out(db, p) for p in db.scalars(select(Project).where(Project.user_id == user.id).order_by(Project.id.desc()))]


@router.post("")
def create_project(body: ProjectIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = Project(user_id=user.id, **body.model_dump())
    db.add(p)
    db.commit()
    return project_out(db, p)


@router.get("/{pid}")
def get_project(pid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return project_out(db, own_project(db, user, pid))


@router.patch("/{pid}")
def update_project(pid: int, body: ProjectIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = own_project(db, user, pid)
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    db.commit()
    return project_out(db, p)


@router.delete("/{pid}")
def delete_project(pid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(own_project(db, user, pid))
    db.commit()
    return {"ok": True}


THEME_LEXICON = {
    "family": ["mother", "father", "mom", "dad", "grandmother", "grandfather", "sister", "brother", "family", "parents"],
    "immigration & culture": ["immigrant", "immigrated", "culture", "heritage", "language", "accent", "country", "visa", "homeland"],
    "science & research": ["lab", "experiment", "research", "hypothesis", "data", "science", "biology", "chemistry", "physics"],
    "technology & coding": ["code", "coding", "program", "software", "app", "robot", "robotics", "computer", "algorithm"],
    "sports & athletics": ["team", "coach", "game", "practice", "season", "match", "tournament", "field", "court"],
    "music & arts": ["music", "piano", "violin", "band", "orchestra", "painting", "art", "drawing", "theater", "dance"],
    "service & community": ["volunteer", "volunteering", "community", "service", "shelter", "tutoring", "nonprofit"],
    "leadership": ["led", "leader", "leadership", "president", "captain", "organized", "founded"],
    "adversity & illness": ["hospital", "illness", "diagnosis", "loss", "died", "struggle", "injury"],
    "work & responsibility": ["job", "shift", "work", "worked", "store", "restaurant", "customers", "paycheck"],
    "writing & reading": ["book", "books", "writing", "poem", "poetry", "story", "novel", "library"],
}


def _content_words(t):
    return [w.lower() for w in WORD_RE.findall(t) if w.lower() not in STOPWORDS and len(w) > 3]


def _shingles(t, n=5):
    w = [x.lower() for x in WORD_RE.findall(t)]
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


CALENDAR = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "January", "February", "March", "April", "June", "July", "August", "September", "October", "November", "December"}


def _proper_nouns(t):
    out = Counter()
    for s in sentences(t):
        toks = WORD_RE.findall(s["text"])
        for i, tok in enumerate(toks):
            if i > 0 and tok[0].isupper() and tok.lower() not in STOPWORDS and tok not in CALENDAR and len(tok) > 2:
                out[tok] += 1
    return out


def essay_map(essays: list[Essay]) -> dict:
    """Deterministic overlap analysis. It points to overlap; whether overlap is a problem is the student's call."""
    items = [e for e in essays if e.content_text.strip()]
    per = []
    for e in items:
        cw = Counter(_content_words(e.content_text))
        themes = {th: sum(cw[w] for w in words) for th, words in THEME_LEXICON.items()}
        per.append({"id": e.id, "title": e.title, "institution": e.institution, "category": e.category, "word_count": word_count(e.content_text),
                    "themes": [t for t, c in sorted(themes.items(), key=lambda x: -x[1]) if c >= 2][:4],
                    "key_terms": [w for w, _ in cw.most_common(8)], "names_places": [w for w, c in _proper_nouns(e.content_text).most_common(6)]})
    pairs = []
    for a, b in combinations(items, 2):
        sa, sb = _shingles(a.content_text), _shingles(b.content_text)
        shared_phr = sa & sb
        ca, cb = set(_content_words(a.content_text)), set(_content_words(b.content_text))
        jacc = len(ca & cb) / max(1, len(ca | cb))
        pa, pb = set(_proper_nouns(a.content_text)), set(_proper_nouns(b.content_text))
        shared_names = sorted(pa & pb)
        level = "high" if len(shared_phr) >= 6 or (jacc > 0.35 and shared_names) else "moderate" if jacc > 0.22 or len(shared_phr) >= 2 or len(shared_names) >= 2 else "low"
        pairs.append({"a": a.id, "b": b.id, "a_title": a.title, "b_title": b.title, "vocabulary_overlap": round(jacc, 2),
                      "shared_passages": sorted(shared_phr)[:6], "shared_names_places": shared_names[:8], "level": level})
    theme_counts = Counter(t for p in per for t in p["themes"])
    notes = []
    for t, c in theme_counts.items():
        if c >= 3:
            notes.append(f"{c} essays tell of {t.replace(' & ', ' and ')}. That can be the thread that holds them together, or room to show something else about you.")
    for p in pairs:
        if p["level"] == "high":
            notes.append(f"“{p['a_title']}” and “{p['b_title']}” share many words, or the same people and places. Check whether they tell the same story.")
    uncovered = [t for t in THEME_LEXICON if t not in theme_counts]
    return {"essays": per, "pairs": sorted(pairs, key=lambda p: -p["vocabulary_overlap"]), "theme_counts": dict(theme_counts), "notes": notes,
            "themes_not_present": uncovered,
            "method": "Compares passages of five words, the vocabulary, names and places, and a list of themes. It points to what comes twice and doesn’t judge it."}


@router.post("/{pid}/map")
def build_map(pid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = own_project(db, user, pid)
    essays = list(db.scalars(select(Essay).where(Essay.project_id == p.id)))
    if len([e for e in essays if e.content_text.strip()]) < 2:
        raise HTTPException(422, "Add at least two essays with text to this project to build an Application Essay Map.")
    p.map_result = essay_map(essays)
    db.commit()
    return p.map_result
