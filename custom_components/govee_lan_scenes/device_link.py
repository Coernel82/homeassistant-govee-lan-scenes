"""Decide which device the entities of an entry belong to."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceEntry, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN

if TYPE_CHECKING:
    from . import GoveeLanScenesConfigEntry


def own_device_info(entry: GoveeLanScenesConfigEntry) -> DeviceInfo:
    """Device info of the stand-alone Govee device."""
    model = entry.runtime_data.model
    return DeviceInfo(
        identifiers={(DOMAIN, entry.unique_id)},
        manufacturer="Govee",
        model=model,
        name=f"Govee {model}",
    )


def attach_device(entity: Entity, entry: GoveeLanScenesConfigEntry) -> None:
    """Put the entity on the linked light's device, else on the own device.

    runtime_data.linked_device is set at setup only when the configured light
    resolved to a device.
    """
    linked: DeviceEntry | None = entry.runtime_data.linked_device
    if linked is not None:
        entity.device_entry = linked
    else:
        entity._attr_device_info = own_device_info(entry)  # noqa: SLF001
