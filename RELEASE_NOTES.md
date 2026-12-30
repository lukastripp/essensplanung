# Essensplanung 1.2.0 – Stable

Ein großes kumulatives Update der gesamten Planung: Ernährungsübersicht, Meal-Prep, vorbereitete Portionen, Zeitbudgets und Einkaufsoptimierung.

- **Ernährungsorientierung:** optionale persönliche Richtwerte, bekannte Energie/Makronährstoffe je geplantem Rezept und Tag, Wochensummen mit Kennzeichnung fehlender Angaben. Die optionale Auswahlpräferenz verkleinert keine Portionen und streicht keine Mahlzeiten.
- **Vorkochen:** geeignete Reste aus freien Portionen oder auf Wunsch neu geplante Mehrportionen für den Folgetag, ohne doppelte Zutaten.
- **Gefrierschrank & Vorbereitung:** Chargen mit Lagerort, Bereit-ab/Lagerdatum, Reservierungen über Wochen hinweg und expliziter Entnahmebuchung. Brot oder andere vorbereitete Beilagen lassen sich mit einem Rezept und einer Tagesnotiz verknüpfen.
- **Persönliche Planung:** Bewertungen der Mitessenden, Rezeptstatistiken und Sortieroptionen, bevorzugte aktive Arbeitszeit je Wochentag.
- **Einkauf:** optionale Präferenz für gemeinsame frische Zutaten, Lagerdatum-Hinweis, manuelle Verbrauchsbuchung.
- **Anleitung:** erweiterte integrierte Schritt-für-Schritt-Hilfe und GitHub-Dokumentation mit echten Screenshots einer fiktiven Demo.

**Upgrade:** Backup inklusive SQLite erstellen, HACS aktualisieren, Home Assistant neu starten und Dashboard neu laden. Die Datenbank migriert additiv auf Schema 6; bisherige Rezepte, Fotos, Pläne, Personen und Vorräte bleiben erhalten. Keine YAML-Pflege. Der große Rezeptimport aus 1.1.1 bleibt kompatibel.

[Anleitung, Algorithmus und Beispiele](https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md)
