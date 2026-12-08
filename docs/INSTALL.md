# Installing v0.1.1

## Requirements

- A rooted Meta Quest Pro (`seacliff`) with Singularity-Magisk.
- Android incremental **51503870024400340**, reported Horizon OS **2.7.0**.
- Paired Touch Pro controllers.

The installer refuses other devices and builds. This module does not install
root, change firmware, or enable ADB.

## Download and verify

From this repository's v0.1.1 release, download:

- `QuestControllerRecovery-0.1.1.zip` — the installable Magisk module.
- `SHA256SUMS` — the module ZIP's SHA-256 checksum.

Do not install the automatically generated **Source code** ZIP or tar archive.

On Linux, verify the download with both files in the same directory:

```sh
sha256sum -c SHA256SUMS
```

In PowerShell, compare the displayed hash with `SHA256SUMS`:

```powershell
Get-FileHash .\QuestControllerRecovery-0.1.1.zip -Algorithm SHA256
```

## Install through the manager

1. Copy the module ZIP to the headset, for example to its Download folder.
2. Open **Singularity/Magisk → Modules → Install from storage**.
3. Select `QuestControllerRecovery-0.1.1.zip` and confirm installation.
4. Reboot the headset when ready and restore root if required by your setup.
5. Confirm **Quest Pro Controller Tracking Recovery** is enabled in Modules.

Automatic recovery starts after boot completes plus 20 seconds. Installing this
release enables the listener; it is not an observe-only package.

## Install over ADB

Use an already-authorized ADB connection. Replace `HEADSET_SERIAL` with the device
selector shown by `adb devices`:

```sh
adb devices
adb -s HEADSET_SERIAL push QuestControllerRecovery-0.1.1.zip /sdcard/Download/
adb -s HEADSET_SERIAL shell "su -c 'magisk --install-module /sdcard/Download/QuestControllerRecovery-0.1.1.zip'"
```

Check that Magisk reports a successful installation, then reboot when ready.
The ZIP transfer and module installation write to flash once; the running module
keeps its own state and diagnostics in RAM. The Download-folder ZIP can be deleted
after installation.

## First check

Keep the headset awake and avoid Miracast or other shared Wi-Fi Direct activity.
Hold Meta to recenter, then allow the controllers to reacquire their positions.
Wait at least 90 seconds before trying **Quick Controls → Reset View**.

Normal recentering should still work. If recovery causes problems, disable the
module in the manager. No pairing, calibration, or saved-map changes need undoing.
See [operations and rollback](OPERATIONS.md) for manual recovery and removal.
