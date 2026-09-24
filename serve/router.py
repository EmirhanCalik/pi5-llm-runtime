import os

import requests


def get_router_status():
    enabled = os.environ.get("ROUTER_ENABLED", "0") == "1"
    has_key = bool(os.environ.get("ROUTER_API_KEY", ""))
    return enabled, has_key

def _send_local(messages, url):
    payload = {
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 512
    }
    try:
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return {
            "source": "local",
            "status": "success",
            "text": data["choices"][0]["message"]["content"]
        }
    except requests.RequestException as e:
        return {"source": "local", "status": "error", "text": str(e)}

def _send_cloud(messages, api_key):
    if not api_key:
        raise ValueError("No API key")
        
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json"
    }
    
    # Adapt simple messages format to Anthropic
    anthropic_messages = []
    system_prompt = ""
    for m in messages:
        if m["role"] == "system":
            system_prompt += m["content"] + "\n"
        else:
            anthropic_messages.append({"role": m["role"], "content": m["content"]})
            
    payload = {
        "model": "claude-3-haiku-20240307",
        "max_tokens": 512,
        "messages": anthropic_messages
    }
    
    if system_prompt:
        payload["system"] = system_prompt.strip()
        
    response = requests.post(url, headers=headers, json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()
    return {
        "source": "cloud",
        "status": "success",
        "text": data["content"][0]["text"]
    }

def route_request(messages, local_url="http://127.0.0.1:8080/v1/chat/completions"):
    enabled, has_key = get_router_status()
    
    if not enabled or not has_key:
        return _send_local(messages, local_url)
    
    try:
        return _send_cloud(messages, os.environ.get("ROUTER_API_KEY"))
    except Exception as e:  # noqa: BLE001
        print(f"Cloud request failed ({e}), falling back to local.")
        return _send_local(messages, local_url)
