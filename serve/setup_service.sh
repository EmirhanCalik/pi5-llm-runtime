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
ENABLE_SVC=0
CTX=4096
THREADS=""
THREADS_SET=0
LOW_POWER=0
REASONING_BUDGET=512

usage() {
    echo "Kullanım: $0 {install|uninstall} [MODEL_PATH] [--yes] [--dry-run] [--start] [--enable] [--lan]"
    echo "          [--ctx=N] [--threads=N] [--low-power]"
    echo "  --start      servisi şimdi başlatır (açılışta otomatik başlatmaz)"
    echo "  --enable     servisi açılışta otomatik başlatır (ısı ve güç testi sonrası önerilir)"
    echo "  --ctx=N      bağlam uzunluğu (varsayılan 4096)"
    echo "  --threads=N  CPU thread sayısı (varsayılan 4; --low-power ile 2)"
    echo "  --low-power  resmi 27 W güç kaynağı yoksa: 2 thread, açılışta ısınma yok"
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
        --enable) ENABLE_SVC=1 ;;
        --lan) LAN_MODE=1 ;;
        --revert) LAN_MODE=0 ;;
        --ctx=*) CTX="${arg#*=}" ;;
        --threads=*) THREADS="${arg#*=}"; THREADS_SET=1 ;;
        --low-power) LOW_POWER=1 ;;
        *) usage ;;
    esac
done

if [ "$THREADS_SET" -eq 0 ]; then
    if [ "$LOW_POWER" -eq 1 ]; then THREADS=2; else THREADS=4; fi
fi
for num in "$CTX" "$THREADS"; do
    if ! [[ "$num" =~ ^[1-9][0-9]*$ ]]; then
        echo "Hata: --ctx ve --threads pozitif tam sayı olmalı (verilen: $num)."
        exit 1
    fi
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
    if [ ! -f "$DIR/$SVC_FILE" ] || [ ! -f "$DIR/pi5-llm-thermal-watch.service" ] || [ ! -f "$DIR/thermal_watch.sh" ]; then
        echo "Hata: Servis dosyalari veya izleyici (thermal_watch.sh) bulunamadi."
        exit 1
    fi
    
    # Mutlak yol kontrolu (Madde 4)
    MODEL_PATH=$(realpath "$MODEL_PATH")
    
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

    if [ ! -f "$DIR/../runtime/build-native/bin/llama-server" ]; then
        if [ "$DRY_RUN" -eq 1 ]; then
            echo "Uyari: runtime/build-native/bin/llama-server bulunamadi. Normalde once runtime/build.sh --yes calistirilmali."
        else
            echo "Hata: runtime/build-native/bin/llama-server bulunamadi. once runtime/build.sh --yes calistir."
            exit 1
        fi
    fi

    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo mkdir -p /opt/pi5-llm-runtime/runtime/build-native/bin /opt/pi5-llm-runtime/serve /opt/pi5-llm-runtime/models"
        run_cmd "sudo cp -a $DIR/../runtime/build-native/bin/. /opt/pi5-llm-runtime/runtime/build-native/bin/ || true"
        run_cmd "sudo cp -a $DIR/thermal_watch.sh /opt/pi5-llm-runtime/serve/"
        run_cmd "sudo chown -R root:root /opt/pi5-llm-runtime"
        run_cmd "sudo chmod -R 755 /opt/pi5-llm-runtime"
        run_cmd "sudo cp -a $MODEL_PATH /opt/pi5-llm-runtime/models/"
        run_cmd "sudo chown -R pi5llm:pi5llm /opt/pi5-llm-runtime/models"
        run_cmd "sudo chmod -R 644 /opt/pi5-llm-runtime/models/* || true"
        run_cmd "LD_LIBRARY_PATH=/opt/pi5-llm-runtime/runtime/build-native/bin ldd /opt/pi5-llm-runtime/runtime/build-native/bin/llama-server | grep 'not found' && exit 1 || true"
    else
        sudo mkdir -p /opt/pi5-llm-runtime/runtime/build-native/bin /opt/pi5-llm-runtime/serve /opt/pi5-llm-runtime/models
        # Hata vermesin diye kontrol et
        if [ -d "$DIR/../runtime/build-native/bin" ]; then
            sudo cp -a "$DIR/../runtime/build-native/bin/." /opt/pi5-llm-runtime/runtime/build-native/bin/
        fi
        sudo cp -a "$DIR/thermal_watch.sh" /opt/pi5-llm-runtime/serve/
        sudo chown -R root:root /opt/pi5-llm-runtime
        sudo chmod -R 755 /opt/pi5-llm-runtime
        
        sudo cp -a "$MODEL_PATH" /opt/pi5-llm-runtime/models/
        sudo chown -R pi5llm:pi5llm /opt/pi5-llm-runtime/models
        sudo chmod -R 644 /opt/pi5-llm-runtime/models/* 2>/dev/null || true
        
        if [ ! -x "/opt/pi5-llm-runtime/serve/thermal_watch.sh" ]; then
            echo "Hata: /opt/pi5-llm-runtime/serve/thermal_watch.sh kopyalanamadi veya calistirilabilir degil!"
            exit 1
        fi
        
        # Servis LD_LIBRARY_PATH=/opt/... ile ve /home'a erişmeden çalışır; kontrol de öyle yapılır.
        LDD_OUT=$(LD_LIBRARY_PATH=/opt/pi5-llm-runtime/runtime/build-native/bin ldd /opt/pi5-llm-runtime/runtime/build-native/bin/llama-server 2>&1 || true)
        if echo "$LDD_OUT" | grep -q "not found"; then
            echo "Hata: llama-server bazi paylasimli kutuphaneleri bulamadi (ldd not found)."
            exit 1
        fi
        if echo "$LDD_OUT" | grep -E "lib(llama|ggml)" | grep -q "/home/"; then
            echo "Hata: kutuphaneler hala /home altindan yukleniyor; servis ProtectHome=true ile bunlari okuyamaz."
            exit 1
        fi
    fi
    
    # Model yolu artık kopyalanan yer
    MODEL_PATH="/opt/pi5-llm-runtime/models/$(basename "$MODEL_PATH")"
    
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

    MODEL_ALIAS=$(basename "$MODEL_PATH" .gguf)
    SERVER_ARGS="-c $CTX -t $THREADS -tb $THREADS --alias $MODEL_ALIAS --reasoning-budget $REASONING_BUDGET"
    if [ "$LOW_POWER" -eq 1 ]; then
        SERVER_ARGS="$SERVER_ARGS --no-warmup"
    fi
    echo "Sunucu ayarları: $SERVER_ARGS"

    echo "Servis dosyalari yapılandırılıp kopyalanıyor..."
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sed -e \"s|SED_MODEL_PATH|$MODEL_PATH|g\" -e \"s|SED_SERVER_ARGS|$SERVER_ARGS|g\" -e \"s|SED_HOST_ARGS|$HOST_ARGS|g\" -e \"s|SED_MODEL_DIR|$MODEL_DIR|g\" $DIR/$SVC_FILE | sudo tee $TARGET > /dev/null"
        run_cmd "sudo cp -a $DIR/pi5-llm-thermal-watch.service /etc/systemd/system/"
    else
        sed -e "s|SED_MODEL_PATH|$MODEL_PATH|g" -e "s|SED_SERVER_ARGS|$SERVER_ARGS|g" -e "s|SED_HOST_ARGS|$HOST_ARGS|g" -e "s|SED_MODEL_DIR|$MODEL_DIR|g" "$DIR/$SVC_FILE" | sudo tee "$TARGET" > /dev/null
        sudo cp -a "$DIR/pi5-llm-thermal-watch.service" /etc/systemd/system/
    fi

    run_cmd sudo systemctl daemon-reload

    if [ "$ENABLE_SVC" -eq 1 ]; then
        echo "Servisler açılışta otomatik başlayacak şekilde etkinleştiriliyor..."
        run_cmd sudo systemctl enable pi5-llm-thermal-watch.service
        run_cmd sudo systemctl enable "$SVC_FILE"
    fi

    if [ "$START_SVC" -eq 1 ]; then
        echo "Servisler başlatılıyor..."
        run_cmd sudo systemctl start pi5-llm-thermal-watch.service
        run_cmd sudo systemctl start "$SVC_FILE"
        echo "Servis kuruldu ve başlatıldı."
    else
        echo "Servis kuruldu. Sağlık testinden sonra manuel olarak başlatın (systemctl start pi5-llm-thermal-watch.service && systemctl start $SVC_FILE)."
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
    echo "Servisler durduruluyor ve kaldırılıyor..."
    run_cmd sudo systemctl stop "$SVC_FILE" || true
    run_cmd sudo systemctl disable "$SVC_FILE" || true
    run_cmd sudo systemctl stop pi5-llm-thermal-watch.service || true
    run_cmd sudo systemctl disable pi5-llm-thermal-watch.service || true
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo rm -f $TARGET"
        run_cmd "sudo rm -f /etc/systemd/system/pi5-llm-thermal-watch.service"
        run_cmd "sudo rm -f /etc/pi5-llm/server.env"
        run_cmd "sudo rm -rf /opt/pi5-llm-runtime"
    else
        sudo rm -f "$TARGET"
        sudo rm -f "/etc/systemd/system/pi5-llm-thermal-watch.service"
        sudo rm -f /etc/pi5-llm/server.env
        sudo rm -rf /opt/pi5-llm-runtime
    fi
    run_cmd sudo systemctl daemon-reload
    echo "Servis kaldırıldı."
fi
