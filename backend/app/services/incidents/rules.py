"""
Rule-based root-cause analysis.

Deliberately NOT a machine-learning model - just correlation rules, as
specified. Every generated "cause" is phrased as an inference ("Likely",
"Possible", "Evidence suggests"), never presented as a confirmed fact.
The UI is expected to keep Observed Evidence visually separate from this
inference.
"""
from dataclasses import dataclass

from app.models.incident import IncidentSeverity, IncidentType


@dataclass
class RootCauseResult:
    possible_cause: str
    recommended_action: str


def analyze_segment_failure(device_count: int, subnet: str) -> RootCauseResult:
    return RootCauseResult(
        possible_cause=(
            f"Possible infrastructure/path issue: {device_count} devices on {subnet} became "
            "unhealthy at roughly the same time. When multiple otherwise-unrelated devices fail "
            "together, the shared cause is more often the network path than each individual device."
        ),
        recommended_action=(
            "Check the shared infrastructure for this segment first: the gateway/router, the "
            "switch, or the access point serving these devices, before troubleshooting individual "
            "machines."
        ),
    )


def analyze_device_specific(incident_type: IncidentType, metric_value: str) -> RootCauseResult:
    if incident_type == IncidentType.DEVICE_OFFLINE:
        return RootCauseResult(
            possible_cause=(
                "Likely a device-specific issue: this device stopped responding while other "
                "devices on the network remained healthy, which points away from a network-wide "
                "problem."
            ),
            recommended_action=(
                "Check whether the device is powered on and connected. If it's a wireless device, "
                "confirm it's still associated with the access point. Consider whether it recently "
                "changed IP/MAC address (some devices randomize their MAC)."
            ),
        )
    if incident_type == IncidentType.HIGH_LATENCY:
        return RootCauseResult(
            possible_cause=(
                f"Latency has remained elevated ({metric_value}) on this device while others are "
                "unaffected. Evidence suggests a local factor - Wi-Fi signal strength, a "
                "bandwidth-heavy process on the device, or a weak physical link - rather than a "
                "network-wide issue."
            ),
            recommended_action=(
                "Check the device's signal strength (if wireless) or cable connection (if wired), "
                "and check for bandwidth-heavy applications running on it."
            ),
        )
    # PACKET_LOSS
    return RootCauseResult(
        possible_cause=(
            f"Packet loss has exceeded the configured threshold ({metric_value}) on this device "
            "specifically. This pattern is often associated with a weak wireless signal, "
            "interference, or an unstable physical connection for this one device."
        ),
        recommended_action=(
            "Move the device closer to the access point or check for wireless interference. If "
            "wired, check the cable and switch port."
        ),
    )


def analyze_congestion(latency_ms: float, packet_loss_pct: float) -> RootCauseResult:
    """Used when a single device shows BOTH high latency and high packet loss together."""
    return RootCauseResult(
        possible_cause=(
            f"This device shows both elevated latency ({latency_ms:.0f}ms) and packet loss "
            f"({packet_loss_pct:.1f}%) at the same time. Evidence suggests network congestion or "
            "an unstable path, rather than two unrelated problems."
        ),
        recommended_action=(
            "Check for bandwidth-heavy activity on the network (large downloads, streaming, "
            "backups) and check the physical/wireless path to this device for instability."
        ),
    )


def severity_for_latency(latency_ms: float, warning_ms: float, critical_ms: float) -> IncidentSeverity:
    if latency_ms >= critical_ms:
        return IncidentSeverity.CRITICAL
    if latency_ms >= warning_ms:
        return IncidentSeverity.WARNING
    return IncidentSeverity.INFO


def severity_for_packet_loss(loss_pct: float, warning_pct: float, critical_pct: float) -> IncidentSeverity:
    if loss_pct >= critical_pct:
        return IncidentSeverity.CRITICAL
    if loss_pct >= warning_pct:
        return IncidentSeverity.WARNING
    return IncidentSeverity.INFO
