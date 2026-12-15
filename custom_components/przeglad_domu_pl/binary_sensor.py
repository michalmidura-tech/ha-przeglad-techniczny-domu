"""Sensor binarny sygnalizujący konieczność wykonania przeglądu."""
from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change

from .const import (
    CONF_INTERVAL_MONTHS,
    CONF_LAST_DATE,
    CONF_LEGAL_BASIS,
    CONF_NAME,
    CONF_WARNING_DAYS,
    DEFAULT_WARNING_DAYS,
    DOMAIN,
    add_months,
    signal_update,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Dodanie sensora binarnego alertu."""
    async_add_entities([PrzegladRequiredBinarySensor(entry)])


class PrzegladRequiredBinarySensor(BinarySensorEntity):
    """Włącza stan problem, gdy termin jest blisko lub minął."""

    _attr_has_entity_name = True
    _attr_name = "Wymagany przegląd"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_required"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="Przegląd Techniczny Domu",
            model=self._entry.data[CONF_LEGAL_BASIS],
        )

    @property
    def is_on(self) -> bool:
        last_date = date.fromisoformat(self._entry.data[CONF_LAST_DATE])
        next_date = add_months(last_date, int(self._entry.data[CONF_INTERVAL_MONTHS]))
        days_left = (next_date - date.today()).days
        return days_left <= int(self._entry.data.get(CONF_WARNING_DAYS, DEFAULT_WARNING_DAYS))

    async def async_added_to_hass(self) -> None:
        """Nasłuch zmiany daty oraz przeliczanie o północy."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                signal_update(self._entry.entry_id),
                self._handle_update,
            )
        )
        self.async_on_remove(
            async_track_time_change(
                self.hass, self._handle_update, hour=0, minute=1, second=0
            )
        )

    @callback
    def _handle_update(self, *_args: Any) -> None:
        self.async_write_ha_state()
