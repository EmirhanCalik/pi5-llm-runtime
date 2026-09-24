import os
import sys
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

@patch("router.requests.post")
def test_router_enabled_with_key(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "valid-key")
    
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"content": [{"text": "Cloud response"}]}
    mock_post.return_value = mock_resp
    
    res = router.route_request(dummy_messages)
    assert res["source"] == "cloud"
    assert res["text"] == "Cloud response"
    assert mock_post.call_count == 1
    assert "anthropic" in mock_post.call_args[0][0]

@patch("router.requests.post")
def test_router_fallback(mock_post, dummy_messages, monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "invalid-key")
    
    import requests
    
    def side_effect(*args, **kwargs):
        if "anthropic" in args[0]:
            resp = MagicMock()
            resp.raise_for_status.side_effect = requests.RequestException("Unauthorized")
            return resp
        else:
            resp = MagicMock()
            resp.json.return_value = {"choices": [{"message": {"content": "Fallback local response"}}]}
            return resp
            
    mock_post.side_effect = side_effect
    
    res = router.route_request(dummy_messages)
    assert res["source"] == "local"
    assert res["text"] == "Fallback local response"
    assert mock_post.call_count == 2
