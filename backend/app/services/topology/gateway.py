"""
Default gateway detection.

This is the only network relationship we can determine with real
confidence on a typical machine: "my traffic to the internet goes through
this IP." We use that as the center of the topology view - every
discovered device is connected to the gateway, because on a normal flat
home/office/campus subnet (no visibility into intermediate switches),
that IS the real path traffic takes. This is NOT the same as claiming to
know the physical switch/AP wiring between devices - see the Topology
page's disclaimer in the UI for that distinction.
"""
import platform
import re
import subprocess


def detect_default_gateway() -> str | None:
    system = platform.system()
    try:
        if system == "Linux":
            return _detect_linux()
        if system == "Darwin":
            return _detect_macos()
        if system == "Windows":
            return _detect_windows()
    except Exception:
        # Detection is best-effort - never let this crash the topology page.
        return None
    return None


def _detect_linux() -> str | None:
    try:
        output = subprocess.run(
            ["ip", "route", "show", "default"], capture_output=True, text=True, timeout=5
        ).stdout
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return None
    match = re.search(r"default via (\d{1,3}(?:\.\d{1,3}){3})", output)
    return match.group(1) if match else None


def _detect_macos() -> str | None:
    try:
        output = subprocess.run(
            ["route", "-n", "get", "default"], capture_output=True, text=True, timeout=5
        ).stdout
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return None
    match = re.search(r"gateway:\s*(\d{1,3}(?:\.\d{1,3}){3})", output)
    return match.group(1) if match else None


def _detect_windows() -> str | None:
    try:
        output = subprocess.run(
            ["route", "print", "-4"], capture_output=True, text=True, timeout=5
        ).stdout
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return None
    for line in output.splitlines():
        if line.strip().startswith("0.0.0.0"):
            parts = line.split()
            if len(parts) >= 3:
                candidate = parts[2]
                if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", candidate):
                    return candidate
    return None
