#!/usr/bin/env bash
# serve/thermal_watch.sh
# Llama-server icin systemd tabanli isi korumasi.

set -euo pipefail

VCGENCMD="${VCGENCMD_MOCK:-vcgencmd}"
POLL_INTERVAL=2
HIGH_TEMP_SEC=0
MAX_TEMP_DURATION=10
MAX_TEMP=80
HARD_MAX_TEMP=85

stop_server() {
    local reason="$1"
    echo "!!! WATCHDOG TETIKLENDI: $reason !!!"
    if [ -z "${VCGENCMD_MOCK:-}" ]; then
        systemctl stop llama-server.service || true
    fi
    exit 1
}

while true; do
    temp_out=$($VCGENCMD measure_temp 2>/dev/null) || stop_server "sensor_error"
    if [[ ! "$temp_out" =~ temp=([0-9.]+) ]]; then
        stop_server "sensor_error"
    fi
    temp="${BASH_REMATCH[1]}"
    
    throttle_out=$($VCGENCMD get_throttled 2>/dev/null) || stop_server "sensor_error"
    if [[ ! "$throttle_out" =~ throttled=(0x[0-9a-fA-F]+) ]]; then
        stop_server "sensor_error"
    fi
    throttled="${BASH_REMATCH[1]}"
    
    if awk -v t="$temp" -v ht="$HARD_MAX_TEMP" 'BEGIN {exit !(t >= ht)}'; then
        stop_server "abort_hard_temp"
    fi
    
    throttled_dec=$(printf "%d" "$throttled")
    if (( (throttled_dec & 0xF) != 0 )); then
        stop_server "abort_throttled"
    fi
    
    if awk -v t="$temp" -v mt="$MAX_TEMP" 'BEGIN {exit !(t > mt)}'; then
        HIGH_TEMP_SEC=$((HIGH_TEMP_SEC + POLL_INTERVAL))
        if (( HIGH_TEMP_SEC >= MAX_TEMP_DURATION )); then
            stop_server "abort_temp"
        fi
    else
        HIGH_TEMP_SEC=0
    fi
    
    sleep "$POLL_INTERVAL"
done
