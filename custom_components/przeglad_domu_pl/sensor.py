"""Sensor odliczający dni do następnego przeglądu."""
from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change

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
    add_months,
    signal_update,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Dodanie sensora dni do przeglądu."""
    async_add_entities([PrzegladDaysLeftSensor(entry)])


class PrzegladDaysLeftSensor(SensorEntity):
    """Sensor zwracający liczbę dni do upływu terminu przeglądu."""

    _attr_has_entity_name = True
    _attr_name = "Dni do przeglądu"
    _attr_native_unit_of_measurement = "dni"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_days_left"
        preset = INSPECTION_PRESETS.get(entry.data[CONF_INSPECTION_TYPE], {})
        self._attr_icon = str(preset.get("icon", "mdi:clipboard-clock"))

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="Przegląd Techniczny Domu",
            model=self._entry.data[CONF_LEGAL_BASIS],
        )

    def _next_date(self) -> date:
        last_date = date.fromisoformat(self._entry.data[CONF_LAST_DATE])
        return add_months(last_date, int(self._entry.data[CONF_INTERVAL_MONTHS]))

    @property
    def native_value(self) -> int:
        return (self._next_date() - date.today()).days

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        days_left = self.native_value
        warning_days = int(self._entry.data.get(CONF_WARNING_DAYS, DEFAULT_WARNING_DAYS))

        if days_left < 0:
            status = "Po terminie"
        elif days_left <= warning_days:
            status = "Zbliża się termin"
        else:
            status = "Aktualny"

        return {
            "ostatni_przeglad": self._entry.data[CONF_LAST_DATE],
            "nastepny_przeglad": self._next_date().isoformat(),
            "interwal_miesiecy": self._entry.data[CONF_INTERVAL_MONTHS],
            "dni_ostrzegania": warning_days,
            "podstawa_prawna": self._entry.data[CONF_LEGAL_BASIS],
            "wykonawca": self._entry.data.get(CONF_CONTRACTOR, ""),
            "numer_uprawnien": self._entry.data.get(CONF_LICENSE, ""),
            "adres_wykonawcy": self._entry.data.get(CONF_ADDRESS, ""),
            "telefon": self._entry.data.get(CONF_PHONE, ""),
            "email": self._entry.data.get(CONF_EMAIL, ""),
            "cena_pln": self._entry.data.get(CONF_PRICE, 0),
            "status": status,
        }

    async def async_added_to_hass(self) -> None:
        """Nasłuch zmiany daty oraz automatyczne przeliczanie po północy."""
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
