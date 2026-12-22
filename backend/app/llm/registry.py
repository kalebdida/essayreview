"""Resolves the active provider and model. Admin-selected model is stored in app_settings."""
from ..config import get_settings
from .base import LLMUnavailable
from .ollama import OllamaProvider

_provider = None

# Curated, verified catalog (licenses checked against model cards; see docs/MODELS.md).
MODEL_CATALOG = [
    {"name": "gemma4:e4b-it-qat", "family": "Gemma 4", "params": "8B (4B effective)", "license": "Apache-2.0", "approx_ram_gb": 7.5, "tier": "full",
     "notes": "Default. The best editor of the models tested, and over three times faster than qwen3:4b. Needs a machine with 16 GB of memory."},
    {"name": "gemma4:e2b-it-qat", "family": "Gemma 4", "params": "4.6B (2B effective)", "license": "Apache-2.0", "approx_ram_gb": 4.0, "tier": "full",
     "notes": "For machines with less memory. A little faster; its notes are safe but more generic, and it sometimes praises clichés."},
    {"name": "qwen3:4b", "family": "Qwen3", "params": "4B", "license": "Apache-2.0", "approx_ram_gb": 3.5, "tier": "full",
     "notes": "The earlier default. Careful, but slow without a graphics card (see docs/MODEL_COMPARISON.md)."},
    {"name": "qwen3:1.7b", "family": "Qwen3", "params": "1.7B", "license": "Apache-2.0", "approx_ram_gb": 2.0, "tier": "light",
     "notes": "Small and faster. Suited to grammar and proofreading only; its editorial feedback is shallow and less reliable (see docs/MODEL_COMPARISON.md)."},
    {"name": "qwen3:8b", "family": "Qwen3", "params": "8B", "license": "Apache-2.0", "approx_ram_gb": 6.5,
     "notes": "Higher quality, slow on CPU (expect several minutes per comprehensive review)."},
    {"name": "gemma3:4b", "family": "Gemma 3", "params": "4B", "license": "Gemma Terms of Use", "approx_ram_gb": 4.0,
     "notes": "Strong prose quality; custom license with use restrictions—review before commercial use."},
    {"name": "mistral:7b", "family": "Mistral", "params": "7B", "license": "Apache-2.0", "approx_ram_gb": 5.0,
     "notes": "Older but permissive; weaker structured output than Qwen3."},
    {"name": "phi4-mini", "family": "Phi-4", "params": "3.8B", "license": "MIT", "approx_ram_gb": 3.5,
     "notes": "Evaluated, not recommended: grounded, but misjudged essay quality and skipped most review dimensions (see docs/MODEL_COMPARISON.md)."},
    {"name": "granite3.3:2b", "family": "Granite 3.3", "params": "2.5B", "license": "Apache-2.0", "approx_ram_gb": 2.0,
     "notes": "Evaluated, not recommended: rated weak drafts 'ready' and gave flat scores; slower than the light-tier model (see docs/MODEL_COMPARISON.md)."},
    {"name": "llama3.2:3b", "family": "Llama 3.2", "params": "3B", "license": "Llama 3.2 Community License", "approx_ram_gb": 3.0,
     "notes": "Capable; community license with attribution and acceptable-use terms."},
]
EMBEDDING_CATALOG = [
    {"name": "nomic-embed-text", "license": "Apache-2.0", "dims": 768, "notes": "Default local embedding model (~275 MB)."},
]


def inference_is_local(url: str | None = None) -> bool:
    """True when the model server is on this machine or a private network address, so essays never leave it."""
    import ipaddress
    import socket
    from urllib.parse import urlparse
    host = urlparse(url or get_settings().ollama_url).hostname or ""
    if host in ("localhost", "ollama"):  # "ollama" = the docker-compose service name
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            ip = ipaddress.ip_address(socket.gethostbyname(host))
        except OSError:
            return False
    return ip.is_loopback or ip.is_private


def get_provider():
    global _provider
    s = get_settings()
    if _provider is None:
        if s.llm_provider != "ollama":
            raise LLMUnavailable(f"Unsupported provider '{s.llm_provider}'. Only local providers are supported.")
        _provider = OllamaProvider()
    return _provider


# Modes a "light" (small) model is suited to. Other modes still run, but the UI says the feedback will be shallower.
LIGHT_MODES = ["grammar", "proofread"]


def model_info(name: str) -> dict:
    """Catalog entry for a model; unknown models are treated as full-tier but unverified."""
    base = name if ":" in name else f"{name}:latest"
    for m in MODEL_CATALOG:
        if m["name"] in (name, base):
            return {"name": name, "tier": m.get("tier", "full"), "verified": "tier" in m, "notes": m["notes"], "light_modes": LIGHT_MODES}
    return {"name": name, "tier": "full", "verified": False, "notes": "Not evaluated by MARGIN.", "light_modes": LIGHT_MODES}


def active_model(db=None) -> str:
    if db is not None:
        from ..models import AppSetting
        row = db.get(AppSetting, "llm")
        if row and row.value.get("model"):
            return row.value["model"]
    return get_settings().llm_model
