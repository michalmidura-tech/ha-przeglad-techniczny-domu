"""Stałe i szablony przeglądów technicznych domu według polskiego prawa."""
from __future__ import annotations

import calendar
from datetime import date

DOMAIN = "przeglad_domu_pl"
PLATFORMS = ["date", "sensor", "binary_sensor"]

PANEL_URL = "przeglad-techniczny-domu"
PANEL_TITLE = "Przegląd Domu"
PANEL_ICON = "mdi:home-check"
STATIC_URL_PATH = "/przeglad_domu_pl_static"

CONF_INSPECTION_TYPE = "inspection_type"
CONF_NAME = "name"
CONF_LAST_DATE = "last_date"
CONF_INTERVAL_MONTHS = "interval_months"
CONF_WARNING_DAYS = "warning_days"
CONF_LEGAL_BASIS = "legal_basis"
CONF_CONTRACTOR = "contractor"
CONF_PHONE = "phone"
CONF_EMAIL = "email"
CONF_PRICE = "price"
CONF_ADDRESS = "address"
CONF_LICENSE = "license_number"

DEFAULT_WARNING_DAYS = 40

INSPECTION_PRESETS: dict[str, dict[str, str | int]] = {
    "kominiarski": {
        "name": "Przegląd przewodów kominowych",
        "interval_months": 12,
        "legal_basis": "Art. 62 ust. 1 pkt 1 lit. c Prawa budowlanego (roczny, wpis do CEEB)",
        "icon": "mdi:fireplace",
    },
    "gazowy": {
        "name": "Przegląd instalacji gazowej",
        "interval_months": 12,
        "legal_basis": "Art. 62 ust. 1 pkt 1 lit. c Prawa budowlanego (roczny)",
        "icon": "mdi:gas-burner",
    },
    "ochrona_srodowiska": {
        "name": "Instalacje ochrony środowiska",
        "interval_months": 12,
        "legal_basis": "Art. 62 ust. 1 pkt 1 lit. b Prawa budowlanego (szambo, oczyszczalnia)",
        "icon": "mdi:water-check",
    },
    "elektryczny": {
        "name": "Pomiary elektryczne i odgromowe",
        "interval_months": 60,
        "legal_basis": "Art. 62 ust. 1 pkt 2 Prawa budowlanego (co 5 lat)",
        "icon": "mdi:flash-triangle",
    },
    "budowlany_5lat": {
        "name": "Przegląd 5-letni ogólnobudowlany",
        "interval_months": 60,
        "legal_basis": "Art. 62 ust. 1 pkt 2 Prawa budowlanego (co 5 lat)",
        "icon": "mdi:home-search",
    },
    "zbiornik_lpg_udt": {
        "name": "Zbiornik LPG – rewizja zewnętrzna UDT",
        "interval_months": 24,
        "legal_basis": "Ustawa o dozorze technicznym (co 2 lata)",
        "icon": "mdi:propane-tank",
    },
    "zbiornik_lpg_proba": {
        "name": "Zbiornik LPG – próba ciśnieniowa UDT",
        "interval_months": 120,
        "legal_basis": "Ustawa o dozorze technicznym (co 10 lat)",
        "icon": "mdi:propane-tank-outline",
    },
    "czyszczenie_komina_stale": {
        "name": "Czyszczenie komina (paliwo stałe)",
        "interval_months": 3,
        "legal_basis": "Rozporządzenie MSWiA ws. ochrony ppoż. (4 razy w roku)",
        "icon": "mdi:broom",
    },
    "czyszczenie_komina_gaz": {
        "name": "Czyszczenie komina (gaz / olej)",
        "interval_months": 6,
        "legal_basis": "Rozporządzenie MSWiA ws. ochrony ppoż. (2 razy w roku)",
        "icon": "mdi:fire",
    },
    "czyszczenie_wentylacji": {
        "name": "Czyszczenie przewodów wentylacyjnych",
        "interval_months": 12,
        "legal_basis": "Rozporządzenie MSWiA ws. ochrony ppoż. (1 raz w roku)",
        "icon": "mdi:air-filter",
    },
    "kociol_co": {
        "name": "Przegląd kotła / pieca CO",
        "interval_months": 12,
        "legal_basis": "Zalecenie producenta i warunki polisy ubezpieczeniowej",
        "icon": "mdi:radiator",
    },
    "pompa_ciepla": {
        "name": "Serwis pompy ciepła / F-gazy",
        "interval_months": 12,
        "legal_basis": "Ustawa o F-gazach / warunki gwarancji producenta",
        "icon": "mdi:heat-pump",
    },
    "rekuperacja": {
        "name": "Serwis rekuperacji i klimatyzacji",
        "interval_months": 12,
        "legal_basis": "Zalecenie higieniczne i serwisowe (roczny)",
        "icon": "mdi:fan",
    },
    "fotowoltaika": {
        "name": "Przegląd instalacji fotowoltaicznej",
        "interval_months": 60,
        "legal_basis": "PN-EN 62446 oraz art. 62 ust. 1 pkt 2 Prawa budowlanego",
        "icon": "mdi:solar-power",
    },
    "pojazd_badanie_techniczne": {
        "name": "Pojazd – badanie techniczne (SKP)",
        "interval_months": 12,
        "legal_basis": "Art. 81 ustawy Prawo o ruchu drogowym (badanie okresowe SKP)",
        "icon": "mdi:car-wrench",
    },
    "pojazd_ubezpieczenie_oc": {
        "name": "Pojazd – ubezpieczenie OC / AC",
        "interval_months": 12,
        "legal_basis": "Ustawa o ubezpieczeniach obowiązkowych (polisa OC)",
        "icon": "mdi:shield-car",
    },
    "wlasny": {
        "name": "Własny przegląd techniczny",
        "interval_months": 12,
        "legal_basis": "Harmonogram własny / gwarancja / polisa",
        "icon": "mdi:clipboard-check",
    },
}


def add_months(source_date: date, months: int) -> date:
    """Dodaje określoną liczbę miesięcy bez zewnętrznych bibliotek."""
    month = source_date.month - 1 + months
    year = source_date.year + month // 12
    month = month % 12 + 1
    day = min(source_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def signal_update(entry_id: str) -> str:
    """Zwraca nazwę sygnału odświeżania encji dla wpisu."""
    return f"{DOMAIN}_update_{entry_id}"
