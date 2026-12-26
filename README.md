<p align="center">
  <img src="assets/logo.png" alt="Przegląd Techniczny Domu" width="360" />
</p>

# Przegląd Techniczny Domu – integracja Home Assistant

Integracja niestandardowa dla **Home Assistant** (zgodna z HACS), umożliwiająca pilnowanie obowiązkowych przeglądów technicznych domu jednorodzinnego zgodnie z polskim Prawem budowlanym (art. 62), ustawą o dozorze technicznym (UDT), przepisami ppoż. oraz pilnowanie **badań technicznych (SKP), ubezpieczeń OC/AC i historii napraw pojazdów (CEPiK)**.

W pakiecie znajduje się wbudowany, **graficzny panel boczny („Przegląd Domu”)** z interaktywną mapą domu, podjazdem dla pojazdów i lokalnym archiwum IndexedDB.

---

## Co nowego w wersji v1.4.0

* **Podjazd z samochodami na Interaktywnej Mapie Przeglądów Domu**: dodane pojazdy automatycznie parkują na kostkowym podjeździe przed domem — z dokładną wersją nadwozia (10 typów), wybranym kolorem lakieru lub **autentycznym zdjęciem**, wskaźnikiem statusu BT/OC oraz miniaturą polskiej tablicy rejestracyjnej.
* **Wyszukiwarka autentycznych zdjęć modelu i rocznika** (Wikimedia Commons, np. *Opel Insignia Kombi 2011*) oraz możliwość wgrania własnego zdjęcia auta do lokalnej bazy IndexedDB.
* **14 metalicznych próbek lakieru + własny wybór koloru** i podgląd pojazdu na żywo w formularzu.
* **Bezpieczna migracja danych** zapisanych w poprzednich wersjach (`v1.1`–`v1.3`).

---

## Najważniejsze funkcje

* **15 gotowych szablonów przeglądów domu** według polskiego prawa (kominy / CEEB, instalacja gazowa, pomiary elektryczne SEP, przegląd 5-letni ogólnobudowlany, zbiornik LPG UDT, ochrona środowiska, czyszczenie kominów, kocioł CO, pompa ciepła, rekuperacja, fotowoltaika i własne).
* **Moduł Pojazdy i CEPiK (`cepik_api.py`)**: dekoder polskich tablic i numeru VIN, zapytania do publicznego `api.cepik.gov.pl`, parser raportów PDF/TXT z `historiapojazdu.gov.pl`, podwójne mierniki terminów **SKP (BT)** i **OC/AC** oraz książka serwisowa napraw.
* **Prawdziwa wysyłka SMTP (`smtp_api.py`)**: bezpośrednie połączenie z serwerem pocztowym z backendu Home Assistant wraz z pełnym logiem sesji (DNS, TLS, `AUTH` z maskowaniem hasła, `250 OK`).
* **Nielimitowane archiwum protokołów i faktur (IndexedDB)** ze ścisłą **bramką zatwierdzania kosztów** (koszt trafia do statystyk dopiero po wpisaniu ostatecznej ceny > 0 zł i wgraniu pliku).
* **Statystyki wydatków (wykresy SVG)** z przełącznikiem *Wszystkie / Dom / Pojazdy* oraz **Kalendarz** z eksportem do Google Calendar, Apple Calendar (`.ics` z alarmem `-40 dni`) i Microsoft Outlook / 365.

---

## Instalacja i aktualizacja przez HACS

1. W Home Assistant otwórz **HACS → menu (`⋮`) → Niestandardowe repozytoria**, dodaj link do repozytorium jako kategorię **Integracja (Integration)**.
2. Pobierz (lub zaktualizuj) **Przegląd Techniczny Domu** do wersji **v1.4.0** i **uruchom ponownie Home Assistant**.
3. Po restarcie otwórz w bocznym menu **Przegląd Domu** i odśwież stronę kombinacją **Ctrl + F5** (na telefonie zamknij i otwórz ponownie aplikację Companion).

---

## Autor

Projekt i opracowanie: **Michał Midura**  
Licencja: MIT
