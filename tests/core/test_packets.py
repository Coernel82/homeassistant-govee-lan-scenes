import base64
import json
from pathlib import Path

import pytest

from custom_components.govee_lan_scenes.core.packets import finish_frame, ptreal_message, scene_frames

VECTORS = json.loads((Path(__file__).parent / "data" / "golden_vectors.json").read_text(encoding="utf-8"))["vectors"]


@pytest.mark.parametrize("vector", VECTORS, ids=[f"{v['model']}-{v['scene']}" for v in VECTORS])
def test_golden_vector(vector):
    frames = scene_frames(vector["code"], vector["param"], vector["model"])
    assert [f.hex() for f in frames] == vector["frames"]


def test_finish_frame_pads_and_checksums():
    frame = finish_frame([0x33, 0x05, 0x04, 0x2A, 0x00])
    assert len(frame) == 20
    assert frame[:5] == bytes([0x33, 0x05, 0x04, 0x2A, 0x00])
    assert frame[5:19] == bytes(14)
    assert frame[19] == 0x33 ^ 0x05 ^ 0x04 ^ 0x2A


def test_finish_frame_accepts_bytes_and_full_length():
    data = bytes(range(1, 20))
    frame = finish_frame(data)
    assert frame[:19] == data
    assert finish_frame(b"") == bytes(20)


def test_finish_frame_too_long():
    with pytest.raises(ValueError):
        finish_frame(bytes(20))


@pytest.mark.parametrize("code", [-1, 65536])
def test_code_out_of_range(code):
    with pytest.raises(ValueError):
        scene_frames(code, "", "H6022")


def test_code_extremes():
    assert scene_frames(65535, "", "H6022")[-1][:5] == bytes([0x33, 0x05, 0x04, 0xFF, 0xFF])
    assert scene_frames(0, None, "H6022")[-1][:5] == bytes([0x33, 0x05, 0x04, 0, 0])


def test_ptreal_message_shape_and_round_trip():
    frames = [finish_frame([1, 2, 3]), finish_frame([4])]
    message = json.loads(ptreal_message(frames).decode("utf-8"))
    assert list(message) == ["msg"]
    assert message["msg"]["cmd"] == "ptReal"
    assert [base64.b64decode(c) for c in message["msg"]["data"]["command"]] == frames
