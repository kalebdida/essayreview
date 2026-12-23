"""Hybrid retrieval: local semantic search + keyword search, fused with reciprocal-rank fusion.

Keyword search uses PostgreSQL's full-text index in production and an in-Python BM25 on SQLite."""
import asyncio
import logging
import math
import re
from collections import Counter

from sqlalchemy import and_, func, or_, select, text

from ..config import get_settings
from ..models import KnowledgeChunk, KnowledgeSource, PrincipleCard
from .chunk import skippable
from .embed import embed_sync
from .store import get_store

log = logging.getLogger("margin.knowledge")
TOK = re.compile(r"[a-z0-9']+")
STOP = set("the a an and or of to in on for with is are was be it that this as by at from".split())
# What a question is made of, and what stands on every page of a book about essays: such words find everything.
EVERYDAY = set("""i i'm i've me my mine you your we us our they them their he she his her how what what's when where which who why do does did don't can can't could should would
will may might must am been being have has had not no yes if so than then there here very more most much many some any all good bad best better make makes made get
about into over without before after say says tell mean means thing things okay ok really just like need want use using
essay essays write writes writing writer writers written college colleges application applications personal statement student students""".split())
KEYWORDS = """WITH every AS (SELECT count(*) AS n FROM knowledge_chunks WHERE source_id = ANY(:sids)),
words AS (SELECT q, count(*) AS n FROM unnest(CAST(:words AS text[])) AS w, to_tsquery('english', w) AS q JOIN knowledge_chunks c ON c.tsv @@ q AND c.source_id = ANY(:sids) GROUP BY q)
SELECT c.id, sum(ts_rank(c.tsv, words.q, 1) * ln(1 + (every.n - words.n + 0.5) / (words.n + 0.5))) AS r
FROM every, words JOIN knowledge_chunks c ON c.tsv @@ words.q AND c.source_id = ANY(:sids) GROUP BY c.id ORDER BY r DESC, c.id LIMIT :k"""


def _tok(t: str) -> list[str]:
    return [w for w in TOK.findall(t.lower()) if w not in STOP]


def bm25(queries: list[str], docs: list[tuple[int, str]], k: int) -> list[list[tuple[int, float]]]:
    """The best `k` of `docs` for each query."""
    counted = [(i, Counter(_tok(t))) for i, t in docs]
    lengths = {i: sum(tf.values()) for i, tf in counted}
    N, avg = len(counted), sum(lengths.values()) / max(1, len(counted)) or 1
    having: dict[str, list[tuple[int, int]]] = {}
    for i, tf in counted:
        for w, n in tf.items():
            having.setdefault(w, []).append((i, n))
    out = []
    for q in queries:
        scores: dict[int, float] = {}
        for w in _tok(q):
            found = having.get(w, [])
            idf = math.log(1 + (N - len(found) + 0.5) / (len(found) + 0.5))
            for i, n in found:
                scores[i] = scores.get(i, 0.0) + idf * n * 2.2 / (n + 1.2 * (0.25 + 0.75 * lengths[i] / avg))
        out.append(sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k])
    return out


def keyword_search(db, query: str, k: int, sids: list[int]) -> list[tuple[int, float]]:
    """The passages with the query's words. The rarer a word is in the library, the more it counts, as in bm25()."""
    if get_settings().is_postgres:
        words = {w.strip("'") for w in _tok(query)}  # _tok leaves only [a-z0-9'], so the tsquery needs no escaping
        words = sorted(w for w in words if w and "'" not in w)
        rows = db.execute(text(KEYWORDS), {"words": words, "sids": sids, "k": k}) if words else []
        return [(r.id, float(r.r)) for r in rows]
    rows = db.execute(select(KnowledgeChunk.id, KnowledgeChunk.text, KnowledgeChunk.section).where(KnowledgeChunk.source_id.in_(sids))).all()
    return bm25([query], [(r.id, f"{r.section} {r.text}") for r in rows], k)[0]


def usable():
    """Sources whose passages can be looked up. One that is being indexed again keeps its old passages until the new ones are complete."""
    again = and_(KnowledgeSource.status.in_(["pending", "processing"]), KnowledgeSource.processed_at.is_not(None), KnowledgeSource.embedding_model == get_settings().embedder[1])
    return or_(KnowledgeSource.status.in_(["ready", "partial"]), again)


def visible_source_ids(db, include_private: bool) -> list[int]:
    q = select(KnowledgeSource.id).where(usable())
    if not include_private:
        q = q.where(KnowledgeSource.visibility == "shared")
    return list(db.scalars(q))


def _rank(db, query: str, k: int, sids: list[int], vector: list[float] | None, craft_only: bool) -> list[dict]:
    """The best `k` passages by meaning and by words together, without their text."""
    kw, sem = keyword_search(db, query, k * 3, sids), []
    if vector:
        try:
            sem = get_store().query(vector, k * 3, sids)
        except Exception as e:  # noqa: BLE001  words alone still find something
            log.warning("search by meaning failed: %s", type(e).__name__)
    fused: dict[int, float] = {}
    for found in (sem, kw):
        for rank, (cid, _) in enumerate(found):
            fused[cid] = fused.get(cid, 0) + 1 / (60 + rank)
    where = {i: (sid, section) for i, sid, section in db.execute(
        select(KnowledgeChunk.id, KnowledgeChunk.source_id, KnowledgeChunk.section).where(KnowledgeChunk.id.in_(list(fused))))} if fused else {}
    by = {"semantic": dict(sem), "keyword": dict(kw)}
    best = [cid for cid, _ in sorted(fused.items(), key=lambda x: -x[1]) if cid in where and not (craft_only and skippable(where[cid][1]))]
    return [{"chunk_id": cid, "source_id": where[cid][0], "score": round(fused[cid], 4), "match": "+".join(n for n, hits in by.items() if cid in hits)} for cid in best[:k]]


def _load(db, ranked: list[dict]) -> list[dict]:
    """The passages with their text and where they come from. Two questions to the database, however many passages: it may be in another building."""
    chunks = {c.id: c for c in db.scalars(select(KnowledgeChunk).where(KnowledgeChunk.id.in_([r["chunk_id"] for r in ranked])))} if ranked else {}
    sources = {s.id: s for s in db.scalars(select(KnowledgeSource).where(KnowledgeSource.id.in_({c.source_id for c in chunks.values()})))} if chunks else {}
    out = []
    for r in (r for r in ranked if r["chunk_id"] in chunks):  # a source can be removed at any moment
        ch = chunks[r["chunk_id"]]
        src = sources[ch.source_id]
        out.append({"id": f"S{len(out) + 1}", "chunk_id": ch.id, "source_id": src.id, "title": src.title, "author": src.author,
                    "publication": src.publication, "section": ch.section, "page_start": ch.page_start, "page_end": ch.page_end,
                    "rights": src.rights, "text": ch.text, "score": r["score"], "excerpt_visible": src.rights != "reference_only", "match": r["match"]})
    return out


def telling(question: str) -> str:
    """The words of a question that say what it is about. May be none: then only its meaning finds something."""
    return " ".join(w for w in _tok(question.replace("’", "'")) if w not in EVERYDAY)


def search(db, query: str, k: int = 6, include_private: bool = False, craft_only: bool = False, books: list[int] | None = None, words: str | None = None) -> list[dict]:
    """The best passages for `query` by meaning and by words. `books`: only in these sources. `words`: what to look for as words, if not the query itself."""
    sids, vector = visible_source_ids(db, include_private), None
    if books:
        sids = [s for s in sids if s in books]
    if not sids:
        return []
    try:
        vector = embed_sync([query], kind="query")[0]
    except Exception:  # noqa: BLE001, S110  keyword search still works if embeddings are down
        pass
    out = _load(db, _rank(db, query if words is None or not vector else words, k, sids, vector, craft_only))
    if out and vector is None:
        out[0]["note"] = "Semantic search unavailable; keyword results only."
    return out


_topic_vectors: dict[tuple[str, str], list[float]] = {}  # (model, phrase): the phrases are our own and few (signals.py, modes.py)


def _vectors_for(topics: list[str]) -> list[list[float] | None]:
    model = get_settings().embedder[1]
    new = [t for t in topics if (model, t) not in _topic_vectors]
    if new:
        try:
            _topic_vectors.update(zip(((model, t) for t in new), embed_sync(new, kind="query")))  # one request for all of them
        except Exception:  # noqa: BLE001, S110  keyword search still works if embeddings are down
            pass
    return [_topic_vectors.get((model, t)) for t in topics]


_rankings: dict[tuple, list[dict]] = {}  # (state of the library, topic, k) -> its best passages, by number: the topics are few and come back in every review


def passages_for(db, topics: list[str], k: int, per_source: int = 4) -> list[dict]:
    """The best passage for each topic in turn, then the second-best ones, until there are `k`. No single book fills the list."""
    topics = [t for t in dict.fromkeys(topics) if t]
    library = tuple(tuple(r) for r in db.execute(  # changes with every passage that is added, removed or hidden
        select(KnowledgeSource.id, func.max(KnowledgeChunk.id), func.count(KnowledgeChunk.id)).join(KnowledgeChunk, KnowledgeChunk.source_id == KnowledgeSource.id)
        .where(usable(), KnowledgeSource.visibility == "shared").group_by(KnowledgeSource.id).order_by(KnowledgeSource.id)))
    if not library:
        return []
    found = {t: _rankings.get((library, t, k)) for t in topics}
    new = [t for t, r in found.items() if r is None]
    if new:
        found |= {t: _rank(db, t, k, [sid for sid, *_ in library], v, craft_only=True) for t, v in zip(new, _vectors_for(new))}
        if len(_rankings) > 200:
            _rankings.clear()
        _rankings.update({(library, t, k): found[t] for t in new if any("semantic" in r["match"] for r in found[t])})  # words alone found less: try again next time
    out, seen, used = [], set(), Counter()
    for r in (row[n] for n in range(k) for row in found.values() if n < len(row)):
        if len(out) < k and r["chunk_id"] not in seen and used[r["source_id"]] < per_source:
            seen.add(r["chunk_id"])
            used[r["source_id"]] += 1
            out.append(r)
    return _load(db, out)


def principles_for(db, queries: list[str], categories: list[str], k: int = 5, skip: tuple[str, ...] = ()) -> list[dict]:
    """The best lesson for each query in turn, most specific query first, then second-best ones until there are `k`."""
    P = PrincipleCard
    cards = db.execute(select(P.id, P.name, P.category, P.description, P.problem).where(P.status == "approved", P.category.not_in(skip)).order_by(P.id)).all()
    docs = [(c.id, f"{c.name} {c.category.replace('_', ' ')} {c.description} {c.problem}") for c in cards]
    ranked = [[i for i, _ in found] for found in bm25(queries, docs, k)]
    chosen = list(dict.fromkeys(r[n] for n in range(k) for r in ranked if n < len(r)))
    chosen += [c.id for c in cards if c.category in categories and c.id not in chosen]
    byid = {c.id: c for c in db.scalars(select(P).where(P.id.in_(chosen[:k])))}
    return [{"id": f"C{c.id}", "card_id": c.id, "name": c.name, "category": c.category, "guidance": c.guidance or c.description,
             "source_label": c.source_label, "source_ref": c.source_ref, "confidence": c.confidence, "kind": "principle"} for c in (byid[i] for i in chosen[:k] if i in byid)]


def learn_phrases() -> None:
    """Get the vectors of everything a review may look up. These are MARGIN's own phrases, so it can happen as soon as a student opens a draft."""
    from ..analysis.modes import ESSAY_TOPICS, MODES
    from ..analysis.signals import PHRASES
    _vectors_for([*PHRASES, *ESSAY_TOPICS.values(), *(m["query"] for m in MODES.values())])


def make_review_retriever():
    from ..analysis.modes import ESSAY_TOPICS, MODES
    from ..analysis.signals import signals
    from ..db import SessionLocal

    def look_up(mode: str, category: str, text: str) -> tuple[list[dict], list[dict]]:
        m = MODES[mode]
        # What this draft seems to need first, then its kind of essay, then the lens. Never the essay's own words: they find passages on the same subject, not advice.
        topics = signals(text, category) + ([ESSAY_TOPICS[category]] if category in ESSAY_TOPICS else []) + [m["query"]]
        passages, _, lessons, _ = get_settings().library_share
        with SessionLocal() as db:  # its own connection: parts of the review are being written and saved meanwhile
            if passages <= len(topics):  # too few to take one for each topic
                refs = search(db, " ".join(topics[:3]), passages, craft_only=True)
            else:
                refs = passages_for(db, topics, passages)
            # How to work (notes, breaks, feedback) is for the library; a review is about the draft.
            return refs, principles_for(db, topics, m["dims"], lessons, ("process",) if category in ("why_college", "scholarship", "other") else ("process", "institutional_fit"))

    async def retrieve(mode, essay, text):
        return await asyncio.to_thread(look_up, mode, essay.category, text)
    return retrieve
