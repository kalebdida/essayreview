"""Hybrid retrieval: local semantic search + keyword search, fused with reciprocal-rank fusion.

Keyword search uses PostgreSQL's full-text index in production and an in-Python BM25 on SQLite."""
import math
import re
from collections import Counter

from sqlalchemy import select, text

from ..config import get_settings
from ..models import KnowledgeChunk, KnowledgeSource, PrincipleCard
from .chunk import skippable
from .embed import embed_sync
from .store import get_store

TOK = re.compile(r"[a-z0-9']+")
STOP = set("the a an and or of to in on for with is are was be it that this as by at from".split())


def _tok(t: str) -> list[str]:
    return [w for w in TOK.findall(t.lower()) if w not in STOP]


def bm25(query: str, docs: list[tuple[int, str]], k: int) -> list[tuple[int, float]]:
    q = _tok(query)
    if not q or not docs:
        return []
    toks = [(i, _tok(t)) for i, t in docs]
    N = len(toks)
    avg = sum(len(t) for _, t in toks) / N
    df = Counter(w for _, t in toks for w in set(t))
    scores = []
    for i, t in toks:
        tf = Counter(t)
        s = 0.0
        for w in q:
            if w in tf:
                idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(t) / avg))
        if s > 0:
            scores.append((i, s))
    return sorted(scores, key=lambda x: -x[1])[:k]


def keyword_search(db, query: str, k: int, sids: list[int]) -> list[tuple[int, float]]:
    if get_settings().is_postgres:
        words = {w.strip("'") for w in _tok(query)}  # _tok leaves only [a-z0-9'], so the tsquery needs no escaping
        q = " | ".join(sorted(w for w in words if w and "'" not in w))
        if not q:
            return []
        rows = db.execute(text("SELECT id, ts_rank_cd(tsv, q, 1) AS r FROM knowledge_chunks, to_tsquery('english', :q) q "
                               "WHERE tsv @@ q AND source_id = ANY(:sids) ORDER BY r DESC, id LIMIT :k"), {"q": q, "sids": sids, "k": k})
        return [(r.id, float(r.r)) for r in rows]
    rows = db.execute(select(KnowledgeChunk.id, KnowledgeChunk.text, KnowledgeChunk.section).where(KnowledgeChunk.source_id.in_(sids))).all()
    return bm25(query, [(r.id, f"{r.section} {r.text}") for r in rows], k)


def visible_source_ids(db, include_private: bool) -> list[int]:
    q = select(KnowledgeSource.id).where(KnowledgeSource.status.in_(["ready", "partial"]))
    if not include_private:
        q = q.where(KnowledgeSource.visibility == "shared")
    return list(db.scalars(q))


def search(db, query: str, k: int = 6, include_private: bool = False, semantic: bool = True, craft_only: bool = False, vector: list[float] | None = None) -> list[dict]:
    """`vector`: the query's embedding, when the caller already has it."""
    sids = visible_source_ids(db, include_private)
    if not sids:
        return []
    kw = keyword_search(db, query, k * 3, sids)
    sem, sem_error = [], None
    if semantic:
        try:
            sem = get_store().query(vector or embed_sync([query], kind="query")[0], k * 3, sids)
        except Exception as e:  # noqa: BLE001  keyword search still works if embeddings are down
            sem_error = str(e)
    fused: dict[int, float] = {}
    for rank, (cid, _) in enumerate(sem):
        fused[cid] = fused.get(cid, 0) + 1 / (60 + rank)
    for rank, (cid, _) in enumerate(kw):
        fused[cid] = fused.get(cid, 0) + 1 / (60 + rank)
    out = []
    for cid, score in sorted(fused.items(), key=lambda x: -x[1]):
        if len(out) == k:
            break
        ch = db.get(KnowledgeChunk, cid)
        if not ch or craft_only and skippable(ch.section):
            continue
        src = db.get(KnowledgeSource, ch.source_id)
        out.append({"id": f"S{len(out) + 1}", "chunk_id": ch.id, "source_id": src.id, "title": src.title, "author": src.author,
                    "publication": src.publication, "section": ch.section, "page_start": ch.page_start, "page_end": ch.page_end,
                    "rights": src.rights, "text": ch.text, "score": round(score, 4),
                    "excerpt_visible": src.rights != "reference_only",
                    "match": ("semantic+keyword" if cid in dict(sem) and cid in dict(kw) else "semantic" if cid in dict(sem) else "keyword")})
    if sem_error and out:
        out[0]["note"] = "Semantic search unavailable; keyword results only."
    return out


def passages_for(db, topics: list[str], k: int, per_source: int = 4) -> list[dict]:
    """The best passage for each topic in turn, then the second-best ones, until there are `k`. No single book fills the list."""
    topics = [t for t in dict.fromkeys(topics) if t]
    try:
        vectors = embed_sync(topics, kind="query")  # one request for all of them
    except Exception:  # noqa: BLE001  keyword search still works if embeddings are down
        vectors = None
    found = [search(db, t, k, semantic=vectors is not None, craft_only=True, vector=vectors[i] if vectors else None) for i, t in enumerate(topics)]
    out, seen, used = [], set(), Counter()
    for r in (row[n] for n in range(k) for row in found if n < len(row)):
        if len(out) < k and r["chunk_id"] not in seen and used[r["source_id"]] < per_source:
            seen.add(r["chunk_id"])
            used[r["source_id"]] += 1
            out.append(r | {"id": f"S{len(out) + 1}"})
    return out


def principles_for(db, queries: list[str], categories: list[str], k: int = 5, skip: str = "") -> list[dict]:
    """The best lesson for each query in turn, most specific query first, then second-best ones until there are `k`."""
    cards = list(db.scalars(select(PrincipleCard).where(PrincipleCard.status == "approved", PrincipleCard.category != skip).order_by(PrincipleCard.id)))
    byid = {c.id: c for c in cards}
    docs = [(c.id, f"{c.name} {c.category.replace('_', ' ')} {c.description} {c.problem}") for c in cards]
    ranked = [[i for i, _ in bm25(q, docs, k)] for q in queries]
    chosen = list(dict.fromkeys(r[n] for n in range(k) for r in ranked if n < len(r)))
    chosen += [c.id for c in cards if c.category in categories and c.id not in chosen]
    return [{"id": f"C{c.id}", "card_id": c.id, "name": c.name, "category": c.category, "guidance": c.guidance or c.description,
             "source_label": c.source_label, "source_ref": c.source_ref, "confidence": c.confidence, "kind": "principle"} for c in (byid[i] for i in chosen[:k])]


def make_review_retriever(db):
    from ..analysis.modes import ESSAY_TOPICS, MODES
    from ..analysis.signals import signals

    async def retrieve(mode, essay, text):
        import asyncio
        m = MODES[mode]
        # What this draft seems to need first, then its kind of essay, then the lens. Never the essay's own words: they find passages on the same subject, not advice.
        topics = signals(text, essay.category) + ([ESSAY_TOPICS[essay.category]] if essay.category in ESSAY_TOPICS else []) + [m["query"]]
        passages, _, lessons = get_settings().library_share
        if passages <= len(topics):  # too few to take one for each topic
            refs = await asyncio.to_thread(search, db, " ".join(topics[:3]), passages, craft_only=True)
        else:
            refs = await asyncio.to_thread(passages_for, db, topics, passages)
        principles = await asyncio.to_thread(principles_for, db, topics, m["dims"], lessons,
                                             "" if essay.category in ("why_college", "scholarship", "other") else "institutional_fit")
        return refs, principles
    return retrieve
