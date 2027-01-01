# Essensplanung 1.2.2 – Stable

## Tatsächliche Reste einfach weiterverwenden

- **Reste übrig** direkt in Wochen- und Tagesansicht: fertige Portionen oder einzelne Zutaten mit Gramm, Milliliter oder Stück erfassen.
- **Vorschläge für den Folgetag:** passende Rezepte aus Favoriten oder allen Rezepten suchen, vorhandene Mahlzeit bewusst anpassen – auch über den Wochenwechsel. Saison, Teilnahme, Kochlimit und geschützte Mahlzeiten bleiben berücksichtigt.
- **Teilmengen:** Beispiel 250 g gekochter Reis vorhanden, 400 g ausdrücklich gekochter Reis benötigt → 150 g zusätzlich zuzubereiten. Keine automatische Roh/Gar-Umrechnung; bei abweichender Form bestätigt ihr die passende Anrechnung selbst.
- **Fertige Gerichte:** echte Restportionen reservieren, fehlende Portionen frisch zubereiten; keine doppelte Einkaufsliste.
- **Vorräte:** Restbestand, freie/reservierte Mengen, tatsächliche Verbrauchsbuchung, Rückbuchung und Auflösen. Momentan ein Zutatenrest pro Zielmahlzeit.
- **Anleitung:** neuer eigener Abschnitt mit Schritt-für-Schritt-Beispielen und Original-Screenshots. Fehlende WebSocket-Freigaben der bestehenden Chargen-/Vorratsbuchung korrigiert.

**Upgrade:** Backup inklusive SQLite erstellen, HACS aktualisieren, Home Assistant neu starten und das Dashboard neu laden. Additive Migration auf Schema 8; bestehende Rezepte, Bewertungen, Pläne und Vorräte bleiben erhalten. Keine YAML-Pflege.

[Anleitung zur Resteverwertung](https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md#20-tats%C3%A4chliche-reste-einfach-weiterverwenden)
