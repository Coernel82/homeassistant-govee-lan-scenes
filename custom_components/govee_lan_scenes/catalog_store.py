"""Load the scene catalogue of a model from storage or download it."""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .core.catalog import (
    CATALOG_HEADERS,
    CatalogError,
    Scene,
    catalog_url,
    parse_library,
    scenes_from_data,
    scenes_to_data,
)

_LOGGER = logging.getLogger(__name__)

_DOWNLOAD_TIMEOUT = 15
_LOCKS: dict[str, asyncio.Lock] = {}


class CatalogUnavailable(Exception):
    """The scene catalogue could not be loaded."""


def _lock(model: str) -> asyncio.Lock:
    return _LOCKS.setdefault(model, asyncio.Lock())


def _store(hass: HomeAssistant, model: str) -> Store:
    return Store(hass, 1, f"{DOMAIN}.catalog_{model.lower()}")


async def _download(hass: HomeAssistant, model: str) -> list[Scene]:
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(_DOWNLOAD_TIMEOUT):
            async with session.get(
                catalog_url(model), headers=CATALOG_HEADERS
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
        scenes = parse_library(payload, model)
        if not scenes:
            raise CatalogError("catalogue is empty")
    except (aiohttp.ClientError, TimeoutError, CatalogError, ValueError) as err:
        raise CatalogUnavailable(
            f"Cannot download scene catalogue for {model}: {err}"
        ) from err
    await _store(hass, model).async_save(scenes_to_data(model, scenes))
    _LOGGER.debug("Downloaded %d scenes for %s", len(scenes), model)
    return scenes


async def async_load_scenes(hass: HomeAssistant, model: str) -> list[Scene]:
    """Return the scenes of a model: stored copy first, download otherwise."""
    async with _lock(model):
        data = await _store(hass, model).async_load()
        if data:
            scenes = scenes_from_data(data)
            if scenes:
                return scenes
        return await _download(hass, model)


async def async_refresh_scenes(hass: HomeAssistant, model: str) -> list[Scene]:
    """Always download the catalogue again and store it."""
    async with _lock(model):
        return await _download(hass, model)
