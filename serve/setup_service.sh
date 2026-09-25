#!/usr/bin/env bash
# serve/setup_service.sh
# systemd servisini kurar veya kaldırır.

set -euo pipefail

DRY_RUN=1
YES=0
START_SVC=0
ACTION=""
MODEL_PATH=""

usage() {
    echo "Kullanım: $0 {install|uninstall} [MODEL_PATH] [--yes] [--dry-run] [--start]"
    exit 1
}

if [ "${1:-}" = "install" ] || [ "${1:-}" = "uninstall" ]; then
    ACTION="$1"
    shift
else
    usage
fi

if [ "$ACTION" = "install" ] && [ $# -gt 0 ] && [[ "$1" != --* ]]; then
    MODEL_PATH="$1"
    shift
fi

for arg in "$@"; do
    case $arg in
        --yes) YES=1; DRY_RUN=0 ;;
        --dry-run) DRY_RUN=1 ;;
        --start) START_SVC=1 ;;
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
    if [ -z "$MODEL_PATH" ]; then
        echo "Hata: install için MODEL_PATH belirtilmeli."
        exit 1
    fi
    if [ "$DRY_RUN" -eq 0 ] && [ ! -f "$MODEL_PATH" ]; then
        echo "Hata: Model dosyası bulunamadı: $MODEL_PATH"
        exit 1
    fi
    if [ ! -f "$DIR/$SVC_FILE" ]; then
        echo "Hata: $DIR/$SVC_FILE bulunamadı."
        exit 1
    fi
    
    echo "Sistem kullanıcısı kontrol ediliyor (pi5llm)..."
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo useradd -r -s /bin/false pi5llm || true"
    else
        if ! id "pi5llm" >/dev/null 2>&1; then
            run_cmd sudo useradd -r -s /bin/false pi5llm
        else
            echo "Kullanıcı pi5llm zaten mevcut."
        fi
    fi
    
    echo "Servis dosyası yapılandırılıp kopyalanıyor..."
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sed -e 's|SED_MODEL_PATH|$MODEL_PATH|g' $DIR/$SVC_FILE | sudo tee $TARGET > /dev/null"
    else
        sed -e "s|SED_MODEL_PATH|$MODEL_PATH|g" "$DIR/$SVC_FILE" | sudo tee "$TARGET" > /dev/null
    fi
    
    run_cmd sudo systemctl daemon-reload
    
    if [ "$START_SVC" -eq 1 ]; then
        run_cmd sudo systemctl enable "$SVC_FILE"
        run_cmd sudo systemctl start "$SVC_FILE"
        echo "Servis kuruldu, etkinleştirildi ve başlatıldı."
    else
        echo "Servis kuruldu. Sağlık testinden sonra manuel olarak başlatın (systemctl start $SVC_FILE)."
    fi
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
