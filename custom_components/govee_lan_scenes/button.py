"""Button to reload the scene catalogue."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GoveeLanScenesConfigEntry
from .catalog_store import CatalogUnavailable, async_refresh_scenes
from .device_link import attach_device

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GoveeLanScenesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the reload button."""
    async_add_entities([GoveeReloadCatalogButton(entry)])


class GoveeReloadCatalogButton(ButtonEntity):
    """Downloads the scene catalogue again and reloads the entry."""

    _attr_has_entity_name = True
    _attr_translation_key = "reload_catalog"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: GoveeLanScenesConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.unique_id}_reload_catalog"
        attach_device(self, entry)

    async def async_press(self) -> None:
        """Refresh the catalogue, then reload so the select gets new options."""
        try:
            await async_refresh_scenes(self.hass, self._entry.runtime_data.model)
        except CatalogUnavailable as err:
            raise HomeAssistantError(str(err)) from err
        self.hass.config_entries.async_schedule_reload(self._entry.entry_id)
