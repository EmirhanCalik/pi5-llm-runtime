#!/usr/bin/env bash
# tests/integration/run_integration.sh
# GERÇEK llama.cpp çıktısına karşı bench/serve kodunu sınar (x86 CI, Pi DEĞİL).
# Buradaki hız rakamları Pi sonucu değildir, hiçbir yerde sonuç olarak yayınlanmaz.
# Beklenen ortam: runtime/build-native/bin/ derlenmiş, models/ içinde TinyLlama,
# PATH'in başında sahte (sağlıklı) vcgencmd, HOT_VCGENCMD_DIR sıcak sahte vcgencmd dizini.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BIN="$ROOT/runtime/build-native/bin"
export LD_LIBRARY_PATH="$BIN:${LD_LIBRARY_PATH:-}"
OUT="${INTEGRATION_OUT:-$ROOT/integration-out}"
MODEL_NAME="TinyLlama-1.1B"
MODEL="$ROOT/models/$MODEL_NAME.gguf"
HOT_BIN="${HOT_VCGENCMD_DIR:-}"

mkdir -p "$OUT"
export PI5_RESULTS_DIR="$OUT/results"
mkdir -p "$PI5_RESULTS_DIR"

fail() {
    echo "INTEGRATION FAIL: $*" >&2
    exit 1
}

for b in llama-bench llama-perplexity llama-completion llama-server; do
    [ -x "$BIN/$b" ] || fail "$BIN/$b yok"
done
[ -f "$MODEL" ] || fail "model yok: $MODEL"
command -v vcgencmd >/dev/null || fail "sahte vcgencmd PATH'te değil"

echo "=== (a) bench/run.py gerçek llama-bench çıktısı ==="
python3 "$ROOT/bench/run.py" --yes --reps 1
python3 - "$PI5_RESULTS_DIR" <<'PY'
import glob
import json
import sys

d = sys.argv[1]
raws = sorted(glob.glob(d + "/raw/run_*.json"))
assert raws, "raw run_*.json oluşmadı"
with open(raws[-1], encoding="utf-8") as f:
    data = json.load(f)
rows = data["results"]
assert rows, "sonuç satırı yok"
for r in rows:
    assert "aborted" not in r["status"], r["status"]
    assert r["data"], "ayrıştırılmış veri boş (parse_error?)"
    for v in r["data"].values():
        float(v["pp_tok_s"])
        float(v["tg_tok_s"])
with open(d + "/SUMMARY.md", encoding="utf-8") as f:
    summary = f.read()
assert "parse_error" not in summary
print("run.py OK:", len(rows), "kayıt")
PY
cp "$PI5_RESULTS_DIR"/raw/run_*.json "$OUT/"

echo "=== (b) bench/quality.py (kısa) ==="
python3 "$ROOT/bench/quality.py" --yes --max-tasks 1 --ppl-chunks 2 --results-dir "$OUT/quality"
python3 - "$OUT/quality" <<'PY'
import glob
import json
import sys

raws = sorted(glob.glob(sys.argv[1] + "/raw/quality_*.json"))
assert raws, "quality raw yok"
with open(raws[-1], encoding="utf-8") as f:
    res = json.load(f)["quality_results"]
assert res, "quality sonucu yok"
for r in res:
    assert r["status"].startswith("ok"), (r["type"], r["status"])
    assert r["raw_out"], "boş çıktı"
print("quality.py OK:", len(res), "kayıt")
PY

echo "=== (c) llama-server + API anahtarı ==="
export LLAMA_API_KEY="test123"
"$BIN/llama-server" -m "$MODEL" --host 127.0.0.1 --port 8080 -c 512 >"$OUT/server.log" 2>&1 &
SRV=$!
trap 'kill "$SRV" 2>/dev/null || true' EXIT
for _ in $(seq 1 120); do
    if [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/health)" = "200" ]; then
        break
    fi
    sleep 1
done
code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/health)
[ "$code" = "200" ] || fail "/health $code"
BODY='{"messages":[{"role":"user","content":"Hi"}],"max_tokens":8}'
code=$(curl -s -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d "$BODY" http://127.0.0.1:8080/v1/chat/completions)
[ "$code" = "401" ] || fail "anahtarsız chat 401 olmalıydı, $code"
code=$(curl -s -o "$OUT/chat.json" -w '%{http_code}' -H 'Content-Type: application/json' -H "Authorization: Bearer $LLAMA_API_KEY" -d "$BODY" http://127.0.0.1:8080/v1/chat/completions)
[ "$code" = "200" ] || fail "anahtarlı chat 200 olmalıydı, $code"
bash "$ROOT/serve/smoke.sh" --yes

echo "--- (c.2) Web UI kontrolü ---"
# UI var mı? (llama.cpp yerleşik HTML arayüzü)
ui_code=$(curl -s --compressed -o "$OUT/ui_body.html" -w '%{http_code}' -H "Authorization: Bearer $LLAMA_API_KEY" http://127.0.0.1:8080/)
echo "UI yanıt kodu (anahtarlı): $ui_code" > "$OUT/ui.txt"
if grep -qi "<html" "$OUT/ui_body.html" 2>/dev/null; then
    echo "UI DURUMU: VAR (HTML içerik döndü)" >> "$OUT/ui.txt"
else
    echo "UI DURUMU: YOK veya HTML değil" >> "$OUT/ui.txt"
    echo "Gövde ilk 200 karakter:" >> "$OUT/ui.txt"
    head -c 200 "$OUT/ui_body.html" >> "$OUT/ui.txt" 2>/dev/null || true
    echo "" >> "$OUT/ui.txt"
fi

# Anahtarsız UI erişimi: API anahtarı olmadan / rotasına eriş
ui_noauth_code=$(curl -s --compressed -o "$OUT/ui_noauth_body.html" -w '%{http_code}' http://127.0.0.1:8080/)
echo "UI yanıt kodu (anahtarsız): $ui_noauth_code" >> "$OUT/ui.txt"
if [ "$ui_noauth_code" = "200" ]; then
    if grep -qi "<html" "$OUT/ui_noauth_body.html" 2>/dev/null; then
        echo "ANAHTARSIZ UI: AÇIK (HTML döndü, 200). Telefondan girerken UI görünür, API çağrısı anahtar ister." >> "$OUT/ui.txt"
    else
        echo "ANAHTARSIZ UI: 200 ama HTML değil" >> "$OUT/ui.txt"
    fi
elif [ "$ui_noauth_code" = "401" ]; then
    echo "ANAHTARSIZ UI: 401 — UI de anahtar istiyor, telefondan arayüze erişim için anahtar gerekecek." >> "$OUT/ui.txt"
else
    echo "ANAHTARSIZ UI: beklenmedik kod $ui_noauth_code" >> "$OUT/ui.txt"
fi
cat "$OUT/ui.txt"

echo "--- (c.3) -md / --model-draft bayrak kontrolü ---"
"$BIN/llama-server" --help > "$OUT/help-server.txt" 2>&1 || true
"$BIN/llama-completion" --help > "$OUT/help-completion.txt" 2>&1 || true
if grep -qE '\-md|--model-draft|--spec-draft-model' "$OUT/help-server.txt"; then
    echo "llama-server: -md / --model-draft MEVCUT" | tee "$OUT/md-flag.txt"
else
    echo "llama-server: -md / --model-draft BULUNAMADI" | tee "$OUT/md-flag.txt"
fi
if grep -qE '\-md|--model-draft|--spec-draft-model' "$OUT/help-completion.txt"; then
    echo "llama-completion: -md / --model-draft MEVCUT" | tee -a "$OUT/md-flag.txt"
else
    echo "llama-completion: -md / --model-draft BULUNAMADI" | tee -a "$OUT/md-flag.txt"
fi

kill "$SRV" 2>/dev/null || true
wait "$SRV" 2>/dev/null || true
trap - EXIT
echo "server OK"

echo "=== (d) watchdog abort (sahte sıcak vcgencmd) ==="
[ -n "$HOT_BIN" ] || fail "HOT_VCGENCMD_DIR verilmedi"
set +e
PATH="$HOT_BIN:$PATH" python3 "$ROOT/bench/thermal_guard.py" --cmd "$BIN/llama-bench" -m "$MODEL" -p 512 -n 128 -r 1 -o json
rc=$?
set -e
[ "$rc" -eq 1 ] || fail "watchdog abort beklenirdi (rc=1), rc=$rc"
sleep 2
if pgrep -f "$BIN/llama-bench" >/dev/null; then
    fail "abort sonrası llama-bench hâlâ çalışıyor"
fi
echo "watchdog OK"

echo "INTEGRATION OK (x86, Pi sonucu değildir)"
