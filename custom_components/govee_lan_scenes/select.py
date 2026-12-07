"""Scene select entities: all scenes, and a short list of favorites."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import GoveeLanScenesConfigEntry
from .const import DOMAIN
from .device_link import attach_device

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GoveeLanScenesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the scene select and, if there are favorites, the favorites select."""
    entities: list[SelectEntity] = [GoveeSceneSelect(entry)]
    if entry.runtime_data.favorites:
        entities.append(GoveeFavoriteSceneSelect(entry))
    else:
        registry = er.async_get(hass)
        unique_id = f"{entry.unique_id}_favorite_scene"
        if entity_id := registry.async_get_entity_id("select", DOMAIN, unique_id):
            registry.async_remove(entity_id)
    async_add_entities(entities)


class _BaseSceneSelect(SelectEntity, RestoreEntity):
    """Plays a Govee Home app scene; the state is the last scene sent."""

    _attr_has_entity_name = True
    _attr_assumed_state = True
    _attr_should_poll = False
    _unique_suffix: str

    def __init__(
        self, entry: GoveeLanScenesConfigEntry, options: list[str]
    ) -> None:
        data = entry.runtime_data
        self._player = data.player
        self._scenes = data.scenes
        self._attr_options = options
        self._attr_current_option = None
        self._attr_unique_id = f"{entry.unique_id}_{self._unique_suffix}"
        attach_device(self, entry)

    async def async_added_to_hass(self) -> None:
        """Restore the last scene if it still exists and follow the player."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            if last.state in self._attr_options:
                self._attr_current_option = last.state
        self.async_on_remove(self._player.add_listener(self._scene_played))

    def _scene_played(self, label: str) -> None:
        self._attr_current_option = label if label in self._attr_options else None
        self.async_write_ha_state()

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Code of the current scene."""
        scene = self._scenes.get(self._attr_current_option or "")
        return {"scene_code": scene.code} if scene else None

    async def async_select_option(self, option: str) -> None:
        """Send the scene to the light through the shared player."""
        await self._player.async_play(option)


class GoveeSceneSelect(_BaseSceneSelect):
    """All scenes of the model."""

    _attr_translation_key = "scene"
    _unique_suffix = "scene"

    def __init__(self, entry: GoveeLanScenesConfigEntry) -> None:
        super().__init__(entry, list(entry.runtime_data.scenes))


class GoveeFavoriteSceneSelect(_BaseSceneSelect):
    """Only the scenes the user marked as favorites."""

    _attr_translation_key = "favorite_scene"
    _unique_suffix = "favorite_scene"

    def __init__(self, entry: GoveeLanScenesConfigEntry) -> None:
        super().__init__(entry, list(entry.runtime_data.favorites))
