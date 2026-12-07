from custom_components.govee_lan_scenes.core.rules import CONFIRMED_MODELS, DEFAULT_HEADER, MODEL_RULES, header_for


def test_h6022_41():
    assert header_for("H6022", b"\x41\x01\x02") == ((0x58, 0x5A), b"\x01\x02")


def test_h6022_00():
    assert header_for("H6022", b"\x00\x05") == ((0x04,), b"\x05")


def test_other_first_byte_uses_default():
    assert header_for("H6022", b"\x50\x01") == (DEFAULT_HEADER, b"\x50\x01")


def test_unknown_model_uses_default():
    assert header_for("H9999", b"\x41\x01") == (DEFAULT_HEADER, b"\x41\x01")


def test_lower_case_model():
    assert header_for("h6022", b"\x41\x01") == ((0x58, 0x5A), b"\x01")


def test_empty_param():
    assert header_for("H6022", b"") == (DEFAULT_HEADER, b"")


def test_rule_table():
    rules = {r.first_byte: r for r in MODEL_RULES["H6022"]}
    assert rules[0x41].confirmed and not rules[0x00].confirmed
    assert set(CONFIRMED_MODELS) == {"H6022", "H6841"}
