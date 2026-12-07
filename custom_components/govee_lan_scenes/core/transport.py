"""UDP transport for the Govee LAN API: discovery and sending."""

from __future__ import annotations

import json
import logging
import socket
import time
from dataclasses import dataclass

_LOGGER = logging.getLogger(__name__)

SCAN_ADDRESS = ("239.255.255.250", 4001)
SCAN_REPLY_PORT = 4002


@dataclass(frozen=True)
class DiscoveredDevice:
    ip: str
    device_id: str
    model: str


def scan_message() -> bytes:
    return json.dumps({"msg": {"cmd": "scan", "data": {"account_topic": "reserve"}}}, separators=(",", ":")).encode()


def parse_scan_reply(data: bytes) -> DiscoveredDevice | None:
    """Parse a scan reply; ``None`` for anything malformed."""
    try:
        msg = json.loads(data)["msg"]
        if msg["cmd"] != "scan":
            return None
        info = msg["data"]
        ip, device_id, model = info["ip"], info["device"], info["sku"]
    except (ValueError, KeyError, TypeError):
        return None
    if not all(isinstance(v, str) and v for v in (ip, device_id, model)):
        return None
    return DiscoveredDevice(ip=ip, device_id=device_id, model=model.upper())


def scan(timeout: float = 3.0) -> list[DiscoveredDevice]:
    """Multicast a scan and collect replies for ``timeout`` seconds. Blocking."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("", SCAN_REPLY_PORT))
        except OSError as err:
            _LOGGER.warning("Cannot bind UDP port %s for discovery: %s", SCAN_REPLY_PORT, err)
            return []
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        sock.sendto(scan_message(), SCAN_ADDRESS)
        found: dict[str, DiscoveredDevice] = {}
        deadline = time.monotonic() + timeout
        while (remaining := deadline - time.monotonic()) > 0:
            sock.settimeout(remaining)
            try:
                data, _addr = sock.recvfrom(4096)
            except (TimeoutError, socket.timeout):
                break
            except OSError as err:
                _LOGGER.warning("Discovery receive failed: %s", err)
                break
            device = parse_scan_reply(data)
            if device is not None:
                found.setdefault(device.device_id, device)
        return list(found.values())
    finally:
        sock.close()


def send(ip: str, message: bytes, port: int = 4003) -> None:
    """Send one UDP datagram."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.sendto(message, (ip, port))
    finally:
        sock.close()
