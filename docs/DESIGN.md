# How recovery works

## Recenter detection

On the supported build, both recenter routes produce this sequence:

1. Shell event `recenterInitiated`.
2. Runtime message `RuntimeServiceSDKServer::RecenterLocalSpace_Internal`.
3. Shell event `recenterComplete`.

`watcher.sh` streams the `Shell` and `VrRuntimeService` log tags through RAM pipes
into `detect.awk`. The parser requires matching shell PIDs, a sequence lasting
0.1–10 seconds, and runtime confirmation within 0.25 seconds before completion.
It discards records from before listener startup. Before recovery, `reset.sh`
checks that the shell and runtime PIDs are current and the event is fresh.

These messages are an observed interface, not a stable public API. Missing or
changed messages cause no reset. Text from another application's PID is rejected.
The listener does not intercept input or change Meta's recenter implementation.

## Preconditions

Recovery requires the supported device/build, completed boot, an awake headset,
both paired STARLET controllers, and a verified `/dev` tmpfs filesystem. An
exclusive lock prevents overlapping manual and automatic resets.

Immediately before stopping the connection, `cm_wifi` must report exactly one
`SERVICE_CMS` owner and one `Any controller updating: false` field. Missing,
ambiguous, or other ownership blocks recovery.

This matters because the diagnostic stop tears down controller RPC, map sharing,
and a shared Wi-Fi Direct group also used by Miracast. The check does not reserve
that resource atomically. Do not start another shared-P2P activity concurrently.

## Reset, cooldown, and reconnection

The reset stops the controller connection, waits two seconds, and starts it again.
It does not request firmware updates or edit pairing credentials, calibration, or
saved maps. Reconnection uses the platform's normal negotiation.

The cooldown uses monotonic uptime. It is checked again and recorded under the
lock immediately before stop, with a one-tick margin for integer rounding. A
failed cooldown-state write prevents the reset. At least 90 seconds must pass
before another recovery.

Each `dumpsys` call has a time limit. After a 20-second wait, the script checks for
CMS ownership and both controller links reporting `Connected` and `Running`.
Command success alone is not treated as reconnection, and reconnection does not
prove physical position accuracy.

If interrupted after stop, cleanup attempts one bounded start only while CMS still
owns the resource and no update is reported. It never sends another stop or loops
through resets. An ownership change, power loss, SIGKILL, or framework failure
can still prevent restoration.

## Runtime storage and startup

All runtime files live under `/dev/quest-controller-recovery`, verified as tmpfs.
They include locks, a PID file, pipes, a cooldown timestamp, and the latest bounded
snapshots. Debug audit logging defaults off; enabling it still keeps its bounded
output in RAM. Module code and configuration are installed persistently by Magisk.
Android and the root manager may maintain their own logs independently.

`service.sh` runs at late start, waits for boot completion plus 20 seconds, and
backgrounds the listener. The listener has one log reader and one AWK parser. It
exits if either stops and checks disable/remove markers during bounded reads.
Cleanup stops its child processes and removes the RAM pipes and PID file.
