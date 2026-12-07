"""Govee LAN Scenes: play Govee Home app scenes on Govee lights over the local network."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.device import async_entity_id_to_device
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.helpers.helper_integration import (
    async_handle_source_entity_changes,
    async_remove_helper_devices,
)

from .catalog_store import CatalogUnavailable, async_load_scenes
from .const import CONF_FAVORITES, CONF_HOST, CONF_LIGHT_ENTITY, CONF_MODEL
from .core.catalog import Scene, scene_labels
from .player import ScenePlayer

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SELECT, Platform.BUTTON]


@dataclass
class GoveeLanScenesData:
    """Runtime data of one config entry."""

    host: str
    model: str
    scenes: dict[str, Scene]
    player: ScenePlayer
    favorites: list[str] = field(default_factory=list)
    linked_device: DeviceEntry | None = None


type GoveeLanScenesConfigEntry = ConfigEntry[GoveeLanScenesData]


def _resolve_linked_device(
    hass: HomeAssistant, entry: GoveeLanScenesConfigEntry
) -> DeviceEntry | None:
    """Return the device of the configured light, or None (with a warning)."""
    light = entry.options.get(CONF_LIGHT_ENTITY)
    if not light:
        return None
    try:
        device = async_entity_id_to_device(hass, light)
    except ValueError:
        device = None
    # A DeviceEntry is required; a composite device has no concrete entry to link.
    if not isinstance(device, DeviceEntry):
        _LOGGER.warning(
            "Light %s has no device; using a separate Govee device instead", light
        )
        return None
    return device


async def async_setup_entry(
    hass: HomeAssistant, entry: GoveeLanScenesConfigEntry
) -> bool:
    """Set up one light."""
    model = entry.data[CONF_MODEL]
    try:
        scenes = await async_load_scenes(hass, model)
    except CatalogUnavailable as err:
        raise ConfigEntryNotReady(str(err)) from err
    labels = scene_labels(scenes)
    favorites = []
    for label in entry.options.get(CONF_FAVORITES, []):
        if label in labels and label not in favorites:
            favorites.append(label)
        else:
            _LOGGER.debug("Dropping favorite %s: not in catalog of %s", label, model)
    host = entry.data[CONF_HOST]
    entry.runtime_data = GoveeLanScenesData(
        host=host,
        model=model,
        scenes=labels,
        player=ScenePlayer(hass, host, model, labels),
        favorites=favorites,
    )

    device = _resolve_linked_device(hass, entry)
    if device is not None:
        light = entry.options[CONF_LIGHT_ENTITY]
        entry.runtime_data.linked_device = device
        # Remove the old own device; its entities move to the light's device.
        async_remove_helper_devices(
            hass,
            helper_config_entry_id=entry.entry_id,
            source_device_id=device.id,
            remove_all_devices=True,
        )

        def set_source_entity_id_or_uuid(entity_id: str) -> None:
            hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_LIGHT_ENTITY: entity_id}
            )
            hass.config_entries.async_schedule_reload(entry.entry_id)

        try:
            entry.async_on_unload(
                async_handle_source_entity_changes(
                    hass,
                    helper_config_entry_id=entry.entry_id,
                    set_source_entity_id_or_uuid=set_source_entity_id_or_uuid,
                    source_device_id=device.id,
                    source_entity_id_or_uuid=light,
                )
            )
        except ValueError as err:
            _LOGGER.warning("Cannot watch light %s: %s", light, err)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: GoveeLanScenesConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
