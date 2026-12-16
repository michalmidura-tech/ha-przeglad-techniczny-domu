"""Kreator konfiguracji UI oraz opcji dla integracji Przegląd Techniczny Domu."""
from __future__ import annotations

from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ADDRESS,
    CONF_CONTRACTOR,
    CONF_EMAIL,
    CONF_INSPECTION_TYPE,
    CONF_INTERVAL_MONTHS,
    CONF_LAST_DATE,
    CONF_LEGAL_BASIS,
    CONF_LICENSE,
    CONF_NAME,
    CONF_PHONE,
    CONF_PRICE,
    CONF_WARNING_DAYS,
    DEFAULT_WARNING_DAYS,
    DOMAIN,
    INSPECTION_PRESETS,
)


class PrzegladDomuConfigFlow(ConfigFlow, domain=DOMAIN):
    """Dwuetapowy konfigurator przeglądów technicznych."""

    VERSION = 1

    def __init__(self) -> None:
        self._selected_type: str = "wlasny"

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Zwraca formularz edycji opcji dla istniejącego przeglądu."""
        return PrzegladDomuOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Krok 1: Wybór rodzaju przeglądu z szablonów prawnych."""
        if user_input is not None:
            self._selected_type = user_input[CONF_INSPECTION_TYPE]
            return await self.async_step_details()

        options = {key: str(val["name"]) for key, val in INSPECTION_PRESETS.items()}
        schema = vol.Schema(
            {
                vol.Required(CONF_INSPECTION_TYPE, default="kominiarski"): vol.In(options),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Krok 2: Daty, interwał, cena i dane wykonawcy."""
        preset = INSPECTION_PRESETS[self._selected_type]

        if user_input is not None:
            data = {
                CONF_INSPECTION_TYPE: self._selected_type,
                CONF_NAME: user_input[CONF_NAME],
                CONF_LAST_DATE: user_input[CONF_LAST_DATE],
                CONF_INTERVAL_MONTHS: int(user_input[CONF_INTERVAL_MONTHS]),
                CONF_WARNING_DAYS: int(user_input[CONF_WARNING_DAYS]),
                CONF_LEGAL_BASIS: user_input[CONF_LEGAL_BASIS],
                CONF_CONTRACTOR: user_input.get(CONF_CONTRACTOR, ""),
                CONF_LICENSE: user_input.get(CONF_LICENSE, ""),
                CONF_ADDRESS: user_input.get(CONF_ADDRESS, ""),
                CONF_PHONE: user_input.get(CONF_PHONE, ""),
                CONF_EMAIL: user_input.get(CONF_EMAIL, ""),
                CONF_PRICE: float(user_input.get(CONF_PRICE, 0)),
            }
            return self.async_create_entry(title=data[CONF_NAME], data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=preset["name"]): selector.TextSelector(),
                vol.Required(
                    CONF_LAST_DATE, default=date.today().isoformat()
                ): selector.DateSelector(),
                vol.Required(
                    CONF_INTERVAL_MONTHS, default=preset["interval_months"]
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=120, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    CONF_WARNING_DAYS, default=DEFAULT_WARNING_DAYS
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=180, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    CONF_LEGAL_BASIS, default=preset["legal_basis"]
                ): selector.TextSelector(),
                vol.Optional(CONF_CONTRACTOR, default=""): selector.TextSelector(),
                vol.Optional(CONF_LICENSE, default=""): selector.TextSelector(),
                vol.Optional(CONF_ADDRESS, default=""): selector.TextSelector(),
                vol.Optional(CONF_PHONE, default=""): selector.TextSelector(),
                vol.Optional(CONF_EMAIL, default=""): selector.TextSelector(),
                vol.Optional(CONF_PRICE, default=0): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=50000, step=1, mode=selector.NumberSelectorMode.BOX
                    )
                ),
            }
        )
        return self.async_show_form(step_id="details", data_schema=schema)


class PrzegladDomuOptionsFlow(OptionsFlow):
    """Edycja ustawień istniejącego przeglądu z poziomu UI."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Formularz aktualizacji danych przeglądu."""
        if user_input is not None:
            new_data = {
                **self._entry.data,
                CONF_NAME: user_input[CONF_NAME],
                CONF_INTERVAL_MONTHS: int(user_input[CONF_INTERVAL_MONTHS]),
                CONF_WARNING_DAYS: int(user_input[CONF_WARNING_DAYS]),
                CONF_LEGAL_BASIS: user_input[CONF_LEGAL_BASIS],
                CONF_CONTRACTOR: user_input.get(CONF_CONTRACTOR, ""),
                CONF_LICENSE: user_input.get(CONF_LICENSE, ""),
                CONF_ADDRESS: user_input.get(CONF_ADDRESS, ""),
                CONF_PHONE: user_input.get(CONF_PHONE, ""),
                CONF_EMAIL: user_input.get(CONF_EMAIL, ""),
                CONF_PRICE: float(user_input.get(CONF_PRICE, 0)),
            }
            self.hass.config_entries.async_update_entry(
                self._entry, title=new_data[CONF_NAME], data=new_data
            )
            return self.async_create_entry(title="", data={})

        d = self._entry.data
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=d.get(CONF_NAME, "")): selector.TextSelector(),
                vol.Required(
                    CONF_INTERVAL_MONTHS, default=d.get(CONF_INTERVAL_MONTHS, 12)
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=120, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    CONF_WARNING_DAYS, default=d.get(CONF_WARNING_DAYS, DEFAULT_WARNING_DAYS)
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=180, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    CONF_LEGAL_BASIS, default=d.get(CONF_LEGAL_BASIS, "")
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_CONTRACTOR, default=d.get(CONF_CONTRACTOR, "")
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_LICENSE, default=d.get(CONF_LICENSE, "")
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_ADDRESS, default=d.get(CONF_ADDRESS, "")
                ): selector.TextSelector(),
                vol.Optional(CONF_PHONE, default=d.get(CONF_PHONE, "")): selector.TextSelector(),
                vol.Optional(CONF_EMAIL, default=d.get(CONF_EMAIL, "")): selector.TextSelector(),
                vol.Optional(CONF_PRICE, default=d.get(CONF_PRICE, 0)): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=50000, step=1, mode=selector.NumberSelectorMode.BOX
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
