"""Persistent local vector store. Chroma by default; a numpy/SQLite fallback keeps the app usable without Chroma."""
import json
import threading

import numpy as np

from ..config import get_settings

_lock = threading.Lock()
_store = None


class ChromaStore:
    def __init__(self):
        import chromadb
        from chromadb.config import Settings as CS
        s = get_settings()
        self.client = chromadb.PersistentClient(path=str(s.chroma_dir), settings=CS(anonymized_telemetry=False))
        self.col = self.client.get_or_create_collection("knowledge", metadata={"hnsw:space": "cosine"})

    def upsert(self, ids, vectors, metas):
        self.col.upsert(ids=ids, embeddings=vectors, metadatas=metas)

    def delete_source(self, source_id: int):
        self.col.delete(where={"source_id": source_id})

    def query(self, vector, k: int, source_ids: list[int] | None = None):
        where = {"source_id": {"$in": source_ids}} if source_ids else None
        if source_ids is not None and not source_ids:
            return []
        n = self.col.count()
        if n == 0:
            return []
        r = self.col.query(query_embeddings=[vector], n_results=min(k, n), where=where)
        return [(int(i), 1 - d) for i, d in zip(r["ids"][0], r["distances"][0])]

    def count(self):
        return self.col.count()


class NumpyStore:
    """Vectors persisted as .npy + json index under data/vectors. Fine for tens of thousands of chunks."""
    def __init__(self):
        self.dir = get_settings().data_dir / "vectors"
        self.dir.mkdir(exist_ok=True)
        self._load()

    def _load(self):
        idx = self.dir / "index.json"
        if idx.exists():
            self.meta = json.loads(idx.read_text())
            self.mat = np.load(self.dir / "vectors.npy")
        else:
            self.meta, self.mat = [], np.zeros((0, 0), dtype=np.float32)

    def _save(self):
        np.save(self.dir / "vectors.npy", self.mat)
        (self.dir / "index.json").write_text(json.dumps(self.meta))

    def upsert(self, ids, vectors, metas):
        v = np.asarray(vectors, dtype=np.float32)
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
        keep = [i for i, m in enumerate(self.meta) if m["id"] not in set(ids)]
        self.meta = [self.meta[i] for i in keep] + [{"id": i, **m} for i, m in zip(ids, metas)]
        self.mat = np.vstack([self.mat[keep], v]) if self.mat.size else v
        self._save()

    def delete_source(self, source_id):
        keep = [i for i, m in enumerate(self.meta) if m["source_id"] != source_id]
        self.meta = [self.meta[i] for i in keep]
        self.mat = self.mat[keep] if self.mat.size else self.mat
        self._save()

    def query(self, vector, k, source_ids=None):
        if not self.meta:
            return []
        q = np.asarray(vector, dtype=np.float32)
        q /= np.linalg.norm(q) + 1e-9
        sims = self.mat @ q
        order = np.argsort(-sims)
        out = []
        for i in order:
            if source_ids is not None and self.meta[i]["source_id"] not in source_ids:
                continue
            out.append((int(self.meta[i]["id"]), float(sims[i])))
            if len(out) >= k:
                break
        return out

    def count(self):
        return len(self.meta)


def get_store():
    global _store
    with _lock:
        if _store is None:
            if get_settings().vector_backend == "chroma":
                try:
                    _store = ChromaStore()
                except Exception:  # noqa: BLE001
                    _store = NumpyStore()
            else:
                _store = NumpyStore()
    return _store
