# Essensplanung 1.1.1 – Großer Rezeptimport mit Bildern

- Behebt fehlgeschlagene Sammelimporte oberhalb des Home-Assistant-WebSocket-Nachrichtenlimits: JSON-Sammlungen bis 8 MiB werden automatisch in kleinen Paketen übertragen.
- Fortschrittsanzeige für Übertragung und Speicherung. Erst bei vollständiger Übertragung werden alle Rezepte gemeinsam in einer SQLite-Transaktion gespeichert.
- Genauere Meldungen bei Validierungsfehlern, einschließlich betroffener Rezeptnamen.
- Bestehende Daten, Importformat und SQLite-Schema bleiben unverändert.

## Update
HACS → Essensplanung → Aktualisieren, danach Home Assistant neu starten.
Vorhandene JSON-Datei erneut importieren. Bei bereits importierten Rezepten den Überschreiben-Haken nur bewusst setzen.

[Anleitung](https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md)
