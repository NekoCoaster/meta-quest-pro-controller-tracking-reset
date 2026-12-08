# Tracking behavior and recovery notes

## Why restart the controller connection?

A controller Wi-Fi/map-sharing restart recovered positional drift while keeping
the headset awake. During testing, both controllers reconnected, reacquired valid
maps, and returned to 6DoF without restarting the headset tracking or management
processes. The controllers also returned to their correct physical positions.

After installation and a fresh reboot/root restoration, Meta-button recentering
triggered the same reacquisition behavior. It began after roughly 5–10 seconds.
The post-reboot result was confirmed visually; a separate instrumentation trace
was not collected for that test.

A direct Touch Pro reboot command was investigated but not established. Headset
root does not provide controller root or a controller ADB shell. The recovery
module uses the existing `cm_wifi` diagnostic interface instead.

## Symptoms that need separate diagnosis

- `6 DoF` and valid map lookup do not guarantee accurate controller positions.
- A stationary controller can be classified as not in hand even while held.
  A model disappearing until movement can reflect presence detection or rendering
  suppression; it does not by itself prove sleep or connection loss.
- Controller drift with a stable displayed world suggests a separate controller
  alignment problem, but does not provide ground-truth headset pose measurement.
- Headset-side submap-validation warnings coincided with one drift capture. Their
  role in the drift remains unknown.
- Reduced stability with visible lights off and IR lamps on motivated the recovery
  workaround. The cause of that regression and a permanent fix remain unresolved.

## Interfaces and rejected approaches

The installed controller-management path includes `com.oculus.os.cm`,
`OVRRemoteService`, `cm_wifi`, and Wi-Fi RPC/map sharing. Pulsar and Wi-Fi appear
as separate links in its state machine. Pulsar carries management and tracking
status messages; Wi-Fi carries maps and IP RPC. The underlying Pulsar radio
protocol was not verified.

Kernel snapshots do not include the complete proprietary management stack.
`QRC_REBOOT` and `setControllerSleepMode` in unrelated driver paths were not
established as Touch Pro interfaces and were never invoked. A native debug
`reset battery` command cleared a headset-side override rather than rebooting a
controller. Crashing a service, forcing an update, and disconnecting a transport
are not substitutes for an understood reboot operation.
