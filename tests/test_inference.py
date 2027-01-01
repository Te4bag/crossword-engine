"""Network-free checks for the transport boundary and raw timing probe."""
import io
import json

import pytest

from crossword import inference
from crossword.storage import Settings
from tools import probe_nvidia


def test_transport_normalizes_only_answer_and_usage(monkeypatch):
    class StubConnection:
        def __init__(self, host, port, timeout):
            assert (host, timeout) == ("provider.example", 90)

        def request(self, method, url, body, headers):
            assert (method, url) == ("POST", "/v1/chat/completions")
            assert json.loads(body)["model"] == "requested"

        def getresponse(self):
            response = io.BytesIO(json.dumps({
                "choices": [{"message": {"content": "GOLD"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 3},
            }).encode())
            response.status = 200
            return response

        def close(self):
            pass

    monkeypatch.setattr(inference, "HTTPSConnection", StubConnection)
    settings = Settings(api_key="test-only", model="requested", base_url="https://provider.example/v1")
    actual = inference.complete(settings, "requested", [], {})
    assert actual == inference.Completion("GOLD", "stop", 12, 3)


def test_unsupported_provider_never_reuses_nvidia_key():
    with pytest.raises(ValueError, match="Unknown provider"):
        Settings.load("unknown")


def test_explicit_provider_requires_its_own_model_endpoint_and_key(monkeypatch):
    from crossword import pilot

    monkeypatch.setenv("LLM_API_KEY", "default-test")
    monkeypatch.setenv("ALT_BASE_URL", "https://example.org/v1")
    monkeypatch.setenv("ALT_MODEL", "approved")
    monkeypatch.setenv("ALT_API_KEY", "default-test")
    with pytest.raises(ValueError, match="reuse"):
        Settings.load("alt")
    monkeypatch.setenv("ALT_API_KEY", "alternate-test")
    assert Settings.load("alt").base_url == "https://example.org/v1"
    with pytest.raises(ValueError, match="match provider"):
        pilot.run("different", False, provider="alt")


def test_groq_requires_explicit_model_and_uses_official_host(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-only")
    monkeypatch.setenv("GROQ_BASE_URL", "https://example.org/")
    monkeypatch.setenv("GROQ_MODEL", "")
    with pytest.raises(ValueError, match="incomplete"):
        Settings.load("groq")
    config = Settings.load("groq", requested_model="explicit")
    assert config.model == "explicit"
    assert config.base_url == "https://api.groq.com/openai/v1"


@pytest.mark.parametrize("model, expected_options", [
    (probe_nvidia.GLM, {"seed": 0}),
    (probe_nvidia.CONTROL, {"seed": 42, "parallel_tool_calls": True,
                            "chat_template_kwargs": {"enable_thinking": True}}),
    (probe_nvidia.QWEN, {"chat_template_kwargs": {"enable_thinking": False}}),
    (probe_nvidia.GEMMA, {}),
])
def test_nvidia_greeting_keeps_options_model_specific(model, expected_options):
    payload = probe_nvidia.greeting(model)
    assert payload.pop("messages") == [{"role": "user", "content": 'Reply with only "Hello"'}]
    is_control = model == probe_nvidia.CONTROL
    assert payload == dict(model=model, stream=True, max_tokens=1024,
                           temperature=1 if is_control else .5, top_p=.95 if is_control else 1,
                           **expected_options)


@pytest.mark.parametrize("timeout", [True, False])
def test_probe_separates_headers_first_token_answer_and_completion(monkeypatch, capsys, timeout):
    class FakeSocket:
        def settimeout(self, seconds):
            assert 0 < seconds <= 240

        def connect(self, addr):
            pass

        def version(self):
            return "TLSv1.3"

    class TLS:
        def wrap_socket(self, sock, server_hostname):
            assert server_hostname == "integrate.api.nvidia.com"
            return sock

    class Connection:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, method, path, body, headers):
            data = json.loads(body)
            assert data["stream"] is True
            assert data["messages"][0]["content"][0]["text"] == 'Reply with only "Hello"'
            assert headers["Accept"] == "text/event-stream"

        def getresponse(self):
            if timeout:
                raise TimeoutError
            response = io.BytesIO(
                b'data: {"choices":[{"delta":{"role":"assistant"}}]}\n\n'
                b'data: {"choices":[{"delta":{"reasoning_content":"private-test"}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"Hel"}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"lo"},"finish_reason":"stop"}]}\n\n'
                b'data: [DONE]\n')
            response.status = 200
            response.getheader = {"x-ratelimit-limit-requests": "30",
                                  "retry-after": "private-test"}.get
            return response

        def close(self):
            pass

    monkeypatch.setattr(probe_nvidia.ssl, "create_default_context", TLS)
    monkeypatch.setattr(probe_nvidia.socket, "getaddrinfo",
                        lambda *a, **k: [(probe_nvidia.socket.AF_INET, 1, 0, "", ())])
    monkeypatch.setattr(probe_nvidia.socket, "socket", lambda *a: FakeSocket())
    monkeypatch.setattr(probe_nvidia.http.client, "HTTPSConnection", Connection)
    monkeypatch.setattr(probe_nvidia.time, "monotonic", iter(range(100)).__next__)
    result = probe_nvidia.probe(probe_nvidia.MINIMAX, "secret-test")
    output = capsys.readouterr().out + json.dumps(result)
    assert "secret-test" not in output and "private-test" not in output
    if timeout:
        assert result["stage"] == "headers"
        assert result["headers_s"] is result["first_token_s"] is result["completed_s"] is None
        assert not result["match"]
    else:
        assert result["response"] == {"x-ratelimit-limit-requests": 30}
        assert result["match"]
        assert result["connected_s"] < result["headers_s"] < result["first_event_s"]
        assert result["first_event_s"] < result["first_token_s"] < result["first_answer_s"]
        assert result["first_answer_s"] < result["completed_s"]
