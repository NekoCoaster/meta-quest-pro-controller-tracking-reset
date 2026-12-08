# Maintenance guidelines

Read `README.md`, `docs/DESIGN.md`, and `docs/VALIDATION.md` before changing behavior.
Keep this utility focused on guarded controller recovery.

- Preserve the device/build, awake-state, pairing, update, P2P ownership,
  event freshness/PID, locking, and cooldown checks.
- Keep runtime writes under verified `/dev` tmpfs. Do not add persistent logs,
  analytics, network dependencies, or automatic downloads/updates.
- Do not add firmware updates, unpairing, factory reset, partition writes,
  persistent calibration/map edits, input interception, or guessed Binder calls.
- Host tests must not connect to a headset or use real device logs. Headset changes
  require an explicit request and a clear test plan.
- Distinguish drift, display hiding, sleep, and disconnection. Neither `6 DoF` nor
  the in-hand classifier proves physical position or hand presence.
- For releases, run the host tests, privacy scanner, and builder. Scan the exact
  staged content and generated assets; keep private denylists outside the repository.
- Write documentation in a natural maintainer voice. Keep internal coordination,
  session records, and temporary plans outside published documentation. Describe
  completed tests and known limits without claiming general compatibility or safety.
- Keep this repository private. Public publication requires a separate request.

The module uses the [standard Magisk module format](https://topjohnwu.github.io/Magisk/guides.html).
Do not include proprietary APKs, native libraries, or decompiled vendor code.
