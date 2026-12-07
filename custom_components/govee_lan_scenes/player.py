"""Shared scene player: one per config entry, used by all scene selects."""

from __future__ import annotations

import logging
from collections.abc import Callable

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .core import packets, transport
from .core.catalog import Scene

_LOGGER = logging.getLogger(__name__)


class ScenePlayer:
    """Sends scenes to one light and tells listeners which scene was sent last."""

    def __init__(
        self, hass: HomeAssistant, host: str, model: str, scenes: dict[str, Scene]
    ) -> None:
        self._hass = hass
        self._host = host
        self._model = model
        self._scenes = scenes
        self._listeners: list[Callable[[str], None]] = []
        self.current: str | None = None

    def add_listener(self, listener: Callable[[str], None]) -> Callable[[], None]:
        """Call listener(label) after each played scene; return an unsubscribe function."""
        self._listeners.append(listener)

        def remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove

    async def async_play(self, label: str) -> None:
        """Send the scene with this label to the light."""
        scene = self._scenes[label]
        frames = packets.scene_frames(scene.code, scene.param, self._model)
        message = packets.ptreal_message(frames)
        try:
            await self._hass.async_add_executor_job(
                transport.send, self._host, message
            )
        except OSError as err:
            raise HomeAssistantError(
                f"Cannot send scene '{label}' to {self._host}: {err}"
            ) from err
        _LOGGER.debug(
            "Sent scene model=%s label=%s code=%s frames=%d",
            self._model,
            label,
            scene.code,
            len(frames),
        )
        self.current = label
        for listener in list(self._listeners):
            listener(label)
