"""Heuristic privacy gate for source trees, the Git index, and module ZIPs.

Real private values belong in an external denylist, never in this source file.
Diagnostics deliberately omit the matched text.
"""
from __future__ import annotations

import argparse
import ipaddress
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "dist", "build"}
FORBIDDEN_PARTS = {"private", "captures", "logs"}
PATTERNS = {
    "email-in-content": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "MAC-address": re.compile(r"(?i)(?<![0-9a-f])(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?![0-9a-f])"),
    "controller-shaped-ID": re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{16}(?![0-9a-f])"),
    "user-profile-path": re.compile(r"(?i)(?:[a-z]:[\\/]Users[\\/][a-z0-9_.-]+|/(?:home|Users)/[a-z0-9_.-]+)"),
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "GitHub-token": re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
}
IPV4 = re.compile(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b")


def inspect_bytes(name: str, data: bytes, denied: tuple[str, ...] = ()) -> list[str]:
    issues: list[str] = []
    if any(part.lower() in FORBIDDEN_PARTS for part in Path(name).parts):
        issues.append(f"{name}: forbidden capture/private path")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return issues + [f"{name}: unexpected binary content"]
    if "\x00" in text:
        issues.append(f"{name}: unexpected NUL byte")
    for number, line in enumerate(text.splitlines(), 1):
        categories = [category for category, pattern in PATTERNS.items() if pattern.search(line)]
        for candidate in IPV4.findall(line):
            try:
                address = ipaddress.ip_address(candidate)
            except ValueError:
                continue
            if any(address in ipaddress.ip_network((base, prefix)) for base, prefix in (
                (0x0A000000, 8), (0xAC100000, 12), (0xC0A80000, 16),
            )):
                categories.append("private-network-address")
        if any(value.casefold() in line.casefold() for value in denied):
            categories.append("external-private-value")
        for category in sorted(set(categories)):
            issues.append(f"{name}:{number}: {category}")
    return issues


def tree_entries(root: Path):
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError(f"{relative.as_posix()}: symlinks are not allowed")
        if path.is_file():
            yield relative.as_posix(), path.read_bytes()


def staged_entries(root: Path):
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
        cwd=root, capture_output=True, check=True,
    )
    for raw in result.stdout.split(b"\0"):
        if raw:
            name = raw.decode("utf-8")
            content = subprocess.run(["git", "show", ":" + name], cwd=root, capture_output=True, check=True)
            yield name, content.stdout


def archive_entries(path: Path):
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            if info.file_size > 1024 * 1024:
                raise ValueError("unexpected large archive member")
            if info.filename.startswith("/") or ".." in Path(info.filename).parts:
                raise ValueError("unsafe archive member path")
            yield info.filename, archive.read(info)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--denylist-file", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    denied: tuple[str, ...] = ()
    if args.denylist_file:
        denyfile = args.denylist_file.resolve()
        if denyfile.is_relative_to(root):
            parser.error("the private denylist must remain outside the repository")
        denied = tuple(line.strip() for line in denyfile.read_text(encoding="utf-8").splitlines() if line.strip())
    entries = archive_entries(args.archive) if args.archive else staged_entries(root) if args.staged else tree_entries(root)
    count = 0
    issues = []
    for name, data in entries:
        count += 1
        issues.extend(inspect_bytes(name, data, denied))
    if issues:
        print("\n".join(issues))
        return 1
    print(f"Privacy checks passed for {count} files; matched values are never printed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
