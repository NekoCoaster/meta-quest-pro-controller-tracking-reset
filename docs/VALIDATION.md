# Testing and compatibility

Testing covers Quest Pro / seacliff on Android incremental
**51503870024400340**, reported Horizon OS **2.7.0**, with Singularity-Magisk
version code **30700**. Support for other builds is deliberately blocked.

## Completed checks

| Check | Result |
| --- | --- |
| Build and root | Device/build properties and functional root verified |
| Manual recovery | Both controllers reconnected; headset stayed awake; tracking and management process IDs stayed unchanged |
| Positional drift | Correct controller positions restored after recovery |
| Recenter detection | Both Meta-button and Quick Controls routes passed recorded-event and live observe-only tests |
| Startup | Installed module ran after a fresh reboot and root restoration |
| Installed Meta shortcut | Reacquisition began after roughly 5–10 seconds and restored correct positions |
| Host tests | Synthetic event parsing, ownership/update refusal, cooldown timing, and failed-reconnection handling passed |

The startup and installed-shortcut results were confirmed through headset use.
They were not accompanied by a separate post-reboot diagnostic capture.

Still to test: the installed Quick Controls automatic path, sustained isolated-network
use, complete tracking-loss recovery, long-term stability, failure restoration,
and the manager's Action-button UI. Concurrent Miracast use is outside the tested
conditions. The underlying tracking regression remains unresolved.

## Host checks

```sh
python -m unittest discover -s tests -v
python scripts/check_privacy.py
python scripts/build.py
```

These tests use synthetic events and stubbed platform commands, never ADB. They
check shell control flow and packaging, not Android scheduling, Binder behavior,
root context, physical pose accuracy, or boot safety.

## Testing changes on a headset

1. Preserve root-compatible firmware and verify the build and root status.
2. Inspect the actual management interface before changing any firmware guard.
   Do not assume another build supports the same commands or log messages.
3. Capture both recenter routes read-only and verify their owning processes and
   event order. Run the listener in observe-only mode before enabling resets.
4. Verify `/dev` is tmpfs and run the reset's dry-run checks. Confirm exclusive
   controller-service P2P ownership and no controller update. Avoid casting.
5. Request one recovery while tracking normally. Compare controller connections,
   headset power state, process IDs, and physical positions before and after.
6. Test the actual fault after preserving its failed state. Status flags alone
   cannot establish that a visible position error was corrected.
7. Install, reboot when ready, test both shortcuts at least 90 seconds apart,
   and check disabling/removal before expanding to sustained use.

Keep raw captures private and redact them before sharing.
