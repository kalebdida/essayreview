"""Text to vectors. Locally with Ollama (nomic-embed-text) or sentence-transformers; on the hosted service when the review model is hosted too."""
import httpx

from ..config import get_settings
from ..llm.base import LLMUnavailable

_st_model = None


def _prefix(texts, kind):
    s = get_settings()
    if "nomic" in s.embedding_model:
        p = "search_query: " if kind == "query" else "search_document: "
        return [p + t for t in texts]
    return texts


def embed_sync(texts: list[str], kind: str = "document") -> list[list[float]]:
    s = get_settings()
    provider, model = s.embedder
    if provider == "hosted":
        from ..llm.hosted import embed_hosted
        return embed_hosted(texts, model)
    if provider == "sentence-transformers":
        global _st_model
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise LLMUnavailable("sentence-transformers is not installed (pip install sentence-transformers).") from e
        if _st_model is None:
            _st_model = SentenceTransformer(s.embedding_model)
        return _st_model.encode(texts, normalize_embeddings=True).tolist()
    out = []
    try:
        with httpx.Client(timeout=300) as c:
            for i in range(0, len(texts), 32):
                batch = _prefix(texts[i:i + 32], kind)
                r = c.post(f"{s.ollama_url}/api/embed", json={"model": s.embedding_model, "input": batch, "truncate": True, "keep_alive": s.llm_keep_alive})
                if r.status_code == 404:
                    raise LLMUnavailable(f"Embedding model '{s.embedding_model}' is not installed. Run: ollama pull {s.embedding_model}")
                r.raise_for_status()
                out.extend(r.json()["embeddings"])
    except httpx.ConnectError as e:
        raise LLMUnavailable(f"Ollama is not running at {s.ollama_url}; embeddings cannot be generated.") from e
    except (httpx.TransportError, httpx.HTTPStatusError) as e:
        raise LLMUnavailable(f"The embedding model didn't answer ({type(e).__name__}).") from e
    return out
