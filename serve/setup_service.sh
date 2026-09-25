#!/usr/bin/env bash
# serve/setup_service.sh
# systemd servisini kurar veya kaldırır.

set -euo pipefail

DRY_RUN=1
YES=0
START_SVC=0
ACTION=""
MODEL_PATH=""

LAN_MODE=0

usage() {
    echo "Kullanım: $0 {install|uninstall} [MODEL_PATH] [--yes] [--dry-run] [--start] [--lan]"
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
        --lan) LAN_MODE=1 ;;
        --revert) LAN_MODE=0 ;;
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
        run_cmd "sudo mkdir -p /etc/pi5-llm"
        run_cmd "sudo chown root:root /etc/pi5-llm"
        run_cmd "sudo chmod 755 /etc/pi5-llm"
    else
        if ! id "pi5llm" >/dev/null 2>&1; then
            run_cmd sudo useradd -r -s /bin/false pi5llm
        else
            echo "Kullanıcı pi5llm zaten mevcut."
        fi
        sudo mkdir -p /etc/pi5-llm
        sudo chown root:root /etc/pi5-llm
        sudo chmod 755 /etc/pi5-llm
    fi

    HOST_ARGS="--host 127.0.0.1"
    API_KEY=""
    if [ "$LAN_MODE" -eq 1 ]; then
        HOST_ARGS="--host 0.0.0.0"
        echo "LAN modu aktif, API anahtarı oluşturuluyor..."
        if ! command -v openssl >/dev/null 2>&1; then
            echo "Hata: openssl bulunamadı, API anahtarı üretilemiyor."
            exit 1
        fi
        API_KEY=$(openssl rand -hex 24)
        if [ "$DRY_RUN" -eq 1 ]; then
            run_cmd "echo 'LLAMA_API_KEY=***' | sudo tee /etc/pi5-llm/server.env"
        else
            echo "LLAMA_API_KEY=$API_KEY" | sudo tee /etc/pi5-llm/server.env > /dev/null
            sudo chown root:root /etc/pi5-llm/server.env
            sudo chmod 600 /etc/pi5-llm/server.env
        fi
    else
        echo "Yerel mod aktif (127.0.0.1)."
        if [ "$DRY_RUN" -eq 1 ]; then
            run_cmd "sudo rm -f /etc/pi5-llm/server.env"
        else
            sudo rm -f /etc/pi5-llm/server.env
        fi
    fi
    
    MODEL_DIR=$(dirname "$(realpath -m "$MODEL_PATH")")
    
    echo "Servis dosyası yapılandırılıp kopyalanıyor..."
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sed -e \"s|SED_MODEL_PATH|$MODEL_PATH|g\" -e \"s|SED_HOST_ARGS|$HOST_ARGS|g\" -e \"s|SED_MODEL_DIR|$MODEL_DIR|g\" $DIR/$SVC_FILE | sudo tee $TARGET > /dev/null"
    else
        sed -e "s|SED_MODEL_PATH|$MODEL_PATH|g" -e "s|SED_HOST_ARGS|$HOST_ARGS|g" -e "s|SED_MODEL_DIR|$MODEL_DIR|g" "$DIR/$SVC_FILE" | sudo tee "$TARGET" > /dev/null
    fi
    
    run_cmd sudo systemctl daemon-reload
    
    if [ "$START_SVC" -eq 1 ]; then
        run_cmd sudo systemctl enable "$SVC_FILE"
        run_cmd sudo systemctl start "$SVC_FILE"
        echo "Servis kuruldu, etkinleştirildi ve başlatıldı."
    else
        echo "Servis kuruldu. Sağlık testinden sonra manuel olarak başlatın (systemctl start $SVC_FILE)."
    fi

    if [ "$LAN_MODE" -eq 1 ] && [ "$DRY_RUN" -eq 0 ]; then
        echo ""
        echo "================================================================"
        echo "LAN MODU AKTIF! API ANAHTARINIZ:"
        echo "$API_KEY"
        echo "Bu anahtarı bir yere kaydedin. Bir daha gösterilmeyecektir."
        echo "================================================================"
    fi
else
    echo "Servis durduruluyor ve kaldırılıyor..."
    run_cmd sudo systemctl stop "$SVC_FILE" || true
    run_cmd sudo systemctl disable "$SVC_FILE" || true
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo rm -f $TARGET"
        run_cmd "sudo rm -f /etc/pi5-llm/server.env"
    else
        sudo rm -f "$TARGET"
        sudo rm -f /etc/pi5-llm/server.env
    fi
    run_cmd sudo systemctl daemon-reload
    echo "Servis kaldırıldı."
fi
