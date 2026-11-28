"""
NetworkController abstraction.

IMPORTANT REALISM NOTE:
A generic Python application running on a single host CANNOT universally
block, disconnect, or restrict an arbitrary device on a network. That
capability only exists if there is an authorized, supported integration
with the actual infrastructure that controls the network -- a router API,
an access point controller, a managed switch, or similar.

This module defines the interface every controller adapter must implement.
Until a real, supported integration is configured, NetSentinel uses
MockController, which simulates the action for demo/hackathon purposes and
is clearly labeled as simulated everywhere it appears (API responses,
audit log entries, and the UI).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ControllerActionResult:
    success: bool
    simulated: bool
    message: str


class NetworkController(ABC):
    """Interface for anything capable of actually enforcing device access rules."""

    name: str = "base"

    @abstractmethod
    def block_device(self, ip_address: str, mac_address: str | None) -> ControllerActionResult: ...

    @abstractmethod
    def unblock_device(self, ip_address: str, mac_address: str | None) -> ControllerActionResult: ...

    @abstractmethod
    def disconnect_device(self, ip_address: str, mac_address: str | None) -> ControllerActionResult: ...


class MockController(NetworkController):
    """
    Safe demonstration controller.

    Does not touch any real network hardware. Always "succeeds" so the
    incident-response / management workflow can be demoed end-to-end, but
    every result is explicitly marked simulated=True.
    """

    name = "mock"

    def block_device(self, ip_address: str, mac_address: str | None) -> ControllerActionResult:
        return ControllerActionResult(
            success=True,
            simulated=True,
            message=(
                f"SIMULATED: would block {ip_address} "
                f"(mac={mac_address or 'unknown'}). No real router/AP integration is configured."
            ),
        )

    def unblock_device(self, ip_address: str, mac_address: str | None) -> ControllerActionResult:
        return ControllerActionResult(
            success=True,
            simulated=True,
            message=f"SIMULATED: would unblock {ip_address}. No real integration is configured.",
        )

    def disconnect_device(self, ip_address: str, mac_address: str | None) -> ControllerActionResult:
        return ControllerActionResult(
            success=True,
            simulated=True,
            message=f"SIMULATED: would force-disconnect {ip_address}. No real integration is configured.",
        )


def get_active_controller() -> NetworkController:
    """
    Returns whichever controller is currently active.

    Today this always returns MockController. When a real RouterController /
    AccessPointController / SwitchController adapter is implemented and
    configured (see .env), this factory is the single place that decides
    which one to use.
    """
    return MockController()
