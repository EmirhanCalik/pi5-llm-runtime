import os

import requests

# Bulut yolu yalnizca ROUTER_ENABLED=1 ve ROUTER_API_KEY varken kullanilir.
# claude-3-haiku-20240307 2026-04-20'de kullanimdan kalkti; yerine gecen guncel Haiku.
CLOUD_MODEL = "claude-haiku-5-5"
# Haiku 5.5'te dusunme varsayilan olarak acik ve max_tokens'tan pay alir; dusuk deger cevabi keser.
CLOUD_MAX_TOKENS = 16000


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
    headers = {}
    # Servis LAN modunda (--lan) kuruluysa yerel sunucu da API anahtari ister.
    local_key = os.environ.get("LLAMA_API_KEY", "")
    if local_key:
        headers["Authorization"] = f"Bearer {local_key}"
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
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

    # Istege bagli bagimlilik: yalnizca router acikken gerekir (pip install anthropic).
    # Kurulu degilse ImportError route_request'te yakalanir ve yerel modele dusulur.
    import anthropic

    system_prompt = ""
    cloud_messages = []
    for m in messages:
        if m["role"] == "system":
            system_prompt += m["content"] + "\n"
        else:
            cloud_messages.append({"role": m["role"], "content": m["content"]})

    request = {
        "model": CLOUD_MODEL,
        "max_tokens": CLOUD_MAX_TOKENS,
        "messages": cloud_messages,
    }
    if system_prompt:
        request["system"] = system_prompt.strip()

    client = anthropic.Anthropic(api_key=api_key, timeout=60.0)
    response = client.messages.create(**request)

    if response.stop_reason == "refusal":
        raise RuntimeError("Cloud model declined the request (stop_reason=refusal)")
    text = "".join(block.text for block in response.content if block.type == "text")
    if not text:
        raise RuntimeError(f"Cloud response had no text (stop_reason={response.stop_reason})")
    return {
        "source": "cloud",
        "status": "success",
        "text": text,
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
