"""Inicjalizacja integracji Przegląd Techniczny Domu wraz z panelem bocznym i backendem SMTP."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL,
    PLATFORMS,
    STATIC_URL_PATH,
)
from .cepik_api import async_register_cepik_views
from .smtp_api import async_register_smtp_views


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Rejestruje statyczny panel aplikacji w bocznym menu Home Assistant."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get("panel_registered"):
        return

    frontend_dir = Path(__file__).parent / "frontend"
    if not frontend_dir.exists():
        return

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                STATIC_URL_PATH,
                str(frontend_dir),
                cache_headers=False,
            )
        ]
    )

    frontend.async_register_built_in_panel(
        hass,
        component_name="iframe",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        frontend_url_path=PANEL_URL,
        config={"url": f"{STATIC_URL_PATH}/index.html?v=1.4.0"},
        require_admin=False,
    )
    domain_data["panel_registered"] = True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Konfiguracja integracji z wpisu UI."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    domain_data.setdefault("entries", set()).add(entry.entry_id)

    async_register_smtp_views(hass)
    async_register_cepik_views(hass)
    await _async_register_panel(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Przeładowuje wpis po zmianie opcji w UI."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Usunięcie wpisu integracji."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        domain_data = hass.data.get(DOMAIN, {})
        entries: set[str] = domain_data.get("entries", set())
        entries.discard(entry.entry_id)
        if not entries and domain_data.get("panel_registered"):
            frontend.async_remove_panel(hass, PANEL_URL)
            domain_data["panel_registered"] = False
    return unload_ok
