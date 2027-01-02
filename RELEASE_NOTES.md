# Essensplanung 1.2.4 – Stable

## Wochenplan komplett neu planen

- **Woche leeren:** direkt neben Woche würfeln; Datum, Vorschau und Bestätigung. Fixierte Mahlzeiten und Ereignisse/Platzhalter optional einbeziehen.
- **Nur die gewählte Woche:** Rezepte, Anwesenheit, Essens-Teilnahme, Tagesnotizen, manuelle Einkäufe und Vorratsmengen bleiben erhalten. Freie Restreservierungen werden gelöst. Gebuchte Entnahmen und Quellen erhaltener Restemahlzeiten werden nicht gelöscht.
- **Keine sofortige Wiederbefüllung:** Automatische Wiederholungen dieser Woche bleiben nach dem Leeren ausgesetzt; Regeln und andere Wochen bleiben unverändert. Bewusstes erneutes Anwenden ist möglich.
- **Stabilität:** Löschvorschau und Restmengen werden gegen zwischenzeitliche Änderungen geprüft. Wochenansicht benötigt weniger wiederholte SQLite-Abfragen; bei der Restesuche werden keine Bilddaten geladen.
- **Anleitung:** neuer Abschnitt mit Beispiel und Original-Screenshot.

**Upgrade:** Backup inklusive SQLite erstellen, HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden. SQLite-Schema 8 unverändert.

[Anleitung](https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md)
