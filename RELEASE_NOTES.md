# Essensplanung 1.1.0 – Alltagstauglicher Wochenplan

- **Eine Kochmahlzeit am Tag**: Mittag und Abend werden flexibel geplant, die Kochmahlzeit bevorzugt bei gemeinsamer Anwesenheit und bei Gleichstand abends.
- **To-go und schnelle Mahlzeiten**: bei Abwesenheit mit geplantem Bedarf mitnehmbare Auswahl; keine zweite Kochmahlzeit als Notlösung.
- **Frühstück nach Routine**: Müsli/Bircher etc. dürfen sich werktags wiederholen, besondere Frühstücke am Wochenende.
- **Vorbereitung/Backen**: Brot- und Brötchenrezepte bleiben im Rezeptbuch und können über Tagesnotizen geplant werden, erscheinen aber nicht als eigenständige gewürfelte Mahlzeit.
- Neue Mahlzeitenarten und Frühstücksregeln im Rezepteditor, Filter und Kennzeichnungen im Plan. Automatische Einstufung für Altbestand; manuell korrigierbar.
- JSON-Import/Export rückwärtskompatibel; keine Schemaänderung und keine erneute Datenbankinitialisierung. Bestehende geschützte Mahlzeiten bleiben unangetastet.

## Update
HACS → Essensplanung → Aktualisieren, danach Home Assistant neu starten.
Vorher vollständiges Backup erstellen. Im Rezeptbuch die automatische Einstufung prüfen, ggf. Mitnehm-Portionen im Zahnrad einstellen und **Woche würfeln → Einfache, nicht fixierte Mahlzeiten neu würfeln** wählen. Unpassende freie Felder werden nicht erzwungen befüllt.

[Vollständige Anleitung](https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md)
