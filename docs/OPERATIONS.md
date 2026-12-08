# Operation and rollback

The module ID is `quest_controller_recovery`. After installation and reboot, its
files are in `/data/adb/modules/quest_controller_recovery`. Magisk may stage them
under `/data/adb/modules_update` until that reboot.

## Normal and manual recovery

Use the Meta button or Quick Controls Reset View as usual. After recentering,
recovery runs if its guards pass. Wait for the controllers to reacquire, then
check their actual positions. Recentring during the 90-second cooldown does not
run another recovery.

The manager's Action button, where supported, requests manual recovery with the
same guards and cooldown. The Action-button UI has not been tested separately in
Singularity-Magisk. A local root terminal provides the same operation:

```sh
su -c '/data/adb/magisk/busybox sh /data/adb/modules/quest_controller_recovery/reset.sh --manual'
```

Use `--dry-run` instead to check preconditions without resetting. Network ADB is
not required for either command.

## Disable, remove, or pause

Disable or remove the module in Singularity/Magisk and follow its reboot flow.
An idle listener checks the disable/remove markers at most every five seconds.
An in-progress reset finishes its bounded restoration attempt before exiting.
No system calibration, pairing, or map settings need reverting.

To pause only automatic resets from a root terminal:

```sh
su -c 'touch /data/adb/modules/quest_controller_recovery/pause-automatic'
```

Remove that exact file to resume. Creating or removing the pause marker is an
explicit configuration write to flash, not routine runtime logging. Manual
recovery remains available.

## Troubleshooting

Avoid repeated resets. The latest snapshots are in `/dev/quest-controller-recovery`
until reboot. They can contain identifiers and network details; keep them private.
If the controller connection needs starting manually:

```sh
su -c 'dumpsys cm_wifi start'
```

That command can refuse a resource owned by another service. If recovery remains
unreliable, use the usual headset recovery and disable the module. Do not escalate
to unpairing, firmware changes, or guessed Binder calls.

For listener development, `watcher.sh --observe` prints detections without sending
resets. Stop the installed listener before running it; the lock rejects duplicate
listeners. This mode has no effect on Meta's normal recentering.
