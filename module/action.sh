#!/system/bin/sh
MODDIR=${0%/*}
/data/adb/magisk/busybox sh "$MODDIR/reset.sh" --manual
