"""
Local network interface detection.

Finds the IPv4 networks this machine is actually connected to, so
discovery can default to scanning "your own network" instead of requiring
the operator to know their subnet in advance. Falls back gracefully if
psutil isn't available or a platform quirk prevents detection - discovery
can still be run manually against NETWORK_RANGE from settings.
"""
import ipaddress
import socket
from dataclasses import dataclass


@dataclass
class LocalInterface:
    name: str
    ip_address: str
    netmask: str
    network_cidr: str


def _mask_to_prefixlen(netmask: str) -> int:
    return ipaddress.IPv4Network(f"0.0.0.0/{netmask}").prefixlen


def detect_local_interfaces() -> list[LocalInterface]:
    """
    Returns every non-loopback IPv4 interface found on this machine, each
    with its network in CIDR form (e.g. 192.168.1.0/24).

    Uses psutil when available (works cross-platform without shelling out).
    If psutil is missing or detection fails, returns an empty list - the
    caller should fall back to the configured NETWORK_RANGE.
    """
    interfaces: list[LocalInterface] = []
    try:
        import psutil

        for if_name, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET and addr.address and not addr.address.startswith("127."):
                    if not addr.netmask:
                        continue
                    try:
                        prefixlen = _mask_to_prefixlen(addr.netmask)
                        network = ipaddress.IPv4Network(
                            f"{addr.address}/{prefixlen}", strict=False
                        )
                        interfaces.append(
                            LocalInterface(
                                name=if_name,
                                ip_address=addr.address,
                                netmask=addr.netmask,
                                network_cidr=str(network),
                            )
                        )
                    except (ValueError, ipaddress.AddressValueError):
                        continue
    except ImportError:
        # psutil not installed - caller falls back to configured NETWORK_RANGE.
        return []

    return interfaces
