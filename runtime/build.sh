#!/usr/bin/env bash
# runtime/build.sh
# llama.cpp'yi belirli bir commit'e pinleyerek baseline ve native olarak derler.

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
    echo "Hata: --yes veya --dry-run belirtilmelidir."
    usage
fi

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$DIR/llama.cpp"
COMMIT_FILE="$DIR/LLAMA_CPP_COMMIT"

if [ ! -f "$COMMIT_FILE" ]; then
    echo "Hata: $COMMIT_FILE bulunamadı."
    exit 1
fi
COMMIT=$(tr -d '[:space:]' < "$COMMIT_FILE")

# Hash 40 hex karakter olmalı
if ! echo "$COMMIT" | grep -qE '^[0-9a-f]{40}$'; then
    echo "Hata: LLAMA_CPP_COMMIT geçersiz hash ($COMMIT). 40 hex karakter olmalı."
    exit 1
fi

run_cmd() {
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] $*"
    else
        echo "[RUN] $*"
        "$@"
    fi
}

echo "=== llama.cpp Build Script ==="
echo "Hedef Commit: $COMMIT"

if [ ! -d "$REPO_DIR" ]; then
    echo "llama.cpp klonlanıyor..."
    run_cmd git clone https://github.com/ggerganov/llama.cpp.git "$REPO_DIR"
else
    echo "llama.cpp klasörü zaten mevcut."
fi

if [ "$DRY_RUN" -eq 0 ]; then
    pushd "$REPO_DIR" > /dev/null || exit 1
else
    echo "[DRY-RUN] cd $REPO_DIR"
fi

echo "Commit checkout yapılıyor..."
run_cmd git fetch origin
run_cmd git checkout "$COMMIT"

echo "--- Baseline Build (GGML_NATIVE=OFF) ---"
run_cmd mkdir -p build-baseline
if [ "$DRY_RUN" -eq 0 ]; then pushd build-baseline > /dev/null || exit 1; else echo "[DRY-RUN] cd build-baseline"; fi
run_cmd cmake .. -DGGML_NATIVE=OFF
run_cmd python3 "$DIR/../bench/thermal_guard.py" --cmd cmake --build . --config Release -j 2 --target llama-bench llama-perplexity llama-completion llama-server
if [ "$DRY_RUN" -eq 0 ]; then popd > /dev/null || exit 1; else echo "[DRY-RUN] cd .."; fi

echo "--- Native Build (GGML_NATIVE=ON) ---"
run_cmd mkdir -p build-native
if [ "$DRY_RUN" -eq 0 ]; then pushd build-native > /dev/null || exit 1; else echo "[DRY-RUN] cd build-native"; fi
run_cmd cmake .. -DGGML_NATIVE=ON
run_cmd python3 "$DIR/../bench/thermal_guard.py" --cmd cmake --build . --config Release -j 2 --target llama-bench llama-perplexity llama-completion llama-server
if [ "$DRY_RUN" -eq 0 ]; then popd > /dev/null || exit 1; else echo "[DRY-RUN] cd .."; fi

if [ "$DRY_RUN" -eq 0 ]; then
    popd > /dev/null || exit 1
else
    echo "[DRY-RUN] cd .."
fi

# Betikler (bench/run.py, serve/setup_service.sh) ikilileri runtime/build-<varyant>/bin altında arar.
for variant in baseline native; do
    run_cmd mkdir -p "$DIR/build-$variant/bin"
    run_cmd cp -a "$REPO_DIR/build-$variant/bin/." "$DIR/build-$variant/bin/"
done

echo "Build işlemi tamamlandı. İkililer: $DIR/build-native/bin"
