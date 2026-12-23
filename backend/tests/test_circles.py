"""A model that repeats itself is stopped; one that doesn't is left alone."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from app.llm.base import in_circles
from app.llm.ollama import OllamaProvider

SAME = '{"quote": "I still use my knuckle.", "observation": "The sentence is short.", "suggestion": ""}, '
REPORTS = sorted((Path(__file__).parents[2] / "frontend/src/examples").glob("*.json"))


def test_circles_are_noticed():
    start = '{"line_comments": [{"quote": "The rule was local.", "observation": "This is where the essay turns.", "suggestion": ""}, '
    assert not in_circles(start) and not in_circles(start + SAME * 2)
    assert in_circles(start + SAME * 4) and in_circles(start + SAME * 9 + SAME[:50])
    assert in_circles('{"verdict": "' + "It is good and " * 40) and in_circles("ha" * 200) and in_circles(start + "x" * 700 + SAME * 5)
    assert not in_circles("") and not in_circles("a") and not in_circles("ha" * 30)


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.stem)
def test_a_real_report_is_never_taken_for_circles(path):
    whole = json.dumps(json.loads(path.read_text()), ensure_ascii=False)
    assert len(whole) > 5000 and not any(in_circles(whole[:i]) for i in range(0, len(whole), 40))


def test_the_local_model_is_stopped_and_what_it_finished_stays(monkeypatch):
    class Ollama(BaseHTTPRequestHandler):
        sent, answer = 0, ""

        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.end_headers()
            try:
                for i in range(0, len(self.answer), 5):
                    self.wfile.write(json.dumps({"message": {"content": self.answer[i:i + 5]}, "done": False}).encode() + b"\n")
                    Ollama.sent += 1
                self.wfile.write(json.dumps({"message": {"content": ""}, "done": True, "done_reason": "stop", "eval_count": 9}).encode() + b"\n")
            except OSError:  # MARGIN has hung up
                pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Ollama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    p = OllamaProvider()
    monkeypatch.setattr(p, "base_url", f"http://127.0.0.1:{server.server_port}")

    def ask(answer, **kw):
        Ollama.answer, Ollama.sent = answer, 0
        return asyncio.run(p.generate("s", "u", model="m", **kw))
    try:
        r = ask('{"line_comments": [' + SAME * 40_000, json_schema={"type": "object"})
        assert r.raw["done_reason"] == "stuck" and Ollama.sent < 200_000 and json.loads(r.text)["line_comments"][0]["quote"] == "I still use my knuckle."
        r = ask('{"ok": true}', json_schema={"type": "object"})
        assert json.loads(r.text) == {"ok": True} and r.raw["done_reason"] == "stop" and r.output_tokens == 9
    finally:
        server.shutdown()
        server.server_close()
