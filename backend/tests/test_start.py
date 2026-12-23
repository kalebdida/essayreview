"""How a container starts (app/serve.py): everything in one process, and only what is needed."""
import json
import os
import signal
import socket
import subprocess
import sys
import time

import httpx
from alembic.config import Config
from alembic.script import ScriptDirectory

from app import serve

LOOK = """import json, os, sys
from app import serve
ready = serve.prepare()
from app.config import get_settings
print(json.dumps({"ready": ready, "alembic": "alembic" in sys.modules, "env": get_settings().env, "key": get_settings().secret_key,
                  "loaded": sorted(m for m in sys.modules if m.startswith("app."))}))"""


def _env(tmp_path, **more) -> dict:
    return {k: v for k, v in os.environ.items() if not k.startswith("MARGIN_")} | {
        "MARGIN_ENV": "production", "MARGIN_DATABASE_URL": f"sqlite:///{tmp_path}/m.db", "MARGIN_DATA_DIR": str(tmp_path), "MARGIN_LLM_PROVIDER": "hosted"} | more


def _start(env) -> dict:
    out = subprocess.run([sys.executable, "-c", LOOK], cwd=serve.HERE, env=env, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr[-1500:]
    return json.loads(out.stdout.splitlines()[-1])


def test_the_last_migration_is_found_without_alembic():
    assert serve.newest() == ScriptDirectory.from_config(Config(str(serve.HERE / "alembic.ini"))).get_current_head()


def test_a_new_database_gets_its_tables_and_a_later_start_leaves_them_alone(tmp_path):
    first, second = _start(_env(tmp_path)), _start(_env(tmp_path))
    assert first["ready"] and first["alembic"] and second["ready"] and not second["alembic"]
    assert len(first["key"]) >= 32 and first["key"] == second["key"] and first["env"] == "production"
    # Whatever is loaded this early keeps the settings from before there was a key: nothing that signs or answers may be among it.
    assert set(second["loaded"]) == {"app.config", "app.db", "app.models", "app.serve", "app.services", "app.services.database_ready", "app.services.signing_key"}
    assert _start(_env(tmp_path, MARGIN_SECRET_KEY="k" * 40))["key"] == "k" * 40


def test_it_serves(tmp_path):
    with socket.socket() as s:  # a free port: another run of these tests may be under way
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, "-m", "app.serve"], cwd=serve.HERE, env=_env(tmp_path, MARGIN_API_PORT=str(port)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(150):
            try:
                assert httpx.get(f"http://127.0.0.1:{port}/api/live", trust_env=False).json()["ok"]
                break
            except httpx.TransportError:
                assert p.poll() is None, p.stdout.read()[-1500:]
                time.sleep(0.2)
        else:
            raise AssertionError("no answer after 30 seconds")
    finally:
        p.terminate()
        said = p.communicate(timeout=20)[0]
    assert "Application shutdown complete." in said and p.returncode in (0, -signal.SIGTERM), said[-1500:]


def test_the_control_center_shows_margins_own_memory_and_not_the_machines(tmp_path):
    """A hosting platform gives MARGIN a small part of a big machine; what the whole machine has says nothing about it."""
    from app.routers.admin import own_share
    for name, text in {"memory.max": "536870912\n", "memory.current": "314572800\n", "memory.stat": "anon 1\ninactive_file 104857600\nactive_file 5\n"}.items():
        (tmp_path / name).write_text(text)
    assert own_share(str(tmp_path)) == {"memory_mb": 200, "memory_of_mb": 512}  # files kept at hand don't count as used
    (tmp_path / "memory.max").write_text("max\n")  # no limit of its own: the machine is all there is
    assert own_share(str(tmp_path))["memory_of_mb"] > 512 and own_share(str(tmp_path / "nothing"))["memory_mb"] > 0
