"""The person's own model: addresses, how much it can hold, and a server that is not llama.cpp."""
import http.server
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

os.environ["ACADEMIC_AUDIT_HOME"] = tempfile.mkdtemp(prefix="aa-test-")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine as e
import words

assert e.local_address("127.0.0.1:8093") == "http://127.0.0.1:8093"
assert e.local_address(" http://192.168.1.20:1234/v1/ ") == "http://192.168.1.20:1234"
assert e.local_address("100.101.102.103:8093") and e.local_address("[::1]:8093") == "http://[::1]:8093"
assert e.local_address("") == ""
for bad, key in (("8.8.8.8:80", "not_private"), ("http://1.1.1.1/v1", "not_private"), ("nobody.invalid:80", "bad_address")):
    try:
        e.local_address(bad)
        raise AssertionError(bad)
    except e.Failed as x:
        assert x.key == key and x.key in words.W, (bad, x.key)

KIND, CTX = "llama", 16384


class Fake(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def say(self, d, code=200):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        answers = {"/v1/models": {"data": [{"id": "text-embed-x"}, {"id": "big"}, {"id": "small"}]}}
        if KIND == "llama":
            answers["/props"] = {"default_generation_settings": {"n_ctx": CTX}, "modalities": {"vision": True}}
        if KIND == "studio":
            answers["/api/v0/models"] = {"data": [{"id": "big", "type": "vlm", "loaded_context_length": CTX}]}
        if KIND == "ollama":
            answers["/api/ps"] = {"models": [{"name": "big", "context_length": CTX}]}
        self.say(answers.get(self.path, {}), 200 if self.path in answers else 404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/show" and KIND == "ollama":
            return self.say({"capabilities": ["completion", "vision"]})
        if self.path != "/v1/chat/completions":
            return self.say({}, 404)
        assert "Authorization" not in self.headers
        self.send_response(200)
        self.end_headers()
        for t in ("O", "K"):
            self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": t}}], "m": body["model"]}).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
e.save_settings({"local_url": f"127.0.0.1:{srv.server_port}"})
for KIND in ("llama", "studio", "ollama"):
    for CTX, depth in ((16384, "parts"), (131072, "proofreader"), (262144, "whole")):
        s = e.local_server()
        assert (s["model"], s["context"], s["sees"]) == ("big", CTX, True), (KIND, s)
        assert s["models"] == ["big", "small"] and e.local_depth(s) == depth and "local_" + depth in words.W
KIND = "unknown"
assert e.local_server()["context"] == 8192 and not e.local_server()["sees"]
assert e.ask_local("hello", e.Runner()) == "OK" and e.local_state(e.Runner())["model"] == "big"
e.save_settings({**e.load_settings(), "local_model": "small"})
assert e.local_server()["model"] == "small"
srv.shutdown()
srv.server_close()
assert e.local_server() is None

# a model that takes the last memory is stopped, said, and not started again
if sys.platform == "linux":
    e.LOCAL = (f"http://127.0.0.1:{srv.server_port}",)             # nobody there any more
    e.save_settings({"local_start": [sys.executable, "-c", "import time; time.sleep(60)"]})
    e.memory_left = lambda: 500
    for _ in range(2):
        try:
            e.start_local(e.Runner())
            raise AssertionError("not stopped")
        except e.Failed as x:
            assert x.key == "local_memory"
    assert e._started[0].poll() is not None
    e.stop_local()
    (Path(e.home()) / "c").mkdir()
    (Path(e.home()) / "c/paper_text.json").write_text(json.dumps({"parts": [{"where": "x", "text": "word " * 90}]}))
    rep = {"items": [{"kind": "copied_block"}], "unchecked": []}
    e.local_review(Path(e.home()) / "c", rep, "English", e.Runner(), print)
    assert rep["unchecked"] == ["local_memory"] and rep["coverage"][-1]["state"] == "failed" and rep["items"]
    e.stop_local()
print("ok")
