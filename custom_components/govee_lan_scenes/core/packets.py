"""Encoding of Govee BLE-style 20-byte frames and the LAN ``ptReal`` message."""

from __future__ import annotations

import base64
import json
from functools import reduce

from .rules import header_for

LAN_PORT = 4003
_DATA_LEN = 19


def finish_frame(data: bytes | list[int]) -> bytes:
    """Pad to 19 bytes with zeros and append the XOR checksum (20 bytes in total)."""
    if len(data) > _DATA_LEN:
        raise ValueError(f"frame data too long: {len(data)} > {_DATA_LEN}")
    body = bytes(data).ljust(_DATA_LEN, b"\x00")
    return body + bytes([reduce(lambda a, b: a ^ b, body, 0)])


def scene_frames(code: int, param: str | None, model: str) -> list[bytes]:
    """Build the frames that start a scene: parameter frames (always at least one), then the code frame."""
    if not 0 <= code <= 0xFFFF:
        raise ValueError(f"scene code out of range: {code}")
    raw = base64.b64decode(param) if param else b""
    header, payload = header_for(model, raw)

    # Stream of bytes: first frame a3 00 01 <count> <header>, continuation frames a3 <index>, all 19 bytes wide.
    stream = [0xA3, 0x00, 0x01, 0x00, *header]
    rows = 0
    last_index = 1  # position of the index byte of the last frame
    for byte in payload:
        if len(stream) % _DATA_LEN == 0:
            rows += 1
            stream.append(0xA3)
            last_index = len(stream)
            stream.append(rows)
        stream.append(byte)
    stream[last_index] = 0xFF  # the last parameter frame carries ff instead of its index
    stream[3] = rows + 1  # number of a3 frames

    frames = [finish_frame(stream[i : i + _DATA_LEN]) for i in range(0, len(stream), _DATA_LEN)]
    frames.append(finish_frame([0x33, 0x05, 0x04, code & 0xFF, code >> 8]))
    return frames


def ptreal_message(frames: list[bytes]) -> bytes:
    """Wrap frames into the LAN ``ptReal`` JSON message."""
    commands = [base64.b64encode(frame).decode("ascii") for frame in frames]
    message = {"msg": {"cmd": "ptReal", "data": {"command": commands}}}
    return json.dumps(message, separators=(",", ":")).encode("utf-8")
