# Essensplanung – Schritt-für-Schritt-Anleitung

Stand 1.1.1 · Deutsch

Diese vollständige Anleitung ist auch direkt in der Essensplanung unter **Anleitung** (vor Diagnose) verfügbar.

![Wochenplan mit fiktiven Beispieldaten](preview/wochenplan.png)

## Inhaltsverzeichnis

- [1. Einrichtung und Upgrade](#1-einrichtung-und-upgrade)
- [2. Wochenplan: Anwesenheit und Mahlzeiten](#2-wochenplan-anwesenheit-und-mahlzeiten)
- [3. Tagesansicht, Mitnehmen, Meal-Prep und Reste](#3-tagesansicht-mitnehmen-meal-prep-und-reste)
- [4. Tagesnotizen, Vorbereitung und Handy-Erinnerungen](#4-tagesnotizen-vorbereitung-und-handy-erinnerungen)
- [5. Rezepte: anlegen, importieren, bearbeiten](#5-rezepte-anlegen-importieren-bearbeiten)
- [6. Saison, Woche würfeln und Planungsprofile](#6-saison-woche-würfeln-und-planungsprofile)
- [7. Kochmodus und Timer](#7-kochmodus-und-timer)
- [8. Wochenvorlagen und wiederkehrende Mahlzeiten](#8-wochenvorlagen-und-wiederkehrende-mahlzeiten)
- [9. Einkaufsliste: Bedarf zusammenfassen](#9-einkaufsliste-bedarf-zusammenfassen)
- [10. Vorräte: Bestand und Mindestreserve](#10-vorräte-bestand-und-mindestreserve)
- [11. Anwesenheit: Dienstplan importieren](#11-anwesenheit-dienstplan-importieren)
- [12. Home-Assistant-Entitäten und Automationen](#12-home-assistant-entitäten-und-automationen)
- [13. Diagnose, Datenschutz und Sicherung](#13-diagnose-datenschutz-und-sicherung)

---

## 1. Einrichtung und Upgrade

Ein Haushalt, eine lokale SQLite-Datenbank. Keine zusätzliche YAML- oder Lovelace-Konfiguration nötig.

1. HACS → Menü (⋮) → Benutzerdefinierte Repositories öffnen. https://github.com/lukastripp/essensplanung als Integration hinzufügen, herunterladen und Home Assistant neu starten.
2. Bei einer Neuinstallation: Einstellungen → Geräte & Dienste → Integration hinzufügen → Essensplanung. Namen (1–20) eingeben, optional Beispieldaten wählen; danach die gezielt angelegte Seitenleisten-Ansicht öffnen.
3. Bei einem Update zuerst ein vollständiges HA-Backup inklusive essensplanung.sqlite3 erstellen. Integration aktualisieren und neu starten. Bestehende YAML-Einrichtung wird einmalig übernommen und die Datenbank erhalten. Die alte YAML-Zeile darf stehen bleiben; lösche oder ersetze die DB nicht.
4. Das Zahnrad oben rechts öffnet die Haushaltseinstellungen. Personen hinzufügen, benennen, aktivieren oder deaktivieren. Deaktivierte Personen behalten ihre historischen Angaben.
5. Für Push-Benachrichtigungen der Person einen bereits registrierten Companion-App-Dienst (notify.mobile_app_…) zuordnen, eine Testnachricht senden und speichern.

## 2. Wochenplan: Anwesenheit und Mahlzeiten

Plane Frühstück, Mittagessen und Abendessen für die ganze Woche.

1. Pfeile oben wechseln die Kalenderwoche; Heute springt zur aktuellen Woche. Die farblich getrennte Kopfzeile zeigt die Tagesanwesenheit (3/3 = ganztags da). Eine Person in der Kopfzeile antippen, um den ganzen Tag umzuschalten.
2. In jeder Mahlzeit den Namen einer Person antippen, um nur diese Anwesenheit zu ändern. Grün bedeutet alle da, Gelb teilweise, Rot niemand da.
3. Leere Zelle (+) oder Stift öffnen. Rezept(e) auswählen, eine eigene Bezeichnung und gegebenenfalls Notiz, Portionszahl und Fixierung eintragen. Du kannst Rezepte auch aus dem Rezeptbestand in die Kachel ziehen oder antippen und danach eine Zelle wählen.
4. Mehrere Rezepte in einer Mahlzeit sind möglich, etwa Brötchenrezept plus Aufstrich und Ei. Die Rezepte bleiben separat anklickbar, Zutaten fließen in den Wochenbedarf ein.
5. Die Kacheln zeigen ihre Mahlzeitenart: Kochen, Schnell oder To-go; Frühstück zeigt die Frühstücksregel. Sind zwei Kochmahlzeiten bereits vorhanden, erscheint ein Hinweis am Tageskopf. Für Essen bei Freunden, Urlaub oder Feiertag den Haken Als Ereignis / Platzhalter setzen, Titel und Kategorie wählen. Ein Ereignis hat keine Rezeptzutaten und wird nicht automatisch gewürfelt.
6. Über den Mahlzeitentitel ziehen, um eine nicht fixierte Kachel zu verschieben oder zu tauschen. Fixierte, zusammengesetzte oder benannte Mahlzeiten werden beim automatischen Würfeln geschützt.

## 3. Tagesansicht, Mitnehmen, Meal-Prep und Reste

Anwesenheit und Essensbedarf sind getrennt.

1. Die Tagesansicht ist die kompakte Ansicht fürs Handy oder Küchentablet. Tag wählen, Mahlzeit oder Notiz öffnen und bei Bedarf bearbeiten.
2. Im Zahnrad pro Person automatische Mitnehm-Portionen für bestimmte Mahlzeiten aktivieren. Alternativ im Mahlzeiteneditor unter Wer benötigt eine Portion? pro Person festlegen, ob trotz Abwesenheit eine Portion eingeplant wird.
3. Für Meal-Prep in der ursprünglichen Mahlzeit Kochmenge insgesamt setzen, z. B. vier Portionen. In einer späteren Mahlzeit Reste aus einer früheren Mahlzeit verknüpfen.
4. Die Einkaufsliste rechnet verbrauchte Restemahlzeiten nicht doppelt. Verknüpfungen vor dem Löschen oder Verschieben der Ursprungsmahlzeit lösen. Die tatsächliche Haltbarkeit von Resten selbst prüfen.

## 4. Tagesnotizen, Vorbereitung und Handy-Erinnerungen

Auch außerhalb einer Mahlzeit kannst du Rezepte verknüpfen.

1. Im Tageskopf Notiz öffnen und einen Text eintragen (z. B. Brot vorbereiten). Ein oder mehrere Rezepte aus dem Rezeptbuch verknüpfen. Sie erscheinen als anklickbare Rezeptlinks im Tageskopf.
2. Je Rezept die Grundmenge oder eine Portionszahl für die Vorbereitung wählen. Auf Einkaufsliste bleibt aktiv, wenn Zutaten zusätzlich benötigt werden. Bei bereits eingeplantem Bedarf abwählen, damit nicht doppelt gerechnet wird.
3. Erinnerung anhaken, Empfänger mit zugeordnetem Handy auswählen und Uhrzeit sowie Vorlauf festlegen (0–7 Tage). Standard: einen Tag vorher um 18:00 Uhr. Speichern.
4. Der HA-Server prüft fällige Erinnerungen auch bei geschlossenem Dashboard. Das Handy muss Push-Benachrichtigungen erlauben. Die Übernahme an HA ist keine Garantie für tatsächliche Zustellung.

## 5. Rezepte: anlegen, importieren, bearbeiten

Das Rezeptbuch ist deine gemeinsame Grundlage für Planung und Einkauf.

1. Rezepte → Neues Rezept. Name, Kategorien (Frühstück/Mittag/Abend), Grundportionen, Zutaten (Menge | Einheit | Name), Zubereitung sowie optional Quelle, Foto, Energie je Portion, Zubereitungszeiten, tags und Geräte/Sammlungen eintragen.
2. Im Rezepteditor die Mahlzeitenart auswählen: Kochen, schnell zu Hause, To-go oder Vorbereitung/Backen. Automatisch erkannte Typen sind Vorschläge und können überschrieben werden. Für Frühstück zusätzlich Alltag, Wochenende oder Werktage wählen.
3. Vorhandene Rezeptfotos können als Anhang gespeichert werden; automatische Texterkennung ist nicht Bestandteil des Dashboards. Für Foto-/Screenshot-Import in einem separaten Chat die Rezeptimport-Startanweisung aus GitHub nutzen und die erzeugte JSON-Datei unter JSON importieren öffnen.
4. Einzelrezept-JSON bzw. eine JSON-Sammlung mit recipes (bis 500 Rezepte/8 MiB je Datei) importieren, Vorschau prüfen. Große Dateien werden automatisch in kleinen Paketen übertragen und anschließend gemeinsam gespeichert. Bei einem Validierungsfehler wird der Rezeptname angezeigt, falls identifizierbar. Gleichnamige Rezepte standardmäßig überspringen oder bewusst aktualisieren. Als HA-Administrator kannst du unterstützte öffentliche Rezept-URLs mit strukturierten Daten importieren; Ergebnis im Editor kontrollieren.
5. Im Rezeptbuch suchen, nach Mahlzeitenart, Kategorie, Schlagwort, Gerät oder Sammlung filtern. Favoriten setzen, pro Person bewerten, Rezept als Variante duplizieren oder bearbeiten.
6. Über JSON exportieren ausgewählte oder alle Rezepte herunterladen, bei Bedarf inklusive Fotos. Der Rezept-Export ist kein vollständiges Datenbank-Backup.
7. Archivieren entfernt ein Rezept aus der neuen Auswahl, erhält historische Verknüpfungen. Archivierte Rezepte können reaktiviert werden. Löschen ist endgültig und entfernt die Verknüpfungen nach Bestätigung.

![Rezeptbuch mit fiktiven Beispieldaten](preview/rezepte.png)

## 6. Saison, Woche würfeln und Planungsprofile

Automatisch Vorschläge aus deinen eigenen Rezepten erzeugen.

1. Im Rezepteditor Saison automatisch erkennen lassen, ganzjährig setzen, bestimmte Monate bevorzugen oder nur dann einplanen. Frische Kürbisse werden z. B. vor allem September bis November erkannt; manuelle Planung bleibt möglich.
2. Im Wochenplan Woche würfeln öffnen. Nur freie Felder füllen oder vorhandene einfache, nicht fixierte Mahlzeiten neu würfeln wählen. Wiederholungsabstand und Planungsprofil festlegen.
3. Mittag/Abend: maximal einmal aktiv kochen. Der Zeitpunkt mit den meisten zu Hause erhält die Kochmahlzeit; bei Gleichstand der Abend. Wer unterwegs eine Portion benötigt, bekommt keine neue Kochmahlzeit in diesem Zeitfenster. Das andere Zeitfenster ist schnell, bei Abwesenheit To-go. Im Zahnrad Mitnehm-Portionen für die jeweiligen Personen einstellen.
4. Frühstück unter der Woche nutzt Alltagsrezepte, die sich auch täglich wiederholen dürfen (z. B. Bircher, Müsli). Am Wochenende haben die dafür markierten Frühstücke Vorrang. Backrezepte wie Dinkelkrossis oder Kosakenbrot nicht würfeln: als Vorbereitung in Tagesnotiz verknüpfen; belegte Schnitten/Brotzeit als eigenes To-go-Rezept anlegen.
5. Die Vorschläge berücksichtigen weiterhin Saison, Favoriten, Bewertungen, Zeitaufwand und Vorräte. Platzhalter und geschützte Mahlzeiten bleiben erhalten und zählen ggf. gegen das Kochlimit. Wenn passende Rezepte fehlen, bleiben Felder frei; beim Neuwürfeln können nicht geschützte unpassende Rezepte entfernt werden.
6. Im Mahlzeiteneditor kann auch nur eine einzelne Zelle gewürfelt werden. Vorschläge prüfen und gegebenenfalls manuell ändern.

## 7. Kochmodus und Timer

Rezepte beim Kochen direkt im Dashboard benutzen.

1. Einen Rezeptnamen anklicken und Kochmodus öffnen. Portionen anpassen, Zutaten abhaken und die Zubereitungsschritte nacheinander lesen.
2. Über den Timer im Kochmodus oder das Uhrsymbol oben einen oder mehrere Küchentimer starten. Dauer, Name und optional Handy-Empfänger wählen.
3. Timer laufen serverseitig weiter, auch wenn der Browser geschlossen bzw. HA neu gestartet wird. Timer lassen sich stoppen oder löschen. Zutatenhaken und Kochschritte gelten für die aktuelle Kochansicht.
4. Soweit der Browser Wake-Lock unterstützt, bleibt der Bildschirm im Kochmodus aktiv; dies ist nicht auf allen Geräten garantiert.

## 8. Wochenvorlagen und wiederkehrende Mahlzeiten

Wiederkehrende Routinen speichern, ohne bestehende Pläne zu überschreiben.

1. Im Wochenplan Vorlagen & Wiederholungen öffnen. Aktuelle Woche als Vorlage speichern und benennen. Vorlagen enthalten Mahlzeiten, Titel, Rezepte und Fixierungen, nicht die persönlichen Anwesenheiten oder Tagesnotizen.
2. In der Zielwoche Vorlage anwenden. Nur geeignete freie Zellen werden gefüllt; archivierte bzw. gelöschte Rezepte werden übersprungen.
3. Wiederkehrende Mahlzeit anlegen: Wochentag, Mahlzeit, Rezept, Portionen, Start und Intervall (1–12 Wochen) wählen. Automatische Übernahme pro Regel aktivieren oder manuell anwenden.
4. Bereits belegte Zellen und strenge Saisonregeln werden berücksichtigt. Eine gelöschte automatisch erzeugte Mahlzeit wird nicht bei jedem Abruf erneut angelegt.

## 9. Einkaufsliste: Bedarf zusammenfassen

Alle geplanten Zutaten werden für den Wochen-Einkauf gesammelt.

1. Einkaufsliste öffnen. Der Bedarf ergibt sich aus geplanten Rezepten, tatsächlichen Essensportionen, Kochmengen und Vorbereitungsrezepten mit aktivem Einkaufs-Haken.
2. Gleiche Produkte werden zusammengefasst, kompatible Einheiten (g/kg, ml/l) addiert. Unterschiedliche Sorten oder nicht umrechenbare Einheiten bleiben getrennt. Unbekannte Mengen erscheinen als nach Bedarf.
3. Produkte nach Warengruppe, Alphabet oder Einkaufsort sortieren und filtern. Über den Stift Produktgruppe, Anzeigenamen, Einkaufsort, Synonyme und Grundvorrat pflegen.
4. Grundvorräte wie Salz, Mehl, Öl und Reis werden als vorhanden vorgeschlagen. Andere Produkte stehen unter Muss gekauft werden. Vorhanden oder Gekauft setzen; auf Einkaufsliste bringt einen Eintrag zurück.
5. Produkt hinzufügen erlaubt eigene Einkäufe unabhängig von Rezepten. Offenen Einkauf kopieren übernimmt die offenen Produkte der ausgewählten Gruppen. Die HA-To-do-Liste ist ebenfalls verfügbar.
6. Wurden die Wochenpläne nach dem Abhaken geändert, den neuen Bedarf kontrollieren. Einkaufsstatus gilt je Kalenderwoche, nicht als echte Verbrauchsbuchung.

![Einkaufsliste mit Beispielprodukten](preview/einkaufsliste.png)

## 10. Vorräte: Bestand und Mindestreserve

Pflege nur die Mengen, die du wirklich erfassen möchtest.

1. Vorräte → Produkt hinzufügen oder vorhandenes Produkt bearbeiten. Status ausreichend, knapp, leer oder unbekannt setzen.
2. Optional Menge, Einheit, Mindestreserve und MHD erfassen. Bei kompatiblen Mengen wird die fehlende Einkaufsmenge aus Wochenbedarf plus Reserve abzüglich Bestand errechnet.
3. Knapp markierte Produkte können auch ohne eingeplantes Rezept auf der Einkaufsliste erscheinen. Bestand und MHD werden nicht automatisch durch Kochen oder Einkaufen aktualisiert.
4. Mengen und Status nach dem Einkauf oder Kochen bei Bedarf korrigieren. MHD beachten; das Dashboard beurteilt keine Lebensmittelsicherheit.

## 11. Anwesenheit: Dienstplan importieren

Mehrere Wochen für eine Person übersichtlich anlegen.

1. Dienstplan-Foto in einem separaten Chat mit der Anwesenheitsimport-Startanweisung und eigenen Schichtregeln auswerten. Nur bekannte Anwesenheit übernehmen; unklare Tage oder Schichten klären.
2. In Anwesenheit → Anwesenheits-JSON öffnen die erzeugte Datei auswählen. Zielperson, Datumsbereich und Tagesvorschau prüfen. Anwesenheit übernehmen bestätigt den Import für bis zu 90 Tage.
3. JSON-Boolesche Werte true/false stehen ausschließlich für zu Hause/unterwegs. Fehlende Mahlzeiten bleiben unverändert. Andere Personen und bestehende Mahlzeiten bleiben unberührt.
4. Für Homeoffice, Urlaub oder ganztägige Reisen Person, Von/Bis-Datum und Zu Hause bzw. Unterwegs auswählen. Vorschau erstellen und bestätigen. Die Essensportionen zum Mitnehmen werden getrennt eingestellt.

- [Anwesenheitsimport-Startanweisung](../Anwesenheitsimport-Startanweisung.md)
- [Anwesenheits-JSON-Vorlage](../anwesenheits-import-vorlage.json)

## 12. Home-Assistant-Entitäten und Automationen

Die Integration fügt native Entitäten automatisch hinzu.

1. Einstellungen → Geräte & Dienste → Essensplanung → Entitäten öffnen. Sensoren zeigen heutige Mahlzeiten, offene Einkäufe, Rezeptanzahl und laufende Timer. Der Vorbereitungssensor meldet eine fällige Tagesnotiz.
2. calendar.essensplanung zeigt den Mahlzeiten- und Vorbereitungsplan. todo.essensplanung_einkaufsliste zeigt offene bzw. erledigte Einkaufsposten der aktuellen Woche. In HA können Einträge hinzugefügt und abgehakt werden.
3. Unter Einstellungen → Automationen & Szenen eigene Automationen über den grafischen Editor erstellen, etwa eine Nachricht bei fälliger Vorbereitung. Entity-IDs können bei Namenskonflikten in HA abweichen.
4. Handy-Dienste werden aus HA übernommen; die Integration installiert oder registriert keine Companion-App automatisch.

## 13. Diagnose, Datenschutz und Sicherung

Überprüfe die lokale Datenbank und halte ein Backup vor.

1. Diagnose zeigt SQLite-Verfügbarkeit, Schema, Datenbankgröße, Journal-Dateien, Tabellengrößen und die letzten Ereignisse. Integrität prüfen führt eine lesende Schnellprüfung aus.
2. Regelmäßige vollständige Home-Assistant-Backups inklusive essensplanung.sqlite3 erstellen. Für eine separate DB-Kopie HA stoppen oder ein konsistentes SQLite-Backup verwenden. Rezept-JSON allein enthält keine Wochenpläne oder Haushaltsdaten.
3. Bei Startproblemen unter Einstellungen → Geräte & Dienste die Integration prüfen und HA-Systemprotokolle ansehen. Browser oder Companion-App bei einem Update neu laden. Keine DB löschen, wenn die Ansicht nicht erreichbar ist.
4. Alle angemeldeten HA-Nutzer mit Panel-Zugriff können die gemeinsame Planung bearbeiten. SQLite liegt lokal außerhalb des www-Verzeichnisses. Die Diagnose ist kein SQL-Editor und verändert keine Daten.
5. Fehler über GitHub Issues melden. Nur bereinigte Logs teilen, keine privaten Rezepte, Dienstpläne, Datenbanken, Tokens oder Zugangsdaten.

## Importvorlagen

- [Rezeptimport-Startanweisung](../Rezeptimport-Startanweisung.md)
- [Einzelrezept-JSON](../rezept-import-vorlage.json)
- [Rezeptsammlung-JSON](../rezept-import-sammlung-vorlage.json)

[Zurück zur README](../README.md)
