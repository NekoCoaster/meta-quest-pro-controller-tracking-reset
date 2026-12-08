"""Build and verify a deterministic Magisk ZIP from module source files."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import zipfile

from check_privacy import inspect_bytes

ROOT = Path(__file__).resolve().parents[1]
MODULE_FILES = {
    "module.prop", "skip_mount", "config.conf", "common.sh", "detect.awk",
    "reset.sh", "watcher.sh", "service.sh", "action.sh", "customize.sh",
}


def main() -> None:
    source = ROOT / "module"
    if {path.name for path in source.iterdir()} != MODULE_FILES:
        raise ValueError("module file inventory differs from the expected file list")
    contents = {}
    for name in sorted(MODULE_FILES):
        path = source / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("module members must be regular files")
        data = path.read_bytes()
        if b"\r" in data:
            raise ValueError(f"{name}: module files must use LF line endings")
        problems = inspect_bytes(name, data)
        if problems:
            raise ValueError("\n".join(problems))
        contents[name] = data
    match = re.search(r"^version=([0-9]+\.[0-9]+\.[0-9]+)$", contents["module.prop"].decode(), re.MULTILINE)
    if not match:
        raise ValueError("module version must be a numeric three-part version")
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    target = output / f"QuestControllerRecovery-{match.group(1)}.zip"
    with zipfile.ZipFile(target, "w") as archive:
        for name, data in contents.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != MODULE_FILES:
            raise ValueError("archive integrity or inventory check failed")
        for name, data in contents.items():
            if archive.read(name) != data:
                raise ValueError("archive differs from source files")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (output / "SHA256SUMS").write_text(f"{digest}  {target.name}\n", encoding="utf-8", newline="\n")
    print(f"Built and verified {target.relative_to(ROOT).as_posix()} ({len(contents)} files)")


if __name__ == "__main__":
    main()
