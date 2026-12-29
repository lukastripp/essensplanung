# Essensplanung 1.0.0 – erster Stable-Release

Die komplette Essensplanung als native Home-Assistant-Integration: grafische Einrichtung,
Wochenplanung für bis zu 20 Personen, Rezeptbuch, Vorräte und Einkaufsliste, Dienstplan-
und Rezeptimporte, Reste/Meal-Prep, Kochmodus und Erinnerungen, SQLite-Diagnose,
HA-Sensoren, Kalender und To-do-Liste.

## Neu gegenüber 0.9.0

- Einrichtung über **Einstellungen → Geräte & Dienste → Integration hinzufügen**.
- Automatische, einmalige Migration aus vorhandenem YAML beim Neustart.
- Bestehende SQLite-Daten bleiben erhalten; keine erneute Beispielbefüllung.
- Frontend vollständig im Integrationsordner gebündelt.
- HACS-fähige Repository-Struktur, deutsches/englisches Setup, MIT-Lizenz,
  automatisierte Tests und Release-Paket.

## Upgrade bestehender Installation

Vor dem Update ein vollständiges HA-Backup erstellen. Die bestehende
`essensplanung.sqlite3` beibehalten, die Integration vollständig aktualisieren
und Home Assistant neu starten. Die alte YAML-Zeile darf unverändert stehen
bleiben; das Backend übernimmt sie, ohne die Konfiguration umzuschreiben.

Installation und weitere Informationen: [README](README.md).
Die SQLite- und Frontend-Vertragstests ersetzen keinen Test auf einer echten
Home-Assistant-Installation. Bitte nach dem Update Panel und Integrationsstatus prüfen.
