"""ADB device discovery and low-level command execution.

Works with any emulator that exposes ADB. Multi-instance managers listen on
predictable localhost ports, so `discover()` can also probe and connect them:

  - LDPlayer 9:  5555, 5557, 5559, ...          (5555 + 2*n)
  - MuMu 12:     16384, 16416, 16448, ...       (16384 + 32*n)
  - BlueStacks:  5555 (enable ADB in settings; extra instances vary)
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

ADB = "adb"

WELL_KNOWN_PORTS = [5555 + 2 * n for n in range(8)] + [16384 + 32 * n for n in range(8)]


class AdbError(RuntimeError):
    pass


def _run(args: list[str], timeout: float = 30.0, binary: bool = False) -> bytes | str:
    proc = subprocess.run(
        [ADB, *args],
        capture_output=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        raise AdbError(f"adb {' '.join(args)} failed: {proc.stderr.decode(errors='replace').strip()}")
    return proc.stdout if binary else proc.stdout.decode(errors="replace")


def connect_port(port: int) -> bool:
    """Try `adb connect 127.0.0.1:<port>`. Returns True if it connected."""
    try:
        out = _run(["connect", f"127.0.0.1:{port}"], timeout=5.0)
    except (AdbError, subprocess.TimeoutExpired):
        return False
    return "connected" in out


def list_serials() -> list[str]:
    out = _run(["devices"])
    serials = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) == 2 and parts[1] == "device":
            serials.append(parts[0])
    return serials


def discover(probe_ports: bool = True) -> list[str]:
    """Return serials of all online devices, probing well-known emulator ports first."""
    if probe_ports:
        for port in WELL_KNOWN_PORTS:
            connect_port(port)
    return list_serials()


@dataclass
class Device:
    """One emulator instance, addressed by ADB serial."""

    serial: str

    def shell(self, *args: str, timeout: float = 30.0) -> str:
        return _run(["-s", self.serial, "shell", *args], timeout=timeout)

    def screencap_png(self) -> bytes:
        return _run(["-s", self.serial, "exec-out", "screencap", "-p"], binary=True)

    def tap(self, x: int, y: int) -> None:
        self.shell("input", "tap", str(int(x)), str(int(y)))

    def swipe(self, x1: int, y1: int, x2: int, y2: int, ms: int = 300) -> None:
        self.shell("input", "swipe", *map(str, (int(x1), int(y1), int(x2), int(y2), int(ms))))

    def keyevent(self, code: str | int) -> None:
        self.shell("input", "keyevent", str(code))

    def launch(self, package: str) -> None:
        self.shell("monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1")

    def force_stop(self, package: str) -> None:
        self.shell("am", "force-stop", package)

    def clear_app_data(self, package: str) -> None:
        """Full data wipe. DIGIMON UP has in-game account delete, so this is a fallback."""
        self.shell("pm", "clear", package)

    def resolution(self) -> tuple[int, int]:
        out = self.shell("wm", "size")
        # "Physical size: 1080x1920"
        wh = out.strip().split()[-1]
        w, h = wh.split("x")
        return int(w), int(h)
