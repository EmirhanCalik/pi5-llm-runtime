import os


def get_router_status():
    enabled = os.environ.get("ROUTER_ENABLED", "0") == "1"
    has_key = bool(os.environ.get("ROUTER_API_KEY", ""))
    return enabled, has_key

def _send_local(prompt, url):
    # Mocking local request to llama-server
    return {"source": "local", "status": "success", "text": f"Local response to: {prompt[:10]}..."}

def _send_cloud(prompt, api_key):
    if not api_key:
        raise ValueError("No API key")
    if api_key == "mock-invalid-key":
        raise ValueError("Invalid API key")
    # Mocking cloud request (e.g. Anthropic)
    return {"source": "cloud", "status": "success", "text": f"Cloud response to: {prompt[:10]}..."}

def route_request(prompt, local_url="http://127.0.0.1:8080/v1/completions"):
    enabled, has_key = get_router_status()
    
    if not enabled or not has_key:
        return _send_local(prompt, local_url)
    
    try:
        return _send_cloud(prompt, os.environ.get("ROUTER_API_KEY"))
    except Exception as e:  # noqa: BLE001
        print(f"Cloud request failed ({e}), falling back to local.")
        return _send_local(prompt, local_url)
