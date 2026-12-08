# Handling diagnostics and private information

Keep raw device logs and platform dumps outside this repository. They can contain
controller IDs, serial numbers, network details, application lists, and room/map
information. Do not publish APKs, native libraries, or decompiled vendor source.
Use synthetic events in tests.

Before committing or attaching a file to a release:

1. Check the complete file list, including untracked files and generated archives.
2. Run `python scripts/check_privacy.py`. For known private values, supply
   `--denylist-file` with a file kept outside the repository. The scanner reports
   locations and categories without printing matched values.
3. Build and scan the ZIP, then scan the exact staged files with `--staged`.
4. Inspect the content manually. Pattern checks cannot identify every private detail.

Git author and committer metadata use the maintainer's configured identity.
That does not permit personal email addresses or identifiers in source, fixtures,
documentation, or release assets.

Ignoring or deleting a file does not remove it from Git history. Redact before
committing. Keep this repository private; public distribution and
licensing require a separate decision.
