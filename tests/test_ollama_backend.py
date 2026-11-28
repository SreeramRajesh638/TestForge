"""Tests for the Ollama backend against a stand-in server speaking Ollama's
/api/chat protocol (no real model needed)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from testforge.config import Config
from testforge.llm import LLMError, OllamaClient
from testforge.models import GeneratedTests, TestPlan
from testforge.orchestrator import Orchestrator

SIGN_SRC = '''
def sign(x: int) -> int:
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0
'''

PLAN = {"cases": [{"target": "sign", "category": "boundary", "description": "zero",
                   "inputs": "0", "expected": "0"}]}
FIRST_TESTS = "from sign import sign\n\ndef test_positive():\n    assert sign(5) == 1\n"
REFINED = ("from sign import sign\n\ndef test_zero():\n    assert sign(0) == 0\n\n"
           "def test_negative():\n    assert sign(-1) == -1\n\ndef test_one():\n    assert sign(1) == 1\n")


class FakeOllama(BaseHTTPRequestHandler):
    requests: list[dict] = []
    break_first_reply = False
    repeat_aborts = 0

    def log_message(self, *args):  # keep test output quiet
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllama.requests.append(body)
        if body["model"] == "missing-model":
            self._send(404, {"error": f"model '{body['model']}' not found"})
            return
        if body["model"] == "loopy" and FakeOllama.repeat_aborts > 0:
            FakeOllama.repeat_aborts -= 1
            self._send(500, {"error": "prediction aborted, token repeat limit reached"})
            return
        if body["model"] == "runaway" and FakeOllama.repeat_aborts > 0:
            FakeOllama.repeat_aborts -= 1  # reply cut off at num_predict
            self._send(200, {"message": {"role": "assistant", "content": '{"code": "x' + " " * 50},
                             "done_reason": "length", "prompt_eval_count": 100, "eval_count": 4096})
            return
        title = body["format"].get("title")
        if FakeOllama.break_first_reply:
            FakeOllama.break_first_reply = False
            content = '{"code": 42}'  # wrong type -> client must retry
        elif title == "TestPlan":
            content = json.dumps(PLAN)
        elif title == "RefinedTests":
            content = json.dumps({"code": REFINED, "equivalent_mutant_ids": [], "notes": "more"})
        else:
            content = json.dumps({"code": FIRST_TESTS, "notes": "first draft"})
        self._send(200, {"message": {"role": "assistant", "content": content},
                         "prompt_eval_count": 100, "eval_count": 20})

    def _send(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture
def server():
    FakeOllama.requests = []
    FakeOllama.break_first_reply = False
    FakeOllama.repeat_aborts = 0
    httpd =HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def test_request_uses_schema_and_deterministic_options(server):
    client = OllamaClient(model="tiny", host=server, num_ctx=4096)
    plan = client.complete("planner", "sys", "prompt", TestPlan)
    assert plan.cases[0].target == "sign"
    req = FakeOllama.requests[0]
    assert req["model"] == "tiny" and req["stream"] is False
    assert req["format"]["title"] == "TestPlan"
    assert req["options"] == {"temperature": 0, "num_ctx": 4096, "num_predict": 4096}
    assert req["messages"][0]["role"] == "system"
    assert client.usage.input_tokens == 100 and client.usage.output_tokens == 20


def test_invalid_reply_is_retried_with_the_error(server):
    FakeOllama.break_first_reply = True
    client = OllamaClient(model="tiny", host=server)
    out = client.complete("writer", "sys", "prompt", GeneratedTests)
    assert out.code == FIRST_TESTS
    retry = FakeOllama.requests[1]["messages"]
    assert "did not match the required JSON schema" in retry[-1]["content"]


def test_repetition_abort_is_retried_with_penalty(server):
    FakeOllama.repeat_aborts = 1
    out = OllamaClient(model="loopy", host=server).complete("writer", "sys", "prompt", GeneratedTests)
    assert out.code == FIRST_TESTS
    retry = FakeOllama.requests[1]["options"]
    assert retry["temperature"] > 0 and retry["repeat_penalty"] > 1 and "seed" in retry


def test_reply_cut_off_at_cap_is_retried_with_penalty(server):
    FakeOllama.repeat_aborts = 1
    client = OllamaClient(model="runaway", host=server)
    out = client.complete("fixer", "sys", "prompt", GeneratedTests)
    assert out.code == FIRST_TESTS
    assert FakeOllama.requests[0]["options"]["num_predict"] == 4096
    assert FakeOllama.requests[1]["options"]["repeat_penalty"] > 1
    assert client.usage.output_tokens == 4096 + 20  # the cut-off reply still counts


def test_repetition_gives_up_after_two_retries(server):
    FakeOllama.repeat_aborts = 99
    with pytest.raises(LLMError, match="kept repeating"):
        OllamaClient(model="loopy", host=server).complete("writer", "sys", "prompt", GeneratedTests)
    assert len(FakeOllama.requests) == 3


def test_missing_model_gives_pull_hint(server):
    with pytest.raises(LLMError, match="ollama pull missing-model"):
        OllamaClient(model="missing-model", host=server).complete("planner", "s", "p", TestPlan)


def test_unreachable_server_gives_clear_error():
    with pytest.raises(LLMError, match="Is Ollama running"):
        OllamaClient(host="http://127.0.0.1:9", timeout_s=5).complete("planner", "s", "p", TestPlan)


def test_full_pipeline_on_ollama_backend(server, tmp_path):
    module = tmp_path / "sign.py"
    module.write_text(SIGN_SRC)
    cfg = Config(llm="ollama", model="tiny", ollama_host=server, max_refine_iterations=2)
    report = Orchestrator(cfg).run(str(module))
    first, last = report.iterations[0], report.iterations[-1]
    assert last.mutation_score > first.mutation_score
    assert last.tests_passing == last.tests_total == 4
    assert report.cost_usd == 0.0 and report.config["model"] == "tiny"


def test_default_context_window_depends_on_model():
    assert Config(llm="ollama").model == "qwen2.5-coder:7b"                 # default model
    assert Config(llm="ollama").num_ctx == 4096                             # fits a 4 GB GPU
    assert Config(llm="ollama", model="qwen2.5-coder:3b").num_ctx == 8192
    assert Config(llm="ollama", model="qwen2.5-coder:7b", num_ctx=8192).num_ctx == 8192  # explicit wins


def test_cli_leaves_context_window_to_the_config(monkeypatch):
    from testforge import cli
    seen = {}

    class FakeOrchestrator:
        def __init__(self, cfg, on_event=None):
            seen["num_ctx"] = cfg.num_ctx

        def run(self, module):
            raise LLMError("stop here")

    monkeypatch.setattr(cli, "Orchestrator", FakeOrchestrator)
    cli.main(["generate", "x.py", "--llm", "ollama", "--model", "qwen2.5-coder:7b"])
    assert seen["num_ctx"] == 4096
    cli.main(["generate", "x.py", "--llm", "ollama", "--model", "qwen2.5-coder:7b", "--num-ctx", "6000"])
    assert seen["num_ctx"] == 6000


def test_client_picks_context_window_by_model():
    assert OllamaClient().num_ctx == 4096                                   # 7b default
    assert OllamaClient(model="qwen2.5-coder:3b").num_ctx == 8192
    assert OllamaClient(num_ctx=6000).num_ctx == 6000
