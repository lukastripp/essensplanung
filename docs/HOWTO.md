# Essensplanung – Schritt-für-Schritt-Anleitung

Stand 1.2.4 · Deutsch · Alle Screenshots zeigen fiktive Demodaten.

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
- [14. Ernährungsorientierung](#14-ernährungsorientierung--freiwillig-pro-person)
- [15. Würfelalgorithmus im Detail](#15-so-entscheidet-der-würfelalgorithmus)
- [16. Meal-Prep](#16-meal-prep-einmal-kochen-mehrfach-nutzen)
- [17. Gefrierschrank und verknüpfte Vorbereitungen](#17-gefrierschrank-und-verknüpfte-vorbereitungen)
- [18. Einkaufsoptimierung und Verbrauchsbuchung](#18-einkaufsoptimierung-und-vorratsbuchung)
- [19. Update von 1.1.1](#19-update-von-111)
- [20. Tatsächliche Reste einfach weiterverwenden](#20-tatsächliche-reste-einfach-weiterverwenden)
- [21. Favoriten und Vorräte direkt im Wochenplan](#21-favoriten-und-vorräte-direkt-im-wochenplan)
- [22. Woche leeren und neu planen](#22-woche-leeren-und-neu-planen)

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
5. Im Rezeptbuch zwischen **Kacheln** und **Liste** wechseln. Suche, Kategorie, Mahlzeitenart, Schlagwörter, Favoriten und Hinzufügedatum lassen sich kombinieren. Die Liste zeigt Name, Kategorie, Mahlzeitenart, Sternebewertung, Hinzugefügt am und Aktionen. Sortiere nach Name, Bewertung, neu/alt oder Planungshistorie. Direkt auf die Bewertung klicken, um eine Bewertung zu setzen.
   - Eine einzige Bewertung von 1–5 Sternen (egal von welcher Person) macht ein Rezept zum gemeinsamen Favoriten. Bei Entfernung der letzten Bewertung verschwindet es aus dem Favoritenfilter. Die bisherige manuelle Markierung bleibt separat als Zusatzpräferenz.
   - Neue Rezepte erhalten beim Anlegen/Import einen Zeitstempel. Gleichnamige Updates behalten ihn; ältere Rezepte ohne gespeichertes Datum zeigen „Unbekannt“. Die Datumsauswahl umfasst die letzten 7, 30 oder 90 Tage sowie unbekannte Daten.
6. Über JSON exportieren ausgewählte oder alle Rezepte herunterladen, bei Bedarf inklusive Fotos. Der Rezept-Export ist kein vollständiges Datenbank-Backup.
7. Archivieren entfernt ein Rezept aus der neuen Auswahl, erhält historische Verknüpfungen. Archivierte Rezepte können reaktiviert werden. Löschen ist endgültig und entfernt die Verknüpfungen nach Bestätigung.

![Rezeptbuch mit fiktiven Beispieldaten](preview/rezepte.png)

![Kompakte Rezeptliste mit Hinzufügedatum](preview/rezepte-liste.png)

![Nur bewertete Favoriten in der Listenansicht](preview/rezepte-favoriten.png)

## 6. Saison, Woche würfeln und Planungsprofile

Automatisch Vorschläge aus deinen eigenen Rezepten erzeugen.

1. Im Rezepteditor Saison automatisch erkennen lassen, ganzjährig setzen, bestimmte Monate bevorzugen oder nur dann einplanen. Frische Kürbisse werden z. B. vor allem September bis November erkannt; manuelle Planung bleibt möglich.
2. Im Wochenplan Woche würfeln öffnen. Nur freie Felder füllen oder vorhandene einfache, nicht fixierte Mahlzeiten neu würfeln wählen. Rezept-Auswahl, Wiederholungsabstand und Planungsprofil festlegen. „Nur Favoriten“ wählt ausschließlich bewertete Mahlzeitenrezepte; „Alle“ lässt auch unbewertete zu. Angezeigte Zahlen zählen nicht archivierte Mahlzeitenrezepte vor Saison-/Anwesenheitsprüfung. Wenn kein passender Favorit vorhanden ist, bleibt das Feld offen; ohne jegliche planbaren Favoriten wird das Würfeln ohne Änderungen abgebrochen.
3. Mittag/Abend: maximal einmal aktiv kochen. Der Zeitpunkt mit den meisten zu Hause erhält die Kochmahlzeit; bei Gleichstand der Abend. Wer unterwegs eine Portion benötigt, bekommt keine neue Kochmahlzeit in diesem Zeitfenster. Das andere Zeitfenster ist schnell, bei Abwesenheit To-go. Im Zahnrad Mitnehm-Portionen für die jeweiligen Personen einstellen.
4. Frühstück unter der Woche nutzt Alltagsrezepte, die sich auch täglich wiederholen dürfen (z. B. Bircher, Müsli). Am Wochenende haben die dafür markierten Frühstücke Vorrang. Backrezepte wie Dinkelkrossis oder Kosakenbrot nicht würfeln: als Vorbereitung in Tagesnotiz verknüpfen; belegte Schnitten/Brotzeit als eigenes To-go-Rezept anlegen.
5. Die Vorschläge berücksichtigen weiterhin Saison, Favoriten, Bewertungen, Zeitaufwand und Vorräte. Platzhalter und geschützte Mahlzeiten bleiben erhalten und zählen ggf. gegen das Kochlimit. Wenn passende Rezepte fehlen, bleiben Felder frei; beim Neuwürfeln können nicht geschützte unpassende Rezepte entfernt werden.
6. Im Mahlzeiteneditor kann auch nur eine einzelne Zelle mit der zuletzt gewählten Rezept-Auswahl der aktuellen Sitzung gewürfelt werden. Vorschläge prüfen und gegebenenfalls manuell ändern.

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

## 14. Ernährungsorientierung – freiwillig, pro Person

**Zahnrad → Einstellungen → Personen & Planung → Ernährungsorientierung.**

- Selbst gewählten bzw. individuell empfohlenen Tagesrichtwert und optionalen Spielraum eintragen. Es gibt keine eingebauten Ernährungsvorgaben. Wie alle Haushaltsdaten sind die Profile lokal gespeichert und für Benutzer mit Zugriff auf das gemeinsame Panel sichtbar.
- **Übersicht anzeigen** blendet unter dem Wochenplan und in der Tagesansicht die geplanten Werte ein. **Makronährstoffe anzeigen** ergänzt Protein, Kohlenhydrate, Fett und Ballaststoffe (g).
- **Beim Würfeln berücksichtigen** schaltet eine begrenzte, symmetrische Gewichtung ein. Die Anzeige allein verändert den Algorithmus nicht. Der Richtwert ist keine Obergrenze; es werden keine Mahlzeiten oder Portionen zur Kalorienreduktion gestrichen.
- Je Rezept kcal und Nährwerte immer für **eine Rezeptportion** erfassen (auch per JSON: `calories`, `details.protein`, `details.carbs`, `details.fat`, `details.fiber`). Fehlende Angaben leer lassen. Keine automatisch geschätzten Nährwerte.
- Für jede mitessende Person wird eine Rezeptportion gezählt, auch wenn sie unterwegs ist. Wenn die Gesamtportionen manuell von der Personenanzahl abweichen und die Verteilung unklar ist, bleiben diese Werte unbekannt. Platzhalter und leere Zellen zählen nicht als null kcal. Die Tagesnotiz ist Vorbereitung und kein Verzehr.
- Bekannte Teilsummen werden ausdrücklich als teilweise markiert; die Wochensumme ist nur der geplante, bekannte Bedarf. Sie enthält nicht automatisch andere Getränke, Snacks oder außer Haus gegessene, nicht verknüpfte Mahlzeiten.

![Ernährungsprofile in der grafischen Einrichtung – fiktive Daten](preview/einstellungen.png)

![Geplante Nährwerte unter dem Wochenplan – fiktive Daten](preview/ernaehrung.png)

## 15. So entscheidet der Würfelalgorithmus

![Würfeldialog mit Planungsprofilen und optionalen Regeln](preview/wuerfeln.png)

| Stufe | Entscheidung |
| --- | --- |
| 1. Schutz | Fixierte, benannte oder zusammengesetzte Mahlzeiten, Ereignisse, verknüpfte Reste, Kochmengen und Vorratsreservierungen bleiben bestehen. Wiederholungen können vorher angewendet werden. |
| 2. Bedarf | Essens-Teilnahme ist getrennt von Anwesenheit. Mitnehmen kann pro Person automatisch oder je Zelle abweichend eingestellt werden. |
| 2a. Rezept-Auswahl | Optional nur Rezepte mit mindestens einer persönlichen Bewertung (1–5 Sterne). Auch automatisch genutzte Reste und Chargen werden gefiltert. Bestehende geschützte Einträge, bewusst angewendete Wiederholungen und explizit verknüpfte Beilagen bleiben möglich. |
| 3. Kochslot | Maximal eine neue aktive Koch-Hauptmahlzeit pro Tag. Bevorzugt viele Anwesende, bei Gleichstand abends. Keine neu zu kochende Mahlzeit, wenn ein mitessender Teilnehmer unterwegs ist. |
| 4. Geeignete Typen | Frühstücksregel, schnelle/To-go-Gerichte, Saison, Archivierung und Vorbereitungsrezepte werden berücksichtigt. Bei Abwesenheit ist für neue Snacks/To-go nur der passende Typ zugelassen. |
| 5. Vorbereitet | Optional vorhandene freie Chargen bzw. geeignete Reste aus früheren Mahlzeiten; optional zusätzliche Portionen für den Folgetag. Bestandsgerichte sind bereits vorbereitet und müssen nicht erneut saisonal produziert werden. |
| 6. Wiederholung | Bei Hauptgerichten möglichst ungenutzte/nicht kürzlich geplante Rezepte. Bei kleinem Bestand wird nur der Wiederholungsabstand gelockert, nicht der Favoritenfilter. Alltagsfrühstück darf wiederkehren. |
| 7. Gewichtung | Favoriten, Bewertungen mitessender Personen, Saisonpräferenz, Planungsprofil, gemessene Vorräte, aktive Arbeitszeit und optional frische Zutaten sowie Ernährungsorientierung. |
| 8. Auswahl | Gewichteter Zufall statt starrer Optimierung. Kein passendes Rezept? Die Mahlzeit bleibt offen. Bei bewusstem Neuwürfeln können unpassende ungeschützte Rezepte geleert werden. |

**Zeitbudget:** Zahnrad → Planungsregeln → aktive Arbeitszeit pro Wochentag. Bekannte Zeiten bis zur bevorzugten Tagesarbeitszeit bekommen mehr Gewicht, längere weiterhin eine Chance. Reine Ruhezeit zählt nicht zum aktiven Budget. Die Profile Schnelle Küche/Arbeitswoche/Urlaub berücksichtigen zudem die bekannten Gesamtzeiten. Es handelt sich nicht um ein garantiertes Zeitlimit.

![Planungsregeln und Tages-Zeitbudgets](preview/planungsregeln.png)

**Ernährungsorientierung:** Wenn ein Tageswert für alle anderen vorgesehenen Mahlzeiten bekannt ist, wird die Tagesprojektion verwendet. Sonst dient eine gleichmäßig auf die vorgesehenen Mahlzeiten verteilte Orientierung als grobe Gewichtung. Der Einfluss ist begrenzt, fehlende Kandidaten-Nährwerte bleiben neutral. Kein Ausgleich über mehrere Tage, keine Portionsänderung und keine Optimierung auf möglichst wenige kcal.

**Frische Zutaten:** Überschneidungen innerhalb von drei Tagen erhalten optional ein Zusatzgewicht. Keine automatische Schätzung von Packungsgrößen oder Lagerfähigkeit. Bereits geplante und während des Laufs ausgewählte Mahlzeiten werden berücksichtigt.

**Persönliche Bewertungen:** Rezept öffnen → Bewerten → Person und 1–5 Sterne wählen. Bewertungsgewicht wird aus den mitessenden aktiven Personen gebildet. Jede Bewertung erzeugt den gemeinsamen Favoritenstatus, unabhängig von der Anzahl mitessender Personen. Im Modus Alle Rezepte erhalten bewertete oder manuell bevorzugte Rezepte zusätzliches Gewicht; im Favoritenmodus werden unbewertete Rezepte ausgeschlossen. Die Rezeptstatistik zählt vergangene und anstehende **Planungseinträge**, nicht gegessene Mahlzeiten. Im Rezeptbuch nach selten/nie, zuletzt oder häufig geplant sortieren.

![Rezepteditor – Nährwerte, Mahlzeitenart und vorbereitete Beilage](preview/rezept-einstellungen.png)

## 16. Meal-Prep: einmal kochen, mehrfach nutzen

1. Im Mahlzeiteneditor **Kochmenge insgesamt** setzen, z. B. vier Portionen statt zwei.
2. Am nächsten Tag die Mahlzeit öffnen, unter **Reste aus einer früheren Mahlzeit** die Quelle auswählen. Die verknüpfte Mahlzeit übernimmt die Rezepte, die Einkaufsliste zählt nur die Kochquelle.
3. Im Würfeldialog **Geplante freie Reste vom Vortag verwenden** ankreuzen, um vorhandene freie Portionen vorzuziehen.
4. **Beim neuen Kochen gleich Portionen für den Folgetag einplanen** kann für eine neu gewürfelte Kochmahlzeit eine Restemahlzeit am Folgetag verknüpfen; die Quellkochmenge erhöht sich entsprechend. Es werden nur passende freie Felder verwendet; manuelle geschützte Mahlzeiten bleiben unverändert.
5. Mitnehmbar sind To-go-Gerichte bzw. Rezepte, in denen ausdrücklich **Vorbereitete Portionen / Reste mitnehmbar** gesetzt ist. Bitte Lagerfähigkeit, sichere Aufbewahrung und Transport selbst prüfen.

![Mahlzeiteneditor – Kochmenge, Reste und Vorratsreservierung](preview/mealprep.png)

## 17. Gefrierschrank und verknüpfte Vorbereitungen

**Vorräte → Vorbereitete Portionen → Charge hinzufügen.**

- Rezept, Portionenbestand, Lagerort und Bereit-ab-Datum erfassen; optional ein selbst festgelegtes Lagerdatum. Es existiert keine automatisch berechnete Haltbarkeit.
- Im Mahlzeiteneditor eine vorbereitete Charge wählen. Das zugehörige Rezept wird ergänzt. Wenn beispielsweise zwei Portionen reserviert werden, sinkt der freie Bestand um zwei; erfasste Menge und Lagerort ändern sich erst nach bestätigter Entnahme. Reservierungen gelten über Wochen hinweg.
- Nur reservierte Portionen dieses Rezepts werden aus dem Einkaufsbedarf herausgenommen. Alle weiteren Rezepte derselben Mahlzeit bleiben im Einkauf. Ein geänderter Bedarf wird als Hinweis sichtbar; fehlende Portionen verbleiben auf der Einkaufsliste.
- **Entnahme bestätigen** ist eine ausdrückliche Buchung in der Mahlzeit nach tatsächlicher Entnahme. Sie kann rückgängig gemacht werden. Keine automatische Abbuchung beim Würfeln, Öffnen der Woche oder Ablauf eines Datums.
- Chargen mit belegten oder gebuchten Mahlzeiten bleiben referenziert. Beim Löschen zuerst Verknüpfungen lösen (gebuchte Entnahmen bewusst rückbuchen, wenn sie fehlerhaft waren); ansonsten stehen sie als Historie zur Verfügung.
- Wenn im Würfeldialog Vorratsnutzung aktiv ist, können passende, verfügbare vorbereitete Gerichte und verknüpfte Beilagen automatisch in freien Mahlzeiten reserviert werden. Backwaren allein sind weiterhin keine automatisch gewürfelte Mahlzeit.

### Beispiel: Mittwoch Brot backen, Donnerstag Brotzeit

1. Unter **Tagesnotiz** am Mittwoch das Brotrezept verknüpfen, z. B. vier Rezeptportionen und „Auf Einkaufsliste“.
2. Die Tagesnotiz speichern, dort das verknüpfte Brotrezept öffnen, **Als Charge vorbereiten** wählen. Datum und Portionen bestätigen; „Noch nicht zubereitet“ gesetzt lassen.
3. Brotzeit-Rezept (Aufstrich, Käse oder Belag) ohne das Brot selbst erfassen. Unter **Vorbereitete Beilage** das Brotrezept wählen. Bei Bedarf das Brotrezept als mitnehmbaren vorbereiteten Rest markieren.
4. Im Wochenplan Würfeln mit vorbereiteten Portionen aktivieren. Wenn das Brotzeit-Rezept gewählt wird und die Charge genug freie Portionen hat, wird die Beilage hinzugefügt und reserviert. Alternativ im Mahlzeiteneditor manuell auswählen.
5. Nach dem Backen unter Vorräte die Charge öffnen und „Noch nicht zubereitet“ abwählen. Nach Entnahme im Mahlzeiteneditor buchen. Die ursprüngliche Einkaufsmenge aus der Tagesnotiz wird nicht doppelt gezählt.

**Wichtig:** Das Hauptrezept soll die separate Beilage nicht bereits in Zutaten und Nährwerten enthalten. Andernfalls würden beide gezählt. Ist keine Charge vorhanden, bleibt das Hauptrezept allein planbar; geplante Beilagen ggf. manuell ergänzen.

![Vorbereitete Portionen, Gefrierschrank und Rohvorräte](preview/vorraete.png)

![Charge mit geplanter Vorbereitung und Lagerort](preview/charge.png)

## 18. Einkaufsoptimierung und Vorratsbuchung

- Im Zahnrad **Überschneidende frische Zutaten bevorzugen** aktivieren. Im Würfeldialog pro Lauf an-/abwählen.
- Die Einkaufsliste hat weiterhin Produktgruppen, Einkaufsorte, Grundvorrat, Synonyme, Gesamtbedarf, konkrete Einkaufsmenge und Einzelquellen. Die Quellen machen nachvollziehbar, für welche Mahlzeiten das Produkt eingeplant wurde.
- Gemessene Vorräte mit Mindestreserve und passender Einheit werden abgezogen. Liegt ein eingetragenes Lagerdatum vor der letzten geplanten Verwendung, wird der Bestand zur Prüfung markiert und konservativ in der Einkaufsliste berücksichtigt. Das Datum bewertet nicht die tatsächliche Lebensmittelsicherheit.
- Im Vorräte-Tab **Verbrauch buchen** für mengenmäßig erfasste Produkte verwenden. Der gebuchte Verbrauch wird von der Menge abgezogen, nicht aus früheren Planungen entfernt. Einkauf und Rezepte führen nicht automatisch zu einer Mengenbuchung.
- Für vorbereitete Portionen erfolgt die separate Entnahmebuchung in der Mahlzeit, nicht zusätzlich als Rohstoffverbrauch.

![Wochenplan auf dem Smartphone (fiktive Daten)](preview/mobil.png)

## 19. Update von 1.1.1

1. Backup erstellen (inkl. `essensplanung.sqlite3`).
2. Version 1.2.4 über HACS herunterladen und HA neu starten. Bei einem Upgrade von älteren Versionen wird SQLite additiv auf Schema 8 migriert; ab 1.2.2 bleibt das Schema unverändert. Neu hinzugefügte Rezepte erhalten ein Datum; für Altbestand fehlt es weiterhin. Rezepte, Fotos, Personen, Pläne, Bewertungen, Einkaufsstatus und Vorräte bleiben erhalten.
3. Dashboard neu laden. Neue Ernährungsprofile, Zeitbudgets, Vorratsnutzung und automatische Mehrportionen sind optional; es werden keine bestehenden Pläne automatisch neu gewürfelt.
4. Einstellungen und Rezepte bei Bedarf pflegen. Die JSON-Importstruktur bleibt kompatibel, einschließlich großer Sammlungen mit Bildern aus 1.1.1.

## Importvorlagen

- [Rezeptimport-Startanweisung](../Rezeptimport-Startanweisung.md)
- [Einzelrezept-JSON](../rezept-import-vorlage.json)
- [Rezeptsammlung-JSON](../rezept-import-sammlung-vorlage.json)

[Zurück zur README](../README.md)


## 20. Tatsächliche Reste einfach weiterverwenden

Dieser Ablauf ist für Reste nach dem Kochen gedacht. Er unterscheidet sich vom geplanten Vorkochen in Abschnitt 16.

### Beispiel A: 250 g gekochter Reis, morgen braucht das Rezept 400 g

1. Im Wochenplan an der heutigen Mahlzeit **Reste übrig** öffnen. Alternativ in der Tagesansicht oder unter Vorräte → Zutatenreste.
2. **Einzelne Zutat** wählen, „Reis“, Menge **250**, Einheit **g**, Zustand **Gekocht / zubereitet** erfassen. Lagerort, gegebenenfalls eigenes geprüftes Lagerdatum und Notiz (z. B. „mit etwas Soße“) ergänzen. Speichern & einplanen.

![Reste erfassen – fiktive Beispieldaten](preview/reste-erfassen.png)

3. Zieltag wählen (Folgetag ist vorgeschlagen), zum Beispiel Montagabend – auch wenn die Ursprungsmahlzeit am Sonntag lag. Wähle **Nur Favoriten** oder **Alle planbaren Rezepte** und klicke **Passende Rezepte suchen**.
4. Ein Rezept auswählen, das Reis als Zutat enthält. Der bisherige Eintrag wird bevorzugt angezeigt, wenn er passt. Bei ausdrücklich gleicher Zubereitungsform und kompatiblen Einheiten wird die Teilmenge vorgeschlagen.

| Menge | Beispiel |
|---|---:|
| Bedarf des Zielrezepts für die geplanten Personen | 400 g gekochter Reis |
| Aus dem tatsächlichen Rest | 250 g |
| Zusätzlich zuzubereiten | 150 g |

Wenn ein Rezept lediglich „Reis“ oder „Trockenreis“ nennt, ist keine automatische Umrechnung zuverlässig. In diesem Fall ist die Anrechnung zunächst 0: Wenn du die passende Menge in der Rezept-Einheit selbst geprüft hast, diese eintragen und bestätigen. Bei fehlender Mengenangabe bleibt der Einkaufsbedarf unverändert. Die App rechnet keine Gar- oder Ausbeuteverluste um.

![Vorschläge und Anrechnung einer Teilmenge](preview/reste-teilmenge.png)

5. Bestehende einfache Mahlzeit bewusst anpassen/ersetzen und Eignung, Transport und Lagerfähigkeit für den Zieltag selbst prüfen und bestätigen. **Rest & Mahlzeit einplanen**. Die ursprüngliche Mahlzeit bleibt unverändert. Fixierte, zusammengesetzte, benannte und schon verknüpfte Mahlzeiten werden nicht überschrieben; andere Anwesende und das Kochlimit werden berücksichtigt.

![Reservierter Zutatenrest im Ziel-Wochenplan](preview/reste-wochenplan.png)

6. Die verknüpfte Mahlzeit zeigt den Rest und die noch benötigte Menge. Die Einkaufsliste zieht nur die bestätigte Menge dieser einen Rezeptzutat ab; andere Zutaten bleiben unverändert. Bei geänderten Rezeptdaten oder Portionsbedarf wird eine Prüfung angezeigt. Am Zieltag über Tagesansicht oder Mahlzeit bearbeiten **Verbrauch bestätigen**; Rückbuchung und Reservierung lösen sind möglich.

![Zutatenreste mit freiem und reserviertem Bestand](preview/reste-vorrat.png)

### Beispiel B: Ein fertiges Gericht ist teilweise übrig

1. An der Ursprungsmahlzeit **Reste übrig → Fertiges Gericht** wählen.
2. Das Rezept und die tatsächlichen vollständigen Restportionen eingeben (z. B. eine von zwei für morgen benötigten Portionen). Tatsächliche Restportionen werden als vorbereitete Charge gespeichert, ohne die ursprüngliche Kochmenge zu erhöhen.
3. Zieltag/-mahlzeit wählen, **Zielmahlzeit prüfen** und bestätigen. Eine vorbereitete Portion deckt eine Portion des Zielbedarfs; im Beispiel wird eine zusätzliche Portion frisch zubereitet und deren Zutaten werden eingekauft. Bei ausreichend Resten entsteht für das Rezept kein neuer Zutatenbedarf.
4. Unter Vorräte → Vorbereitete Portionen stehen freie und reservierte Portionen. Am Zieltag die Entnahme im Mahlzeiteneditor bestätigen. Schon über Meal-Prep verknüpfte Restportionen nicht nochmals als tatsächlichen Restbestand erfassen.

### Wann wird was berücksichtigt?

- Zutatenreste werden über Produktnamen (einschließlich vorhandener Produktaliasse) gefunden, keine automatische Rezept- oder Zustandskonvertierung. Es gibt keine Rückkehr zu unbewerteten Rezepten im Modus Nur Favoriten.
- Eine Restreservierung ist wochenübergreifend und schützt den Ziel-Eintrag beim Würfeln. Die Mengen werden beim tatsächlichen Verbrauch aus dem Bestand gebucht, nicht beim Planen. Jede Zielmahlzeit kann gegenwärtig einen Zutatenrest verwerten.
- Manuell festgelegte Lagerdaten begrenzen die Vorschläge; fehlende Daten bedeuten nicht unbegrenzte Haltbarkeit. Die App prüft keine tatsächliche Lagerfähigkeit, Qualität oder Garzustände.
- Ist noch keine passende Mahlzeit gewählt, steht **Später einplanen** zur Verfügung. Die Reste bleiben im Vorräte-Tab, bis du sie einplanst, eine freie Menge entfernst oder den Verbrauch buchst.

## 21. Favoriten und Vorräte direkt im Wochenplan

### Rezeptbestand filtern

Unterhalb des Wochenplans im Abschnitt **Aus dem Rezeptbestand planen** neben dem Rezeptbuch-Link wählen:

- **Alle Rezepte:** alle nicht archivierten Rezepte gemäß den bestehenden Kategorien.
- **Favoriten:** mindestens eine persönliche Bewertung mit 1–5 Sternen; eine einzelne bewertende Person genügt.
- **Ohne Bewertung:** nur Rezepte ohne persönliche Bewertung.

Alle Kategorien werden gemeinsam gefiltert, inklusive Vorbereitung/Backen. Das Rezeptbuch sowie der Favoritenmodus beim Würfeln bleiben unabhängig davon. Die Filterauswahl wird im jeweiligen Browser gespeichert; bei gesperrtem Browserspeicher gilt sie während der aktuellen Sitzung. Rezepte wie bisher ziehen bzw. antippen, Vorbereitungsrezepte über Tagesnotizen planen.

![Favoritenfilter im Wochenplan](preview/wochenplan-rezeptfilter.png)

### Fertige Pizza oder Zutaten aus dem Vorrat einplanen

1. Sonntag nach dem Essen **Reste übrig → Fertiges Gericht** wählen, z. B. zwei Pizzaportionen erfassen und **Später einplanen**. Das Lagerdatum nach eigener Prüfung eintragen.
2. Zur nächsten Woche wechseln. **Aus dem Vorrat planen** zeigt die freien tatsächlichen Restportionen und Zutatenreste, deren eingetragene Daten in die gewählte Woche passen.
3. Die Pizza auf die gewünschte Mahlzeit ziehen (Zieltag und Mahlzeit werden vorausgewählt) oder auf dem Handy antippen und im Dialog den Termin wählen.
4. **Zielmahlzeit prüfen** und nach Kontrolle **Rest & Mahlzeit einplanen**. Bei Zutaten zunächst **Passende Rezepte suchen** und die Mengen prüfen. Fixierte oder bereits verknüpfte Einträge bleiben geschützt.
5. Sind beide benötigten Portionen aus dem Vorrat gedeckt, entstehen für diese Pizza keine neuen Einkaufszutaten. Für teilweise gedeckten Bedarf bleiben die fehlenden Mengen auf der Einkaufsliste. Erst bei tatsächlicher Verwendung **Entnahme bestätigen** bzw. **Verbrauch bestätigen**.

![Freie tatsächliche Vorräte im Wochenplan](preview/wochenplan-vorrat.png)

![Ziel nach Drag-and-drop vorausgewählt und geprüft](preview/wochenplan-vorrat-dialog.png)

Nur freie, bereits vorhandene Restbestände werden angeboten; geplante Chargen, vollständig reservierte Mengen und Bestände außerhalb des gewählten Zeitraums bleiben in **Vorräte** verwaltbar. Vorbereitungsrezepte wie Brot bleiben über den Mahlzeiteneditor verknüpfbar. Das Dashboard bestimmt keine tatsächliche Haltbarkeit; das eingetragene Lagerdatum ist nur eine Planungshilfe.

## 22. Woche leeren und neu planen

1. Im Wochenplan die gewünschte Kalenderwoche auswählen. Neben **Woche würfeln** auf **Woche leeren** klicken.
2. Falls gewünscht, auch fixierte Mahlzeiten bzw. Ereignisse/Platzhalter zum Löschen markieren. Ohne Haken bleiben sie erhalten.
3. **Vorschau prüfen** zeigt die Anzahl sowie die zu löschenden und geschützten Einträge. Prüfe Kalenderwoche und Umfang.
4. Löschung ausdrücklich bestätigen und **Woche jetzt leeren**. Danach neu würfeln oder manuell planen.

![Woche leeren mit Vorschau und geschützten Einträgen](preview/woche-leeren.png)

Rezepte, Bewertungen, Anwesenheit, manuell gesetzte Essens-Teilnahme, Tagesnotizen einschließlich verknüpfter Rezepte und Erinnerungen, Vorratsmengen und manuelle Einkaufsposten bleiben erhalten. Der Rezeptbedarf auf der Einkaufsliste wird aus der neuen Planung berechnet. Nicht gebuchte Reservierungen gelöschter Mahlzeiten werden freigegeben. Bereits gebuchter Verbrauch und Mahlzeiten, von denen weiterhin eine Resteverknüpfung abhängt, bleiben geschützt und werden in der Vorschau genannt. Andere Wochen bleiben unverändert.

Automatische Wiederholungen werden nicht sofort wieder eingetragen; über **Vorlagen & Wiederholungen** können sie bewusst neu angewendet werden. Vor dem Löschen prüft die Integration nochmals den aktuellen Stand. Wurde der Plan inzwischen auf einem anderen Gerät verändert, muss die Vorschau erneut geprüft werden. Die Löschung ist nicht rückgängig zu machen; bei Bedarf vorher eine Wochenvorlage speichern.
