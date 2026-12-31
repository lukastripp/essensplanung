# Essensplanung 1.2.1 – Stable

## Favoriten und übersichtliches Rezeptbuch

- **Bewertungen werden Favoriten:** Jede Bewertung mit 1–5 Sternen von mindestens einer Person genügt. Die letzte Bewertung zu entfernen hebt den Favoritenstatus auf.
- **Woche würfeln:** Alle planbaren Rezepte oder ausschließlich bewertete Favoriten auswählen. Keine automatische Rückkehr zu unbewerteten Mahlzeiten; Saison, Anwesenheit, Kochlimit, Frühstücksregeln und fixierte Einträge bleiben unverändert. Automatische Reste und Chargen werden ebenfalls gefiltert. Bewusst festgelegte Wiederholungen und verknüpfte Beilagen dürfen unbewertet sein.
- **Rezeptübersicht:** Kachel-/Listenansicht, kombinierbare Favoriten- und Datumsfilter, Sortierung nach Bewertung/Hinzufügedatum sowie direkte Bewertungs- und Rezeptaktionen.
- **Hinzugefügt am:** Neue Rezepte und Importe speichern den Zeitpunkt der erstmaligen Aufnahme in die lokale Datenbank. Bei Updates bleibt das Datum erhalten; für vor 1.2.1 hinzugefügte Rezepte ist es unbekannt.
- **Anleitung:** Neue Schritte und aktualisierte Screenshots, inklusive Rezeptliste und Favoritenansicht.

**Upgrade:** Backup inklusive SQLite erstellen, HACS aktualisieren, Home Assistant neu starten und Dashboard neu laden. Additive Migration auf Schema 7; bestehende Rezepte, Bewertungen, Fotos, Wochenpläne und Vorräte bleiben erhalten. Keine YAML-Pflege.

[Anleitung, Algorithmus und Beispiele](https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md)
