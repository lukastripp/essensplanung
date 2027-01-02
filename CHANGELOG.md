# Änderungen

## 1.2.4 – Woche leeren & Stabilität (Stable)

- Neuer Button Woche leeren mit Vorschau und ausdrücklicher Bestätigung; optional fixierte Mahlzeiten und Ereignisse einbeziehen.
- Nur ausgewählte Woche; Rezepte, Anwesenheit, Essens-Teilnahme, Tagesnotizen, Vorratsmengen und manuelle Einkäufe bleiben erhalten. Nicht gebuchte Restreservierungen werden freigegeben; gebuchte Entnahmen und Quellen erhaltener Restemahlzeiten bleiben geschützt.
- Gegen gleichzeitige Änderungen geschützte Löschvorschau und Resteverwertung; automatische Wiederholungen füllen die geleerte Woche nicht unmittelbar neu.
- Weniger SQL-Abfragen pro Wochenansicht durch einmalige Anwesenheitsberechnung je Tag und gemeinsames Laden der Mahlzeiten; Restesuche liest keine Base64-Rezeptbilder. Tests und Anleitung ergänzt; SQLite-Schema 8 unverändert.

## 1.2.3 – Favoriten und Vorräte direkt im Wochenplan (Stable)

- Rezeptbestand unter der Wochenübersicht mit eigenständigem Filter (alle, bewertet, unbewertet); Browser merkt Auswahl. Alle Kategorien einschließlich Vorbereitung bleiben vorhanden.
- Neuer Bereich Aus dem Vorrat planen: freie, tatsächlich vorhandene Gerichte und Zutatenreste mit Mengen und Lagerdaten für die gewählte Woche.
- Antippen oder Drag-and-drop auf eine Mahlzeit öffnet die bewährte Zielprüfung und Reservierung. Keine automatische Entnahme oder Überschreibung; keine Änderung am Würfelalgorithmus.
- Anleitung, Vorschau und Regressionstests ergänzt. SQLite-Schema 8 unverändert.

## 1.2.2 – Tatsächliche Reste und anteilige Zutatenverwertung (Stable)

- Direkter Reste-Dialog in Wochen- und Tagesansicht, fertige Rezeptportionen oder einzelne rohe/zubereitete Zutaten.
- Zielmahlzeit auch über Kalenderwochen hinweg, Vorschläge aus Favoriten oder allen Rezepten; bisherige Mahlzeit explizit bestätigen. Geschützte Einträge und Kochregeln bleiben berücksichtigt.
- Reservieren, anteiligen bestätigten Rezeptbedarf abziehen (250 g von 400 g = 150 g), Verbrauch und Rückbuchung. Keine automatische Roh/Gar-Umrechnung.
- Zutatenreste als eigener Vorratsbereich, bestehende vorbereitete Portionen direkt einplanbar. Additive SQLite-Migration auf Schema 8.
- WebSocket-Freigaben für zuvor fehlende Vorratsbuchungen korrigiert, Anleitung und echte Demo-Screenshots ergänzt.

## 1.2.1 – Favoriten & Rezeptliste (Stable)

- Jede persönliche Sternebewertung (1–5) kennzeichnet einen gemeinsamen Favoriten; Filter für bewertet/unbewertet und strikter Favoriten-Würfelmodus, einschließlich automatischer Reste und Chargen.
- Wahl zwischen Kacheln und kompakter Liste, direkt bewerten/bearbeiten, kombinierbare Filter und Sortierung nach Bewertung bzw. Hinzufügedatum.
- Additive SQLite-Migration auf Schema 7: neue Rezepte erhalten einen UTC-Erstellungszeitpunkt; zuvor nicht erfasste Daten bleiben unbekannt. Bearbeitung und Reimport bewahren den Zeitpunkt.
- Aktualisierte Anleitung und mit fiktiven Beispieldaten gerenderte Screenshots.

## 1.2.0 – Smart Meal Planning (kumulatives Stable-Update)
- Freiwillige Ernährungsprofile je Person; bekannte kcal/Makronährstoffe pro Rezeptportion, Tages-/Wochenübersicht mit Abdeckungskennzeichnung. Optionale symmetrische, begrenzte Planungspräferenz statt Diätlimit.
- Weiterentwickeltes Meal-Prep mit automatisch verknüpften Folgetagesportionen auf Wunsch; portable Reste ausdrücklich kennzeichnen.
- Vorbereitete Chargen mit Lagerort, Verfügbarkeit, optionalem Lagerdatum, wochenübergreifenden Reservierungen und bestätigter/reversibler Entnahme. Geplante Chargen aus Tagesnotizen und vorbereitete Rezeptbeilagen.
- Persönliche Bewertungen der beteiligten Personen, Rezeptstatistik und zusätzliche Sortierung; individuelles Tages-Zeitbudget für aktive Arbeitszeit.
- Optionaler Frische-Zutaten-Abgleich, Lagerdatum-Hinweis und manuelle Verbrauchsbuchung für Rohvorräte.
- SQLite-Schema 6, additive transaktionale Migration; bestehende JSON-Importe einschließlich Bildpaketen unverändert.
- Erweiterte integrierte Anleitung, ausführliche GitHub-Anleitung und echte gerenderte Demo-Screenshots.

## 1.1.1 – Großer Rezeptimport mit Bildern
- Große JSON-Sammlungen werden in kleinen, bestätigten WebSocket-Paketen übertragen und erst nach vollständiger Übertragung gemeinsam in SQLite gespeichert.
- Fortschrittsanzeige, kontrollierte Import-Sitzungen mit Größen-/Zeitlimit und verständlichere Fehler einschließlich Rezeptname.
- Rückwärtskompatibel mit bisherigen JSON-Dateien, unveränderte Datenbankstruktur.

## 1.1.0 – Alltagstauglicher Wochenplan
- Maximal eine neue Kochmahlzeit pro Tag in Mittag/Abend; Auswahl nach Anwesenheit, bei Gleichstand abends.
- Schnelle Mahlzeiten und To-go, separate Back-/Vorbereitungsrezepte, einstellbare Frühstücksregeln mit bewusst wiederholbaren Alltagsfrühstücken und Wochenendideen.
- Mahlzeitenarten in Kacheln, Rezepteditor und Filter; Vorbereitungsrezepte über Tagesnotizen nutzbar.
- Bei fehlenden passenden Rezepten bleiben Felder frei; geschützte bestehende Pläne bleiben erhalten.
- Rückwärtskompatibler JSON-Import/Export, keine Schemaänderung; automatische Einstufung für Altbestand.
- Tests für Anwesenheit, Kochlimit, Frühstück, Vorbereitung, Reste, Import/Export und Upgrade.

## 1.0.1 – Anleitung und Darstellung
- Neuer eigenständiger Tab **Anleitung** vor Diagnose, direkt in der Integration und ohne Datenbankverbindung lesbar.
- Vollständige GitHub-Schritt-für-Schritt-Anleitung für Einrichtung, Planung, Rezepte, Einkauf, Vorräte, Anwesenheit, HA-Entitäten, Diagnose und Backup.
- Passende, optimierte HACS/HA-Brand-Assets: Kalender-Teller-Icon in 256/512 px und Wortmarke für helle und dunkle Oberflächen.
- Echte UI-Vorschaubilder mit fiktiven Daten; automatisch aus dem Dashboard gerendert.
- Bestehende Datenbank, YAML-Migration und Funktionen bleiben unverändert.

## 1.0.0 – erster Stable-Release
- Nativer grafischer Home-Assistant-Config-Flow inkl. Haushaltsnamen, 1–20 Personen und optionaler Demo.
- Automatische YAML-Übernahme; keine manuelle Änderung der configuration.yaml nötig.
- SQLite bleibt maßgebliche Datenquelle, ohne erneute Beispieldaten oder Überschreiben des Bestands.
- Gebündeltes Frontend; native Plattformen und Zeitintervalle über Config-Entry-Lebenszyklus.
- Übernahme vorhandener DB bei manueller Neueinrichtung; Schutz gegen versehentliche Neuanlage.
- HACS-Metadaten, lokales Integrationslogo, MIT-Lizenz, GitHub-Workflows und Release-Notizen.
- 38 Python-Tests sowie Node-Frontend-Vertragstest. Echte Home-Assistant-Installation noch praktisch zu prüfen.

## 0.9.0 – kumulatives Update von 0.6.0 (0.7/0.8/0.9)
- SQLite-Schema 5, erhaltende Migration von 1–4.
- Separater Essensbedarf inkl. Mitnehm-Vorgaben, Meal-Prep, Resteverknüpfungen über Wochenwechsel.
- Produkt-Einkaufsorte, manuelle Einkäufe, Zutatenherkunft, Synonyme, optionale Vorratsmengen/Mindestreserve/MHD.
- Tagesansicht, Rezept-URL-Import, Zeiten, Bewertungen, Schlagwörter, Geräte, Sammlungen, Varianten.
- Kochmodus, Zutatenhaken, Wake-Lock soweit unterstützt, persistente serverseitige Küchentimer mit optionaler Push-Nachricht.
- Wochenvorlagen, automatische/manuelle Wiederholungen, intelligente gewichtete Planungsprofile.
- Native Sensoren, Binary Sensor, Kalender und To-do-Liste.
- 35 Regressionstests/Vertragstests und erweiterter Node-Test; kein echter HA-Server, kein lauffähiger Chromium im Testsystem.
