"""Host-only tests. No ADB, real identifiers, or headset operations."""
from pathlib import Path
import os
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "module"
SHELL = os.environ.get("TEST_SHELL") or shutil.which("bash") or shutil.which("sh")


def quote(path):
    return shlex.quote(Path(path).as_posix())


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def event(time, pid, tag, message):
    return f"{time:.3f} {pid} 33 I {tag}: {message}\n"


def sequence(time=1000, shell_pid=11, runtime_pid=22):
    return (
        event(time, shell_pid, "Shell", "sound with event name recenterInitiated")
        + event(time + 1, runtime_pid, "VrRuntimeService", "RuntimeServiceSDKServer::RecenterLocalSpace_Internal")
        + event(time + 1.001, shell_pid, "Shell", "sound with event name recenterComplete")
    )


class ParserTests(unittest.TestCase):
    def parse(self, data, cutoff=0):
        self.assertTrue(SHELL, "A POSIX shell with awk is required; set TEST_SHELL")
        result = subprocess.run(
            [SHELL, "-c", f"awk -v cutoff={cutoff} -f {quote(MODULE / 'detect.awk')}"],
            input=data, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def test_sequence_boundaries(self):
        start = event(1000, 11, "Shell", "sound with event name recenterInitiated")
        runtime = event(1001, 22, "VrRuntimeService", "RuntimeServiceSDKServer::RecenterLocalSpace_Internal")
        end = event(1001.001, 11, "Shell", "sound with event name recenterComplete")
        cases = {
            "complete": (sequence(), 1),
            "no initiation": (runtime + end, 0),
            "no runtime": (start + end, 0),
            "no completion": (start + runtime, 0),
            "wrong shell PID": (start + runtime + event(1001.001, 44, "Shell", "sound with event name recenterComplete"), 0),
            "duplicate completion": (sequence() + end, 1),
            "too long": (start + sequence(1011)[len(start):], 0),
            "clock reversal": (start + event(999, 22, "VrRuntimeService", "RuntimeServiceSDKServer::RecenterLocalSpace_Internal") + end, 0),
            "late runtime confirmation": (start + runtime + event(1002, 11, "Shell", "sound with event name recenterComplete"), 0),
            "two recenters": (sequence() + sequence(1004), 2),
            "short button press": (event(1000, 11, "SystemButtonHandler", "onButtonUp: DOWN_BEFORE_SHORT_PRESS -> SHORT_PRESS_PENDING"), 0),
            "malformed record": ("unstructured message recenterComplete\n", 0),
        }
        for name, (data, expected) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(len(self.parse(data)), expected)

    def test_stale_replay(self):
        self.assertEqual(self.parse(sequence(), cutoff=1002), [])

    def test_shell_syntax(self):
        self.assertTrue(SHELL)
        for path in MODULE.glob("*.sh"):
            with self.subTest(file=path.name):
                result = subprocess.run([SHELL, "-n", path.as_posix()], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


class RecoveryControlTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SHELL, "A POSIX shell is required; set TEST_SHELL")
        self.scratch = tempfile.TemporaryDirectory(prefix="controller-recovery-test-")
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.module = self.root / "module"
        self.state = self.root / "state"
        self.bin = self.root / "bin"
        for directory in (self.module, self.state, self.bin):
            directory.mkdir()
        write(self.bin / "getprop", "#!/bin/sh\necho 1\n")
        write(self.bin / "pidof", "#!/bin/sh\necho 101 202\n")
        write(self.bin / "bb", """#!/bin/sh
command=$1; shift
case "$command" in
 flock|sleep) exit 0;;
 *) exec "$command" "$@";;
esac
""")
        for path in self.bin.iterdir():
            path.chmod(0o755)
        common = (MODULE / "common.sh").read_text()
        common += "\nBB=" + quote(self.bin / "bb") + "\nSTATE=" + quote(self.state) + "\nMOCKROOT=" + quote(self.root) + """
compatible() { return 0; }
audit() { :; }
uptime_seconds() { cat "$MOCKROOT/clock"; }
bounded_dump() {
 case "$1:$2" in
 power:) n=$(cat "$MOCKROOT/clock"); delay=$(cat "$MOCKROOT/delay"); echo $((n+delay)) > "$MOCKROOT/clock"; echo 'mWakefulness=Awake';;
 OVRRemoteService:) printf 'Paired device: Type: Right, Model: STARLET\\nPaired device: Type: Left, Model: STARLET\\nWiFi: Connected\\nWiFi: Connected\\nCurrent state: Running\\nCurrent state: Running\\n';;
 cm_wifi:stop) printf 'STOP %s\\n' "$(cat "$MOCKROOT/clock")" >> "$MOCKROOT/calls";;
 cm_wifi:start) echo START >> "$MOCKROOT/calls";;
 cm_wifi:) [ "$(cat "$MOCKROOT/owner")" != UNAVAILABLE ] || return 1; printf 'P2pWifiResourceState: %s\\nAny controller updating: %s\\n' "$(cat "$MOCKROOT/owner")" "$(cat "$MOCKROOT/updating")";;
 *) return 1;;
 esac
}
"""
        self.common = self.module / "common.sh"
        write(self.common, common)
        write(self.module / "config.conf", (MODULE / "config.conf").read_text())
        reset = (MODULE / "reset.sh").read_text().replace("/system/bin/getprop", quote(self.bin / "getprop")).replace("/system/bin/pidof", quote(self.bin / "pidof"))
        write(self.module / "reset.sh", reset)
        self.prepare()

    def prepare(self, clock=100, delay=0, owner="SERVICE_CMS", updating="false"):
        for name, value in (("clock", clock), ("delay", delay), ("owner", owner), ("updating", updating)):
            write(self.root / name, str(value) + "\n")
        write(self.root / "calls", "")
        (self.state / "last-attempt").unlink(missing_ok=True)

    def run_reset(self):
        return subprocess.run([SHELL, (self.module / "reset.sh").as_posix(), "--manual"], capture_output=True, text=True, timeout=10)

    def stops(self):
        return [int(line.split()[1]) for line in (self.root / "calls").read_text().splitlines() if line.startswith("STOP ")]

    def test_slow_then_fast_preflight_cooldown(self):
        self.prepare(delay=11)
        result = self.run_reset()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.stops(), [111])
        self.assertEqual((self.state / "last-attempt").read_text().strip(), "111")
        write(self.root / "clock", "190\n")
        write(self.root / "delay", "0\n")
        self.assertIn("Cooldown active", self.run_reset().stdout)
        self.assertEqual(self.stops(), [111])
        write(self.root / "clock", "202\n")
        self.assertEqual(self.run_reset().returncode, 0)
        self.assertEqual(self.stops(), [111, 202])

    def test_refuse_shared_unknown_or_updating(self):
        for owner, updating in (("SERVICE_MIRACAST", "false"), ("IDLE", "false"), ("UNKNOWN", "false"), ("UNAVAILABLE", "false"), ("SERVICE_CMS", "true")):
            with self.subTest(owner=owner, updating=updating):
                self.prepare(owner=owner, updating=updating)
                self.assertNotEqual(self.run_reset().returncode, 0)
                self.assertEqual(self.stops(), [])

    def test_delivery_without_reconnection_is_not_success(self):
        write(self.common, self.common.read_text().replace("WiFi: Connected", "WiFi: Requested"))
        result = self.run_reset()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not confirmed", result.stdout)
        self.assertEqual(len(self.stops()), 1)


if __name__ == "__main__":
    unittest.main()
