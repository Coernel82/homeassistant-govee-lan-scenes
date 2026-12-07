"""Per-model rules for the header of the scene parameter block (see docs/protocol.md)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HeaderRule:
    """Replace the first byte of the decoded scene parameter by a model-specific header."""

    first_byte: int
    header: tuple[int, ...]
    source: str
    confirmed: bool


# No rule matches: header 02 followed by the full parameter (govee2mqtt).
DEFAULT_HEADER: tuple[int, ...] = (0x02,)

_ALGOCLAW = "AlgoClaw/Govee model_specific_parameters.json"

MODEL_RULES: dict[str, tuple[HeaderRule, ...]] = {
    "H6022": (
        HeaderRule(0x41, (0x58, 0x5A), f"{_ALGOCLAW}; confirmed on hardware 2026-12-05 with scene Fall", True),
        HeaderRule(0x00, (0x04,), _ALGOCLAW, False),
    ),
}

CONFIRMED_MODELS: dict[str, str] = {
    "H6022": "scenes without parameter, and parameter starting with 0x41",
    "H6841": "scenes without parameter only",
}


def header_for(model: str, param: bytes) -> tuple[tuple[int, ...], bytes]:
    """Return ``(header, payload)`` for a model and a decoded scene parameter."""
    if param:
        for rule in MODEL_RULES.get((model or "").upper(), ()):
            if rule.first_byte == param[0]:
                return rule.header, param[1:]
    return DEFAULT_HEADER, param
