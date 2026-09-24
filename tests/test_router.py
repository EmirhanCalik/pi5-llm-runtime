import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'serve')))
import router


def test_router_disabled(monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "0")
    monkeypatch.setenv("ROUTER_API_KEY", "dummy")
    res = router.route_request("Hello")
    assert res["source"] == "local"

def test_router_enabled_no_key(monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.delenv("ROUTER_API_KEY", raising=False)
    res = router.route_request("Hello")
    assert res["source"] == "local"

def test_router_enabled_with_key(monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "valid-key")
    res = router.route_request("Hello")
    assert res["source"] == "cloud"

def test_router_fallback(monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "1")
    monkeypatch.setenv("ROUTER_API_KEY", "mock-invalid-key")
    res = router.route_request("Hello")
    assert res["source"] == "local"
