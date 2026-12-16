# Historia zmian (Changelog)

## v1.1.0 (2026-12)
- Przebudowano Dashboard na wersję graficzną z interaktywną mapą domu (7 animowanych pinezek SVG), pierścieniowym Indeksem Bezpieczeństwa Domu, kartami KPI 3D, osią najbliższych terminów i kartami z kołowym miernikiem cyklu.
- Dodano zakładkę **Kontakty** – pełna baza serwisantów z numerem uprawnień, adresem, szybkim dzwonieniem, wysyłką e-maila, mapą i autouzupełnianiem w kreatorze przeglądów.
- Rozszerzono integrację Home Assistant (`const.py`, `config_flow.py`, `sensor.py`, tłumaczenia) o opcjonalne pola numeru uprawnień i adresu serwisanta.
- Usunięto wszystkie dane demonstracyjne oraz sekcję Generator YAML z zakładki Poczta i Alerty.
- Dodano parametr `?v=1.1.0` w rejestracji panelu (`__init__.py`), aby Home Assistant automatycznie odświeżał cache po aktualizacji.

## v1.0.0
- Pierwsze wydanie integracji **Przegląd Techniczny Domu** dla Home Assistant (HACS) wraz z logo i wbudowanym panelem bocznym.
