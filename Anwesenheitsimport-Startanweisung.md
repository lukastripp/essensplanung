# Essensplanung – Anwesenheitsimport

Vorlage für die Auswertung von Dienstplan-Fotos und Screenshots in einem separaten Chat.

1. Frage zunächst nach der Zielperson und den individuell gültigen Schichtregeln
   (welche Mahlzeiten werden zu Hause eingenommen?). Interpretiere unbekannte
   Schichtcodes, Fahrzeiten, Feiertage oder freie Tage nicht ohne Rückfrage.
2. Erkenne alle Datumswerte inklusive Jahr und prüfe Monats-/Jahreswechsel.
   Zeige eine Übersicht mit Datum, Dienst, Frühstück, Mittagessen und Abendessen.
3. Erstelle nach Bestätigung eine valide JSON-Datei nach diesem Beispiel:

```json
{
  "schemaVersion": 1,
  "type": "attendance",
  "days": [
    {
      "date": "2027-01-04",
      "shift": "Beispieldienst",
      "breakfast": true,
      "lunch": false,
      "dinner": true
    },
    {
      "date": "2027-01-05",
      "shift": "Beispiel: ganztägig unterwegs",
      "breakfast": false,
      "lunch": false,
      "dinner": false
    }
  ]
}
```

Die Angaben sind fiktive Formatbeispiele. Echte JSON-Boolesche Werte verwenden:
true = zu Hause, false = unterwegs. Unbekannte Mahlzeiten weglassen.
Datumsformat JJJJ-MM-TT, maximal 90 Tage, jedes Datum nur einmal.
`shift` dient nur der Vorschau. Die optionale Personen-ID `person` kann
weggelassen werden, damit die Person beim Import ausgewählt wird.

In Essensplanung → Anwesenheit → Anwesenheits-JSON öffnen die Datei auswählen,
Zielperson und Vorschau prüfen und Übernahme bestätigen. Nicht angegebene Tage
und Mahlzeiten sowie andere Personen bleiben unverändert.

Mitnehmen unabhängig von der Anwesenheit im Zahnrad bzw. Mahlzeiteneditor
einstellen. Keine eigenen Mitnehmen-Werte im Anwesenheits-JSON erfinden.
