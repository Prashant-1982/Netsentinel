"""
Topology graph construction.

Real mode: every discovered device connects to the detected default
gateway. This is honest - it's the actual path traffic takes on a flat
subnet - but it is NOT a claim about physical switch/AP wiring, which we
have no way to determine without SNMP/vendor API access. The UI must make
this distinction clear.

Demo mode: a clearly-labeled, hard-coded example topology (Gateway ->
Switch -> a handful of devices) for demonstrating what the page looks
like when richer topology data is available, e.g. via a future SNMP
integration. Every node/edge in demo mode is flagged is_simulated=True.
"""
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.models.device import Device
from app.services.topology.gateway import detect_default_gateway

DEVICE_TYPE_KEYWORDS = {
    "phone": ["iphone", "android", "phone", "pixel", "galaxy"],
    "laptop": ["laptop", "macbook", "thinkpad", "notebook"],
    "desktop": ["desktop", "pc", "imac", "workstation"],
    "tv": ["tv", "roku", "chromecast", "firetv", "appletv"],
    "printer": ["printer", "canon", "epson", "hp-"],
}


@dataclass
class TopologyNode:
    id: str
    label: str
    node_type: str  # gateway | laptop | desktop | phone | tv | printer | device
    status: str
    ip_address: str | None
    device_id: int | None = None
    is_simulated: bool = False


@dataclass
class TopologyEdge:
    id: str
    source: str
    target: str
    is_simulated: bool = False


@dataclass
class TopologyResult:
    nodes: list[TopologyNode] = field(default_factory=list)
    edges: list[TopologyEdge] = field(default_factory=list)
    gateway_detected: bool = False
    gateway_ip: str | None = None
    is_demo: bool = False
    note: str = ""


def _infer_device_type(device: Device) -> str:
    """
    Best-effort guess from the hostname - NOT authoritative. Most devices
    won't match any keyword and are just shown as a generic "device" node,
    which is the honest default rather than guessing wrong.
    """
    haystack = f"{device.hostname or ''} {device.name or ''}".lower()
    for device_type, keywords in DEVICE_TYPE_KEYWORDS.items():
        if any(kw in haystack for kw in keywords):
            return device_type
    return "device"


def build_topology(db: Session) -> TopologyResult:
    gateway_ip = detect_default_gateway()
    devices = db.query(Device).all()

    if gateway_ip is None:
        return TopologyResult(
            nodes=[],
            edges=[],
            gateway_detected=False,
            gateway_ip=None,
            is_demo=False,
            note=(
                "Could not automatically detect your network's gateway on this system, so a real "
                "topology can't be drawn. This can happen due to OS permissions or an unsupported "
                "platform. Try Demo Topology mode to see an example layout instead."
            ),
        )

    nodes = [
        TopologyNode(id="gateway", label=f"Gateway ({gateway_ip})", node_type="gateway", status="online", ip_address=gateway_ip)
    ]
    edges = []
    for device in devices:
        node_id = f"device-{device.id}"
        nodes.append(
            TopologyNode(
                id=node_id,
                label=device.name,
                node_type=_infer_device_type(device),
                status=device.status.value,
                ip_address=device.ip_address,
                device_id=device.id,
            )
        )
        edges.append(TopologyEdge(id=f"e-gateway-{device.id}", source="gateway", target=node_id))

    return TopologyResult(
        nodes=nodes,
        edges=edges,
        gateway_detected=True,
        gateway_ip=gateway_ip,
        is_demo=False,
        note=(
            "Every device connects to the gateway because that's the real path traffic takes on a "
            "flat subnet. This does NOT represent actual switch/access-point wiring between "
            "devices - that level of detail requires SNMP or vendor API access this app doesn't "
            "have yet."
        ),
    )


def build_demo_topology() -> TopologyResult:
    nodes = [
        TopologyNode(id="demo-gateway", label="Gateway (192.168.1.1)", node_type="gateway", status="online", ip_address="192.168.1.1", is_simulated=True),
        TopologyNode(id="demo-switch", label="Switch (simulated)", node_type="switch", status="online", ip_address=None, is_simulated=True),
        TopologyNode(id="demo-ap", label="Access Point (simulated)", node_type="access_point", status="warning", ip_address="192.168.1.2", is_simulated=True),
        TopologyNode(id="demo-laptop", label="Demo Laptop", node_type="laptop", status="online", ip_address="192.168.1.10", is_simulated=True),
        TopologyNode(id="demo-desktop", label="Demo Desktop", node_type="desktop", status="online", ip_address="192.168.1.11", is_simulated=True),
        TopologyNode(id="demo-phone-1", label="Demo Phone A", node_type="phone", status="offline", ip_address="192.168.1.20", is_simulated=True),
        TopologyNode(id="demo-phone-2", label="Demo Phone B", node_type="phone", status="online", ip_address="192.168.1.21", is_simulated=True),
    ]
    edges = [
        TopologyEdge(id="e-demo-1", source="demo-gateway", target="demo-switch", is_simulated=True),
        TopologyEdge(id="e-demo-2", source="demo-gateway", target="demo-ap", is_simulated=True),
        TopologyEdge(id="e-demo-3", source="demo-switch", target="demo-laptop", is_simulated=True),
        TopologyEdge(id="e-demo-4", source="demo-switch", target="demo-desktop", is_simulated=True),
        TopologyEdge(id="e-demo-5", source="demo-ap", target="demo-phone-1", is_simulated=True),
        TopologyEdge(id="e-demo-6", source="demo-ap", target="demo-phone-2", is_simulated=True),
    ]
    return TopologyResult(
        nodes=nodes,
        edges=edges,
        gateway_detected=True,
        gateway_ip="192.168.1.1",
        is_demo=True,
        note=(
            "This is example/simulated data showing what a richer topology (with switch and "
            "access-point detail) would look like. It does not reflect your real network."
        ),
    )
