# Przegląd Techniczny Domu – integracja Home Assistant

Integracja niestandardowa dla **Home Assistant** (zgodna z HACS), umożliwiająca pilnowanie obowiązkowych przeglądów technicznych domu jednorodzinnego zgodnie z polskim Prawem budowlanym (art. 62), ustawą o dozorze technicznym (UDT) oraz przepisami ppoż.

W pakiecie znajduje się również **wbudowany, kolorowy panel boczny** („Przegląd Domu”), który automatycznie pojawia się w menu bocznym Home Assistant po dodaniu pierwszego przeglądu.

---

## Najważniejsze funkcje

* **15 gotowych szablonów przeglądów** według polskiego prawa (kominy / CEEB, instalacja gazowa, pomiary elektryczne 5-letnie, przegląd ogólnobudowlany 5-letni, zbiornik LPG UDT, ochrona środowiska, czyszczenie kominów, kocioł CO, pompa ciepła, fotowoltaika i własne).
* **3 encje dla każdego przeglądu**:
  * `date.*` – edytowalna data ostatniego przeglądu,
  * `sensor.*` – liczba dni do upływu terminu wraz z atrybutami (następny termin, podstawa prawna, wykonawca, telefon, e-mail, cena, status),
  * `binary_sensor.*` – alert problemu włączany na konfigurowalną liczbę dni przed terminem (domyślnie **40 dni**).
* **Wbudowany kolorowy panel boczny** w Home Assistant zawierający:
  * kolorowe kafelki z autorskimi ikonami SVG, szybkim kontaktem (telefon i e-mail),
  * nielimitowaną historię przeglądów i archiwum plików protokołów (IndexedDB),
  * bramkę zatwierdzania kosztów (wymagane jednoczesne podanie ostatecznej ceny i wgranie pliku protokołu),
  * statystyki wydatków z wykresami rocznymi, prognozą i wykresem kategorii,
  * kalendarz z integracją **Google Calendar, Apple Calendar (.ics) i Microsoft Outlook / 365** oraz alarmem 40 dni wcześniej,
  * konfigurator poczty SMTP oraz generator gotowego YAML do Home Assistant.

---

## Instalacja przez HACS

1. Otwórz w Home Assistant **HACS → menu (trzy kropki w prawym górnym rogu) → Niestandardowe repozytoria**.
2. Wklej adres tego repozytorium GitHub i wybierz kategorię **Integracja (Integration)**.
3. Wyszukaj **Przegląd Techniczny Domu**, kliknij **Pobierz** i zrestartuj Home Assistant.
4. Przejdź do **Ustawienia → Urządzenia oraz usługi → Dodaj integrację**, wyszukaj **Przegląd Techniczny Domu** i dodaj wybrane kontrole.
5. Po dodaniu pierwszego przeglądu w lewym menu bocznym Home Assistant pojawi się zakładka **Przegląd Domu**.

---

## Gotowe przykłady YAML

W folderze `examples/` znajdziesz gotowe pliki do skopiowania:
* `examples/dashboard_lovelace.yaml` – kolorowa karta dashboardu Lovelace (Sekcje) dla natywnych encji,
* `examples/automations_powiadomienia.yaml` – automatyzacja powiadomień na telefon oraz wysyłki e-mail 40 dni przed terminem.

---

## Autor

Projekt i opracowanie: **Michał Midura**  
Licencja: MIT
