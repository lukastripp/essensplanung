# Mitwirken

- Fehler und Vorschläge über GitHub Issues melden.
- Änderungen auf einem eigenen Branch entwickeln und als Pull Request gegen main vorschlagen.
- Neue Funktionen mit Tests abdecken; SQLite-Migrationen müssen bestehende Daten erhalten.
- Keine realen Haushaltsdaten, DB-Dateien, Tokens oder privaten Dienstpläne committen.
- Quellcode, Dokumentation und Tests stehen unter der MIT-Lizenz.

Lokale Prüfungen ohne Home Assistant:

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
node --check custom_components/essensplanung/frontend/essensplanung-panel.js
node tests/test_panel.cjs
python scripts/check_release.py
```

Vor einer Veröffentlichung zusätzlich eine echte HA-Installation mit leerer
Datenbank und ein Update mit einer gesicherten Bestandsdatenbank testen.
Versionen in manifest.json, const.py und Panel-Fußzeile synchron erhöhen.
Release-Notizen und CHANGELOG.md aktualisieren.

Der Release-Workflow prüft die Änderungen und veröffentlicht 1.0.0 beim ersten
Push auf main automatisch, sofern die CI-Prüfungen erfolgreich laufen.
Spätere stabile Releases werden über den manuellen Workflow-Aufruf auf main
veröffentlicht. Bereits veröffentlichte Tags werden nicht überschrieben.
