"""Run the core over every scene of the complete catalogues in ``data/catalogs/`` (``tools/fetch_catalogs.py``).

No exact scene counts are asserted: Govee adds scenes over time.
"""

import json
from functools import reduce
from pathlib import Path

import pytest

from custom_components.govee_lan_scenes.core.catalog import (
    parse_library,
    scene_labels,
    scenes_from_data,
    scenes_to_data,
)
from custom_components.govee_lan_scenes.core.packets import scene_frames

CATALOG_FILES = sorted((Path(__file__).parent / "data" / "catalogs").glob("*.json"))


def load(path: Path):
    model = path.stem
    payload = json.loads(path.read_text(encoding="utf-8"))
    return model, parse_library(payload, model)


@pytest.fixture(params=CATALOG_FILES, ids=[p.stem for p in CATALOG_FILES])
def catalog(request):
    return load(request.param)


def test_catalog_files_present():
    assert CATALOG_FILES, "no catalogues under tests/core/data/catalogs/"


def test_parse_yields_scenes_without_non_breaking_spaces(catalog):
    model, scenes = catalog
    assert scenes
    for scene in scenes:
        assert "\u00a0" not in scene.name, (model, scene)
        assert "\u00a0" not in scene.category, (model, scene)
        assert scene.name, (model, scene)


def test_labels_unique_one_per_scene(catalog):
    _, scenes = catalog
    labels = scene_labels(scenes)
    assert len(labels) == len(scenes)
    assert list(labels.values()) == scenes


def test_every_scene_builds_valid_frames(catalog):
    model, scenes = catalog
    for scene in scenes:
        try:
            frames = scene_frames(scene.code, scene.param, model)
        except Exception as err:  # report the scene, not just the traceback
            pytest.fail(f"{model} scene {scene!r}: {type(err).__name__}: {err}")
        assert len(frames) >= 2, scene
        for frame in frames:
            assert len(frame) == 20, (model, scene, frame.hex())
            assert frame[19] == reduce(lambda a, b: a ^ b, frame[:19], 0), (model, scene, frame.hex())
        assert frames[-1][:5] == bytes([0x33, 0x05, 0x04, scene.code & 0xFF, scene.code >> 8])


def test_data_round_trip(catalog):
    model, scenes = catalog
    data = scenes_to_data(model, scenes)
    assert scenes_from_data(json.loads(json.dumps(data))) == scenes
