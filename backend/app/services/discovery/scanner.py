"""
Safe, authorized-only local network discovery primitives.

This module ONLY does two things, both standard and non-intrusive:
  1. Pings each address in a subnet to see who responds (ICMP echo).
  2. Reads the OS's own ARP table to find MAC addresses for hosts that
     have already communicated with this machine.

It does NOT do port scanning, OS fingerprinting, credential attempts, or
anything that could be considered exploitation or unauthorized access.
Only run this against networks/subnets you are authorized to test - see
the README's "Test Network Setup" section.
"""
import ipaddress
import platform
import re
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

try:
    from ping3 import ping as _ping3_ping
except ImportError:  # pragma: no cover - exercised only if ping3 isn't installed
    _ping3_ping = None

MAX_HOSTS_PER_SCAN = 512  # sanity cap so a huge/misconfigured range can't hang the app
PING_TIMEOUT_SECONDS = 1.0
MAX_WORKERS = 32


@dataclass
class PingResult:
    ip_address: str
    reachable: bool
    latency_ms: float | None


def ping_host(ip_address: str) -> PingResult:
    """
    Sends a single ICMP echo request. Requires the process to have raw-socket
    permission on some platforms (may need sudo/admin on Linux/macOS, or
    Npcap on Windows for ping3's default backend). If ping3 can't run at
    all, this degrades to "unreachable" rather than crashing discovery.
    """
    if _ping3_ping is None:
        return PingResult(ip_address, reachable=False, latency_ms=None)
    try:
        result = _ping3_ping(ip_address, timeout=PING_TIMEOUT_SECONDS, unit="ms")
        if result is None or result is False:
            return PingResult(ip_address, reachable=False, latency_ms=None)
        return PingResult(ip_address, reachable=True, latency_ms=round(float(result), 1))
    except Exception:
        # ping3 raises on permission errors, unreachable hosts, etc. Treat any
        # failure as "unreachable" - discovery should never crash on one bad host.
        return PingResult(ip_address, reachable=False, latency_ms=None)


def ping_sweep(network_cidr: str) -> list[PingResult]:
    """
    Pings every usable host address in the given CIDR range in parallel.
    Capped at MAX_HOSTS_PER_SCAN to avoid accidentally sweeping something
    huge like a /8.
    """
    network = ipaddress.ip_network(network_cidr, strict=False)
    hosts = list(network.hosts())[:MAX_HOSTS_PER_SCAN]

    results: list[PingResult] = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(ping_host, str(ip)): ip for ip in hosts}
        for future in as_completed(futures):
            results.append(future.result())

    return results


def read_arp_table() -> dict[str, str]:
    """
    Returns {ip_address: mac_address} by reading the operating system's own
    ARP cache - i.e. devices this machine has already exchanged packets
    with. This is standard OS-level information, not a network attack.

    NOTE: MAC addresses are not a guaranteed permanent identity. Many
    modern phones/laptops randomize their MAC per network or over time.
    """
    system = platform.system()
    try:
        if system == "Linux":
            return _parse_proc_net_arp()
        else:
            return _parse_arp_command_output()
    except Exception:
        # Never let ARP table reading crash discovery - MAC address is
        # optional enrichment, not required for a device to be discovered.
        return {}


def _parse_proc_net_arp() -> dict[str, str]:
    arp_table: dict[str, str] = {}
    try:
        with open("/proc/net/arp") as f:
            lines = f.readlines()[1:]  # skip header
        for line in lines:
            parts = line.split()
            if len(parts) >= 4:
                ip_address, _, _, mac = parts[0], parts[1], parts[2], parts[3]
                if mac and mac != "00:00:00:00:00:00":
                    arp_table[ip_address] = mac.upper()
    except FileNotFoundError:
        pass
    return arp_table


def _parse_arp_command_output() -> dict[str, str]:
    """Fallback for macOS/Windows using the system `arp -a` command."""
    arp_table: dict[str, str] = {}
    try:
        output = subprocess.run(
            ["arp", "-a"], capture_output=True, text=True, timeout=5
        ).stdout
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return arp_table

    # Matches both "192.168.1.1 ... at aa:bb:cc:dd:ee:ff" (macOS) and
    # "192.168.1.1  aa-bb-cc-dd-ee-ff  dynamic" (Windows) style lines.
    pattern = re.compile(
        r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}).*?"
        r"([0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-]"
        r"[0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2})"
    )
    for line in output.splitlines():
        match = pattern.search(line)
        if match:
            ip_address, mac = match.group(1), match.group(2).replace("-", ":").upper()
            arp_table[ip_address] = mac
    return arp_table


def resolve_hostname(ip_address: str) -> str | None:
    """Reverse DNS lookup. Best-effort - many devices won't have a PTR record."""
    try:
        return socket.gethostbyaddr(ip_address)[0]
    except (socket.herror, socket.gaierror, OSError):
        return None
