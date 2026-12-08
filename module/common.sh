#!/system/bin/sh
MODDIR=${0%/*}
BB=/data/adb/magisk/busybox
# /dev must be verified as tmpfs before any runtime state is created.
STATE=/dev/quest-controller-recovery
umask 077

compatible() {
    [ "$(/system/bin/getprop ro.product.device)" = seacliff ] &&
    [ "$(/system/bin/getprop ro.build.version.incremental)" = 51503870024400340 ] &&
    [ -x "$BB" ] &&
    [ "$("$BB" stat -f -c %T /dev)" = tmpfs ]
}

audit() {
    [ "${DEBUG_RAM_LOG:-0}" = 1 ] || return 0
    "$BB" mkdir -p "$STATE"
    if [ -f "$STATE/audit.log" ] && [ "$("$BB" wc -c < "$STATE/audit.log")" -gt 65536 ]; then
        "$BB" mv -f "$STATE/audit.log" "$STATE/audit.previous.log"
    fi
    printf '%s %s\n' "$(/system/bin/date '+%Y-%m-%dT%H:%M:%S%z')" "$*" >> "$STATE/audit.log"
}

uptime_seconds() {
    read -r up rest < /proc/uptime
    printf '%s\n' "${up%%.*}"
}

bounded_dump() {
    "$BB" timeout -k 1 6 /system/bin/dumpsys "$@"
}

# Fail closed on absent/ambiguous ownership or an active controller update.
cms_exclusive() {
    "$BB" awk '
        /^P2pWifiResourceState: / { owners++; owner=$2 }
        /^Any controller updating: / { updates++; updating=$4 }
        END { exit !(owners==1 && owner=="SERVICE_CMS" && updates==1 && updating=="false") }
    ' "$1"
}

cooldown_ready() {
    last=0
    if [ -f "$STATE/last-attempt" ]; then read -r last < "$STATE/last-attempt"; fi
    case "$last" in ''|*[!0-9]*) return 1;; esac
    # Integer uptime rounds down. Require >90 ticks to guarantee at least 90s.
    [ "$last" = 0 ] || { [ "$1" -ge "$last" ] && [ $(( $1-last )) -gt "$COOLDOWN_SECONDS" ]; }
}
