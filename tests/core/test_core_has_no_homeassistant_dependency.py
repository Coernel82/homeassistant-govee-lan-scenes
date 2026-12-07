import ast
from pathlib import Path

CORE = Path(__file__).resolve().parents[2] / "custom_components" / "govee_lan_scenes" / "core"
PKG = "custom_components.govee_lan_scenes"


def imports(path):
    """Yield (module, level) for every import in a file."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, 0
        elif isinstance(node, ast.ImportFrom):
            yield node.module or "", node.level


def test_no_homeassistant_or_voluptuous():
    for path in CORE.glob("*.py"):
        for module, _ in imports(path):
            assert module.split(".")[0] not in ("homeassistant", "voluptuous"), path.name


def test_core_does_not_import_package_root():
    for path in CORE.glob("*.py"):
        for module, level in imports(path):
            if level >= 2:
                assert False, f"{path.name} imports from the package root"
            if level == 0 and module.startswith(PKG):
                assert module.startswith(f"{PKG}.core"), path.name
