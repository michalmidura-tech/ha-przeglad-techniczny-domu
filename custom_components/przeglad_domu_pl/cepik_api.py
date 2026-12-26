"""Backend CEPiK, dekoder VIN/tablic PL oraz parser raportów Historia Pojazdu dla Home Assistant."""
from __future__ import annotations

import base64
from datetime import datetime
import io
import json
import logging
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CEPIK_LOOKUP_URL = "/api/przeglad_domu_pl/cepik_lookup"
CEPIK_PARSE_URL = "/api/przeglad_domu_pl/cepik_parse_report"
HTTP_TIMEOUT = 10

# Kody TERYT województw wymagane przez publiczne API CEPiK 2.0 (api.cepik.gov.pl)
PLATE_VOIVODESHIP: dict[str, tuple[str, str]] = {
    "B": ("20", "podlaskie"),
    "C": ("04", "kujawsko-pomorskie"),
    "D": ("02", "dolnośląskie"),
    "E": ("10", "łódzkie"),
    "F": ("08", "lubuskie"),
    "G": ("22", "pomorskie"),
    "K": ("12", "małopolskie"),
    "L": ("06", "lubelskie"),
    "N": ("28", "warmińsko-mazurskie"),
    "O": ("16", "opolskie"),
    "P": ("30", "wielkopolskie"),
    "R": ("18", "podkarpackie"),
    "S": ("24", "śląskie"),
    "T": ("26", "świętokrzyskie"),
    "W": ("14", "mazowieckie"),
    "Z": ("32", "zachodniopomorskie"),
}

# Popularne polskie wyróżniki powiatów / miast
PLATE_COUNTY: dict[str, str] = {
    "SC": "Częstochowa", "SCZ": "powiat częstochowski", "SK": "Katowice", "SG": "Gliwice",
    "SL": "Ruda Śląska", "SO": "Sosnowiec", "SB": "Bielsko-Biała", "SR": "Rybnik",
    "ST": "Tychy", "SY": "Bytom", "SZ": "Zabrze", "SM": "Mysłowice", "SZA": "powiat zawierciański",
    "SMY": "powiat myszkowski", "SKL": "powiat kłobucki", "SLU": "powiat lubliniecki",
    "WA": "Warszawa", "WB": "Warszawa", "WD": "Warszawa", "WE": "Warszawa", "WF": "Warszawa",
    "WH": "Warszawa", "WI": "Warszawa", "WJ": "Warszawa", "WK": "Warszawa", "WN": "Warszawa",
    "WT": "Warszawa", "WU": "Warszawa", "WW": "Warszawa", "WX": "Warszawa", "WY": "Warszawa",
    "KR": "Kraków", "KK": "Kraków", "KRA": "powiat krakowski", "DW": "Wrocław", "DX": "Wrocław",
    "DWR": "powiat wrocławski", "PO": "Poznań", "PY": "Poznań", "PZ": "powiat poznański",
    "GD": "Gdańsk", "GA": "Gdynia", "GSP": "Sopot", "EL": "Łódź", "ED": "Łódź",
    "ZS": "Szczecin", "CB": "Bydgoszcz", "CT": "Toruń", "LU": "Lublin", "BI": "Białystok",
    "NO": "Olsztyn (warm.-maz.)", "OP": "Opole", "RZ": "Rzeszów", "TK": "Kielce",
    "FZ": "Zielona Góra", "FG": "Gorzów Wielkopolski",
}

# Dekodowanie WMI (pierwsze 3 znaki VIN) -> marka
WMI_BRANDS: dict[str, str] = {
    "WVW": "Volkswagen", "WV1": "Volkswagen", "WV2": "Volkswagen", "WVG": "Volkswagen",
    "WAU": "Audi", "WUA": "Audi", "WBA": "BMW", "WBS": "BMW", "WBY": "BMW", "WBX": "BMW",
    "WDB": "Mercedes-Benz", "WDD": "Mercedes-Benz", "WDC": "Mercedes-Benz", "W1K": "Mercedes-Benz",
    "W1N": "Mercedes-Benz", "W1V": "Mercedes-Benz", "WDF": "Mercedes-Benz",
    "W0L": "Opel", "W0V": "Opel", "VXK": "Opel",
    "WF0": "Ford", "1FA": "Ford", "1FM": "Ford", "1FT": "Ford",
    "TMB": "Škoda", "VSS": "SEAT", "WP0": "Porsche", "WP1": "Porsche",
    "VF1": "Renault", "VF3": "Peugeot", "VF7": "Citroën", "VR3": "Peugeot", "VR7": "Citroën",
    "UU1": "Dacia", "ZFA": "Fiat", "ZAR": "Alfa Romeo", "ZLA": "Lancia", "ZFF": "Ferrari",
    "YV1": "Volvo", "YV4": "Volvo", "YS3": "Saab",
    "SB1": "Toyota", "JTD": "Toyota", "JTJ": "Lexus", "NMT": "Toyota", "VNK": "Toyota",
    "JHM": "Honda", "SHH": "Honda", "SHS": "Honda", "JMZ": "Mazda", "JN1": "Nissan", "SJN": "Nissan",
    "JSA": "Suzuki", "TSM": "Suzuki", "JF1": "Subaru", "JF2": "Subaru", "JMB": "Mitsubishi",
    "KMH": "Hyundai", "TMA": "Hyundai", "NLH": "Hyundai", "KNA": "Kia", "KND": "Kia", "U5Y": "Kia",
    "SAL": "Land Rover", "SAJ": "Jaguar", "5YJ": "Tesla", "XP7": "Tesla", "LRW": "Tesla",
    "1C4": "Jeep", "1J4": "Jeep", "2T1": "Toyota", "3VW": "Volkswagen",
    "SUP": "FSO", "SUD": "Wielton", "SUA": "Autosan", "ZDM": "Ducati", "WB1": "BMW Motorrad",
    "ZD4": "Aprilia", "JY3": "Yamaha", "JYA": "Yamaha", "JH2": "Honda Moto", "JS1": "Suzuki Moto",
}

# 10. znak VIN -> rok modelowy (ISO 3779)
VIN_YEAR_MAP: dict[str, list[int]] = {
    "A": [2010, 1980], "B": [2011, 1981], "C": [2012, 1982], "D": [2013, 1983],
    "E": [2014, 1984], "F": [2015, 1985], "G": [2016, 1986], "H": [2017, 1987],
    "J": [2018, 1988], "K": [2019, 1989], "L": [2020, 1990], "M": [2021, 1991],
    "N": [2022, 1992], "P": [2023, 1993], "R": [2024, 1994], "S": [2025, 1995],
    "T": [2026, 1996], "V": [2027, 1997], "W": [2028, 1998], "X": [2029, 1999],
    "Y": [2000], "1": [2001], "2": [2002], "3": [2003], "4": [2004],
    "5": [2005], "6": [2006], "7": [2007], "8": [2008], "9": [2009],
}

FUEL_TRANSLATIONS: dict[str, str] = {
    "gasoline": "Benzyna",
    "petrol": "Benzyna",
    "diesel": "Diesel (ON)",
    "electric": "Elektryczny",
    "hybrid": "Hybryda",
    "plug-in hybrid": "Hybryda Plug-in",
    "lpg": "Benzyna + LPG",
    "liquefied petroleum gas": "Benzyna + LPG",
    "cng": "CNG",
    "benzyna": "Benzyna",
    "olej napędowy": "Diesel (ON)",
    "energia elektryczna": "Elektryczny",
    "gaz płynny": "Benzyna + LPG",
}


def _clean_plate(plate: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", plate.upper().strip())


def _clean_vin(vin: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", vin.upper().strip())


def decode_plate_pl(plate: str) -> dict[str, str]:
    """Dekoduje polską tablicę rejestracyjną (województwo + kod TERYT dla CEPiK + powiat)."""
    clean = _clean_plate(plate)
    if not clean:
        return {"plate": "", "voivodeship_code": "", "voivodeship": "", "county": ""}
    first = clean[0]
    v_code, v_name = PLATE_VOIVODESHIP.get(first, ("", ""))
    county = ""
    for prefix_len in (3, 2):
        pref = clean[:prefix_len]
        if pref in PLATE_COUNTY:
            county = PLATE_COUNTY[pref]
            break
    return {
        "plate": clean,
        "voivodeship_code": v_code,
        "voivodeship": v_name,
        "county": county,
    }


def decode_vin_offline(vin: str) -> dict[str, Any]:
    """Waliduje i dekoduje podstawowe dane z 17-znakowego numeru VIN bez dostępu do sieci."""
    clean = _clean_vin(vin)
    if not clean:
        return {"valid": False, "vin": "", "reason": "Brak numeru VIN"}
    if len(clean) != 17:
        return {"valid": False, "vin": clean, "reason": f"VIN musi mieć 17 znaków (podano {len(clean)})"}
    if any(ch in clean for ch in ("I", "O", "Q")):
        return {"valid": False, "vin": clean, "reason": "VIN nie może zawierać liter I, O, Q"}

    wmi = clean[:3]
    brand = WMI_BRANDS.get(wmi, "")
    year_candidates = VIN_YEAR_MAP.get(clean[9], [])
    year = year_candidates[0] if year_candidates else None
    return {
        "valid": True,
        "vin": clean,
        "wmi": wmi,
        "brand": brand,
        "year": year,
        "year_candidates": year_candidates,
    }


def _http_get_json(url: str, timeout: int = HTTP_TIMEOUT) -> dict[str, Any]:
    req = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "HomeAssistant-PrzegladTechnicznyDomu/1.3.0",
        },
    )
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def _translate_fuel(val: str) -> str:
    low = (val or "").strip().lower()
    if not low:
        return ""
    for k, pl_val in FUEL_TRANSLATIONS.items():
        if k in low:
            return pl_val
    return val.strip()


def cepik_lookup_sync(payload: dict[str, Any]) -> dict[str, Any]:
    """Łączy dekoder VIN/tablic PL, publiczne API CEPiK 2.0 (api.cepik.gov.pl) oraz NHTSA vPIC."""
    t0 = time.monotonic()
    logs: list[str] = []

    def log(level: str, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        logs.append(f"[{ts}] [{level}] {msg}")

    plate_raw = str(payload.get("plate", "")).strip()
    vin_raw = str(payload.get("vin", "")).strip()
    first_reg_raw = str(payload.get("firstRegDate", "")).strip()

    plate_info = decode_plate_pl(plate_raw)
    vin_info = decode_vin_offline(vin_raw)

    result_data: dict[str, Any] = {
        "plate": plate_info["plate"],
        "vin": vin_info["vin"],
        "firstRegDate": first_reg_raw,
        "voivodeship": plate_info["voivodeship"],
        "voivodeshipCode": plate_info["voivodeship_code"],
        "county": plate_info["county"],
        "brand": vin_info.get("brand", ""),
        "model": "",
        "year": vin_info.get("year") or (int(first_reg_raw[:4]) if len(first_reg_raw) >= 4 and first_reg_raw[:4].isdigit() else ""),
        "fuel": "",
        "engineCc": "",
        "powerKw": "",
        "bodyType": "",
        "vehicleType": "osobowy",
    }

    log("INFO", f"Start wyszukiwania CEPiK: tablica={plate_info['plate'] or '(brak)'}, VIN={vin_info['vin'] or '(brak)'}, 1. rej.={first_reg_raw or '(brak)'}")

    if plate_info["voivodeship"]:
        log("OK", f"Tablica PL rozpoznana: woj. {plate_info['voivodeship']} (TERYT {plate_info['voivodeship_code']})" + (f", {plate_info['county']}" if plate_info["county"] else ""))
    elif plate_raw:
        log("WARN", "Nie rozpoznano polskiego wyróżnika województwa z tablicy.")

    if vin_info["valid"]:
        log("OK", f"VIN poprawny (WMI={vin_info['wmi']}, marka offline={vin_info['brand'] or 'nieznana'}, rok modelowy={vin_info['year'] or '—'})")
    elif vin_raw:
        log("WARN", f"Walidacja VIN: {vin_info.get('reason')}")

    # 1. Live VIN decode (NHTSA vPIC — publiczne API rządowe USA, świetne dla marek globalnych i europejskich)
    nhtsa_ok = False
    if vin_info["valid"]:
        try:
            url_vpic = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin_info['vin']}?format=json"
            log("INFO", "Pobieranie parametrów technicznych z dekodera VIN (vPIC)...")
            vpic = _http_get_json(url_vpic, timeout=8)
            rows = vpic.get("Results") or []
            if rows:
                r = rows[0]
                make = (r.get("Make") or "").strip()
                model = (r.get("Model") or "").strip()
                myear = (r.get("ModelYear") or "").strip()
                fuel = _translate_fuel(r.get("FuelTypePrimary") or "")
                disp_cc = (r.get("DisplacementCC") or "").strip()
                disp_l = (r.get("DisplacementL") or "").strip()
                body = (r.get("BodyClass") or "").strip()
                vtype = (r.get("VehicleType") or "").strip().lower()

                if make and not result_data["brand"]:
                    result_data["brand"] = make.title()
                elif make:
                    result_data["brand"] = make.title()
                if model:
                    result_data["model"] = model
                if myear.isdigit():
                    result_data["year"] = int(myear)
                if fuel:
                    result_data["fuel"] = fuel
                if disp_cc:
                    try:
                        result_data["engineCc"] = int(round(float(disp_cc)))
                    except ValueError:
                        pass
                elif disp_l:
                    try:
                        result_data["engineCc"] = int(round(float(disp_l) * 1000))
                    except ValueError:
                        pass
                if body:
                    result_data["bodyType"] = body
                if "motorcycle" in vtype:
                    result_data["vehicleType"] = "motocykl"
                elif "truck" in vtype or "van" in body.lower():
                    result_data["vehicleType"] = "dostawczy"
                elif "trailer" in vtype:
                    result_data["vehicleType"] = "przyczepa"
                elif "suv" in body.lower() or "multipurpose" in vtype:
                    result_data["vehicleType"] = "suv"

                nhtsa_ok = bool(make or model or fuel or result_data["engineCc"])
                log("OK", f"Dekoder VIN zwrócił: marka={result_data['brand'] or '—'}, model={result_data['model'] or '—'}, rok={result_data['year'] or '—'}, paliwo={result_data['fuel'] or '—'}, poj.={result_data['engineCc'] or '—'} cm³")
        except (URLError, HTTPError, TimeoutError, ValueError) as err:
            log("WARN", f"Dekoder VIN online niedostępny: {err}")

    # 2. Live query to official Polish CEPiK 2.0 API (https://api.cepik.gov.pl)
    cepik_candidates: list[dict[str, Any]] = []
    cepik_api_online = False
    try:
        log("INFO", "Łączenie z publicznym API CEPiK 2.0 (https://api.cepik.gov.pl/wersja)...")
        ver = _http_get_json("https://api.cepik.gov.pl/wersja", timeout=8)
        cepik_ver = (ver.get("data", {}).get("attributes", {}) or {}).get("numer-wersji", "2.0")
        cepik_api_online = True
        log("OK", f"Połączono z api.cepik.gov.pl (wersja API: {cepik_ver}).")

        if plate_info["voivodeship_code"] and re.match(r"^\d{4}-\d{2}-\d{2}$", first_reg_raw):
            date_compact = first_reg_raw.replace("-", "")
            params: dict[str, str] = {
                "wojewodztwo": plate_info["voivodeship_code"],
                "data-od": date_compact,
                "data-do": date_compact,
                "typ-daty": "1",
                "limit": "25",
            }
            if result_data["brand"]:
                params["filter[marka]"] = result_data["brand"].upper()

            query_url = f"https://api.cepik.gov.pl/pojazdy?{urlencode(params)}"
            log("INFO", f"Zapytanie CEPiK 2.0 dla woj. {plate_info['voivodeship']} i daty 1. rejestracji {first_reg_raw}...")
            cepik_resp = _http_get_json(query_url, timeout=10)
            items = cepik_resp.get("data") or []
            log("OK", f"CEPiK 2.0 zwrócił {len(items)} pasujących rekordów rejestracji z tego dnia.")
            for item in items[:10]:
                attrs = item.get("attributes") or {}
                cepik_candidates.append(
                    {
                        "id": item.get("id", ""),
                        "brand": (attrs.get("marka") or "").title(),
                        "model": attrs.get("model") or "",
                        "year": attrs.get("rok-produkcji") or "",
                        "engineCc": attrs.get("pojemnosc-skokowa-silnika") or "",
                        "powerKw": attrs.get("moc-netto-silnika") or "",
                        "fuel": _translate_fuel(attrs.get("rodzaj-paliwa") or ""),
                        "bodyType": attrs.get("podrodzaj-pojazdu") or attrs.get("rodzaj-pojazdu") or "",
                        "massKg": attrs.get("masa-wlasna") or "",
                    }
                )
            # Jeśli dokładnie 1 kandydat lub dopasowanie po modelu — uzupełnij brakujące pola!
            best = None
            if len(cepik_candidates) == 1:
                best = cepik_candidates[0]
            elif cepik_candidates and result_data["model"]:
                for c in cepik_candidates:
                    if result_data["model"].lower() in (c["model"] or "").lower():
                        best = c
                        break
            if best:
                if best["brand"] and not result_data["brand"]:
                    result_data["brand"] = best["brand"]
                if best["model"] and not result_data["model"]:
                    result_data["model"] = best["model"]
                if best["year"] and not result_data["year"]:
                    result_data["year"] = best["year"]
                if best["engineCc"] and not result_data["engineCc"]:
                    result_data["engineCc"] = best["engineCc"]
                if best["powerKw"] and not result_data["powerKw"]:
                    result_data["powerKw"] = best["powerKw"]
                if best["fuel"] and not result_data["fuel"]:
                    result_data["fuel"] = best["fuel"]
                log("OK", f"Automatycznie uzupełniono parametry z CEPiK 2.0: {best['brand']} {best['model']} ({best['engineCc']} cm³, {best['powerKw']} kW)")
        else:
            log("INFO", "Aby pobrać rekordy z api.cepik.gov.pl, podaj polską tablicę rejestracyjną oraz datę pierwszej rejestracji.")
    except (URLError, HTTPError, TimeoutError, ValueError) as err:
        log("WARN", f"Publiczne API api.cepik.gov.pl niedostępne lub brak wyników: {err}")

    log("INFO", "Uwaga prawna CEPiK: indywidualne daty ważności badania technicznego (SKP) i polisy OC wymagają logowania w serwisie rządowym historiapojazdu.gov.pl (Profil Zaufany / mObywatel). Możesz wgrać pobrany stamtąd raport PDF lub wkleić tekst raportu przyciskiem 'Importuj raport CEPiK' — aplikacja automatycznie odczyta wszystkie daty i przebieg.")

    duration_ms = int((time.monotonic() - t0) * 1000)
    return {
        "ok": True,
        "duration_ms": duration_ms,
        "cepik_api_online": cepik_api_online,
        "nhtsa_ok": nhtsa_ok,
        "data": result_data,
        "candidates": cepik_candidates,
        "transcript": "\n".join(logs),
    }


def _normalize_date_pl(raw: str) -> str:
    """Konwertuje datę DD.MM.RRRR lub RRRR-MM-DD na RRRR-MM-DD."""
    raw = raw.strip()
    m1 = re.match(r"^(\d{2})[.\-/](\d{2})[.\-/](\d{4})$", raw)
    if m1:
        return f"{m1.group(3)}-{m1.group(2)}-{m1.group(1)}"
    m2 = re.match(r"^(\d{4})[.\-/](\d{2})[.\-/](\d{2})$", raw)
    if m2:
        return f"{m2.group(1)}-{m2.group(2)}-{m2.group(3)}"
    return ""


def parse_cepik_report_text(text: str) -> dict[str, Any]:
    """Wydobywa dane pojazdu, daty BT i OC oraz przebieg z tekstu/PDF raportu historiapojazdu.gov.pl."""
    extracted: dict[str, Any] = {}
    t = re.sub(r"[ \t]+", " ", text)

    # VIN (17 znaków)
    m = re.search(r"\b(?:VIN|Numer VIN)[:\s]*([A-HJ-NPR-Z0-9]{17})\b", t, re.I)
    if not m:
        m = re.search(r"\b([A-HJ-NPR-Z0-9]{17})\b", t)
    if m:
        extracted["vin"] = m.group(1).upper()

    # Numer rejestracyjny
    m = re.search(r"(?:Numer rejestracyjny|Nr rejestracyjny|Rejestracja)[:\s]+([A-Z]{2,3}\s?[A-Z0-9]{4,5})", t, re.I)
    if m:
        extracted["plate"] = _clean_plate(m.group(1))

    # Marka i model
    m = re.search(r"(?:Marka)[:\s]+([A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9\- ]{2,30})", t, re.I)
    if m:
        extracted["brand"] = m.group(1).strip().split("\n")[0].strip()
    m = re.search(r"(?:Model)[:\s]+([A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9\-/\. ]{1,35})", t, re.I)
    if m:
        extracted["model"] = m.group(1).strip().split("\n")[0].strip()

    # Rok produkcji
    m = re.search(r"(?:Rok produkcji)[:\s]+(19\d{2}|20\d{2})", t, re.I)
    if m:
        extracted["year"] = int(m.group(1))

    # Data pierwszej rejestracji
    m = re.search(r"(?:Data pierwszej rejestracji|Pierwsza rejestracja)[^\d]{0,30}(\d{2}[.\-/]\d{2}[.\-/]\d{4}|\d{4}[.\-/]\d{2}[.\-/]\d{2})", t, re.I)
    if m:
        extracted["firstRegDate"] = _normalize_date_pl(m.group(1))

    # Pojemność silnika (cm3)
    m = re.search(r"(?:Pojemność silnika|Pojemność skokowa)[^\d]{0,20}(\d{3,5})\s*(?:cm|ccm)?", t, re.I)
    if m:
        extracted["engineCc"] = int(m.group(1))

    # Moc silnika (kW)
    m = re.search(r"(?:Moc silnika|Moc netto)[^\d]{0,20}(\d{2,4})\s*kW", t, re.I)
    if m:
        extracted["powerKw"] = int(m.group(1))

    # Paliwo
    m = re.search(r"(?:Paliwo|Rodzaj paliwa)[:\s]+([A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż +/]{3,30})", t, re.I)
    if m:
        extracted["fuel"] = _translate_fuel(m.group(1).split("\n")[0])

    # Badanie techniczne ważne do
    m = re.search(r"(?:Badanie techniczne|Okresowe badanie techniczne)[^\n\d]{0,60}(?:ważne do|aktualne do|do dnia|termin)?[^\d]{0,15}(\d{2}[.\-/]\d{2}[.\-/]\d{4}|\d{4}[.\-/]\d{2}[.\-/]\d{2})", t, re.I)
    if m:
        extracted["btExpiry"] = _normalize_date_pl(m.group(1))

    # Polisa OC ważna do
    m = re.search(r"(?:Polisa OC|Ubezpieczenie OC)[^\n\d]{0,60}(?:ważna do|ważne do|aktualna do|do dnia)?[^\d]{0,15}(\d{2}[.\-/]\d{2}[.\-/]\d{4}|\d{4}[.\-/]\d{2}[.\-/]\d{2})", t, re.I)
    if m:
        extracted["ocExpiry"] = _normalize_date_pl(m.group(1))

    # Ostatni stan licznika (przebieg km)
    odometers = re.findall(r"(?:Stan licznika|Przebieg|Odczyt licznika)[^\d]{0,25}([\d ]{3,9})\s*km", t, re.I)
    if odometers:
        nums = [int(re.sub(r"\D", "", x)) for x in odometers if re.sub(r"\D", "", x)]
        if nums:
            extracted["mileageKm"] = max(nums)

    return extracted


def _extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Próbuje odczytać tekst z pliku PDF (używając pypdf jeśli dostępny, lub dekodowania strumienia)."""
    try:
        from pypdf import PdfReader  # type: ignore
        reader = PdfReader(io.BytesIO(pdf_bytes))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:
        pass
    try:
        import zlib
        chunks: list[str] = []
        for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.S):
            try:
                decompressed = zlib.decompress(m.group(1))
                chunks.append(decompressed.decode("utf-8", errors="ignore"))
            except Exception:
                pass
        if chunks:
            return "\n".join(chunks)
    except Exception:
        pass
    return pdf_bytes.decode("utf-8", errors="ignore")


def parse_cepik_report_sync(payload: dict[str, Any]) -> dict[str, Any]:
    """Parsuje tekst lub plik PDF pobrany z historiapojazdu.gov.pl."""
    text = str(payload.get("text", "") or "")
    pdf_b64 = payload.get("pdfBase64")
    if pdf_b64 and not text.strip():
        try:
            raw = base64.b64decode(pdf_b64)
            text = _extract_text_from_pdf_bytes(raw)
        except Exception as err:
            return {"ok": False, "error": f"Nie udało się odczytać pliku PDF: {err}", "extracted": {}}

    extracted = parse_cepik_report_text(text)
    if not extracted:
        return {
            "ok": False,
            "error": "Nie znaleziono rozpoznawalnych pól raportu CEPiK. Spróbuj zaznaczyć i skopiować tekst ze strony historiapojazdu.gov.pl.",
            "extracted": {},
        }
    return {"ok": True, "extracted": extracted, "count": len(extracted)}


class PrzegladCepikLookupView(HomeAssistantView):
    """Punkt końcowy REST API do pobierania danych pojazdu (CEPiK 2.0 + dekoder VIN)."""

    url = CEPIK_LOOKUP_URL
    name = "api:przeglad_domu_pl:cepik_lookup"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            payload = await request.json()
        except Exception:
            return self.json({"ok": False, "error": "Błędny JSON"}, status_code=400)
        res = await hass.async_add_executor_job(cepik_lookup_sync, payload)
        return self.json(res)


class PrzegladCepikParseView(HomeAssistantView):
    """Punkt końcowy REST API do parsowania raportów PDF/TXT z historiapojazdu.gov.pl."""

    url = CEPIK_PARSE_URL
    name = "api:przeglad_domu_pl:cepik_parse"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            payload = await request.json()
        except Exception:
            return self.json({"ok": False, "error": "Błędny JSON"}, status_code=400)
        res = await hass.async_add_executor_job(parse_cepik_report_sync, payload)
        return self.json(res)


def async_register_cepik_views(hass: HomeAssistant) -> None:
    """Rejestruje punkty końcowe HTTP dla modułu Pojazdy / CEPiK."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get("cepik_views_registered"):
        return
    hass.http.register_view(PrzegladCepikLookupView())
    hass.http.register_view(PrzegladCepikParseView())
    domain_data["cepik_views_registered"] = True
