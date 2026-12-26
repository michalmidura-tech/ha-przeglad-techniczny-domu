# Historia zmian (Changelog)

## v1.4.0 (2026-12)
- Dodano kostkowy podjazd na **Interaktywnej Mapie Przeglądów Domu**, na którym automatycznie parkują dodane pojazdy (z wersją nadwozia, wybranym kolorem lakieru lub autentycznym zdjęciem, statusem BT/OC oraz miniaturą polskiej tablicy rejestracyjnej).
- Dodano **wyszukiwarkę autentycznych zdjęć modelu i rocznika** (Wikimedia Commons, np. *Opel Insignia Kombi 2011*) oraz możliwość wgrywania własnych zdjęć pojazdu do bazy IndexedDB.
- Dodano wybór **10 wersji nadwozia** z automatycznym rozpoznawaniem po nazwie modelu oraz **14 metalicznych próbek lakieru** + własny wybór koloru i podgląd pojazdu na żywo.
- Dodano automatyczną migrację danych zapisanych w poprzednich wersjach (`v1.1`–`v1.3`) oraz zaktualizowano cache-busting panelu (`?v=1.4.0`).

## v1.3.0 (2026-12)
- Dodano zakładkę **Pojazdy** z kartami graficznymi, polską tablicą rejestracyjną, podwójnymi miernikami kołowymi dla **badań technicznych (SKP)** oraz **ubezpieczeń OC/AC/NNW/Assistance**.
- Dodano moduł **CEPiK** (`cepik_api.py` + API `/api/przeglad_domu_pl/cepik_lookup` i `/api/przeglad_domu_pl/cepik_parse_report`): dekodowanie polskich tablic i numeru VIN (offline + vPIC), zapytania do publicznego API `api.cepik.gov.pl` oraz automatyczny importer raportów PDF/TXT pobranych z `historiapojazdu.gov.pl` (odczyt dat BT, OC, przebiegu, silnika, paliwa i roku).
- Dodano pełną **książkę serwisową i historię napraw pojazdów** (naprawy, serwis olejowy, SKP, polisy OC/AC, opony) ze ścisłą bramką zatwierdzania kosztów (wymagana ostateczna cena > 0 zł + wgrany plik faktury/polisy/zaświadczenia w IndexedDB) oraz automatyczną aktualizacją przebiegu i dat ważności BT/OC.
- Zintegrowano pojazdy z całym systemem: osią terminów na **Dashboardzie**, wykresem **Wydatków** (przełącznik Wszystkie / Dom / Pojazdy), **Kalendarzem** (Google / Apple `.ics` / Outlook z alarmem -40 dni), **Kontaktami** (specjalizacje Mechanik / Warsztat oraz Ubezpieczyciel / Agent OC) oraz testami **SMTP**.
- Dodano dwa szablony pojazdów w kreatorze encji Home Assistant (`const.py`): badanie techniczne SKP oraz ubezpieczenie OC/AC.

## v1.2.0 (2026-12)
- Dodano prawdziwy backend wysyłki e-mail SMTP w Home Assistant (`smtp_api.py` + punkty API `/api/przeglad_domu_pl/smtp_send` i `/api/przeglad_domu_pl/smtp_logs`).
- Dodano **pełne logowanie sesji SMTP** krok po kroku (DNS, TCP, TLS/certyfikat, `EHLO`, `AUTH` z automatycznym maskowaniem hasła, `MAIL FROM`, `RCPT TO`, `DATA`, odpowiedź `250 OK` lub dokładny kod błędu i podpowiedź po polsku).
- Dodano przycisk **Testuj samo logowanie SMTP** (weryfikacja logowania bez wysyłki wiadomości), eksport/kopiowanie logu oraz zapis błędów w logach systemowych Home Assistant.
- Dodano automatyczne dopasowywanie portu przy zmianie szyfrowania (465 = SSL/TLS, 587 = STARTTLS) oraz ostrzeżenie przed ich niezgodnością.
- Dodano opcję pomijania niezgodności nazwy certyfikatu SSL dla własnych serwerów hostingowych.

## v1.1.0 (2026-12)
- Przebudowano Dashboard na wersję graficzną z interaktywną mapą domu (7 animowanych pinezek SVG), pierścieniowym Indeksem Bezpieczeństwa Domu, kartami KPI 3D, osią najbliższych terminów i kartami z kołowym miernikiem cyklu.
- Dodano zakładkę **Kontakty** – pełna baza serwisantów z numerem uprawnień, adresem, szybkim dzwonieniem, wysyłką e-maila, mapą i autouzupełnianiem w kreatorze przeglądów.
- Rozszerzono integrację Home Assistant (`const.py`, `config_flow.py`, `sensor.py`, tłumaczenia) o opcjonalne pola numeru uprawnień i adresu serwisanta.
- Usunięto wszystkie dane demonstracyjne oraz sekcję Generator YAML z zakładki Poczta i Alerty.
- Dodano parametr `?v=1.1.0` w rejestracji panelu (`__init__.py`), aby Home Assistant automatycznie odświeżał cache po aktualizacji.

## v1.0.0
- Pierwsze wydanie integracji **Przegląd Techniczny Domu** dla Home Assistant (HACS) wraz z logo i wbudowanym panelem bocznym.
