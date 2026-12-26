<p align="center">
  <img src="assets/logo.png" alt="Przegląd Techniczny Domu" width="360" />
</p>

# Przegląd Techniczny Domu – integracja Home Assistant

Integracja niestandardowa dla **Home Assistant** (zgodna z HACS), umożliwiająca pilnowanie obowiązkowych przeglądów technicznych domu jednorodzinnego zgodnie z polskim Prawem budowlanym (art. 62), ustawą o dozorze technicznym (UDT) oraz przepisami ppoż.

W pakiecie znajduje się wbudowany, **graficzny panel boczny („Przegląd Domu”)** z interaktywną mapą domu i pełnym archiwum lokalnym.

---

## Co nowego w wersji v1.3.0

* **Zakładka Pojazdy (CEPiK, historia napraw, badania techniczne SKP i ubezpieczenia OC/AC)**: pełny garaż z realistyczną polską tablicą rejestracyjną i podwójnymi pierścieniowymi miernikami terminów BT oraz OC/AC.
* **Pobieranie danych z CEPiK (`cepik_api.py`)**: walidacja i dekodowanie VIN oraz polskiej tablicy, zapytania do publicznego `api.cepik.gov.pl` i dekodera vPIC, a także **1-klikowy import raportu PDF/TXT z `historiapojazdu.gov.pl`** (automatycznie wypełnia datę badania technicznego, datę polisy OC, przebieg, silnik i paliwo).
* **Książka serwisowa i historia napraw** z nielimitowanym archiwum faktur/polis w IndexedDB oraz bramką zatwierdzania kosztów (cena > 0 zł + plik).
* **Pełna integracja z Dashboardem, Wydatkami, Kalendarzem (Google/Apple/Microsoft -40 dni), Kontaktami (Mechanik / Agent OC) oraz SMTP**.

---

## Co nowego w wersji v1.2.0

* **Prawdziwa wysyłka poczty SMTP z backendu Home Assistant** (`smtp_api.py`) — koniec z samą symulacją w przeglądarce; integracja łączy się bezpośrednio z Twoim serwerem SMTP (SSL/TLS 465, STARTTLS 587, Hostido, Gmail, WP, Onet, Interia, Outlook, iCloud).
* **Pełny log połączenia i logowania SMTP** w czasie rzeczywistym (DNS, wersja TLS, certyfikat, pełny dialog SMTP z automatycznym maskowaniem hasła) + przycisk **Testuj samo logowanie SMTP** + zapis w logach Home Assistant.
* **Ochrona przed pomyłką portu i szyfrowania** (automatyczne ostrzeżenie przy konfiguracji np. 465 + STARTTLS).

---

## Co nowego w wersji v1.1.0

* **Nowy graficzny Dashboard**: interaktywna wektorowa **Mapa Przeglądów Domu** z 7 animowanymi pinezkami, pierścieniowy **Indeks Bezpieczeństwa Domu**, karty KPI 3D, oś najbliższych terminów oraz karty z kołowymi miernikami cyklu.
* **Moduł Kontakty (baza serwisantów)**: przechowywanie danych serwisantów wraz z **numerem uprawnień**, adresem, linkiem do mapy, szybkim dzwonieniem (`tel:`) i wysyłką e-maila (`mailto:`) oraz autouzupełnianiem w kreatorze przeglądów.
* **Czysty start bez danych demo**: pusta lista gotowa od razu do wpisania własnych danych.
* **Uproszczona zakładka Poczta i Alerty**: usunięto zbędną sekcję Generatora YAML.
* **Dodatkowe atrybuty encji w Home Assistant**: `numer_uprawnien` i `adres_wykonawcy` w `sensor.*` oraz `config_flow.py`.

---

## Najważniejsze funkcje

* **15 gotowych szablonów przeglądów** według polskiego prawa (kominy / CEEB, instalacja gazowa, pomiary elektryczne 5-letnie, przegląd ogólnobudowlany 5-letni, zbiornik LPG UDT, ochrona środowiska, czyszczenie kominów, kocioł CO, pompa ciepła, rekuperacja, fotowoltaika i własne).
* **3 encje dla każdego przeglądu**: `date.*` (ostatni przegląd), `sensor.*` (dni do terminu + pełne atrybuty), `binary_sensor.*` (alert na konfigurowalną liczbę dni, domyślnie **40 dni**).
* **Nielimitowane archiwum protokołów (IndexedDB)** z **bramką zatwierdzania kosztów** (koszt trafia do statystyk dopiero po wpisaniu ostatecznej ceny > 0 zł i wgraniu pliku protokołu).
* **Statystyki wydatków z wykresami SVG** (wydatki roczne + prognoza na 2 lata + wykres kategorii).
* **Kalendarz**: integracja z **Google Calendar, Apple Calendar (.ics z alarmem -40 dni) i Microsoft Outlook / 365**.

---

## Instalacja i aktualizacja przez HACS

1. Otwórz w Home Assistant **HACS → menu (trzy kropki) → Niestandardowe repozytoria**.
2. Wklej adres repozytorium GitHub i wybierz kategorię **Integracja (Integration)**.
3. Pobierz (lub zaktualizuj) **Przegląd Techniczny Domu** i zrestartuj Home Assistant.
4. Po aktualizacji odśwież panel przeglądarki kombinacją **Ctrl + F5** (na telefonie zamknij i otwórz ponownie aplikację Companion).

---

## Autor

Projekt i opracowanie: **Michał Midura**  
Licencja: MIT
