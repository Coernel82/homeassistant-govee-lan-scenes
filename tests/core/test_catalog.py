import json
from pathlib import Path

import pytest

from custom_components.govee_lan_scenes.core.catalog import (
    CATALOG_VERSION,
    CatalogError,
    Scene,
    catalog_url,
    parse_library,
    scene_labels,
    scenes_from_data,
    scenes_to_data,
)

PAYLOAD = json.loads((Path(__file__).parent / "data" / "catalog_excerpt.json").read_text(encoding="utf-8"))


def by_code(scenes):
    return {s.code: s for s in scenes}


def test_catalog_url():
    assert catalog_url("H6022").endswith("?sku=H6022")


def test_parse_normalises_and_skips_code_zero():
    scenes = parse_library(PAYLOAD, "H6022")
    names = [s.name for s in scenes]
    assert "Spring Wind" in names and "Milky Way" in names
    assert not any("\u00a0" in n for n in names)
    assert "Broken" not in names
    assert len(scenes) == 12


def test_parse_order_and_fields():
    scenes = parse_library(PAYLOAD, "H6022")
    assert [s.name for s in scenes][:4] == ["Rainbow", "Spring Wind", "Fall", "Meteor"]
    rainbow = scenes[0]
    assert (rainbow.category, rainbow.code, rainbow.param, rainbow.scene_type) == ("Natural", 42, "", 0)
    assert by_code(scenes)[8494].param.startswith("QQEB")


def test_special_effect_override_matches_model_case_insensitive():
    assert by_code(parse_library(PAYLOAD, "H6022"))[9001].param == "QQEBAg=="
    assert by_code(parse_library(PAYLOAD, "h6841"))[9001].param == "UAEC"
    assert by_code(parse_library(PAYLOAD, "H7777"))[9001].param == "QQEB"


@pytest.mark.parametrize("payload", [{"status": 400, "data": {"categories": []}}, {"status": 200}, {"status": 200, "data": {}}, {}])
def test_catalog_error(payload):
    with pytest.raises(CatalogError):
        parse_library(payload, "H6022")


def test_labels_unique_and_ordered():
    scenes = parse_library(PAYLOAD, "H6841")
    labels = scene_labels(scenes)
    assert len(labels) == len(scenes)
    assert list(labels.values()) == scenes
    assert len(set(labels)) == len(labels)


def test_labels_disambiguation():
    labels = scene_labels(parse_library(PAYLOAD, "H6841"))
    assert "Milky Way (Natural)" in labels and "Milky Way (Universe)" in labels
    assert "Halloween (Festival) #19533" in labels and "Halloween (Festival) #19544" in labels
    assert "Meteor" in labels and "Meteor Fall" in labels
    assert "Halloween" not in labels


def test_data_round_trip():
    scenes = parse_library(PAYLOAD, "H6022")
    data = scenes_to_data("H6022", scenes)
    assert data["version"] == CATALOG_VERSION and data["model"] == "H6022"
    assert scenes_from_data(json.loads(json.dumps(data))) == scenes


def test_from_data_rejects():
    data = scenes_to_data("H6022", [Scene("a", "b", 1, "", 0)])
    assert scenes_from_data({**data, "version": CATALOG_VERSION + 1}) is None
    assert scenes_from_data({"version": CATALOG_VERSION, "scenes": [{"name": "x"}]}) is None
    assert scenes_from_data({}) is None
    assert scenes_from_data(None) is None
