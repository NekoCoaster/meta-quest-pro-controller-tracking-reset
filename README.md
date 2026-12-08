# Quest Pro Controller Tracking Recovery

A Singularity-Magisk module that helps recover Touch Pro controller drift without
putting the headset to sleep. Recenter with the Meta button or **Quick Controls â†’ Reset View**
and the module restarts the controller Wi-Fi and map-sharing connection locally.
No PC, network ADB, or internet connection is needed during use.

The installed Meta-button shortcut has been tested after a fresh reboot and root
restoration. Controller reacquisition began after roughly **5â€“10 seconds** and
returned the controllers to their correct positions. Both recenter routes passed
live listener tests; the installed Quick Controls route and long-term reliability
still need further testing. This is a least intrusive automatic tracking recovery workaround
for intermediate tracking loss, and not a substitute for controller reboots.

## Requirements

**Quest Pro headset rooted using** [Singularity](https://github.com/Lumince/singularity),
running Horizon OS **2.7.0**, build **5150387.2440.340**
(Android incremental `51503870024400340`), with its custom **Singularity-Magisk** fork.

With an authorized ADB connection, check the Horizon OS version and headset build:

```sh
adb shell getprop ro.hzos.build.display_name
adb shell getprop ro.build.version.incremental
```

Print only the firmware version and build number for each controller:

```sh
adb shell "dumpsys OVRRemoteService | sed -n -E 's/.*Type: *([^,]+),.*Firmware: *([^,]+),.*/\1 firmware: \2/p; s@.*build fingerprint.*/([0-9]+):.*@Build: \1@p'"
```

Each `Build` line belongs to the controller immediately above it. Serial numbers,
controller IDs, and other dump details are omitted. If multiple devices are connected, add
`-s HEADSET_SERIAL` after `adb` to select the headset.

Tested on Touch Pro controller firmware build **`51646250024300400`**
(reported firmware version **1.47.65535**).

For support on other Singularity-rooted headsets, fork this repository and point
your AI agent to it, with root ADB access to your headset for compatibility checks
and verification. Version **0.1.1** currently accepts only the headset build above;
verify compatibility before changing its device or build guards.

## Download and install

Open this repository's **Releases** page and download
**`QuestControllerRecovery-0.1.1.zip`** from the v0.1.1 assets. Use the module ZIP,
not GitHub's automatically generated source-code archives.

Install it through **Singularity/Magisk â†’ Modules â†’ Install from storage**, then
reboot when ready. The listener starts after boot completes plus 20 seconds.
[Installation instructions](docs/INSTALL.md) include checksum verification,
ADB installation, and removal.

## Using it

Recenter normally. The headset completes its usual recenter first, then the module
requests controller recovery if its safety checks pass. The controllers may drift
briefly while reacquiring their positions. Allow about 5â€“20 seconds.

There is a minimum **90-second cooldown** between recoveries. Recentring during
that interval still works normally, but does not restart the controller connection.
The module also provides a manual Action script where the installed manager
supports an Action button.

Recovery runs this existing controller-management operation:

```sh
dumpsys cm_wifi stop
sleep 2
dumpsys cm_wifi start
```

It leaves the headset awake and does not reboot controllers, restart the full
headset tracking service, or edit firmware, pairing, calibration, or saved maps.

## Storage and limits

- Runtime files stay in verified `/dev` tmpfs: locks, cooldown state, pipes, and
  the latest diagnostic snapshots. Persistent debug logging is off. Installation,
  updates, and removal write the module files to flash; normal operation does not
  persist its own logs or state. Android and Magisk logging are separate.
- Wi-Fi Direct is shared with services such as Miracast. Recovery is skipped unless
  the controller service owns that resource and no controller update is active.
  Avoid starting another Wi-Fi Direct activity during recovery: the ownership check
  and reset are separate operations, so a simultaneous ownership change is possible.
- The listener reads recenter messages without intercepting buttons or replacing
  normal recentering. If those messages change or disappear, it stops matching.
  There are no Zygisk hooks, system-file overlays, or custom SELinux rules.

[Operations and rollback](docs/OPERATIONS.md) explains pausing, manual recovery,
and troubleshooting. [Validation](docs/VALIDATION.md) separates tested behavior
from remaining checks.

## Build and test

Building requires Python 3.10+ with no third-party packages. Host tests also need
a POSIX shell, `awk`, and `grep`. Git Bash works on Windows; set `TEST_SHELL` to
its `bash.exe` if needed.

```sh
python -m unittest discover -s tests -v
python scripts/check_privacy.py
python scripts/build.py
```

The ZIP and `SHA256SUMS` are written to `dist/`. Tests use synthetic events and
stubbed platform commands; they never connect to a headset.

The source is in `module/`. [Design](docs/DESIGN.md) describes the event sequence
and recovery guards. [Research notes](docs/RESEARCH.md) explain the symptoms and
rejected approaches. [Privacy](docs/PRIVACY.md) covers handling device diagnostics.

No distribution license has been selected yet.
