"""Govee scene catalogue: parsing of the app's light-effect library and (de)serialisation for caching."""

from __future__ import annotations

from dataclasses import dataclass

CATALOG_URL = "https://app2.govee.com/appsku/v1/light-effect-libraries?sku={model}"
CATALOG_HEADERS = {"AppVersion": "6.5.70", "User-Agent": "GoveeHome/6.5.70"}
CATALOG_VERSION = 1


class CatalogError(Exception):
    """The catalogue payload is not usable."""


@dataclass(frozen=True)
class Scene:
    name: str
    category: str
    code: int
    param: str
    scene_type: int


def catalog_url(model: str) -> str:
    return CATALOG_URL.format(model=model)


def _normalise(name: object) -> str:
    return str(name or "").replace("\u00a0", " ").strip()


def _param_for(effect: dict, model: str) -> str:
    wanted = model.upper()
    for special in effect.get("specialEffect") or []:
        skus = [str(s).upper() for s in special.get("supportSku") or []]
        if wanted in skus and special.get("scenceParam"):
            return special["scenceParam"]
    return effect.get("scenceParam") or ""


def parse_library(payload: dict, model: str) -> list[Scene]:
    """Parse a ``light-effect-libraries`` response into scenes (catalogue order)."""
    if not isinstance(payload, dict) or payload.get("status") != 200:
        raise CatalogError(f"unexpected catalogue status: {payload.get('status') if isinstance(payload, dict) else None}")
    data = payload.get("data")
    categories = data.get("categories") if isinstance(data, dict) else None
    if not isinstance(categories, list):
        raise CatalogError("catalogue has no categories")

    scenes: list[Scene] = []
    for category in categories:
        category_name = _normalise(category.get("categoryName"))
        for scene in category.get("scenes") or []:
            effects = scene.get("lightEffects") or []
            if not effects:
                continue
            effect = effects[0]
            code = effect.get("sceneCode")
            if not code:
                continue
            scenes.append(
                Scene(
                    name=_normalise(scene.get("sceneName")),
                    category=category_name,
                    code=int(code),
                    param=_param_for(effect, model),
                    scene_type=int(effect.get("sceneType") or 0),
                )
            )
    return scenes


def scene_labels(scenes: list[Scene]) -> dict[str, Scene]:
    """Unique label per scene, in catalogue order."""
    names: dict[str, int] = {}
    for scene in scenes:
        names[scene.name] = names.get(scene.name, 0) + 1
    with_category = [s.name if names[s.name] == 1 else f"{s.name} ({s.category})" for s in scenes]
    counts: dict[str, int] = {}
    for label in with_category:
        counts[label] = counts.get(label, 0) + 1
    labels: dict[str, Scene] = {}
    for scene, label in zip(scenes, with_category):
        if counts[label] > 1:
            label = f"{label} #{scene.code}"
        labels[label] = scene
    return labels


def scenes_to_data(model: str, scenes: list[Scene]) -> dict:
    return {
        "version": CATALOG_VERSION,
        "model": model,
        "scenes": [
            {"name": s.name, "category": s.category, "code": s.code, "param": s.param, "scene_type": s.scene_type}
            for s in scenes
        ],
    }


def scenes_from_data(data: dict) -> list[Scene] | None:
    """Inverse of :func:`scenes_to_data`; ``None`` on version mismatch or malformed data."""
    try:
        if data["version"] != CATALOG_VERSION:
            return None
        return [
            Scene(
                name=str(item["name"]),
                category=str(item["category"]),
                code=int(item["code"]),
                param=str(item["param"]),
                scene_type=int(item["scene_type"]),
            )
            for item in data["scenes"]
        ]
    except (KeyError, TypeError, ValueError):
        return None
