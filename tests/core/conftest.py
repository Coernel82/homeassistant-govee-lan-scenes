"""Import ``core`` without running the integration ``__init__`` (which will import Home Assistant)."""

import sys
import types
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2] / "custom_components"
_PKG = _ROOT / "govee_lan_scenes"

if "custom_components.govee_lan_scenes" not in sys.modules:
    namespace = types.ModuleType("custom_components")
    namespace.__path__ = [str(_ROOT)]
    package = types.ModuleType("custom_components.govee_lan_scenes")
    package.__path__ = [str(_PKG)]
    sys.modules["custom_components"] = namespace
    sys.modules["custom_components.govee_lan_scenes"] = package
    namespace.govee_lan_scenes = package
