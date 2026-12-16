import os
import sys
import types
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'serve')))
import router


@pytest.fixture
def dummy_messages():
    return [{"role": "user", "content": "Hello"}]

@patch("router.requests.post")
def test_router_disabled(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "0")
    monkeypatch.setenv("ROUTER_API_KEY", "dummy")
    
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"choices": [{"message": {"content": "Local response"}}]}
    mock_post.return_value = mock_resp
    
    res = router.route_request(dummy_messages)
    assert res["source"] == "local"
    assert res["text"] == "Local response"
    assert mock_post.call_count == 1
    assert "127.0.0.1" in mock_post.call_args[0][0]

@patch("router.requests.post")
def test_router_enabled_no_key(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.delenv("ROUTER_API_KEY", raising=False)
    
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"choices": [{"message": {"content": "Local res"}}]}
    mock_post.return_value = mock_resp
    
    res = router.route_request(dummy_messages)
    assert res["source"] == "local"
    assert mock_post.call_count == 1
    assert "127.0.0.1" in mock_post.call_args[0][0]

class _Block:
    def __init__(self, type_, text=""):
        self.type = type_
        self.text = text


class _Response:
    def __init__(self, blocks, stop_reason="end_turn"):
        self.content = blocks
        self.stop_reason = stop_reason


def _fake_anthropic(monkeypatch, response=None, error=None):
    """Install a stand-in 'anthropic' module so tests need neither the SDK nor the network."""
    calls = {}

    class _Messages:
        def create(self, **kwargs):
            calls["request"] = kwargs
            if error:
                raise error
            return response

    class _Client:
        def __init__(self, **kwargs):
            calls["client"] = kwargs
            self.messages = _Messages()

    fake = types.ModuleType("anthropic")
    fake.Anthropic = _Client
    monkeypatch.setitem(sys.modules, "anthropic", fake)
    return calls


def _local_ok(text):
    resp = MagicMock()
    resp.json.return_value = {"choices": [{"message": {"content": text}}]}
    return resp


@patch("router.requests.post")
def test_router_enabled_with_key(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "valid-key")
    calls = _fake_anthropic(monkeypatch, _Response([_Block("thinking"), _Block("text", "Cloud response")]))

    res = router.route_request(dummy_messages)
    assert res["source"] == "cloud"
    assert res["text"] == "Cloud response"
    assert mock_post.call_count == 0
    assert calls["client"]["api_key"] == "valid-key"
    assert calls["request"]["model"] == "claude-haiku-5-5"
    assert calls["request"]["max_tokens"] >= 4096
    assert "temperature" not in calls["request"]


@patch("router.requests.post")
def test_router_cloud_moves_system_messages_to_system_field(mock_post, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "valid-key")
    calls = _fake_anthropic(monkeypatch, _Response([_Block("text", "ok")]))

    router.route_request([{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Hi"}])
    assert calls["request"]["system"] == "Be brief."
    assert calls["request"]["messages"] == [{"role": "user", "content": "Hi"}]


@patch("router.requests.post")
def test_router_fallback(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "invalid-key")
    _fake_anthropic(monkeypatch, error=RuntimeError("Unauthorized"))
    mock_post.return_value = _local_ok("Fallback local response")

    res = router.route_request(dummy_messages)
    assert res["source"] == "local"
    assert res["text"] == "Fallback local response"
    assert mock_post.call_count == 1


@patch("router.requests.post")
def test_router_refusal_falls_back_to_local(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "valid-key")
    _fake_anthropic(monkeypatch, _Response([], stop_reason="refusal"))
    mock_post.return_value = _local_ok("local after refusal")

    res = router.route_request(dummy_messages)
    assert res["source"] == "local"
    assert res["text"] == "local after refusal"


@patch("router.requests.post")
def test_router_without_sdk_falls_back_to_local(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "valid-key")
    monkeypatch.setitem(sys.modules, "anthropic", None)  # import anthropic -> ImportError
    mock_post.return_value = _local_ok("local, no sdk")

    res = router.route_request(dummy_messages)
    assert res["source"] == "local"
    assert res["text"] == "local, no sdk"


@patch("router.requests.post")
def test_local_request_sends_llama_api_key(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "0")
    monkeypatch.setenv("LLAMA_API_KEY", "lan-key")
    mock_post.return_value = _local_ok("hi")

    router.route_request(dummy_messages)
    assert mock_post.call_args.kwargs["headers"] == {"Authorization": "Bearer lan-key"}


@patch("router.requests.post")
def test_local_request_without_key_sends_no_auth(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "0")
    monkeypatch.delenv("LLAMA_API_KEY", raising=False)
    mock_post.return_value = _local_ok("hi")

    router.route_request(dummy_messages)
    assert mock_post.call_args.kwargs["headers"] == {}
