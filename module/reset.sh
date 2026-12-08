#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/common.sh"
compatible || { echo 'Unsupported device/build or missing Magisk BusyBox; no reset sent.'; exit 1; }
"$BB" mkdir -p "$STATE"
exec 9>"$STATE/reset.lock"
"$BB" flock -n 9 || { echo 'Recovery already in progress.'; exit 0; }
need_start=0
cleanup() {
    if [ "$need_start" = 1 ]; then
        if bounded_dump cm_wifi > "$STATE/cleanup-owner.txt" && cms_exclusive "$STATE/cleanup-owner.txt"; then
            audit 'cleanup: one bounded attempt to restore CMS-owned Wi-Fi'
            bounded_dump cm_wifi start >> "$STATE/command.txt" 2>&1
        else
            audit 'cleanup: ownership changed/unknown; no additional command sent'
        fi
    fi
    # Explicit unlock: bounded_dump helper descendants may briefly inherit fd 9.
    "$BB" flock -u 9
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
COOLDOWN_SECONDS=90
. "$MODDIR/config.conf"
case "$COOLDOWN_SECONDS" in ''|*[!0-9]*) exit 1;; esac
[ "$COOLDOWN_SECONDS" -ge 90 ] || COOLDOWN_SECONDS=90
[ "$(/system/bin/getprop sys.boot_completed)" = 1 ] || exit 1
[ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ] || exit 1

# An automatic request must match the current shell PID and be fresh.
if [ "$1" = --event ]; then
    [ ! -e "$MODDIR/pause-automatic" ] || exit 0
    case "$2" in ''|*[!0-9]*) exit 1;; esac
    shellpid=$(/system/bin/pidof com.oculus.vrshell)
    [ "$2" = "$shellpid" ] || { audit 'rejected event: shell PID changed'; exit 1; }
    case "$4" in ''|*[!0-9]*) exit 1;; esac
    runtimepid=$(/system/bin/pidof com.oculus.vrruntimeservice)
    [ "$4" = "$runtimepid" ] || { audit 'rejected event: runtime PID changed'; exit 1; }
    "$BB" awk -v now="$(/system/bin/date +%s)" -v event="$3" 'BEGIN { exit !(event ~ /^[0-9]+\.[0-9]+$/ && now-event>=-1 && now-event<=4) }' || exit 1
elif [ "$1" != --manual ] && [ "$1" != --dry-run ]; then
    echo 'Use --manual, --dry-run, or the module Action button.'; exit 1
fi
now=$(uptime_seconds)
if ! cooldown_ready "$now"; then
    audit 'ignored: 90-second minimum cooldown'; echo 'Cooldown active; no reset sent.'; exit 0
fi
bounded_dump power > "$STATE/power-before.txt" || exit 1
"$BB" grep -q 'mWakefulness=Awake' "$STATE/power-before.txt" || { audit 'ignored: headset not awake'; exit 0; }
bounded_dump OVRRemoteService > "$STATE/remote-before.txt" || exit 1
"$BB" grep -q 'Type:  *Right, Model: STARLET' "$STATE/remote-before.txt" &&
"$BB" grep -q 'Type:  *Left, Model: STARLET' "$STATE/remote-before.txt" || { audit 'refused: both paired STARLET controllers not found'; exit 1; }
/system/bin/pidof trackingservice com.oculus.os.cm > "$STATE/pids-before.txt"
# Diagnostic stop bypasses ownership arbitration. Inspect immediately beforehand.
bounded_dump cm_wifi > "$STATE/wifi-before.txt" || exit 1
cms_exclusive "$STATE/wifi-before.txt" || {
    audit 'refused: CMS not exclusive owner, unknown state, or controller updating'
    echo 'Recovery skipped: shared P2P is not exclusively available to controllers, or an update is active.'
    exit 1
}
if [ "$1" = --dry-run ]; then
    audit 'dry run: compatibility, awake, paired controllers and exclusive CMS ownership passed'
    echo 'Dry-run checks passed; no reset sent.'; exit 0
fi
audit 'starting one controller Wi-Fi/map-sharing recovery'
# Refresh after slow preflight and recheck while holding the exclusive lock.
now=$(uptime_seconds)
cooldown_ready "$now" || { echo 'Cooldown active; no reset sent.'; exit 0; }
printf '%s\n' "$now" > "$STATE/last-attempt" || exit 1
need_start=1
bounded_dump cm_wifi stop > "$STATE/command.txt" 2>&1
stop_rc=$?
"$BB" sleep 2
bounded_dump cm_wifi start >> "$STATE/command.txt" 2>&1
start_rc=$?
if [ "$start_rc" != 0 ]; then audit "CMS start failed ($start_rc); cleanup will retry start once"; exit 1; fi
audit "CMS stop/start delivered (stop=$stop_rc start=$start_rc); waiting for observed reconnection"
"$BB" sleep 20
bounded_dump OVRRemoteService > "$STATE/remote-after.txt" || exit 1
bounded_dump cm_wifi > "$STATE/wifi-after.txt" || exit 1
bounded_dump power > "$STATE/power-after.txt"
/system/bin/pidof trackingservice com.oculus.os.cm > "$STATE/pids-after.txt"
if cms_exclusive "$STATE/wifi-after.txt" &&
    [ "$("$BB" grep -c '^[[:space:]]*WiFi: Connected' "$STATE/remote-after.txt")" = 2 ] &&
    [ "$("$BB" grep -c '^[[:space:]]*Current state: Running' "$STATE/remote-after.txt")" = 2 ]; then
    need_start=0
    audit 'both controller Wi-Fi links observed connected and Running; no reset retry'
    echo 'Both controller Wi-Fi links reconnected. Check their physical positions.'
else
    audit 'controller reconnection not confirmed; no second stop/reset'
    echo 'Controller reconnection was not confirmed. Inspect RAM state or use the usual headset recovery.'
    exit 1
fi
