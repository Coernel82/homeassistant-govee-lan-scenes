"""Config flow for Govee LAN Scenes."""

from __future__ import annotations

import ipaddress
import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigEntryState,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_DEVICE,
    CONF_DEVICE_ID,
    CONF_FAVORITES,
    CONF_HOST,
    CONF_LIGHT_ENTITY,
    CONF_MODEL,
    DOMAIN,
)
from .core import transport

MODEL_RE = re.compile(r"^H[0-9A-Z]{3,5}$")


class GoveeLanScenesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._found: dict[str, transport.DiscoveredDevice] = {}
        self._pending: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> GoveeOptionsFlow:
        """Return the options flow."""
        return GoveeOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose between scan and manual entry."""
        return self.async_show_menu(step_id="user", menu_options=["scan", "manual"])

    async def async_step_scan(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Scan the network for lights."""
        if user_input is not None:
            device = self._found[user_input[CONF_DEVICE]]
            return await self._create(device.ip, device.model, device.device_id)

        devices = await self.hass.async_add_executor_job(transport.scan)
        configured = {
            entry.unique_id for entry in self._async_current_entries()
        }
        self._found = {
            f"{d.model} ({d.ip})": d
            for d in devices
            if d.device_id not in configured
        }
        if not self._found:
            return await self.async_step_manual(errors={"base": "no_devices_found"})
        return self.async_show_form(
            step_id="scan",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(value=key, label=key)
                                for key in self._found
                            ]
                        )
                    )
                }
            ),
        )

    async def async_step_manual(
        self,
        user_input: dict[str, Any] | None = None,
        errors: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """Enter IP address and model by hand."""
        errors = dict(errors or {})
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            model = user_input[CONF_MODEL].strip().upper()
            try:
                ipaddress.IPv4Address(host)
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            if not MODEL_RE.match(model):
                errors[CONF_MODEL] = "invalid_model"
            if not errors:
                return await self._create(host, model, None)
        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST): str,
                    vol.Required(CONF_MODEL): str,
                }
            ),
            errors=errors,
        )

    async def _create(
        self, host: str, model: str, device_id: str | None
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(device_id or f"{model}_{host}")
        self._abort_if_unique_id_configured()
        self._pending = {
            CONF_HOST: host,
            CONF_MODEL: model,
            CONF_DEVICE_ID: device_id,
        }
        return await self.async_step_link()

    async def async_step_link(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Optionally attach the scene entities to an existing light's device."""
        if user_input is not None:
            options = {}
            if light := user_input.get(CONF_LIGHT_ENTITY):
                options[CONF_LIGHT_ENTITY] = light
            return self.async_create_entry(
                title=f"Govee {self._pending[CONF_MODEL]} ({self._pending[CONF_HOST]})",
                data=self._pending,
                options=options,
            )
        return self.async_show_form(
            step_id="link",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_LIGHT_ENTITY): EntitySelector(
                        EntitySelectorConfig(domain="light")
                    )
                }
            ),
        )


class GoveeOptionsFlow(OptionsFlowWithReload):
    """Options: linked light and favorite scenes (reloads the entry on change)."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit the light link and the favorites."""
        entry = self.config_entry
        if entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        if user_input is not None:
            options = {
                CONF_FAVORITES: user_input.get(CONF_FAVORITES, []),
            }
            if light := user_input.get(CONF_LIGHT_ENTITY):
                options[CONF_LIGHT_ENTITY] = light
            return self.async_create_entry(data=options)

        labels = sorted(entry.runtime_data.scenes, key=str.casefold)
        schema = vol.Schema(
            {
                vol.Optional(CONF_LIGHT_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="light")
                ),
                vol.Optional(CONF_FAVORITES): SelectSelector(
                    SelectSelectorConfig(
                        options=labels,
                        multiple=True,
                        mode=SelectSelectorMode.DROPDOWN,
                        sort=False,
                    )
                ),
            }
        )
        current: dict[str, Any] = {
            CONF_FAVORITES: [
                f for f in entry.options.get(CONF_FAVORITES, []) if f in labels
            ],
        }
        if light := entry.options.get(CONF_LIGHT_ENTITY):
            current[CONF_LIGHT_ENTITY] = light
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(schema, current),
        )
