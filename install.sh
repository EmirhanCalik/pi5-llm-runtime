#!/usr/bin/env bash
# install.sh
# Pi 5 LLM Runtime Uçtan Uca Kurulum Scripti
# llama.cpp'yi derler, modelleri indirir, servisi kurar.

set -euo pipefail

DRY_RUN=1
YES=0

LOW_POWER=0

usage() {
    echo "Kullanım: $0 [--yes] [--dry-run] [--low-power]"
    echo "  --low-power  resmi 27 W güç kaynağı yoksa: servis 2 thread ile, ısınmasız kurulur"
    exit 1
}

for arg in "$@"; do
    case $arg in
        --yes) YES=1; DRY_RUN=0 ;;
        --dry-run) DRY_RUN=1 ;;
        --low-power) LOW_POWER=1 ;;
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

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== Pi 5 LLM Runtime Kurulumu ==="

echo "1. Sistem paketleri güncelleniyor..."
if [ "$DRY_RUN" -eq 1 ]; then
    run_cmd "sudo apt update && sudo apt install -y git cmake build-essential python3 python3-pip python3-yaml libssl-dev wget"
else
    # sudo gerektirdiği için sadece Pi'de anlamlı. Hata vermemesi için:
    if command -v apt >/dev/null 2>&1; then
        run_cmd sudo apt update
        run_cmd sudo apt install -y git cmake build-essential python3 python3-pip python3-yaml libssl-dev wget
    else
        echo "Uyarı: 'apt' bulunamadı, paket kurulumu atlanıyor (x86 ortamı olabilir)."
    fi
fi

echo "2. llama.cpp derleniyor..."
if [ "$DRY_RUN" -eq 1 ]; then
    run_cmd "$DIR/runtime/build.sh --dry-run"
else
    run_cmd "$DIR/runtime/build.sh" --yes
fi

echo "3. Örnek model indiriliyor (modeller.yaml'den)..."
MODEL_DIR="$DIR/models"
run_cmd mkdir -p "$MODEL_DIR"

if [ "$DRY_RUN" -eq 1 ]; then
    DOWNLOAD_OUT=$(python3 "$DIR/scripts/download_model.py" "$DIR/bench/models.yaml" "$MODEL_DIR" --dry-run)
    echo "$DOWNLOAD_OUT"
    MODEL_PATH=$(echo "$DOWNLOAD_OUT" | grep "MODEL_PATH=" | cut -d'=' -f2)
else
    DOWNLOAD_OUT=$(python3 "$DIR/scripts/download_model.py" "$DIR/bench/models.yaml" "$MODEL_DIR")
    echo "$DOWNLOAD_OUT"
    MODEL_PATH=$(echo "$DOWNLOAD_OUT" | grep "MODEL_PATH=" | cut -d'=' -f2)
fi

if [ -z "$MODEL_PATH" ]; then
    echo "Hata: Model yolu alınamadı."
    exit 1
fi

echo "4. Servis kuruluyor..."
SERVICE_FLAGS=()
if [ "$LOW_POWER" -eq 1 ]; then
    SERVICE_FLAGS+=(--low-power)
fi
if [ "$DRY_RUN" -eq 1 ]; then
    run_cmd "$DIR/serve/setup_service.sh" install "$MODEL_PATH" --dry-run "${SERVICE_FLAGS[@]}"
else
    if command -v systemctl >/dev/null 2>&1; then
        run_cmd "$DIR/serve/setup_service.sh" install "$MODEL_PATH" --yes "${SERVICE_FLAGS[@]}"
    else
        echo "Uyarı: 'systemctl' bulunamadı, servis kurulumu atlanıyor (x86 ortamı olabilir)."
    fi
fi

echo "Kurulum tamamlandı!"
