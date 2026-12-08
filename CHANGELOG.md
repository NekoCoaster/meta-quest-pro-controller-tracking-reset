# Changelog

## v0.1.1

Initial downloadable release.

- Recover the controller Wi-Fi and map-sharing connection after Meta-button
  recentering or Quick Controls Reset View.
- Require the supported Quest Pro build, an awake headset, paired Touch Pro
  controllers, exclusive CMS Wi-Fi Direct ownership, and no active controller update.
- Enforce a minimum 90-second cooldown and prevent overlapping recoveries.
- Check observed controller reconnection rather than command delivery alone.
- Keep runtime state and diagnostics in RAM, with persistent debug logging disabled.
- Include manual recovery, disable/removal support, host tests, and a reproducible
  module build.

The installed Meta-button path has been tested after reboot. Further compatibility
and long-term testing remain open; see [validation](docs/VALIDATION.md).
