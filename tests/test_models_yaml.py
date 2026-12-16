"""Checks for bench/models.yaml: every entry must be downloadable and verifiable."""

import os
import re

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_YAML = os.path.join(ROOT, "bench", "models.yaml")
THIRD_PARTY = os.path.join(ROOT, "THIRD_PARTY.md")

# Pi 5 has 16 GB; keep room for the OS and the KV cache.
MAX_RUNNABLE_MB = 14 * 1024


def load_models():
    with open(MODELS_YAML, encoding="utf-8") as f:
        return yaml.safe_load(f)["models"]


MODELS = load_models()


def test_list_not_empty():
    assert len(MODELS) >= 2


def test_names_unique():
    names = [m["name"] for m in MODELS]
    assert len(names) == len(set(names))


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m["name"])
def test_required_fields(model):
    for key in ("name", "url", "quant", "size_mb", "sha256"):
        assert key in model, f"{model.get('name')}: missing {key}"
    assert isinstance(model["size_mb"], int) and model["size_mb"] > 0


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m["name"])
def test_sha256_format(model):
    assert re.fullmatch(r"[0-9a-f]{64}", model["sha256"]), model["name"]


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m["name"])
def test_url_is_huggingface_gguf(model):
    assert model["url"].startswith("https://huggingface.co/")
    assert "/resolve/" in model["url"]
    assert model["url"].endswith(".gguf")


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m["name"])
def test_name_is_safe_filename(model):
    # download_model.py saves to <out_dir>/<name>.gguf
    assert re.fullmatch(r"[A-Za-z0-9._-]+", model["name"]), model["name"]


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m["name"])
def test_runnable_models_fit_in_ram(model):
    if model.get("skip"):
        return
    assert model["size_mb"] <= MAX_RUNNABLE_MB, (
        f"{model['name']} is {model['size_mb']} MB; mark it skip: too_large"
    )


def test_smallest_runnable_model_is_the_smoke_model():
    # download_model.py and install.sh fetch only the smallest model by default.
    runnable = [m for m in MODELS if not m.get("skip")]
    smallest = min(runnable, key=lambda m: m["size_mb"])
    assert smallest["name"] == "TinyLlama-1.1B"


def test_every_model_has_a_license_entry():
    with open(THIRD_PARTY, encoding="utf-8") as f:
        text = f.read()
    section = text.split("## Benchmark modelleri", 1)
    assert len(section) == 2, "THIRD_PARTY.md has no model license section"
    for m in MODELS:
        repo = m["url"].split("https://huggingface.co/", 1)[1].split("/resolve/", 1)[0]
        assert repo in section[1], f"{m['name']}: {repo} not listed in THIRD_PARTY.md"
