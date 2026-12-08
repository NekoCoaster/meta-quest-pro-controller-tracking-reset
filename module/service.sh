#!/system/bin/sh
MODDIR=${0%/*}
BB=/data/adb/magisk/busybox
# Late-start service only; no post-fs-data or blocking boot-stage hooks.
while [ "$(/system/bin/getprop sys.boot_completed)" != 1 ]; do
    [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ] || exit 0
    "$BB" sleep 5
done
"$BB" sleep 20
"$BB" sh "$MODDIR/watcher.sh" >/dev/null 2>&1 &
