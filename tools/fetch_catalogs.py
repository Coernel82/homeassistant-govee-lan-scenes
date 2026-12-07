"""Download the raw Govee scene catalogues used by the full-catalogue tests.

Usage:
    py -3.12 tools/fetch_catalogs.py [MODEL ...]

Without arguments the maintainer's models (H6022, H6841, H6870, H70D1) are fetched. Each catalogue is the raw
response of Govee's public scene library (the same one the integration reads at runtime) and is saved
pretty-printed to tests/core/data/catalogs/<MODEL>.json so that diffs stay readable.

Network rules: requests run strictly one after another with a pause of 3 seconds between them. The first failed
request (HTTP error, response that is not JSON, status other than 200, no scenes) stops the whole run at once;
nothing is retried. Standard library only.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "custom_components" / "govee_lan_scenes"))

# ``core`` has no Home Assistant imports, so it can be imported on its own.
from core.catalog import CATALOG_HEADERS, CatalogError, catalog_url, parse_library  # noqa: E402

DEFAULT_MODELS = ["H6022", "H6841", "H6870", "H70D1"]
OUT_DIR = ROOT / "tests" / "core" / "data" / "catalogs"
PAUSE_SECONDS = 3
TIMEOUT_SECONDS = 30


class FetchError(Exception):
    """A request failed; the run stops."""


def fetch(model: str) -> dict:
    request = urllib.request.Request(catalog_url(model), headers=CATALOG_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read()
    except urllib.error.HTTPError as err:
        raise FetchError(f"{model}: HTTP {err.code} {err.reason}") from err
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise FetchError(f"{model}: request failed: {err}") from err
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as err:
        raise FetchError(f"{model}: response is not JSON") from err
    try:
        scenes = parse_library(payload, model)
    except CatalogError as err:
        raise FetchError(f"{model}: {err}") from err
    if not scenes:
        raise FetchError(f"{model}: catalogue has no scenes")
    return payload


def main(argv: list[str]) -> int:
    models = [m.upper() for m in argv] or DEFAULT_MODELS
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for index, model in enumerate(models):
        if index:
            time.sleep(PAUSE_SECONDS)
        try:
            payload = fetch(model)
        except FetchError as err:
            print(f"FAILED, stopping: {err}", file=sys.stderr)
            return 1
        path = OUT_DIR / f"{model}.json"
        path.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        count = len(parse_library(payload, model))
        print(f"{model}: {count} scenes, {path.stat().st_size} bytes -> {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
