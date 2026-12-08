#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/common.sh"
compatible || exit 1
"$BB" mkdir -p "$STATE"
exec 8>"$STATE/watcher.lock"
"$BB" flock -n 8 || exit 0
printf '%s\n' "$$" > "$STATE/watcher.pid"
observe=0
[ "$1" = --observe ] && observe=1
AUTO_RESET=0; DEBUG_RAM_LOG=0
. "$MODDIR/config.conf"
raw="$STATE/raw.fifo"
events="$STATE/events.fifo"
reader_pid=; parser_pid=
cleanup_watcher() {
    [ -z "$reader_pid" ] || kill "$reader_pid" 2>/dev/null
    [ -z "$parser_pid" ] || kill "$parser_pid" 2>/dev/null
    [ -z "$reader_pid" ] || wait "$reader_pid" 2>/dev/null
    [ -z "$parser_pid" ] || wait "$parser_pid" 2>/dev/null
    "$BB" rm -f "$raw" "$events" "$STATE/watcher.pid"
    "$BB" flock -u 8
}
trap cleanup_watcher EXIT
trap 'exit 0' HUP INT TERM
audit "listener starting (observe=$observe); input is never intercepted or injected"
"$BB" rm -f "$raw" "$events"
"$BB" mkfifo -m 600 "$raw" "$events" || exit 1
cutoff=$(/system/bin/date +%s)
/system/bin/logcat -b main -v epoch -T 1 -s 'Shell:I' 'VrRuntimeService:I' '*:S' > "$raw" 2>/dev/null &
reader_pid=$!
"$BB" awk -v cutoff="$cutoff" -f "$MODDIR/detect.awk" < "$raw" > "$events" &
parser_pid=$!
exec 7< "$events"
while [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ]; do
    if read -r -t 5 event_time event_pid runtime_pid <&7; then
        audit "observed completed recenter shell=$event_pid runtime=$runtime_pid observe=$observe"
        if [ "$observe" = 1 ]; then
            echo "OBSERVED_RECENTER $event_time $event_pid $runtime_pid"
        fi
        if [ "$observe" = 0 ] && [ "$AUTO_RESET" = 1 ] && [ ! -e "$MODDIR/pause-automatic" ]; then
            "$BB" sh "$MODDIR/reset.sh" --event "$event_pid" "$event_time" "$runtime_pid" >/dev/null 2>&1
        fi
    fi
    # Fail closed if either stream process exits. No tight retry loop.
    kill -0 "$reader_pid" 2>/dev/null && kill -0 "$parser_pid" 2>/dev/null || break
done
audit 'listener stopped: disabled, removed or stream ended'
