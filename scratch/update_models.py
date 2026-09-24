import requests
import yaml
import os

candidates = [
    {
        "name": "TinyLlama-1.1B",
        "repo": "TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF",
        "filename": "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf",
        "quant": "Q4_K_M"
    },
    {
        "name": "Qwen1.5-1.8B",
        "repo": "Qwen/Qwen1.5-1.8B-Chat-GGUF",
        "filename": "qwen1_5-1_8b-chat-q4_k_m.gguf",
        "quant": "Q4_K_M"
    },
    {
        "name": "Llama-3-8B-Instruct",
        "repo": "QuantFactory/Meta-Llama-3-8B-Instruct-GGUF",
        "filename": "Meta-Llama-3-8B-Instruct.Q4_K_M.gguf",
        "quant": "Q4_K_M"
    },
    {
        "name": "gpt-oss-20b",
        "repo": "unsloth/gpt-oss-20b-GGUF",
        "filename": "gpt-oss-20b-Q4_K_M.gguf",
        "quant": "Q4_K_M"
    },
    {
        "name": "Qwen3-30B-A3B",
        "repo": "unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF",
        "filename": "Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf",
        "quant": "Q4_K_M"
    }
]

models = []

for c in candidates:
    url = f"https://huggingface.co/{c['repo']}/raw/main/{c['filename']}"
    r = requests.get(url)
    
    if r.status_code != 200:
        print(f"Failed to fetch LFS pointer for {c['name']} (status {r.status_code})")
        # Try alternate quantization or skip
        continue
        
    text = r.text
    size = None
    sha256 = None
    for line in text.split("\n"):
        if line.startswith("size "):
            size = int(line.split(" ")[1])
        elif line.startswith("oid sha256:"):
            sha256 = line.split(":")[1].strip()
            
    if size and sha256:
        size_mb = size // (1024 * 1024)
        dl_url = f"https://huggingface.co/{c['repo']}/resolve/main/{c['filename']}"
        
        skip = False
        if size_mb > 14000: # Over 14GB is too large for Pi 5 16GB
            skip = "too_large"
            
        models.append({
            "name": c["name"],
            "url": dl_url,
            "quant": c["quant"],
            "size_mb": size_mb,
            "sha256": sha256,
            "skip": skip
        })
        print(f"Added {c['name']}: {size_mb} MB, sha256: {sha256[:8]}...")
    else:
        print(f"Failed to parse LFS for {c['name']}")

with open("bench/models.yaml", "w", encoding="utf-8") as f:
    yaml.dump({"models": models}, f, sort_keys=False, allow_unicode=True)

print("bench/models.yaml updated.")
