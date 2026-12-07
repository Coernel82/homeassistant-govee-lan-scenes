import json
import socket

from custom_components.govee_lan_scenes.core import transport
from custom_components.govee_lan_scenes.core.transport import DiscoveredDevice, parse_scan_reply, scan, scan_message, send


def reply(**over):
    data = {"ip": "192.0.2.10", "device": "AA:BB:CC:DD:EE:FF:00:11", "sku": "h6022"}
    data.update(over)
    return json.dumps({"msg": {"cmd": "scan", "data": data}}).encode()


def test_scan_message():
    assert json.loads(scan_message()) == {"msg": {"cmd": "scan", "data": {"account_topic": "reserve"}}}


def test_parse_valid_reply():
    assert parse_scan_reply(reply()) == DiscoveredDevice("192.0.2.10", "AA:BB:CC:DD:EE:FF:00:11", "H6022")


def test_parse_garbage():
    for data in (b"", b"\xff\xfe", b"not json", b"[]", b"{}", b'{"msg": 5}', b'{"msg":{"cmd":"devStatus","data":{}}}'):
        assert parse_scan_reply(data) is None


def test_parse_missing_fields():
    for key in ("ip", "device", "sku"):
        payload = json.loads(reply())
        del payload["msg"]["data"][key]
        assert parse_scan_reply(json.dumps(payload).encode()) is None
    assert parse_scan_reply(reply(ip=None)) is None


def test_send_real_udp_loopback():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        server.bind(("127.0.0.1", 0))
        server.settimeout(2)
        send("127.0.0.1", b"hello", server.getsockname()[1])
        assert server.recvfrom(100)[0] == b"hello"
    finally:
        server.close()


class FakeSocket:
    instances: list = []
    bind_error = False

    def __init__(self, *args):
        self.closed = False
        self.sent = []
        self.bound = None
        self.queue = [
            reply(),
            b"garbage",
            reply(ip="192.0.2.11", device="AA:BB:CC:DD:EE:FF:00:22", sku="H6841"),
            reply(ip="192.0.2.99"),  # same device id again
        ]
        FakeSocket.instances.append(self)

    def setsockopt(self, *args):
        pass

    def bind(self, addr):
        if FakeSocket.bind_error:
            raise OSError("in use")
        self.bound = addr

    def sendto(self, data, addr):
        self.sent.append((data, addr))

    def settimeout(self, value):
        pass

    def recvfrom(self, size):
        if not self.queue:
            raise TimeoutError
        return self.queue.pop(0), ("192.0.2.1", 4002)

    def close(self):
        self.closed = True


def patch(monkeypatch, bind_error=False):
    FakeSocket.instances = []
    FakeSocket.bind_error = bind_error
    monkeypatch.setattr(transport.socket, "socket", FakeSocket)


def test_scan_collects_and_dedupes(monkeypatch):
    patch(monkeypatch)
    devices = scan(timeout=1.0)
    assert [d.ip for d in devices] == ["192.0.2.10", "192.0.2.11"]
    sock = FakeSocket.instances[0]
    assert sock.closed and sock.bound == ("", 4002)
    assert sock.sent == [(scan_message(), ("239.255.255.250", 4001))]


def test_scan_bind_error(monkeypatch, caplog):
    patch(monkeypatch, bind_error=True)
    assert scan(timeout=0.1) == []
    assert FakeSocket.instances[0].closed
    assert "4002" in caplog.text
