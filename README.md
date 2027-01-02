# Essensplanung für Home Assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lukastripp/essensplanung/main/custom_components/essensplanung/brand/dark_logo.png">
  <img alt="Essensplanung" src="https://raw.githubusercontent.com/lukastripp/essensplanung/main/custom_components/essensplanung/brand/logo.png" width="420">
</picture>

[![Release](https://img.shields.io/github/v/release/lukastripp/essensplanung)](https://github.com/lukastripp/essensplanung/releases)
[![MIT](https://img.shields.io/github/license/lukastripp/essensplanung)](LICENSE)

Lokale Wochenplanung, Rezeptbuch und Einkaufsliste mit SQLite, direkt in der
Home-Assistant-Seitenleiste. Die gesamte Einrichtung erfolgt grafisch; keine
Lovelace-Konfiguration und keine zusätzliche Cloud erforderlich.

**Version 1.2.4 – Woche leeren & Stabilität:** Gesamten ausgewählten Wochenplan nach Vorschau und Bestätigung zurücksetzen, optional inklusive fixierter Mahlzeiten und Platzhalter. Freie Restreservierungen werden gelöst, gebuchte Entnahmen und abhängige Quellen bleiben geschützt. Verbesserte Prüfung gegen gleichzeitige Änderungen und weniger wiederholte SQLite-Abfragen, keine Bilddaten bei der Restesuche. Keine Datenbankmigration.

**Version 1.2.3 – Direkt im Wochenplan:** Rezeptbestand nach allen, bewerteten Favoriten oder unbewerteten Rezepten filtern. Freie fertige Gerichte und Zutatenreste aus dem Vorrat direkt in Mahlzeiten ziehen oder antippen, sicher prüfen und reservieren. Keine neue Datenbankmigration.

**Version 1.2.2 – Resteverwertung:** Direkt an der Mahlzeit tatsächliche Restportionen oder Zutatenmengen erfassen, passende Rezepte für einen Folgetag aus Favoriten oder allen Rezepten suchen und den Wochenplan nach Bestätigung umplanen. Vergleichbare Mengen werden anteilig verrechnet; keine automatische Umrechnung zwischen rohen und gegarten Mengen. SQLite-Schema 8.

**Version 1.2.1 – Favoriten & Rezeptliste:** Jede vorhandene persönliche Bewertung (1–5 Sterne) macht ein Rezept zum gemeinsamen Favoriten. Beim Würfeln kann ausschließlich dieser Bestand gewählt werden. Kachel-/Listenansicht, kombinierbare Filter und Sortierung nach Bewertung bzw. Hinzufügedatum. Neue Rezepte erhalten einen lokalen Erstellungszeitstempel; alte ohne Datum bleiben als unbekannt gekennzeichnet. Automatisches Upgrade auf SQLite-Schema 7.

**Version 1.2.0 – großes Stable-Update:** freiwillige individuelle Ernährungsprofile mit geplanter Tages-/Wochenübersicht, Meal-Prep und vorbereitete Portionen im Gefrierschrank/Kühlschrank, persönliche Bewertungsgewichtung, Rezeptstatistiken, Zeitbudgets, verknüpfte Vorbereitungsrezepte und intelligente Einkaufsoptimierung. Alle neuen Funktionen sind grafisch bedienbar; die vorhandene SQLite-Datenbank wird automatisch auf Schema 6 erweitert.

**Version 1.1.1** korrigiert den Sammelimport großer JSON-Dateien mit Bildern: Ab 2 MiB wird die Sammlung in kleinen WebSocket-Paketen übertragen und erst nach vollständiger Übertragung gemeinsam gespeichert.

**Version 1.1.0** plant maximal eine aufwendige Kochmahlzeit pro Tag, berücksichtigt To-go-Mahlzeiten bei Abwesenheit und unterscheidet Alltags- und Wochenendfrühstück. Back- und Vorbereitungsrezepte werden separat geplant. Bestehende Daten und alle bisherigen Funktionen bleiben erhalten.

📖 **[Vollständige Schritt-für-Schritt-Anleitung](docs/HOWTO.md)** – auch direkt im Dashboard verfügbar.

![Wochenplan – fiktive Beispieldaten](https://raw.githubusercontent.com/lukastripp/essensplanung/main/docs/preview/wochenplan.png)

*Original-Frontend mit neutraler Demo-Datenbank gerendert, keine persönlichen Planungsdaten.*

### Dashboard kennenlernen

| Ansicht | Was sie zeigt |
| --- | --- |
| [Ernährungsübersicht](docs/preview/ernaehrung.png) | Geplante Werte pro Person und Tag; unbekannte Werte ausdrücklich markiert. |
| [Personen & Einstellungen](docs/preview/einstellungen.png) · [Zeitbudgets](docs/preview/planungsregeln.png) | Freiwillige Richtwerte, Mitnehmen, Zeitbudgets und Planungseinstellungen. |
| [Woche leeren](docs/preview/woche-leeren.png) | Vorschau, geschützte Einträge und bewusste Bestätigung der Löschung. |
| [Woche würfeln](docs/preview/wuerfeln.png) | Planungsprofile, Wiederholungsabstand, Vorkochen, Vorratsnutzung und frische Zutaten. |
| [Rezeptbuch](docs/preview/rezepte.png) · [Liste](docs/preview/rezepte-liste.png) · [Favoriten](docs/preview/rezepte-favoriten.png) · [Editor](docs/preview/rezept-einstellungen.png) | Suche, kombinierte Filter, Bewertung, Hinzufügedatum, Statistik und Rezeptdetails. |
| [Rezeptfilter im Wochenplan](docs/preview/wochenplan-rezeptfilter.png) · [Vorrat direkt planen](docs/preview/wochenplan-vorrat.png) · [Zielprüfung](docs/preview/wochenplan-vorrat-dialog.png) | Favoriten filtern, verfügbare Reste sehen und mit Drag-and-drop reservieren. |
| [Meal-Prep](docs/preview/mealprep.png) | Kochmengen, Reste und Reservierung vorbereiteter Portionen. |
| [Reste erfassen](docs/preview/reste-erfassen.png) · [Teilmengen](docs/preview/reste-teilmenge.png) · [Wochenplan](docs/preview/reste-wochenplan.png) · [Restbestand](docs/preview/reste-vorrat.png) | Tatsächliche Zutatenreste erfassen, Vorschläge wählen und die Restmenge für den Folgetag reservieren. |
| [Vorräte](docs/preview/vorraete.png) · [Charge](docs/preview/charge.png) | Grundvorräte/Mengen und vorbereitete Portionen mit Lagerort und Reservierungen. |
| [Einkaufsliste](docs/preview/einkaufsliste.png) | Kategorien, Wochenbedarf und Herkunft pro Zutat. |
| [Integrierte Anleitung](docs/preview/anleitung.png) · [Mobil](docs/preview/mobil.png) | Schritt-für-Schritt-Hilfe im Dashboard. |

**[Algorithmus im Detail](docs/HOWTO.md#15-so-entscheidet-der-würfelalgorithmus)** · [Meal-Prep & Gefrierschrank](docs/HOWTO.md#16-meal-prep-einmal-kochen-mehrfach-nutzen) · [Ernährungsorientierung](docs/HOWTO.md#14-ernährungsorientierung--freiwillig-pro-person)

- Wochenplan für 1–20 Personen, Anwesenheit, Mitnehmen, Reste und Vorbereitung.
- Rezeptbuch mit JSON-/URL-Import, Fotos, Saisonregeln, Mahlzeitenarten und Kochmodus.
- Zusammengefasste Einkaufsliste, Vorräte, Einkaufsorte und manuelle Produkte.
- Handy-Erinnerungen, Küchentimer, Wochenvorlagen, Wiederholungen und SQLite-Diagnose.
- Native Home-Assistant-Sensoren, Kalender und To-do-Liste.

## 1. Installation

### Über HACS (empfohlen)

1. Vor dem Update ein Home-Assistant-Backup erstellen.
2. HACS öffnen → Menü (⋮) → **Benutzerdefinierte Repositories**.
3. Repository `https://github.com/lukastripp/essensplanung` hinzufügen; Kategorie **Integration**.
4. Essensplanung auswählen und herunterladen. Home Assistant vollständig neu starten.
5. Für einen neuen Haushalt: **Einstellungen → Geräte & Dienste → Integration hinzufügen**,
   nach **Essensplanung** suchen und den Einrichtungsdialog durchlaufen.
   Dort 1–20 Namen (durch Kommas getrennt) eingeben und optional neutrale Beispieldaten wählen.
6. In der Seitenleiste **Essensplanung** öffnen. Das Zahnrad erlaubt weitere
   Personen, aktive Personen, Mitnehmen-Vorgaben und die Zuordnung der
   bereits in Home Assistant verfügbaren Companion-App-Benachrichtigungsdienste.

[HACS-Repository hinzufügen](https://my.home-assistant.io/redirect/hacs_repository/?owner=lukastripp&repository=essensplanung&category=integration)

Die Integration ist als benutzerdefiniertes HACS-Repository vorbereitet; sie
ist nicht automatisch Teil des offiziellen HACS-Standardkatalogs.

### Manuell (ohne HACS)

Aktuelle Home-Assistant-Version verwenden (empfohlen mindestens 2026.1).
Den vollständigen Ordner `custom_components/essensplanung/` aus diesem
Repository oder dem Release in das entsprechende Home-Assistant-
Konfigurationsverzeichnis kopieren, z. B. `/config/custom_components/essensplanung/`.
Home Assistant vollständig neu starten und danach die grafische Einrichtung
wie oben ab Schritt 5 durchführen. Das Frontend ist bereits enthalten;
**keine separate Datei unter www, kein YAML-Eintrag, keine Lovelace-Ressource.**

### Automatisches Upgrade einer bisher per YAML eingerichteten Installation

1. Vollständiges Home-Assistant-Backup einschließlich
   `/config/essensplanung.sqlite3` erstellen. Bei separater Dateikopie HA stoppen
   oder ein konsistentes SQLite-Backup verwenden.
2. Integration per HACS installieren bzw. ihren vollständigen Ordner ersetzen.
   Die vorhandene SQLite-Datei nicht ersetzen und nicht löschen.
3. Home Assistant neu starten. Der bisherige Eintrag `essensplanung:` wird
   einmalig automatisch als Home-Assistant-Konfigurationseintrag übernommen.
   Die bestehende Datenbank wird weiterverwendet; ältere Schemas 1–4 werden
   transaktional auf Schema 8 erweitert.
4. Einstellungen → Geräte & Dienste: **Essensplanung** prüfen. Das Panel lädt
   seine gebündelte JavaScript-Datei automatisch; Browser/App ggf. neu laden.

Die bestehende YAML-Zeile darf unverändert stehen bleiben. Sie wird nach
erfolgreicher Migration nicht erneut ausgewertet. Sie wird bewusst nicht
automatisch aus der Konfigurationsdatei entfernt (Kommentare, Includes und
andere Einstellungen bleiben unberührt). Eine spätere Entfernung der Zeile
ist optional. Wird die Integration bewusst über die grafische Oberfläche
entfernt, bleibt die Datenbank inklusive Migrationsmarkierung erhalten.
Dies verhindert, dass die alte YAML-Zeile sie ungefragt neu anlegt.

Falls die YAML-Zeile schon fehlt, die Integration wie bei einer Neuinstallation
hinzufügen: Eine vorhandene SQLite-Datei wird erkannt und zur Übernahme angeboten.
Personen, Rezepte, Fotos, Pläne, Verknüpfungen, Erinnerungen, Vorräte und
Einkaufsstatus werden nicht neu angelegt. Eine nach erfolgreicher Einrichtung
fehlende Datenbank wird nicht stillschweigend neu erstellt.

Bei einem Update aus sehr alten Lovelace-Versionen kann ein früheres separates
Dashboard bestehen bleiben. Erst nach erfolgreichem Test alte reine
Essensplanungs-Ressourcen entfernen, sofern sie nicht anderweitig benötigt werden.

**Rollback:** Ein vorheriges vollständiges HA-Backup mitsamt SQLite-Datei und
bisherigen Integrationsdateien wiederherstellen. Keine migrierte DB mit einer
älteren Version öffnen. Änderungen nach dem Backup sind darin nicht enthalten.

## 2. Bedienung

### Wochenplan
- Über die Pfeile zwischen Kalenderwochen wechseln; **Heute** springt zur aktuellen Woche.
- Direkt oberhalb jedes Gerichtes stehen die aktiven Personen mit „da“ (grünes
  Haus-Symbol: zu Hause) oder „weg“ (rotes Symbol: unterwegs). Namen antippen,
  um nur diese Person bei dieser Mahlzeit umzustellen.
- Die drei Mahlzeiten Frühstück, Mittagessen und Abendessen lassen sich unabhängig
  planen. Beispiel Spätdienst: Frühstück „da“, Mittagessen „weg“, Abendessen „weg“. Die Essensportion fürs mitgenommene Mittagessen wird unabhängig davon geplant.
- Die Kopfzeile enthält die Schnellwahl für den ganzen Tag: 3/3 bedeutet alle drei
  Mahlzeiten zu Hause, 0/3 ganztags unterwegs. Antippen stellt eine Person für alle
  drei Mahlzeiten auf unterwegs; erneutes Antippen stellt alle auf zu Hause.
  Bei gemischter Anwesenheit (z. B. 2/3) setzt ein Klick alle drei auf unterwegs.
- Die Farbmarkierung einer Mahlzeit zeigt, wie viele Personen dabei sind (grün: alle,
  gelb: teilweise, rot: niemand). Die Statistik oben zählt jetzt Mahlzeiten statt ganzer Tage.
- Eine Mahlzeit bleibt eine einzige Kachel, mit optionaler eigener Bezeichnung
  (z. B. „DIY-Brötchen + Ei“), Notiz und bis zu 12 verknüpften Rezepten.
- Auf das Stiftsymbol oder ein leeres Feld tippen. Mehrere Rezepte im Mahlzeiteneditor
  anhaken; ein neues Rezept kann optional angelegt werden. Eine freie Bezeichnung
  ohne Rezept ist ebenfalls möglich. Die Rezeptkategorie bleibt im Rezeptbuch erhalten.
- Der Haken „Als Ereignis / Platzhalter (kein Rezept)“ ersetzt die Verknüpfungen
  durch eine frei beschriftete Kachel mit Ereigniskategorie (Unterwegs, Bei Freunden
  / Familie, Feier / Anlass, Feiertag, Sonstiges). Die verknüpften Rezepte bleiben
  im Rezeptbuch erhalten. Anwesenheit wird bewusst nicht automatisch umgeschaltet.
  Platzhalter bleiben auch bei 0 anwesenden Personen sichtbar, erzeugen keine Zutaten
  oder kcal und werden nie gewürfelt.
- Einfache Mahlzeit antippen: Rezeptdetails. Bei einer individuellen Bezeichnung
  oder mehreren Rezepten sind die einzelnen Rezepte darunter direkt anklickbar.
- Rezepte per Drag & Drop oder Antippen aus dem Bestand in die Mahlzeitenzeile
  übernehmen. Weitere Rezepte ergänzen die Kachel, statt bisherige zu ersetzen.
  Doppelte Rezepte werden nicht hinzugefügt. Platzhalter und fixierte Mahlzeiten
  sind gegen das Einfügen geschützt. Geplante Kacheln am Titel ziehen zum
  Verschieben/Tauschen der gesamten Mahlzeit inklusive aller Rezepte und Notiz.
- Fixieren schützt vor Würfeln und Verschieben. Platzhalter, Mahlzeiten mit eigener
  Bezeichnung sowie Mahlzeiten mit mehreren Rezepten sind auch ohne Schloss
  vor automatischem Würfeln geschützt.
- Eine Mahlzeit hat eine gemeinsame Portionszahl für ihre Rezepte; sonst gilt
  die Anzahl der Personen, die eine Portion benötigen (nicht nur Anwesenheit).
  Siehe Meal-Prep und Teilnahme unten. Die Farbmarkierung zeigt weiterhin Anwesenheit.
- **Tagesansicht** ist ein separater kompakter Tab für Smartphone/Küchentablet.
  Dort können Mahlzeiten, Notiz, Vorbereitungsrezepte, Mitnehm-Portionen und
  Resteverknüpfungen des ausgewählten Tages aufgerufen werden.

### Tatsächlich übrig geblieben? – Resteverwertung

- Im Wochenplan oder in der Tagesansicht an einer belegten Mahlzeit **Reste übrig** wählen.
- **Fertiges Gericht:** Rezept und tatsächliche übrige Anzahl ganzer Portionen speichern. Zieltag und Mahlzeit prüfen, bewusst übernehmen. Nur fehlende Portionen erzeugen neuen Zutatenbedarf; die ursprüngliche Einkaufsliste bleibt unverändert.
- **Einzelne Zutat:** z. B. 250 g Reis, gekocht/zubereitet, optional eigene Lagerdatumsangabe und Notiz. Zutatenreste sind getrennt von den normalen Rohwaren-Vorräten gespeichert.
- Folgetag / gewünschte Mahlzeit wählen, alle Rezepte oder nur Favoriten durchsuchen. Rezeptnamen und passende Zutaten werden mit gleichem oder ähnlichem Produktnamen gefunden; Vorschläge halten Saison, Teilnahme, Kochlimit und Sperren ein. Bestehende einfache Mahlzeiten werden erst nach ausdrücklicher Bestätigung ersetzt.
- Beispiel: Zielrezept braucht **400 g ausdrücklich gekochten Reis**, 250 g Rest werden eingesetzt, **150 g** bleiben zusätzlich zuzubereiten. Bei unklarer Form oder Trockenreis keine automatische Umrechnung. Manuell in der Rezept-Einheit anrechnen, sofern die Menge selbst geprüft ist; ohne bestätigte Anrechnung kein Abzug. Aktuell ein Zutatenrest je Zielmahlzeit.
- Rest bleibt über Wochen hinweg reserviert. Verbrauch am Zieltag bestätigen; nach Rückbuchung kann die Reservierung gelöst werden. Unter Vorräte → Zutatenreste bzw. Vorbereitete Portionen erneut einplanen. Eigenes Lagerdatum und Eignung prüfen; keine automatische Haltbarkeitsbestimmung.

[Ausführliche Anleitung mit Beispielen](docs/HOWTO.md#20-tatsächliche-reste-einfach-weiterverwenden)

### Essensbedarf, Meal-Prep und Reste
- **Anwesenheit und Essensbedarf sind getrennt.** Standard für bisherige Daten:
  zu Hause = benötigt eine Portion; unterwegs = keine Portion.
  Im Zahnrad unter jeder Person kann bei einzelnen Mahlzeiten „Auch unterwegs
  Portion einplanen“ gesetzt werden. Beispielsweise Mittagessen aktivieren,
  sofern sie bei Abwesenheit das geplante Mittagessen mitnimmt.
- In jeder Mahlzeit unter „Wer benötigt eine Portion?“ wahlweise automatisch,
  Portion einplanen oder keine Portion festlegen. Schalter „da“/„weg“ werden dadurch
  nicht verändert. Manuelle Portionszahl skaliert alle Rezepte; mindestens eine
  teilnehmende Person ist erforderlich, ansonsten nur explizite Kochmenge.
- **Meal-Prep:** In der Ursprungsmahlzeit „Kochmenge insgesamt“ eingeben (z. B. 4
  Portionen, obwohl nur 2 Personen essen). In der späteren Mahlzeit „Reste aus einer
  früheren Mahlzeit“ auswählen. Die Rezepte werden verknüpft, nicht noch einmal
  eingekauft. Ist die Summe der eingeplanten Portionen höher als die Kochmenge,
  wird der berechnete Gesamtbedarf an der ursprünglichen Mahlzeit automatisch erhöht.
- Reste dürfen technisch bis zu 7 Tage zurück verknüpft werden; das ist keine
  Aussage zur tatsächlichen Lagerfähigkeit. Diese selbst prüfen. Wochenübergreifende
  Reste werden in der Einkaufswoche der Ursprungsmahlzeit gerechnet. Reste sind
  eine Planung, kein bestätigter realer Bestand. Keine automatische Verbrauchsbuchung.
- Beim Verschieben oder Löschen von verknüpften Mahlzeiten/Rezepte zuerst die
  Resteverknüpfung in der Zielmahlzeit lösen („Frisch zubereiten“ oder leeren).
  Rubriken für Meal-Prep und Reste sind vor dem Würfeln geschützt.


### Personen und Handys
- Zahnrad → **Person hinzufügen**. Namen vergeben, aktivieren und speichern.
  Unterstützt werden 1 bis 20 aktive Personen. Die Wochenstatistik,
  Ganztagsschalter, Einzelanwesenheiten, Importauswahl und automatischen Portionen
  richten sich danach.
- Personen deaktivieren, statt ihre Daten zu löschen. Reaktivieren erhält ihre
  gespeicherten Anwesenheiten. Aktive Personen gelten über alle Kalenderwochen;
  noch nicht gespeicherte Anwesenheiten (auch bei neuen Personen) gelten als zu Hause.
  Bei alten Wochen werden dadurch die berechneten Portionszahlen möglicherweise
  anders dargestellt; manuelle Portionsüberschreibungen bleiben bestehen.
- Optional jeder Person einen vorhandenen Handy-Dienst (`notify.mobile_app_…`)
  zuordnen. In den Einstellungen stehen die von HA erkannten Dienste zur Auswahl.
  **Testnachricht senden** prüft gezielt den Dienst; anschließend speichern.
  Die Home-Assistant-Companion-App muss eingerichtet und Push erlaubt sein.

### Tagesnotizen und Vorbereitung
- Auf „Notiz“ in der Tageskopfzeile tippen, Text eingeben und ein oder mehrere
  bereits vorhandene Rezepte verknüpfen (z. B. „Brot backen“ und Roggenbrot).
- Die verknüpften Rezepte erscheinen im Tageskopf als eigene anklickbare Links.
  Dazu muss keine Frühstücks-, Mittags- oder Abendessenkachel belegt sein.
- Je verknüpftem Rezept kann „Auf Einkaufsliste“ an- oder abgewählt werden.
  Standard ist an. Ohne Portionsüberschreibung wird das gesamte Grundrezept
  eingekauft; die Menge ist unabhängig von der Mahlzeiten-Anwesenheit.
- Wenn ein Backrezept bereits als Mahlzeit vollständig eingekauft wird und die
  Notiz nur zur Vorbereitung dient, den Einkaufslisten-Haken der Notiz abwählen.
  Es erfolgt kein automatischer Abgleich zwischen Backmenge und Verbrauch.
- Die Planungshistorie des Rezepts kennzeichnet verknüpfte Tagesnotizen als
  „Vorbereitung“. Diese gelten nicht als Wiederholung für den Mahlzeiten-Würfelmodus.
- **Handy-Erinnerung:** In der Tagesnotiz den Haken setzen, einen oder mehrere
  Empfänger mit zugeordnetem Handy wählen und speichern. Standard: einen Tag vor
  dem Notizdatum, 18:00 Uhr (HA-Zeitzone); einstellbar 0–7 Tage vorher.
  Die Nachricht enthält Notizdatum, Notiztext und verknüpfte Rezeptnamen.
  Antippen öffnet die Essensplanung (je nach Companion-App-Plattform).
- Der HA-Server prüft fällige Erinnerungen einmal pro Minute; der Browser muss
  nicht offen sein. Nach einem Neustart werden fällige Erinnerungen bis zum Ende
  des Notiztages nachgeholt. Erfolgreich an HA übergebene Empfänger werden in
  SQLite gespeichert. Fehler werden im Abstand von mindestens 10 Minuten
  erneut versucht; keine Garantie für tatsächliche Push-Zustellung am Handy.
  Bereits abgelaufene Notiztage werden nicht nachträglich benachrichtigt.

### Anwesenheit
- Neuer eigenständiger Tab **Anwesenheit** zwischen Einkaufsliste und Diagnose.
- **Dienstplan importieren:** Screenshot/Fotos des Dienstplans in einem separaten
  Chat auswerten lassen. Mit `Anwesenheitsimport-Startanweisung.md` die passenden
  JSON-Daten erzeugen. Das Dashboard selbst führt kein OCR und keine automatische
  Interpretation von Dienstzeiten durch. Datei über „Anwesenheits-JSON öffnen“
  laden, alle Tage und die Person in der Vorschau prüfen und bestätigen.
- JSON-Format siehe `anwesenheits-import-vorlage.json`. Es unterstützt bis zu
  90 Tage, auch über mehrere Kalenderwochen hinweg. Person a/b entspricht den bisherigen Personen;
  bei weiteren Personen die passende Person in der Vorschau auswählen. Nicht angegebene Mahlzeiten bleiben unverändert.
  Doppelte Datumswerte und ungültige Einträge werden abgelehnt. Die Übernahme ist
  atomar; andere Personen, Notizen und Mahlzeiten ändern sich nicht.
- **Ganztägige Anwesenheit für einen Zeitraum:** Person auswählen, Von/Bis-Datum
  und „Zu Hause“ oder „Unterwegs“ setzen, Vorschau erstellen und bestätigen.
  Geeignet zum Beispiel bei Homeoffice oder ganztägiger Abwesenheit.
- Die Einzel- und Ganztags-Schalter im Wochenplan bleiben unverändert nutzbar.

### Rezepte
- Kategorien: Frühstück, Mittagessen, Abendessen. Ein Rezept kann mehrere haben; Mittag und Abend sind beim automatischen Planen austauschbar, damit die Kochzeit zur Anwesenheit passt.
- **Mahlzeitenart:** Automatik, warme Kochmahlzeit, schnell zu Hause, To-go/Snack oder Vorbereitung/Backen. Unbekannte Hauptgerichte gelten sicherheitshalber als Kochmahlzeit. Typische Brot-, Brötchen- und Teigrezepte werden als Vorbereitung erkannt; Brotzeit, belegte Schnitten, Wraps und Shakes als mitnehmbar. Die automatische Erkennung ist eine Namens-/Zeit-Heuristik, keine KI; bitte im Editor kontrollieren und bei Bedarf überschreiben.
- **Frühstücksregel:** Automatik, Alltagsfrühstück (Wiederholung erlaubt), nur Wochenende oder nur Montag–Freitag. Müsli, Bircher, Joghurt und ähnliche Routinen sind Alltagsfrühstücke; aufwendige Frühstücke und z. B. Rührei/Brunch werden fürs Wochenende vorgeschlagen.
- Backrezepte in einer Tagesnotiz verknüpfen, z. B. „Brot backen“. Für das Essen selbst ein separates Rezept wie „Brotzeit – belegte Schnitten“ anlegen. Den Einkaufs-Haken beim Backrezept verwenden und fertiges Brot gegebenenfalls als vorhanden markieren. Es gibt keine automatische Bestandsbuchung für selbstgebackenes Brot.
- JSON-Import und -Export übernehmen die optionalen Werte in `details.meal_type` (auto/cook/quick/to_go/prep) und `details.breakfast_rule` (auto/everyday/weekend/weekday). Vorhandene Rezepte ohne diese Felder bekommen automatisch abgeleitete Vorschläge; die Datenbankstruktur bleibt unverändert.
- Zutatenmengen beziehen sich auf die beim Grundrezept angegebene Anzahl Portionen.
  Mengen für die ausgewählte Portionenzahl werden beim Öffnen neu berechnet.
- Energie als **kcal je Portion** hinterlegen; sie wird auch auf der Wochenplan angezeigt.
  Es gibt keine automatische Kalorienberechnung, keine geschätzten Werte und keine
  Ernährungsziele. Tragt den Wert des tatsächlichen Rezepts ein.
- Zutaten je Zeile: `Menge | Einheit | Zutat`, z. B. `250 | g | Reis`.
  Unbekannte Menge: ` | | Salz`. Einheiten einheitlich schreiben, z. B. immer g statt Gramm.
- Unter Rezeptfoto könnt ihr ein Foto aus euren Rezeptheften hineinziehen oder auswählen.
  Fotos werden im Browser auf max. 1800 px Kantenlänge verkleinert und als JPEG in SQLite
  gespeichert; es wird kein Bild an einen externen Dienst übertragen.
  Das Foto ist zunächst ein **Anhang**, keine automatische Texterkennung (OCR).
  Zutaten, Mengen und kcal werden vorerst in die entsprechenden Felder eingetragen.
- **JSON importieren:** unverändertes Einzelrezeptformat (`rezept-import-vorlage.json`).
  Bestehende gleichnamige Rezepte können nach Bestätigung im Editor aktualisiert werden.
  Eine JSON-Sammlung (`{"schemaVersion":1,"recipes":[...]}` oder Array) zeigt
  eine Vorschau und überspringt vorhandene Namen standardmäßig; optional aktualisieren. Größere Sammlungen (bis 8 MiB je Datei) werden ab 1.1.1 automatisch paketweise übertragen; bei einem Validierungsfehler bleibt die gesamte Sammlung unverändert.
- **JSON exportieren:** einzelne, mehrere oder alle Rezepte (inklusive archivierter)
  auswählen. Optional Rezeptfotos einschließen. Einzelobjekt bzw. Rezeptsammlung
  können wieder importiert werden. Maximal 500 Rezepte / 8 MiB je Datei.
  Der Rezept-Export ist kein vollständiges SQLite-Backup.
- Siehe `Rezeptimport-Startanweisung.md` für die Fotoauswertung in einem separaten Chat.
- Lieblingsgerichte werden beim Würfeln etwas häufiger berücksichtigt.
- **Archivieren** entfernt ein Rezept aus der neuen Auswahl und dem Würfeln,
  erhält alte Wochen, Notizverknüpfungen und Fotos. Über „Archivierte“ anzeigen
  und „Reaktivieren“ zurückholen.
- **Löschen** entfernt das Rezept endgültig (einschließlich Foto und Verknüpfungen).
  Bei vorhandenen Planungen/Notizen wird die Anzahl der Verknüpfungen vor der
  Bestätigung angezeigt. Die Texte der Mahlzeiten und Notizen bleiben erhalten;
  andere Rezepte in derselben Mahlzeit bleiben verknüpft. Die gelöschten Zutaten
  stehen nicht mehr auf der Einkaufsliste. Für historische Rezepte Archivieren bevorzugen.
- **Saisonregel:** automatisch (Standard), ganzjährig, ausgewählte Monate
  bevorzugen oder nur in ausgewählten Monaten würfeln. Die automatische
  Erkennung betrachtet Name und Zutaten. Die voreingestellte regionale
  Hauptsaison (Deutschland) umfasst Kürbis/Butternut/Hokkaido September–November,
  Spargel April–Juni, Erdbeeren Mai–Juli und Rhabarber April–Juni.
  Die erkannten saisonalen Rezepte werden außerhalb dieser Monate nicht gewürfelt.
  Innerhalb der Monate erhalten passende Rezepte ein dreifaches Gewicht.
  Saisonmonate lassen sich individuell ändern; Lagerware und TK können auf
  ganzjährig gestellt werden. Nicht erkannte Zutaten sind neutral.
  Die manuelle Planung und bestehende Einträge werden nicht automatisch geändert.
  Optionale JSON-Felder: `season_mode` (auto/all/prefer/only) und
  `season_months` (Liste von Monatszahlen 1–12). Ältere Rezepte/Importdateien
  funktionieren weiterhin.
- Die Planungshistorie zeigt geplante Gerichte, nicht bestätigte tatsächlich gegessene Mahlzeiten.
- **URL importieren:** Als HA-Administrator eine öffentliche HTTPS-Rezeptseite
  öffnen lassen. Importiert strukturierte Recipe-JSON-LD-Daten aus dem HTML in
  einen überprüfbaren Editor, keine Skripte oder Login-Inhalte. Nur öffentliche
  Adressen, HTTPS/Port 443 und begrenzte Antwortgröße; Weiterleitungen werden
  separat geprüft. Unterstützte Seiten müssen strukturierte Rezeptdaten liefern.
  Mengen-/Einheitenerkennung ist heuristisch; Portionen und alle Daten kontrollieren.
  kcal und externe Fotos werden nicht automatisch übernommen.
- Arbeitszeit, Koch-/Backzeit und Ruhezeit in Minuten, Schlagwörter, Geräte,
  Kochbücher. Mehrere Werte pro Feld durch Komma trennen. Im Rezeptbuch nach
  Zutaten, Namen, Schlagwörtern, Geräten oder Kochbüchern suchen/filtern.
- **Bewerten & Favoriten:** Pro Person 1–5 Sterne oder Bewertung entfernen. Bereits eine Bewertung genügt für den gemeinsamen Favoritenstatus – auch ein Stern. Entfernt ihr die letzte Bewertung, ist das Rezept kein Favorit mehr. Die frühere manuelle Markierung bleibt als zusätzliche Planungspräferenz erhalten und zählt ohne Bewertung nicht zum Favoritenfilter. Bewertungen bleiben in SQLite; Rezept-JSON enthält bewusst keine personenbezogenen Bewertungen.
- **Kacheln / Liste:** Umschalten, schnell nach Name und Zutaten suchen, nach Favoriten, unbewertet, Mahlzeitenart, Kategorie, Schlagwörtern und Hinzufügedatum filtern. Nach Name, durchschnittlicher Bewertung, neu/alt oder Planungshistorie sortieren. In der Liste direkt bewerten, bearbeiten, exportieren, archivieren oder löschen.
- **Hinzugefügt am:** Zeitpunkt des erstmaligen Anlegens in dieser Installation (auch JSON-Import und neue Varianten). Bearbeiten und gleichnamige Updates ändern das Datum nicht. Vor 1.2.1 wurden keine Zeitstempel gespeichert: Altbestand zeigt „Unbekannt“, Daten werden nicht erfunden. Der Zeitpunkt ist lokale DB-Metadaten, kein Feld des Rezept-JSON-Exports.
- **Duplizieren:** Kopiert das Rezept inklusive Foto als eigene Variante; persönliche
  Bewertungen und vorhandene Wochenverknüpfungen werden nicht mitkopiert.

### Kochmodus und Küchentimer
- Rezeptdetail → Kochmodus: Zutaten auf die gewünschte Portionszahl skaliert,
  abhakbar; Zubereitung schrittweise (jede nichtleere Textzeile ein Schritt).
  Bildschirm wird nach Möglichkeit per Browser-Wake-Lock wach gehalten; auf
  Plattformen ohne Unterstützung oder im Hintergrund nicht garantiert.
- Im Kochmodus oder Uhrsymbol oben beliebige parallele Küchentimer starten.
  Dauer 1–1440 Minuten, maximal 30 laufende Timer. Timer und Ablaufzeit bleiben
  über HA-Neustarts gespeichert; Zutatenhaken und Kochschritt sind dagegen
  bewusst nur für die aktuelle Kochansicht gespeichert.
- Empfänger mit zugeordnetem Handy optional auswählen. Der HA-Server prüft
  ungefähr alle zehn Sekunden; lokale Countdown-Anzeige wird jede Sekunde
  aktualisiert. Push-Fehler werden erneut versucht, maximal bis 24 h nach Ablauf.
  Erfolgreiche Übergabe an HA wird gespeichert; keine Garantie der Zustellung.
  Timer mit Stoppen oder Löschen beenden. Im Kochmodus ist kein Ton erzwungen.

### Wochenvorlagen und wiederkehrende Mahlzeiten
- Wochenplan → Vorlagen & Wiederholungen → aktuelle Woche benennen und speichern.
  Die Vorlage enthält Mahlzeiten, Rezepte, Titel, Mahlzeitennotiz, Fixierung und
  innerhalb der Woche liegende Resteverknüpfungen; **keine Tagesanwesenheiten,
  Tagesnotizen, Erinnerungen oder individuellen Essens-Teilnahmen**.
  Beim Anwenden werden nur leere, nicht fixierte Felder befüllt; archivierte bzw.
  gelöschte Rezepte übersprungen (gelöschte Rezepte werden aus Vorlagen entfernt).
- Wiederholung mit Wochentag, Mahlzeit, Rezept, Portionen und Intervall 1–12 Wochen
  anlegen. Mit Automatik werden passende freie Zellen beim Öffnen einer aktuellen
  oder zukünftigen Woche beziehungsweise beim Abruf durch HA einmalig befüllt und
  fixiert. Vergangene Tage werden nicht automatisch geschrieben. Wenn eine automatisch
  eingefügte Mahlzeit gelöscht wird, wird sie nicht bei jedem Abruf erneut angelegt.
  Manuell „Wiederholungen anwenden“ oder beim Würfeln den entsprechenden Haken wählen.
  Strenge Saisonregeln und Essensbedarf werden berücksichtigt; bestehende Mahlzeiten
  werden nie ersetzt. Für eine weit in der Zukunft liegende Woche diese öffnen,
  damit die Automatik die Einträge materialisiert.


### Würfeln
- **Rezept-Auswahl:** Alle planbaren Rezepte oder **Nur Favoriten (bewertet)**. Ein Stern einer beliebigen Person reicht. Der Favoritenfilter greift vor der Kochslot-Entscheidung und gilt auch für automatisch genutzte Reste und Vorratsportionen. Keine stillschweigende Erweiterung auf unbewertete Rezepte; bei fehlender Eignung bleiben Felder frei. Festgelegte Einträge, bewusst angewendete Wiederholungen und ausdrücklich verknüpfte Beilagen bleiben möglich. Der Einzelwürfel verwendet die zuletzt gewählte Auswahl in der aktuellen Dashboard-Sitzung.
- Modus „Nur freie Felder füllen“ erhält alle bestehenden Gerichte und Notizen.
- Modus „Einfache, nicht fixierte Mahlzeiten neu würfeln“ ersetzt normale Einzelrezepte.
  Findet sich kein geeignetes Rezept, kann ein unpassend belegtes, nicht geschütztes Feld geleert werden; Notizen und Portionsüberschreibungen bleiben erhalten. Platzhalter, Mahlzeiten mit Titel und mehrere Rezepte bleiben unverändert. Vorhandene Gerichte bei Mahlzeiten ganz außer Haus bleiben als
  ausgegraute Einträge erhalten, werden nicht gewürfelt.
- Das einzelne Würfelsymbol im Mahlzeiteneditor würfelt nur diese eine Zelle.
- Frühstück bleibt eine eigene Kategorie. Montag–Freitag werden nur Alltags-/Werktagsfrühstücke gewählt, am Wochenende haben Wochenendfrühstücke Vorrang (sonst Alltag). Der lange Wiederholungsabstand gilt nicht für Alltagsfrühstücke.
- **Maximal eine neue Kochmahlzeit pro Tag in Mittag/Abend**: bevorzugt in dem Zeitfenster mit den meisten zu Hause anwesenden Personen, bei Gleichstand abends. Die andere Mahlzeit ist schnell oder To-go. Bei Abwesenheit ist für die schnelle Hauptmahlzeit ein mitnehmbares Rezept erforderlich; sind Essens-Teilnehmer unterwegs, wird für diesen Zeitpunkt keine neue Kochmahlzeit gewählt.
- Die Anwesenheits-Schalter bleiben bei Frühstück, Mittag und Abend. Für Essensbedarf unterwegs im Zahnrad pro Person die gewünschten Mitnehm-Portionen einstellen (z. B. Mittagessen). Ohne geplanten Essensbedarf bleibt das Zeitfenster unverändert; eine Abwesenheit allein wird nicht als Essensbestellung interpretiert.
- Vorbereitungsrezepte, archivierte Rezepte sowie nicht passende Saison-/Zeitregeln sind von der automatischen Auswahl ausgeschlossen. Vorhandene fixierte, benannte, zusammengesetzte oder verknüpfte Mahlzeiten und Platzhalter werden nicht überschrieben; bereits fest eingeplante Kochmahlzeiten zählen mit. Sind zwei geschützt/bleiben beim Nur-Füllen erhalten, zeigt der Plan einen Hinweis statt sie zu löschen.
- Fehlt ein schnelles oder mitnehmbares Rezept, bleibt die entsprechende Zelle frei. Die Kochregel wird nicht gelockert. Die Mahlzeitenart ist als Kennzeichnung in Kacheln und Rezeptbuch sichtbar.
- Planungsprofile: Ausgewogen, Arbeitswoche (werktags schnellere Rezepte,
  am Wochenende aufwendigere), Schnelle Küche, Urlaub und Vorräte aufbrauchen.
  Favoriten, persönliche Durchschnittsbewertung, erfasste Zeiten, Saison,
  Vorräte, kompatible Mengen und nahes MHD beeinflussen die Gewichtung.
  Anwesenheit bzw. Teilnahme beeinflusst den Portionsbedarf; Arbeitszeiten sind
  nicht minutengenau aus dem Dienstplan abgeleitet. Unbekannte Zeiten sind neutral;
  die Profile sind Präferenzen, keine Optimierungsgarantie.
- Optional geplante freie Reste vom Vortag in einem Nicht-Koch-Zeitfenster einsetzen, wenn Kategorie/Saison passen und die geplante Kochmenge reicht. Bei Abwesenheit nur als mitnehmbar eingestufte Reste. Nur bereits explizit geplante Kochmengen;
  keine automatisch erzeugten großen Restemengen und keine Bestands-/Haltbarkeitsgarantie.
- Abwechslung bei Hauptmahlzeiten und besonderen Wochenendfrühstücken: möglichst keine Wiederholung innerhalb der Woche und bevorzugt Gerichte,
  die nicht innerhalb des eingestellten Abstands (Standard 14 Tage) in früheren Wochen
  geplant wurden. Bei kleinem Bestand wird der Abstand bewusst gelockert. Kein
  Zwang, immer das gleiche Gericht wiederzuverwenden.
- Wochenweise manuell planen und später würfeln ist bereits möglich; es gibt
  keinen zeitgesteuerten Automatismus, der eure Pläne selbstständig überschreibt.

### Einkaufsliste
- Wochenbedarf aus den tatsächlich eingeplanten Portionen und Kochmengen,
  unabhängig von der Anwesenheit. Verknüpfte Restemahlzeiten werden nicht doppelt
  eingerechnet. Rezepte in Tagesnotizen werden wie bisher separat berücksichtigt.
  Platzhalter erzeugen keinen Bedarf. Fehlende Zutatenlisten werden angezeigt.
- Pro Produkt werden die verursachenden Gerichte und Tage angezeigt. Über „Produkt
  hinzufügen“ eigene Einkäufe anlegen und später bearbeiten oder einzeln entfernen;
  sie werden mit gleichen Rezeptzutaten zusammengefasst.
- Über das Produktsymbol einen frei benennbaren **Einkaufsort** (Gemüsestand,
  Supermarkt, Mühle usw.), Anzeigename und Synonyme zuordnen. Nach Einkaufsort
  oder Produktgruppe sortieren, Produktgruppe filtern. Synonyme konservativ pflegen;
  vorhandene separate Vorratsdatensätze zuerst zusammenführen (keine stillschweigende
  Doppelzählung).
- Gleiche Produkte werden in einer Zeile zusammengefasst. Groß-/Kleinschreibung,
  Leerzeichen und ausgewählte eindeutige Synonyme (z. B. Speisesalz/Salz) werden
  vereinheitlicht. g/kg und ml/l lassen sich addieren; EL/TL werden als
  15 ml bzw. 5 ml behandelt (angenommen gestrichene Standard-Messlöffel).
  Keine Umrechnung von Masse in Volumen oder unbekannten Packungsgrößen.
  Unterschiedliche Sorten, z. B. Weizenmehl und Roggenmehl, bleiben getrennt.
  Unbekannte Mengen erscheinen als „nach Bedarf“ zusätzlich zu bekannten Mengen.
- Aufteilung in **Muss gekauft werden**, **Vorhanden zu Hause** und
  **Bereits gekauft**, jeweils mit Produktgruppen (z. B. Obst & Gemüse,
  Milchprodukte & Eier, Gewürze & Öle, Mehl/Reis/Nudeln). Filtern und
  alphabetisch bzw. nach Produktgruppe sortieren.
- Grundvorräte (z. B. Salz, Pfeffer, gängige Öle, Mehl, Nudeln, Reis, Milch und
  Eier) werden vorläufig automatisch als vorhanden vorgeschlagen. Das ist keine
  echte Bestandsmessung. Über das Stiftsymbol jedes Produkts Kategorie und
  dauerhaften Grundvorrat ändern, auch für zukünftige Wochen.
- „Vorhanden“ bzw. „Gekauft“ setzen, oder „Auf Einkaufsliste“ zum Zurückholen
  wählen. Diese Status gelten pro Kalenderwoche und werden geräteübergreifend
  in SQLite gespeichert. Sie bleiben bei Rezeptänderungen in derselben Woche
  erhalten; gestiegene Bedarfe deshalb ggf. erneut überprüfen.
- Die benötigte Gesamtmenge bleibt auch für vorhandene oder gekaufte Produkte
  sichtbar. „Offenen Einkauf kopieren“ kopiert die offenen Produkte der aktuell
  ausgewählten Produktgruppen. Kopieren kann einen sicheren Browserkontext benötigen.

### Optionale Vorratsverwaltung
- Neuer Tab **Vorräte**: Produkt, Status (ausreichend, knapp, leer, nicht bewertet),
  optional genaue Menge, Einheit, Mindestreserve und MHD erfassen.
- Bei gemessenem Bestand wird zusätzlicher Einkauf = max(0, Wochenbedarf +
  Mindestreserve − vorhandene Menge) für kompatible Einheiten berechnet.
  Nicht umrechenbare Einheiten und unbekannte Mengen werden separat behandelt.
  Niedrige Bestände können auch ohne geplantes Rezept auf der Einkaufsliste auftauchen.
  Grundvorrat-Logik gilt weiterhin für Produkte ohne Bestandsdatensatz.
- Genaue Mengen und MHD sind freiwillig; nicht automatisch aus Kauf oder Kochvorgang
  gebucht. Status und Mengen müssen manuell aktuell gehalten werden.
  Explizite Wochenstatus bleiben maßgeblich; bei Plan- oder Bestandsänderungen prüfen.
- Best-before/MHD dient nur als Planungshinweis und keine Aussage über Lebensmittelsicherheit.

### Native Home-Assistant-Entitäten
Ohne zusätzliche YAML werden folgende Plattformen über die Integration geladen.
Bei Namenskonflikten in Home Assistant können die tatsächlichen Entity-IDs abweichen.

| Vorgesehene Entity-ID | Zweck |
|---|---|
| `sensor.essensplanung_heute_fruehstueck` | Name, Portionen, Kochmenge |
| `sensor.essensplanung_heute_mittagessen` | Name, Portionen, Kochmenge |
| `sensor.essensplanung_heute_abendessen` | Name, Portionen, Kochmenge |
| `sensor.essensplanung_offene_einkaeufe` | Anzahl Produkte im Status Kaufen |
| `sensor.essensplanung_rezeptanzahl` | Aktive Rezepte |
| `sensor.essensplanung_laufende_timer` | Laufende Timer |
| `binary_sensor.essensplanung_vorbereitung_faellig` | Tagesnotiz/Vorbereitung heute vorhanden |
| `calendar.essensplanung` | Lesender Kalender mit Mahlzeiten und Vorbereitung |
| `todo.essensplanung_einkaufsliste` | Offene/gekaufte Einträge der aktuellen Woche |

Die Entitäten beziehen Daten lokal aus SQLite, aktualisieren etwa alle 30 Sekunden.
Kalenderzeiten sind feste Anzeige-Zeitfenster 08:00 Frühstück, 12:00 Mittag,
18:00 Abend, 09:00 Vorbereitung, je 30 Minuten (keine exakten Essenszeiten und
kein eingehender HA-Kalenderimport). Kalenderänderungen erfolgen im Essensplan.
Die To-do-Liste kann manuelle Artikel hinzufügen und gekaufte Artikel abhaken/
wieder öffnen; Umbenennen, Entfernen oder Produktmengen direkt im Panel erledigen.
HA-Recorder kann Entitäten einschließlich Mahlzeitennamen bzw. Notizattribute
speichern; bei Bedarf über die eigene Recorder-Konfiguration ausschließen.
Beispiel für Automationen: offene Einkäufe als Trigger/Bedienung nutzen, mit
vorhandener Geräte-/Zonenautomation kombinieren. Keine Zone oder externe
Einkaufslisten-App wird automatisch angelegt.

### SQLite-Diagnose
- Eigenständiger Tab **Diagnose** neben Anwesenheit. Er prüft die tatsächliche
  Lesbarkeit der SQLite-Datenbank und aktualisiert im geöffneten Tab ca. alle 45 Sekunden.
- Anzeige: SQLite- und Schema-Version, Journal-Modus, Dateiname, Größe der DB
  und ihrer WAL-/SHM-/Journal-Dateien, Seitenstatistik und Anzahl der Zeilen in
  den Integrationstabellen.
- „Integrität prüfen“ führt eine manuelle, lesende SQLite-Schnellprüfung
  (`PRAGMA quick_check(1)`) aus. Eine normale Statusabfrage führt keine vollständige
  Integritätsprüfung aus. Kein SQL-Editor, keine Lösch- oder Reparaturfunktion.
- Ereignisprotokoll mit den letzten 150 Aktionen, Warnungen und Datenbankfehlern.
  Es enthält keine Rezeptinhalte und wird nur seit dem HA-Start im Arbeitsspeicher
  gehalten. Für ältere Meldungen bzw. Startfehler die Home-Assistant-Systemprotokolle
  verwenden. Alle angemeldeten Benutzer mit Dashboard-Zugriff können die nicht
  personenbezogenen Diagnosewerte lesen.

## 3. Startbestand

Neuinstallationen beginnen standardmäßig ohne Rezepte oder Pläne. Auf Wunsch
legt der Einrichtungsdialog ausschließlich fiktive Beispieldaten für die
KW 53 (28.12.2026 bis 03.01.2027) an. „Startwoche“ springt zu dieser Woche.
Die Beispielgerichte haben noch keine Zutaten oder Nährwerte. Neue Wochen
starten mit allen aktiven Personen zu Hause, sofern keine abweichende
Anwesenheit importiert wurde. Bestehende Haushalte werden nicht neu befüllt.

## 4. Speicherung, Sicherheit und Updates
- Datenbank: `/config/essensplanung.sqlite3` (nicht im öffentlich abrufbaren www-Verzeichnis).
- Alle Wochen und Rezepte bleiben dauerhaft erhalten, auch bei Neustart.
- Alle angemeldeten Home-Assistant-Benutzer mit Zugriff auf das Dashboard können
  die gemeinsame Planung lesen und ändern. Es gibt keine getrennten Personen-Accounts
  oder Admin-Beschränkung für die normale Rezeptbearbeitung. Nur der optionale URL-Import ist auf HA-Administratoren beschränkt. Die Personen-Schalter sind reine Planung.
- Kommunikation über die authentifizierte Home-Assistant-WebSocket-Verbindung,
  keine Schlüssel in der Javascript-Datei. Rezepte und Bilder werden nicht im www-Verzeichnis gespeichert.
- Mehrere Geräte können die gleiche Datenbank verwenden. Andere Änderungen erscheinen
  spätestens nach ca. 45 Sekunden oder über den Aktualisieren-Knopf; geöffneten Editor
  unterbrechen wir nicht. Gleichzeitige Bearbeitung derselben Zelle: letzte Speicherung gewinnt.
- SQLite-Datenbank regelmäßig sichern (Home-Assistant-Backup prüfen; für die separate
  Kopie HA stoppen bzw. SQLite-Online-Backup verwenden). Bei Updates die Datenbank
  unverändert behalten und nicht mit einer leeren Datei überschreiben.
- Bei Updates registriert die Integration die neue, versionierte Modul-URL automatisch.
  Home Assistant vollständig neu starten und das Frontend neu laden.

## 5. Fehlerbehebung
- „Essensplanung“ fehlt in der Seitenleiste oder das Panel lädt nicht: Integrationsordner,
  grafischen Integrationseintrag, vollständigen Neustart und Systemprotokoll prüfen.
  Die Datei `frontend/essensplanung-panel.js` muss im Integrationsordner vorhanden sein.
- „Backend nicht erreichbar“ / „Unknown command“: Prüft den Ordner
  `custom_components/essensplanung/`, den Integrationseintrag, vollständigen HA-Neustart
  sowie **Einstellungen → System → Protokolle**. Konfiguration prüfen.
- Browser/App neu laden bzw. Browsercache leeren. Jedenfalls prüfen, ob alle Dateien der gleichen Version installiert wurden.
- Fotos am besten als JPEG, PNG oder WebP; HEIC/HEIF wird abhängig vom Browser
  möglicherweise nicht unterstützt. Notfalls vorher als JPEG exportieren.
- Wenn ein Update Fehler erzeugt, die vorherige Integration und alte Kartenressource wiederherstellen.
  Keine Datenbank löschen.

## 6. Prüfung und Entwicklungsstand
- SQLite-Tests für Export/Import (inkl. Fotos, Archivstatus, Duplikatstrategie,
  Transaktions-Rollback), lesende Diagnose, fehlende DB und begrenzte Logs.
- SQLite-Tests für Startplan, Persistenz, Portionsskalierung, Eingabeprüfung,
  Foto-Speicher, Archiv, Würfeln, Anwesenheit je Mahlzeit, Tages-Schnellwahl,
  Schema-1/2/3/4/5/6/7-Upgrade auf Schema 8, Fixieren, Drag-&-Drop-Verschiebelogik,
  zusammengesetzte Mahlzeiten, Platzhalter, Vorbereitung und 28-Tage-Anwesenheitsimport.
- Zusätzliche Tests für dynamische Personen, Einkaufsmengen und Vorräte, Wochenstatus,
  Saisonregeln, Rezeptlöschung und persistente Reminder mit Wiederholungsversuchen;
  Benachrichtigungsaufrufe und HA-Zeitintervall über gemockten HA-Host.
- JavaScript-Syntax per Node geprüft. Python-Syntax kompiliert.
- Registrierung des eigenständigen Panels, Schutz vor doppelter Modul-Registrierung, Menü-
  und Einstellungsaktionen sowie die Einzel- und Tages-Anwesenheitsschalter
  Export-Download, Importvorschau, Mahlzeiteneditor, Tagesnotiz-Rezeptlinks, Anwesenheitsimport, Diagnose, Personenanzahl, Saisonfelder, Einkaufsstatus, Erinnerungsoption, Archiv und Löschen mit einem unabhängigen Node-Test geprüft.
- Registrierung in der Home-Assistant-Seitenleiste über einen gemockten HA-Host sowie das
  Verhalten bei fehlender Frontend-Datei geprüft. Speicherung der Personennamen getestet.
- 38 Python-Tests inklusive echter Schema-4-Testdatenbank und gemockten nativen HA-Entitäten sowie erweiterter Node-Frontend-Test bestanden.
- Ein Home-Assistant-Server war in der Entwicklungsumgebung nicht verfügbar;
  Installation und WebSocket-Integration müssen auf eurem System praktisch getestet werden.
  Der Browser-Smoke-Test ist optional im Ordner tests/ enthalten, konnte hier
  mangels lauffähigem lokalem Chromium nicht ausgeführt werden.

Tests für den unabhängigen SQLite-Speicher:
```sh
python -m unittest discover -s tests -v
node tests/test_panel.cjs
```

Offizielle Referenzen:
- https://www.home-assistant.io/dashboards/dashboards/
- https://contributors.home-assistant.io/frontend/custom-ui/panel/
- https://www.home-assistant.io/integrations/panel_custom/
- https://contributors.home-assistant.io/frontend/extending/websocket-api/

- https://companion.home-assistant.io/docs/notifications/notifications-basic/

- https://contributors.home-assistant.io/core/entities/calendar/
- https://contributors.home-assistant.io/core/entities/todo/
- https://contributors.home-assistant.io/core/entities/sensor/

### Entwicklungsstand
Native grafische Einrichtung, HACS-Struktur und Release-Automatisierung sind
ab 1.0.0 enthalten. Die Einrichtungsdialoge sind Deutsch/Englisch;
das Planungs-Panel ist derzeit deutsch. HA-Backup bleibt der Sicherungsweg.
Die Tests prüfen echte SQLite-Migration und einen simulierten HA-Host;
ein vollständiger End-to-End-Test in einer realen HA-Installation steht aus.

Lizenz: [MIT](LICENSE). Fehler bitte über [GitHub Issues](https://github.com/lukastripp/essensplanung/issues) melden.
Keine privaten Dienstpläne, Rezepte, DB-Dateien oder Zugriffstokens in Issues hochladen.
