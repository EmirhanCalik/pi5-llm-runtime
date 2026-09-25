#!/usr/bin/env bash
# serve/smoke.sh
# llama-server'ın ayakta olduğunu ve OpenAI uyumlu endpoint verdiğini test eder.

set -euo pipefail

DRY_RUN=1
YES=0

usage() {
    echo "Kullanım: $0 [--yes] [--dry-run]"
    exit 1
}

for arg in "$@"; do
    case $arg in
        --yes) YES=1; DRY_RUN=0 ;;
        --dry-run) DRY_RUN=1 ;;
        *) usage ;;
    esac
done

if [ "$YES" -eq 0 ] && [ "$DRY_RUN" -eq 0 ]; then
    echo "Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir."
    usage
fi

run_cmd() {
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] $*"
    else
        echo "[RUN] $*"
        "$@"
    fi
}

echo "=== Serve: API Smoke Test ==="

if [ "$DRY_RUN" -eq 1 ]; then
    echo "Test edilecek endpoint'ler:"
    run_cmd "curl -s http://127.0.0.1:8080/health"
    run_cmd "curl -s http://127.0.0.1:8080/v1/models"
    echo "Dry-run tamamlandı."
    exit 0
fi

echo "Bağlantı kontrolü (/health)..."
if curl -s http://127.0.0.1:8080/health > /dev/null; then
    echo "✅ Health endpoint erişilebilir."
else
    echo "❌ Health endpoint cevap vermiyor. Servis çalışıyor mu?"
    exit 1
fi

echo "Modeller endpoint kontrolü (/v1/models)..."
AUTH=()
if [ -n "${LLAMA_API_KEY:-}" ]; then
    AUTH=(-H "Authorization: Bearer $LLAMA_API_KEY")
fi
if curl -s "${AUTH[@]}" http://127.0.0.1:8080/v1/models | grep -q "object"; then
    echo "✅ /v1/models endpoint geçerli yanıt veriyor."
else
    echo "❌ /v1/models endpoint beklenen JSON formatını vermedi."
    exit 1
fi

echo "Smoke test başarılı."
