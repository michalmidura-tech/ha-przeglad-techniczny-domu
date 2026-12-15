"""Encja daty ostatniego przeglądu."""
from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_INSPECTION_TYPE,
    CONF_LAST_DATE,
    CONF_LEGAL_BASIS,
    CONF_NAME,
    DOMAIN,
    INSPECTION_PRESETS,
    signal_update,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Dodanie encji daty dla przeglądu."""
    async_add_entities([PrzegladLastDateEntity(entry)])


class PrzegladLastDateEntity(DateEntity):
    """Edytowalna data ostatniego wykonania przeglądu."""

    _attr_has_entity_name = True
    _attr_name = "Ostatni przegląd"

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_last_date"
        preset = INSPECTION_PRESETS.get(entry.data[CONF_INSPECTION_TYPE], {})
        self._attr_icon = str(preset.get("icon", "mdi:calendar-check"))

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="Przegląd Techniczny Domu",
            model=self._entry.data[CONF_LEGAL_BASIS],
        )

    @property
    def native_value(self) -> date:
        return date.fromisoformat(self._entry.data[CONF_LAST_DATE])

    async def async_set_value(self, value: date) -> None:
        """Zapisuje nową datę i odświeża pozostałe sensory."""
        new_data = {**self._entry.data, CONF_LAST_DATE: value.isoformat()}
        self.hass.config_entries.async_update_entry(self._entry, data=new_data)
        self.async_write_ha_state()
        async_dispatcher_send(self.hass, signal_update(self._entry.entry_id))
