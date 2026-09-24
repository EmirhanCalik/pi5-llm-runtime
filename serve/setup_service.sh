#!/usr/bin/env bash
# serve/setup_service.sh
# systemd servisini kurar veya kaldırır.

set -euo pipefail

DRY_RUN=1
YES=0
ACTION=""

usage() {
    echo "Kullanım: $0 {install|uninstall} [--yes] [--dry-run]"
    exit 1
}

if [ "${1:-}" = "install" ] || [ "${1:-}" = "uninstall" ]; then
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

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SVC_FILE="llama-server.service"
TARGET="/etc/systemd/system/$SVC_FILE"

echo "=== Serve: systemd Servis Kurulumu ==="
echo "İşlem: $ACTION"

if [ "$ACTION" = "install" ]; then
    if [ ! -f "$DIR/$SVC_FILE" ]; then
        echo "Hata: $DIR/$SVC_FILE bulunamadı."
        exit 1
    fi
    echo "Servis dosyası kopyalanıyor..."
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo cp $DIR/$SVC_FILE $TARGET"
    else
        sudo cp "$DIR/$SVC_FILE" "$TARGET"
    fi
    run_cmd sudo systemctl daemon-reload
    run_cmd sudo systemctl enable "$SVC_FILE"
    run_cmd sudo systemctl start "$SVC_FILE"
    echo "Servis kuruldu ve başlatıldı."
else
    echo "Servis durduruluyor ve kaldırılıyor..."
    run_cmd sudo systemctl stop "$SVC_FILE" || true
    run_cmd sudo systemctl disable "$SVC_FILE" || true
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo rm -f $TARGET"
    else
        sudo rm -f "$TARGET"
    fi
    run_cmd sudo systemctl daemon-reload
    echo "Servis kaldırıldı."
fi
