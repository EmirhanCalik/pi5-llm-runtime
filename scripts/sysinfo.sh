#!/usr/bin/env bash
# scripts/sysinfo.sh
# Sistem bilgisini (OS, kernel, firmware, governor, soğutma, sıcaklık, throttle) JSON olarak verir.
# Pi'de çalışmıyorsa veya --dry-run verilmişse mock JSON döner.

set -euo pipefail

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN=1
fi

get_json_val() {
    echo "${1//\"/\\\"}"
}

LLAMA_COMMIT="unknown"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$DIR/../runtime/LLAMA_CPP_COMMIT" ]; then
    LLAMA_COMMIT=$(cat "$DIR/../runtime/LLAMA_CPP_COMMIT")
fi

# Eğer vcgencmd yoksa (x86 ortamı) veya dry-run ise mock ver
if [ "$DRY_RUN" -eq 1 ] || ! command -v vcgencmd >/dev/null 2>&1; then
    cat <<EOF
{
  "os": "Debian GNU/Linux 12 (bookworm) - MOCK",
  "kernel": "6.6.20+rpt-rpi-2712 - MOCK",
  "firmware": "mock-firmware",
  "governor": "performance",
  "cooling": "active",
  "temperature": "45.0'C",
  "throttled": "0x0",
  "llama_commit": "$LLAMA_COMMIT",
  "mocked": true
}
EOF
    exit 0
fi

# Gerçek Pi okumaları
OS_VER=$(grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '"' || echo "unknown")
KERNEL_VER=$(uname -r || echo "unknown")
FIRMWARE=$(vcgencmd version | head -n 1 || echo "unknown")

GOV="unknown"
if [ -f /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor ]; then
    GOV=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)
fi

COOLING="unknown"
if [ -d /sys/class/thermal/cooling_device0 ]; then
    COOLING=$(cat /sys/class/thermal/cooling_device0/type 2>/dev/null || echo "unknown")
fi

TEMP=$(vcgencmd measure_temp | cut -d= -f2 || echo "unknown")
THROTTLED=$(vcgencmd get_throttled | cut -d= -f2 || echo "unknown")

cat <<EOF
{
  "os": "$(get_json_val "$OS_VER")",
  "kernel": "$(get_json_val "$KERNEL_VER")",
  "firmware": "$(get_json_val "$FIRMWARE")",
  "governor": "$(get_json_val "$GOV")",
  "cooling": "$(get_json_val "$COOLING")",
  "temperature": "$(get_json_val "$TEMP")",
  "throttled": "$(get_json_val "$THROTTLED")",
  "llama_commit": "$(get_json_val "$LLAMA_COMMIT")",
  "mocked": false
}
EOF
