#!/usr/bin/env bash
# tune/headless.sh
# RAM ve CPU'dan tasarruf için masaüstünü kapatır (apply) veya açar (revert).

set -euo pipefail

DRY_RUN=1
YES=0
ACTION=""

usage() {
    echo "Kullanım: $0 {apply|revert} [--yes] [--dry-run]"
    exit 1
}

if [ "${1:-}" = "apply" ] || [ "${1:-}" = "revert" ]; then
    ACTION="$1"
    shift
else
    usage
fi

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

echo "=== Tune: Headless Mod (Masaüstü Kapatma) ==="
echo "İşlem: $ACTION"

if [ "$ACTION" = "apply" ]; then
    TARGET="multi-user.target"
else
    TARGET="graphical.target"
fi

if [ "$DRY_RUN" -eq 1 ]; then
    run_cmd "sudo systemctl set-default $TARGET"
    echo "[DRY-RUN] Uyarı: Bu değişiklik yeniden başlatma gerektirir."
else
    run_cmd sudo systemctl set-default "$TARGET"
    echo "Hedef '$TARGET' yapıldı. Etkinleşmesi için 'sudo reboot' yapmalısınız."
fi
