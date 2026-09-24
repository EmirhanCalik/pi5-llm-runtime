#!/usr/bin/env bash
# tune/governor.sh
# CPU governor ayarını 'performance' yapar (apply) veya 'ondemand'e döndürür (revert).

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

echo "=== Tune: CPU Governor ==="
echo "İşlem: $ACTION"

STATE_DIR="/var/lib/pi5-llm"
STATE_FILE="$STATE_DIR/governor.orig"

if [ "$ACTION" = "apply" ]; then
    TARGET="performance"
    
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "sudo mkdir -p $STATE_DIR"
        run_cmd "cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | head -n 1 | sudo tee $STATE_FILE"
        run_cmd "echo $TARGET | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor"
    else
        if ls /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor >/dev/null 2>&1; then
            run_cmd sudo mkdir -p "$STATE_DIR"
            # Sadece ilk çekirdeğin değerini alıp kaydediyoruz, hepsi genelde aynıdır
            ORIG=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)
            echo "$ORIG" | sudo tee "$STATE_FILE" > /dev/null
            echo "$TARGET" | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > /dev/null
            echo "Governor '$TARGET' yapıldı (Eski: $ORIG kaydedildi)."
        else
            echo "Hata: /sys/devices/... yolu bulunamadı (Pi'de değil misiniz?)."
            exit 1
        fi
    fi
else
    if [ "$DRY_RUN" -eq 1 ]; then
        run_cmd "cat $STATE_FILE | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor"
    else
        if ls /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor >/dev/null 2>&1; then
            if [ -f "$STATE_FILE" ]; then
                TARGET=$(cat "$STATE_FILE")
                echo "$TARGET" | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > /dev/null
                echo "Governor eski haline ('$TARGET') döndürüldü."
            else
                echo "Uyarı: $STATE_FILE bulunamadı, varsayılan 'ondemand' yapılıyor."
                echo "ondemand" | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > /dev/null
            fi
        else
            echo "Hata: /sys/devices/... yolu bulunamadı."
            exit 1
        fi
    fi
fi

