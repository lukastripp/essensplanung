/* Essensplanung v1.2.4 — full-page Home Assistant custom panel. */
(() => {
  const TAG = 'essensplanung-panel';
  if (customElements.get(TAG)) return;
  const SLOTS = ['breakfast','lunch','dinner'];
  const PEOPLE = ['a','b'];
  const LABEL = {breakfast:'Frühstück', lunch:'Mittagessen', dinner:'Abendessen',prep:'Vorbereitung'};
  const MEAL_TYPES={auto:'Automatisch erkennen',cook:'Warme Kochmahlzeit',quick:'Schnelle Mahlzeit (zu Hause)',to_go:'To-go / Snack (mitnehmbar)',prep:'Vorbereitung / Backen (keine Mahlzeit)'};
  const MEAL_SHORT={cook:'Kochen',quick:'Schnell',to_go:'To-go',prep:'Vorbereitung'};
  const MEAL_TYPE_ICON={cook:'mdi:pot-steam-outline',quick:'mdi:clock-fast',to_go:'mdi:food-takeout-box-outline',prep:'mdi:bread-slice-outline'};
  const BREAKFAST_RULES={auto:'Automatisch erkennen',everyday:'Alltagsfrühstück (darf sich wiederholen)',weekend:'Nur am Wochenende würfeln',weekday:'Nur Montag–Freitag würfeln'};
  const breakfastShort={everyday:'Alltag',weekend:'Wochenende',weekday:'Werktage'};
  const mealType=r=>r?.effective_meal_type||((r?.details?.meal_type&&r.details.meal_type!=='auto')?r.details.meal_type:'cook');
  const mealFits=(r,slot)=>slot==='breakfast'?r.categories.includes(slot):r.categories.some(c=>c==='lunch'||c==='dinner');
  const EVENT_LABEL={away:'Unterwegs',friends:'Bei Freunden / Familie',celebration:'Feier / Anlass',holiday:'Feiertag',other:'Sonstiges'};
  const recipeIds=m=>m?.recipe_ids??(m?.recipe_id?[m.recipe_id]:[]);
  const filled=m=>Boolean(m&&(m.kind==='event'||m.title||m.note||recipeIds(m).length));
  const protectedMeal=m=>m?.kind==='event'||Boolean(m?.title)||recipeIds(m).length>1||Boolean(m?.source_day||m?.prepared_id||m?.food_leftover||m?.cook_portions||m?.allocated);
  const ICON = {breakfast:'mdi:coffee-outline',lunch:'mdi:weather-sunny',dinner:'mdi:weather-night'};
  const DAY = ['Mo','Di','Mi','Do','Fr','Sa','So'];
  const esc = v => String(v ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const dstr = d => [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
  const date = s => new Date(s+'T12:00:00');
  const plus = (s,n) => {const d=date(s);d.setDate(d.getDate()+n);return dstr(d);};
  const monday = () => {const d=new Date();d.setDate(d.getDate()-(d.getDay()+6)%7);return dstr(d);};
  const fmt = s => date(s).toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit'});
  const isoYear = s => { const u=new Date(s+'T12:00:00Z');u.setUTCDate(u.getUTCDate()+3);return u.getUTCFullYear(); };
  const isoWeek = s => { const u=new Date(s+'T00:00:00Z');u.setUTCDate(u.getUTCDate()+3); const first=new Date(Date.UTC(u.getUTCFullYear(),0,1));return Math.ceil(((u-first)/86400000+1)/7); };
  const isHome = (d,slot,p) => Boolean(d?.attendance?.[slot]?.[p]);
  const countHome = (d,slot) => Object.values(d?.attendance?.[slot]||{}).filter(Boolean).length;
  const countEat = (d,slot) => Object.values(d?.participation?.[slot]||d?.attendance?.[slot]||{}).filter(Boolean).length;
  const countDay = (d,p) => SLOTS.filter(slot=>isHome(d,slot,p)).length;
  const MONTHS=['Jan','Feb','Mär','Apr','Mai','Jun','Jul','Aug','Sep','Okt','Nov','Dez'];
  const monthLabel=ms=>(ms||[]).map(m=>MONTHS[m-1]).filter(Boolean).join(', ');
  const quantityText=item=>[...(item.quantities||[]).map(q=>nfmt(q.amount)+' '+q.unit),...(item.unknown_count?['nach Bedarf'+(item.unknown_count>1?' ('+item.unknown_count+'×)':'')]:[])].join(' + ')||'nach Bedarf';
  const nfmt = n => Number(n).toLocaleString('de-DE',{maximumFractionDigits:3});
  const buyText=i=>quantityText({...i,quantities:i.buy_quantities??i.quantities,unknown_count:i.buy_unknown?1:(i.buy_quantities?0:i.unknown_count)});
  const splitList=v=>String(v||'').split(',').map(x=>x.trim()).filter(Boolean);
  const numberOrNull=v=>v==null||v===''?null:Number(v);
  const timerText=t=>{if(t.state==='cancelled')return 'Abgebrochen';const sec=Math.max(0,Math.ceil(t.due-Date.now()/1000));return sec===0?'Abgelaufen':String(Math.floor(sec/60)).padStart(2,'0')+':'+String(sec%60).padStart(2,'0');};
  const icon = name => '<ha-icon icon="'+name+'"></ha-icon>';
  const bytes = n => n==null?'—':n<1024?nfmt(n)+' B':n<1048576?nfmt(n/1024)+' KiB':nfmt(n/1048576)+' MiB';
  const dateTime = v => v?new Date(v).toLocaleString('de-DE'):'—';
  const MAX_IMPORT_BYTES=8*1024*1024;
  const IMPORT_DIRECT_BYTES=2*1024*1024;
  const IMPORT_FRAGMENT_CHARS=256*1024;
  const utf8Size=value=>new Blob([value]).size;
  const errorText=(e,fallback)=>typeof e==='string'&&e?e:e?.message||e?.error?.message||(e?.code?'Fehlercode: '+e.code:fallback);
  function importFragments(body) {
    const parts=[];
    for(let offset=0;offset<body.length;){
      let end=Math.min(offset+IMPORT_FRAGMENT_CHARS,body.length);
      // Do not split a surrogate pair (emoji/non-BMP code point).
      if(end<body.length&&body.charCodeAt(end-1)>=0xd800&&body.charCodeAt(end-1)<=0xdbff)end--;
      parts.push(body.slice(offset,end));offset=end;
    }
    return parts;
  }
  const NUTRIENTS=[['protein','Protein'],['carbs','Kohlenhydrate'],['fat','Fett'],['fiber','Ballaststoffe']];
  const STORAGE={freezer:'Gefrierschrank',fridge:'Kühlschrank',pantry:'Sonstiger Vorrat'};
  const nutritionValue=(m,unit)=>!m?.known?'Keine Angabe':nfmt(m.value)+' '+unit+(m.known<m.expected?' · teilweise':'');
  const safePhoto = s => typeof s === 'string' && /^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(s) ? s : '';
  const HELP_SECTIONS = [
  {
    "title": "Einrichtung und Upgrade",
    "intro": "Ein Haushalt, eine lokale SQLite-Datenbank. Keine zusätzliche YAML- oder Lovelace-Konfiguration nötig.",
    "steps": [
      "HACS → Menü (⋮) → Benutzerdefinierte Repositories öffnen. https://github.com/lukastripp/essensplanung als Integration hinzufügen, herunterladen und Home Assistant neu starten.",
      "Bei einer Neuinstallation: Einstellungen → Geräte & Dienste → Integration hinzufügen → Essensplanung. Namen (1–20) eingeben, optional Beispieldaten wählen; danach die gezielt angelegte Seitenleisten-Ansicht öffnen.",
      "Bei einem Update zuerst ein vollständiges HA-Backup inklusive essensplanung.sqlite3 erstellen. Integration aktualisieren und neu starten. Bestehende YAML-Einrichtung wird einmalig übernommen und die Datenbank erhalten. Die alte YAML-Zeile darf stehen bleiben; lösche oder ersetze die DB nicht.",
      "Das Zahnrad oben rechts öffnet die Haushaltseinstellungen. Personen hinzufügen, benennen, aktivieren oder deaktivieren. Deaktivierte Personen behalten ihre historischen Angaben.",
      "Für Push-Benachrichtigungen der Person einen bereits registrierten Companion-App-Dienst (notify.mobile_app_…) zuordnen, eine Testnachricht senden und speichern."
    ],
    "tab": "week"
  },
  {
    "title": "Wochenplan: Anwesenheit und Mahlzeiten",
    "intro": "Plane Frühstück, Mittagessen und Abendessen für die ganze Woche.",
    "steps": [
      "Pfeile oben wechseln die Kalenderwoche; Heute springt zur aktuellen Woche. Die farblich getrennte Kopfzeile zeigt die Tagesanwesenheit (3/3 = ganztags da). Eine Person in der Kopfzeile antippen, um den ganzen Tag umzuschalten.",
      "In jeder Mahlzeit den Namen einer Person antippen, um nur diese Anwesenheit zu ändern. Grün bedeutet alle da, Gelb teilweise, Rot niemand da.",
      "Leere Zelle (+) oder Stift öffnen. Rezept(e) auswählen, eine eigene Bezeichnung und gegebenenfalls Notiz, Portionszahl und Fixierung eintragen. Du kannst Rezepte auch aus dem Rezeptbestand in die Kachel ziehen oder antippen und danach eine Zelle wählen.",
      "Mehrere Rezepte in einer Mahlzeit sind möglich, etwa Brötchenrezept plus Aufstrich und Ei. Die Rezepte bleiben separat anklickbar, Zutaten fließen in den Wochenbedarf ein.",
      "Für Essen bei Freunden, Urlaub oder Feiertag den Haken Als Ereignis / Platzhalter setzen, Titel und Kategorie wählen. Ein Ereignis hat keine Rezeptzutaten und wird nicht automatisch gewürfelt.",
      "Über den Mahlzeitentitel ziehen, um eine nicht fixierte Kachel zu verschieben oder zu tauschen. Fixierte, zusammengesetzte oder benannte Mahlzeiten werden beim automatischen Würfeln geschützt."
    ],
    "tab": "week"
  },
  {
    "title": "Tagesansicht, Mitnehmen, Meal-Prep und Reste",
    "intro": "Anwesenheit und Essensbedarf sind getrennt.",
    "steps": [
      "Die Tagesansicht ist die kompakte Ansicht fürs Handy oder Küchentablet. Tag wählen, Mahlzeit oder Notiz öffnen und bei Bedarf bearbeiten.",
      "Im Zahnrad pro Person automatische Mitnehm-Portionen für bestimmte Mahlzeiten aktivieren. Alternativ im Mahlzeiteneditor unter Wer benötigt eine Portion? pro Person festlegen, ob trotz Abwesenheit eine Portion eingeplant wird.",
      "Für Meal-Prep in der ursprünglichen Mahlzeit Kochmenge insgesamt setzen, z. B. vier Portionen. In einer späteren Mahlzeit Reste aus einer früheren Mahlzeit verknüpfen.",
      "Die Einkaufsliste rechnet verbrauchte Restemahlzeiten nicht doppelt. Verknüpfungen vor dem Löschen oder Verschieben der Ursprungsmahlzeit lösen. Die tatsächliche Haltbarkeit von Resten selbst prüfen."
    ],
    "tab": "today-view"
  },
  {
    "title": "Tagesnotizen, Vorbereitung und Handy-Erinnerungen",
    "intro": "Auch außerhalb einer Mahlzeit kannst du Rezepte verknüpfen.",
    "steps": [
      "Im Tageskopf Notiz öffnen und einen Text eintragen (z. B. Brot vorbereiten). Ein oder mehrere Rezepte aus dem Rezeptbuch verknüpfen. Sie erscheinen als anklickbare Rezeptlinks im Tageskopf.",
      "Je Rezept die Grundmenge oder eine Portionszahl für die Vorbereitung wählen. Auf Einkaufsliste bleibt aktiv, wenn Zutaten zusätzlich benötigt werden. Bei bereits eingeplantem Bedarf abwählen, damit nicht doppelt gerechnet wird.",
      "Erinnerung anhaken, Empfänger mit zugeordnetem Handy auswählen und Uhrzeit sowie Vorlauf festlegen (0–7 Tage). Standard: einen Tag vorher um 18:00 Uhr. Speichern.",
      "Der HA-Server prüft fällige Erinnerungen auch bei geschlossenem Dashboard. Das Handy muss Push-Benachrichtigungen erlauben. Die Übernahme an HA ist keine Garantie für tatsächliche Zustellung."
    ],
    "tab": "week"
  },
  {
    "title": "Rezepte: anlegen, importieren, bearbeiten",
    "intro": "Das Rezeptbuch ist deine gemeinsame Grundlage für Planung und Einkauf.",
    "steps": [
      "Rezepte → Neues Rezept. Name, Kategorien (Frühstück/Mittag/Abend), Grundportionen, Zutaten (Menge | Einheit | Name), Zubereitung sowie optional Quelle, Foto, Energie je Portion, Zubereitungszeiten, tags und Geräte/Sammlungen eintragen.",
      "Mahlzeitenart auswählen: Kochen, schnell zu Hause, To-go oder Vorbereitung/Backen. Automatische Einstufungen sind Vorschläge. Für Frühstück zusätzlich Alltag, Wochenende oder Werktage einstellen.",
      "Vorhandene Rezeptfotos können als Anhang gespeichert werden; automatische Texterkennung ist nicht Bestandteil des Dashboards. Für Foto-/Screenshot-Import in einem separaten Chat die Rezeptimport-Startanweisung aus GitHub nutzen und die erzeugte JSON-Datei unter JSON importieren öffnen.",
      "Einzelrezept-JSON bzw. eine JSON-Sammlung mit recipes (bis 500 Rezepte/8 MiB je Datei) importieren, Vorschau prüfen. Große Dateien werden automatisch in kleinen Paketen übertragen und gemeinsam gespeichert. Gleichnamige Rezepte standardmäßig überspringen oder bewusst aktualisieren. Als HA-Administrator kannst du unterstützte öffentliche Rezept-URLs mit strukturierten Daten importieren; Ergebnis im Editor kontrollieren.",
      "Im Rezeptbuch Kacheln oder Liste wählen. Beide Ansichten lassen sich nach Name, Mahlzeitenart, Kategorie, Favoriten, Schlagwort, Gerät, Sammlung und Hinzufügedatum filtern. Sortierung nach Datum oder Bewertung ist möglich. In der Liste direkt bewerten, öffnen und bearbeiten. Bei alten Rezepten ohne gespeichertes Hinzufügedatum steht Unbekannt; neue Rezepte erhalten beim Anlegen oder Importieren automatisch ein Datum.",
      "Über JSON exportieren ausgewählte oder alle Rezepte herunterladen, bei Bedarf inklusive Fotos. Der Rezept-Export ist kein vollständiges Datenbank-Backup.",
      "Archivieren entfernt ein Rezept aus der neuen Auswahl, erhält historische Verknüpfungen. Archivierte Rezepte können reaktiviert werden. Löschen ist endgültig und entfernt die Verknüpfungen nach Bestätigung."
    ],
    "tab": "recipes"
  },
  {
    "title": "Saison, Woche würfeln und Planungsprofile",
    "intro": "Automatisch Vorschläge aus deinen eigenen Rezepten erzeugen.",
    "steps": [
      "Im Rezepteditor Saison automatisch erkennen lassen, ganzjährig setzen, bestimmte Monate bevorzugen oder nur dann einplanen. Frische Kürbisse werden z. B. vor allem September bis November erkannt; manuelle Planung bleibt möglich.",
      "Im Wochenplan Woche würfeln öffnen. Nur freie Felder füllen oder vorhandene einfache, nicht fixierte Mahlzeiten neu würfeln wählen. Rezept-Auswahl, Wiederholungsabstand und Planungsprofil festlegen. Nur Favoriten nutzt ausschließlich bewertete Mahlzeitenrezepte; ohne passenden Favoriten bleibt das Feld frei.",
      "Mittag/Abend: maximal eine aktiv gekochte Hauptmahlzeit pro Tag. Bevorzugt wenn möglichst viele zu Hause sind, bei Gleichstand abends. Die andere Mahlzeit ist schnell oder bei Abwesenheit To-go. Im Zahnrad bei Bedarf persönliche Mitnehm-Portionen einstellen.",
      "Alltagsfrühstück darf sich täglich wiederholen (Müsli, Bircher). Am Wochenende haben besondere Frühstücke Vorrang. Brot- und Brötchenbacken als Vorbereitung in einer Tagesnotiz planen; Brotzeit/Belegte Schnitten als separates Mahlzeitenrezept.",
      "Die Vorschläge berücksichtigen Saison, Favoriten, Bewertungen, Zeitaufwand und Vorräte. Geschützte Mahlzeiten bleiben erhalten und zählen gegen das Kochlimit. Wenn passende Rezepte fehlen, bleiben Felder frei; beim Neuwürfeln können nicht geschützte unpassende Rezepte entfernt werden.",
      "Im Mahlzeiteneditor kann auch nur eine einzelne Zelle mit der zuletzt gewählten Rezept-Auswahl dieser Sitzung gewürfelt werden. Vorschläge prüfen und gegebenenfalls manuell ändern."
    ],
    "tab": "week"
  },
  {
    "title": "Ernährungsübersicht und persönliche Richtwerte",
    "intro": "Freiwillige Planungsorientierung, kein Diätprogramm und keine Messung des tatsächlichen Verzehrs.",
    "steps": [
      "Zahnrad → Person → Ernährungsorientierung. Einen selbst gewählten oder individuell empfohlenen Richtwert und optionalen Spielraum eingeben. Keine Werte vorgegeben; die Anzeige lässt sich jederzeit deaktivieren.",
      "Übersicht anzeigen aktivieren; optional Makronährstoffe anzeigen. Im Rezepteditor kcal und Protein, Kohlenhydrate, Fett, Ballaststoffe je Portion eintragen, sofern bekannt. Fehlende Angaben leer lassen.",
      "Unter dem Wochenplan und in der Tagesansicht stehen geplante Nährwerte der beteiligten Personen. Mitnehm-Portionen zählen mit, Tagesnotizen nicht. Fehlende Werte und abweichende Gesamtportionen ohne eindeutige Personenzuordnung sind teilweise/unbekannt.",
      "Beim Würfeln berücksichtigen ist ein separater Haken. Der Richtwert beeinflusst geeignete Kandidaten nur moderat und symmetrisch. Bekannte andere Mahlzeiten fließen bei vollständigen Angaben in die Tagesprojektion ein. Keine Mahlzeit wird gestrichen und keine Portion verkleinert, um kcal zu reduzieren.",
      "Die Wochensumme zeigt nur bekannte Rezeptwerte und kennzeichnet Unvollständigkeit. Snacks, Getränke oder außerhalb gegessene Mahlzeiten ohne Rezept sind nicht automatisch erfasst. Kein Vergleich mit tatsächlich gegessenen Mengen."
    ],
    "tab": "settings"
  },
  {
    "title": "Zeitbudget, Bewertungen und Entscheidungslogik",
    "intro": "Einstellungen sind Präferenzen; geschützte Mahlzeiten und die bisherigen Saison-/Anwesenheitsregeln bleiben maßgeblich.",
    "steps": [
      "Im Zahnrad unter Planungsregeln die bevorzugte aktive Arbeitszeit für Montag bis Sonntag eintragen. Leer = keine Vorgabe. Beim Würfeln werden passende bekannte Arbeitszeiten bevorzugt; wenn nur längere Gerichte passen, bleiben sie möglich. Koch- und Ruhezeit sind separat.",
      "Rezepte → Rezept öffnen → Bewerten: persönliche Bewertung je Person setzen oder entfernen. Jede vorhandene Bewertung (1–5 Sterne, auch nur von einer Person) macht das Rezept zum gemeinsamen Favoriten. Im Rezeptbuch nach Favoriten oder unbewerteten Rezepten filtern. Die Bewertungsgewichtung berücksichtigt weiterhin die beteiligten Personen.",
      "Der Algorithmus bestimmt zuerst die Zielmahlzeiten und schützt Fixierungen, Ereignisse, benannte und zusammengesetzte Mahlzeiten, Reste sowie Vorratsreservierungen. Danach kommen Mahlzeitenart, Saison, Anwesenheit und die Frühstücksregel.",
      "Passende Rezepte mit Abstand zur letzten Planung werden bevorzugt. Bei kleinem Bestand wird der Wiederholungswunsch gelockert. Danach beeinflussen bewertete und manuell bevorzugte Rezepte, Bewertungen, Zeit, Vorräte, optionale Ernährungsorientierung und frische Zutaten die gewichtete Zufallsauswahl.",
      "Sortiere das Rezeptbuch nach selten/nie geplant, zuletzt geplant oder häufig geplant. In der Rezeptstatistik siehst du vergangene und anstehende Einträge – keine Aussage über tatsächlichen Verzehr."
    ],
    "tab": "settings"
  },
  {
    "title": "Vorkochen und Reste über den Folgetag",
    "intro": "Einmal kochen, mehrere Portionen planen. Lagerfähigkeit und Transport musst du selbst beurteilen.",
    "steps": [
      "Im Mahlzeiteneditor die gesamte Kochmenge erfassen. Am Folgetag im Editor Restemahlzeit aus früherer Mahlzeit wählen. Das ursprüngliche Rezept wird übernommen, nur die Quelle erzeugt Zutatenbedarf.",
      "Im Würfeldialog „Geplante freie Reste vom Vortag verwenden“ aktivieren, um vorhandene freie Portionen automatisch einzusetzen. Mit „Beim neuen Kochen gleich Portionen für den Folgetag einplanen“ kann eine neu gewürfelte Kochmahlzeit für den folgenden Tag verknüpft werden; die Kochmenge steigt über die geplante Resteverknüpfung.",
      "Reste werden nur in geeignete freie, nicht neu zu kochende Mahlzeiten eingeplant. Für unterwegs muss das Rezept To-go oder ausdrücklich als mitnehmbarer Rest markiert sein. Vorhandene verknüpfte Reste werden beim erneuten Würfeln geschützt.",
      "Eine Vorratscharge ist etwas anderes: bereits zubereitete oder ausdrücklich geplante Portionen, die unabhängig von der ursprünglichen Mahlzeit im Vorräte-Tab verwaltet werden."
    ],
    "tab": "week"
  },
  {
    "title": "Tatsächliche Reste: Reis, Zutaten und fertige Mahlzeiten",
    "intro": "Reste nach dem Essen erfassen und direkt die nächste passende Mahlzeit umplanen – auch über den Sonntag hinaus.",
    "steps": [
      "Im Wochenplan oder in der Tagesansicht bei der Ursprungsmahlzeit auf Reste übrig tippen. Fertiges Gericht wählen, wenn noch vollständige Rezeptportionen vorhanden sind; Einzelne Zutat für Reis, Kartoffeln, Beilagen oder andere Mengen.",
      "Beispiel: Reis, 250 g, Zustand Gekocht/zubereitet, Lagerort und optional ein selbst geprüftes Lagerdatum bis eingeben. Speichern & einplanen. Der Restbestand wird getrennt von Rohwaren gespeichert; die ursprüngliche Mahlzeit und ihr Einkauf bleiben unverändert.",
      "Zieltag (standardmäßig Folgetag) und Mahlzeit wählen. Bei Zutaten Alle planbaren Rezepte oder Nur Favoriten auswählen. Passende Rezepte suchen. Namensübereinstimmungen werden nach vorhandener Planung, passendem Zustand und Bewertung geordnet; Anwesenheit, Saison und Kochlimit bleiben maßgeblich.",
      "Hat ein ausgewähltes Rezept für die mitessenden Personen 400 g ausdrücklich gekochten Reis, werden 250 g eingesetzt und 150 g bleiben zusätzlich zuzubereiten. Menge bei Bedarf anpassen. Ist im Rezept nur Reis oder Trockenreis angegeben, wird nichts automatisch umgerechnet: selbst geprüfte Anrechnung in der Rezept-Einheit eingeben und bestätigen.",
      "Bei fertigen Gerichten übernimmt der Dialog das tatsächliche Gericht und die vorhandenen Portionen. Bei einer übrigen von zwei benötigten Portionen fällt nur eine Portion als neuer Zutatenbedarf an. Vorhandenes einfaches Abendessen bewusst bestätigen oder anderes Zeitfenster wählen. Fixierte, benannte und bereits verknüpfte Mahlzeiten bleiben geschützt.",
      "Eignung, Transport und Lagerfähigkeit für den Zieltag selbst prüfen und bestätigen. Der Rest wird reserviert, nicht sofort als verbraucht gebucht. Am Zieltag in der Mahlzeit Verbrauch bestätigen oder die Reservierung lösen. Unter Vorräte → Zutatenreste bzw. Vorbereitete Portionen später einplanen. Gegenwärtig ist ein Zutatenrest je Zielmahlzeit verknüpfbar."
    ],
    "tab": "week"
  },
  {
    "title": "Wochenplan vollständig neu planen",
    "intro": "Woche leeren entfernt ausschließlich die gewünschte Planung, nicht den Rezeptbestand.",
    "steps": [
      "Zur gewünschten Kalenderwoche wechseln und oben neben Woche würfeln auf Woche leeren klicken.",
      "Wahlweise auch fixierte Mahlzeiten und Ereignisse/Platzhalter leeren. Vorschau prüfen zeigt die Anzahl sowie die gelöschten und geschützten Einträge.",
      "Bestätigen und Woche jetzt leeren. Anwesenheit, Essens-Teilnahme, Tagesnotizen samt Rezepten, Vorratsmengen und manuelle Einkäufe bleiben bestehen; freie Reservierungen werden freigegeben. Bereits gebuchter Verbrauch und Quellen erhaltener Restemahlzeiten bleiben geschützt.",
      "Woche würfeln oder neu manuell planen. Automatische Wiederholungen dieser Woche werden nicht sofort wieder eingetragen; über Vorlagen & Wiederholungen können sie erneut bewusst übernommen werden. Andere Wochen bleiben unverändert."
    ],
    "tab": "week"
  },
  {
    "title": "Direkt im Wochenplan: Favoriten und Vorräte",
    "intro": "Unter dem Wochenplan mit dem bevorzugten Rezeptbestand und vorhandenen Resten arbeiten.",
    "steps": [
      "Neben Rezeptbuch im Bereich Aus dem Rezeptbestand planen Alle Rezepte, Favoriten oder Ohne Bewertung wählen. Favorit bedeutet mindestens eine persönliche Bewertung von 1–5 Sternen. Der Filter gilt für sämtliche Kategorien, wird in diesem Browser gemerkt und beeinflusst den Würfelmodus oder das Rezeptbuch nicht.",
      "Aus dem Vorrat planen zeigt freie, tatsächlich vorhandene fertige Gerichte und Zutatenreste, deren eingetragene Daten in die gewählte Woche passen. Vollständig reservierte, nur geplante oder nicht in dieser Woche verfügbare Bestände bleiben in der Vorräte-Verwaltung. Vorbereitungsrezepte wie Brot weiterhin über den Mahlzeiteneditor verknüpfen.",
      "Beispiel: Zwei übrige Pizzaportionen am Sonntag über Reste übrig erfassen und Später einplanen wählen. In die nächste Woche wechseln und die Pizza direkt aus dem Vorrat auf das gewünschte Abendessen ziehen oder antippen. Bei Drag-and-drop ist die Zielmahlzeit vorausgewählt.",
      "Zielmahlzeit prüfen, Eignung bestätigen, bei Zutaten ein passendes Rezept auswählen und Rest & Mahlzeit einplanen. Nur freie Mengen werden reserviert, fixierte Mahlzeiten nicht überschrieben; keine automatische Haltbarkeitsbestimmung. Entnahme bzw. Verbrauch erst bei tatsächlicher Verwendung bestätigen."
    ],
    "tab": "week"
  },
  {
    "title": "Gefrierschrank, Brot und vorbereitete Portionen",
    "intro": "Portionen reservieren, nicht automatisch als gegessen abbuchen. Eine Charge kann über Wochen verteilt werden.",
    "steps": [
      "Vorräte → Vorbereitete Portionen → Charge hinzufügen. Rezept, Menge in Rezeptportionen, Lagerort, Bereitschaftsdatum und optional selbst festgelegtes Lagerdatum setzen. Keine automatische Haltbarkeitsberechnung.",
      "Im Mahlzeiteneditor die Charge wählen; ihr Rezept wird ergänzt. Es können weitere Rezepte ausgewählt werden. Nur reservierte Portionen des Chargenrezepts fehlen beim Einkauf; nicht abgedeckte Portionen und andere Rezepte bleiben im Bedarf.",
      "Unter Woche würfeln „Vorbereitete Portionen & verknüpfte Beilagen verwenden“ aktivieren. Vorbereitete Hauptgerichte werden für geeignete freie Felder berücksichtigt; Backrezepte bleiben als Einzelmahlzeit ausgeschlossen.",
      "Beispiel Brot: Mittwoch in Tagesnotiz Brot verknüpfen, Menge und Einkauf speichern. Rezept der Notiz öffnen → Als Charge vorbereiten. Portionen und Bereit-ab-Datum eintragen. Die Zutaten bleiben nur bei der Vorbereitung im Einkauf. Für ein Brotzeit-Rezept ohne Brot im Zutaten-/Nährwertbestand das Brot als vorbereitete Beilage auswählen und mitnehmbar markieren. Falls eine Charge verfügbar ist, wird sie beim Würfeln zusammen mit der Brotzeit reserviert.",
      "Reservierungen verringern den freien Bestand über alle Wochen, aber nicht die erfasste Menge. Nach der Zubereitung den Haken „Noch nicht zubereitet“ entfernen. Nach tatsächlicher Entnahme in der Mahlzeit „Entnahme bestätigen“ drücken; Fehler können zurückgebucht werden. Bei geändertem Bedarf erscheint ein Hinweis, die Reservierung zu prüfen.",
      "Bestehende Chargen mit Reservierungen können nicht einfach gelöscht oder umgewidmet werden. Die Mahlzeiten vorher lösen; bestätigte Entnahmen bleiben dokumentiert."
    ],
    "tab": "pantry"
  },
  {
    "title": "Einkaufsoptimierung und Verbrauchsbuchung",
    "intro": "Mengen zusammenfassen, möglichst wenige angebrochene frische Produkte und bewusste Bestandsführung.",
    "steps": [
      "Im Zahnrad „Überschneidende frische Zutaten bevorzugen“ aktivieren oder im Würfeldialog für den aktuellen Lauf wählen. Rezepte mit gemeinsamen frischen Zutaten in einem Planungsabstand von bis zu drei Tagen erhalten zusätzliches Gewicht. Es werden keine Packungsgrößen oder Haltbarkeiten geraten.",
      "Die Einkaufsliste fasst gleiche Zutaten in kompatiblen Einheiten zusammen, zeigt Quellen und berücksichtigt gemessene Vorräte und Mindestreserve. Bei einem erfassten Lagerdatum vor einer späteren geplanten Nutzung wird der Bestand zur Prüfung markiert.",
      "Vorräte → Verbrauch buchen: eine tatsächlich entnommene Menge in der gespeicherten Einheit bestätigen. Einkauf und Planung ändern den Mengenbestand nicht automatisch. Bestände und Datum nach Kauf oder Verbrauch weiter pflegen.",
      "Bei vorbereiteten Portionen erfolgt die Buchung in der verknüpften Mahlzeit; Zutaten der vorbereiteten Charge nicht nochmals als Rohvorrat abziehen."
    ],
    "tab": "shopping"
  },
  {
    "title": "Kochmodus und Timer",
    "intro": "Rezepte beim Kochen direkt im Dashboard benutzen.",
    "steps": [
      "Einen Rezeptnamen anklicken und Kochmodus öffnen. Portionen anpassen, Zutaten abhaken und die Zubereitungsschritte nacheinander lesen.",
      "Über den Timer im Kochmodus oder das Uhrsymbol oben einen oder mehrere Küchentimer starten. Dauer, Name und optional Handy-Empfänger wählen.",
      "Timer laufen serverseitig weiter, auch wenn der Browser geschlossen bzw. HA neu gestartet wird. Timer lassen sich stoppen oder löschen. Zutatenhaken und Kochschritte gelten für die aktuelle Kochansicht.",
      "Soweit der Browser Wake-Lock unterstützt, bleibt der Bildschirm im Kochmodus aktiv; dies ist nicht auf allen Geräten garantiert."
    ],
    "tab": "recipes"
  },
  {
    "title": "Wochenvorlagen und wiederkehrende Mahlzeiten",
    "intro": "Wiederkehrende Routinen speichern, ohne bestehende Pläne zu überschreiben.",
    "steps": [
      "Im Wochenplan Vorlagen & Wiederholungen öffnen. Aktuelle Woche als Vorlage speichern und benennen. Vorlagen enthalten Mahlzeiten, Titel, Rezepte und Fixierungen, nicht die persönlichen Anwesenheiten oder Tagesnotizen.",
      "In der Zielwoche Vorlage anwenden. Nur geeignete freie Zellen werden gefüllt; archivierte bzw. gelöschte Rezepte werden übersprungen.",
      "Wiederkehrende Mahlzeit anlegen: Wochentag, Mahlzeit, Rezept, Portionen, Start und Intervall (1–12 Wochen) wählen. Automatische Übernahme pro Regel aktivieren oder manuell anwenden.",
      "Bereits belegte Zellen und strenge Saisonregeln werden berücksichtigt. Eine gelöschte automatisch erzeugte Mahlzeit wird nicht bei jedem Abruf erneut angelegt."
    ],
    "tab": "week"
  },
  {
    "title": "Einkaufsliste: Bedarf zusammenfassen",
    "intro": "Alle geplanten Zutaten werden für den Wochen-Einkauf gesammelt.",
    "steps": [
      "Einkaufsliste öffnen. Der Bedarf ergibt sich aus geplanten Rezepten, tatsächlichen Essensportionen, Kochmengen und Vorbereitungsrezepten mit aktivem Einkaufs-Haken.",
      "Gleiche Produkte werden zusammengefasst, kompatible Einheiten (g/kg, ml/l) addiert. Unterschiedliche Sorten oder nicht umrechenbare Einheiten bleiben getrennt. Unbekannte Mengen erscheinen als nach Bedarf.",
      "Produkte nach Warengruppe, Alphabet oder Einkaufsort sortieren und filtern. Über den Stift Produktgruppe, Anzeigenamen, Einkaufsort, Synonyme und Grundvorrat pflegen.",
      "Grundvorräte wie Salz, Mehl, Öl und Reis werden als vorhanden vorgeschlagen. Andere Produkte stehen unter Muss gekauft werden. Vorhanden oder Gekauft setzen; auf Einkaufsliste bringt einen Eintrag zurück.",
      "Produkt hinzufügen erlaubt eigene Einkäufe unabhängig von Rezepten. Offenen Einkauf kopieren übernimmt die offenen Produkte der ausgewählten Gruppen. Die HA-To-do-Liste ist ebenfalls verfügbar.",
      "Wurden die Wochenpläne nach dem Abhaken geändert, den neuen Bedarf kontrollieren. Einkaufsstatus gilt je Kalenderwoche, nicht als echte Verbrauchsbuchung."
    ],
    "tab": "shopping"
  },
  {
    "title": "Vorräte: Bestand und Mindestreserve",
    "intro": "Pflege nur die Mengen, die du wirklich erfassen möchtest.",
    "steps": [
      "Vorräte → Produkt hinzufügen oder vorhandenes Produkt bearbeiten. Status ausreichend, knapp, leer oder unbekannt setzen.",
      "Optional Menge, Einheit, Mindestreserve und MHD erfassen. Bei kompatiblen Mengen wird die fehlende Einkaufsmenge aus Wochenbedarf plus Reserve abzüglich Bestand errechnet.",
      "Knapp markierte Produkte können auch ohne eingeplantes Rezept auf der Einkaufsliste erscheinen. Bestand und MHD werden nicht automatisch durch Kochen oder Einkaufen aktualisiert.",
      "Mengen und Status nach dem Einkauf oder Kochen bei Bedarf korrigieren. MHD beachten; das Dashboard beurteilt keine Lebensmittelsicherheit."
    ],
    "tab": "pantry"
  },
  {
    "title": "Anwesenheit: Dienstplan importieren",
    "intro": "Mehrere Wochen für eine Person übersichtlich anlegen.",
    "steps": [
      "Dienstplan-Foto in einem separaten Chat mit der Anwesenheitsimport-Startanweisung und eigenen Schichtregeln auswerten. Nur bekannte Anwesenheit übernehmen; unklare Tage oder Schichten klären.",
      "In Anwesenheit → Anwesenheits-JSON öffnen die erzeugte Datei auswählen. Zielperson, Datumsbereich und Tagesvorschau prüfen. Anwesenheit übernehmen bestätigt den Import für bis zu 90 Tage.",
      "JSON-Boolesche Werte true/false stehen ausschließlich für zu Hause/unterwegs. Fehlende Mahlzeiten bleiben unverändert. Andere Personen und bestehende Mahlzeiten bleiben unberührt.",
      "Für Homeoffice, Urlaub oder ganztägige Reisen Person, Von/Bis-Datum und Zu Hause bzw. Unterwegs auswählen. Vorschau erstellen und bestätigen. Die Essensportionen zum Mitnehmen werden getrennt eingestellt."
    ],
    "tab": "attendance"
  },
  {
    "title": "Home-Assistant-Entitäten und Automationen",
    "intro": "Die Integration fügt native Entitäten automatisch hinzu.",
    "steps": [
      "Einstellungen → Geräte & Dienste → Essensplanung → Entitäten öffnen. Sensoren zeigen heutige Mahlzeiten, offene Einkäufe, Rezeptanzahl und laufende Timer. Der Vorbereitungssensor meldet eine fällige Tagesnotiz.",
      "calendar.essensplanung zeigt den Mahlzeiten- und Vorbereitungsplan. todo.essensplanung_einkaufsliste zeigt offene bzw. erledigte Einkaufsposten der aktuellen Woche. In HA können Einträge hinzugefügt und abgehakt werden.",
      "Unter Einstellungen → Automationen & Szenen eigene Automationen über den grafischen Editor erstellen, etwa eine Nachricht bei fälliger Vorbereitung. Entity-IDs können bei Namenskonflikten in HA abweichen.",
      "Handy-Dienste werden aus HA übernommen; die Integration installiert oder registriert keine Companion-App automatisch."
    ],
    "tab": "diagnostics"
  },
  {
    "title": "Diagnose, Datenschutz und Sicherung",
    "intro": "Überprüfe die lokale Datenbank und halte ein Backup vor.",
    "steps": [
      "Diagnose zeigt SQLite-Verfügbarkeit, Schema, Datenbankgröße, Journal-Dateien, Tabellengrößen und die letzten Ereignisse. Integrität prüfen führt eine lesende Schnellprüfung aus.",
      "Regelmäßige vollständige Home-Assistant-Backups inklusive essensplanung.sqlite3 erstellen. Für eine separate DB-Kopie HA stoppen oder ein konsistentes SQLite-Backup verwenden. Rezept-JSON allein enthält keine Wochenpläne oder Haushaltsdaten.",
      "Bei Startproblemen unter Einstellungen → Geräte & Dienste die Integration prüfen und HA-Systemprotokolle ansehen. Browser oder Companion-App bei einem Update neu laden. Keine DB löschen, wenn die Ansicht nicht erreichbar ist.",
      "Alle angemeldeten HA-Nutzer mit Panel-Zugriff können die gemeinsame Planung bearbeiten. SQLite liegt lokal außerhalb des www-Verzeichnisses. Die Diagnose ist kein SQL-Editor und verändert keine Daten.",
      "Fehler über GitHub Issues melden. Nur bereinigte Logs teilen, keine privaten Rezepte, Dienstpläne, Datenbanken, Tokens oder Zugangsdaten."
    ],
    "tab": "diagnostics"
  }
];
  const CSS = `
    .nutrition-panel,.prepared-panel{margin:18px 0;padding:16px;border:1px solid var(--divider-color,#d6ddd8);border-radius:12px;background:var(--card-background-color,#fff)}
    .nutrition-panel summary{cursor:pointer;font-weight:650}.nutrition-grid{display:grid;grid-template-columns:repeat(7,minmax(120px,1fr));gap:7px;overflow:auto;margin-top:12px}
    .nutrition-day{padding:10px;border:1px solid var(--divider-color,#d6ddd8);border-radius:8px;min-width:120px}.nutrition-day strong{font-size:15px;display:block;margin:4px 0}.nutrition-day small{display:block;color:var(--secondary-text-color,#68746e);line-height:1.55}.nutrition-person{margin:15px 0}.nutrition-person h3{margin:0 0 4px}.nutrition-reference{font-size:12px;color:var(--secondary-text-color,#68746e)}
    .planning-budgets{display:grid;grid-template-columns:repeat(auto-fit,minmax(82px,1fr));gap:8px}.planning-budgets input{width:100%}.prepared-panel .list-card{margin-top:8px}.batch-label{display:block;color:var(--ep-accent);font-size:12px;font-weight:600}.prepared-panel .row{flex-wrap:wrap}

    :host{display:block;width:100%;height:100%;min-width:0;min-height:0;overflow:auto;background:var(--primary-background-color,#f3f6f4);color:var(--primary-text-color,#202c29);--ep-accent:#32866c;--ep-green:#32866c;--ep-amber:#b67a23;--ep-red:#b95858;--ep-border:var(--divider-color,#dce5e1);--ep-soft:var(--secondary-background-color,#f3f6f4);--ep-card:var(--card-background-color,#fff);font-family:var(--paper-font-body1_-_font-family,inherit)}
    *{box-sizing:border-box}[hidden]{display:none!important}.panel-page{width:100%;min-height:100%;padding:24px clamp(16px,2.4vw,36px) 28px;background:var(--primary-background-color,#f3f6f4);min-width:0}.panel-menu{border:0!important;background:transparent!important;padding:8px;min-width:40px;height:40px}.panel-menu ha-icon{--mdc-icon-size:24px}.stat,.recipe-card,.scroll,.shoprow{background:var(--ep-card)}ha-icon{--mdc-icon-size:19px;vertical-align:middle;flex-shrink:0}button,input,textarea,select{font:inherit;color:inherit}button{cursor:pointer;background:var(--ep-card);border:1px solid var(--ep-border);border-radius:10px;padding:9px 13px;display:inline-flex;align-items:center;justify-content:center;gap:7px;line-height:1.2;font-weight:550;min-height:36px}button:hover{border-color:var(--ep-accent);color:var(--ep-accent)}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:2px solid var(--ep-accent);outline-offset:2px}button.primary{color:#fff;background:var(--ep-accent);border-color:var(--ep-accent)}button.small{font-size:12px;padding:6px 9px;min-height:32px}button.bare{background:transparent;border-color:transparent;padding:5px 8px}button.danger{color:var(--ep-red)}button:disabled{opacity:.55;cursor:wait}h1,h2,h3,p{margin:0}h1{font-size:27px;font-weight:700;letter-spacing:-.7px}h2{font-size:19px;letter-spacing:-.2px}h3{font-size:14px}small,.sub,.muted{color:var(--secondary-text-color,#697871);font-size:12px;line-height:1.45}.head,.row{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.head{justify-content:space-between;margin-bottom:20px}.brand{display:flex;gap:12px;align-items:center;min-width:0}.brand-icon{height:45px;width:45px;display:grid;place-items:center;background:color-mix(in srgb,var(--ep-accent) 15%,transparent);color:var(--ep-accent);border-radius:14px}.brand-icon ha-icon{--mdc-icon-size:26px}.nav{display:flex;align-items:center;gap:6px;flex-wrap:wrap}.range{text-align:center;min-width:145px}.range strong{font-size:17px}.tabs{display:flex;gap:6px;border-bottom:1px solid var(--ep-border);margin-bottom:20px;overflow-x:auto}.tabs button{border:0;background:transparent;border-radius:9px 9px 0 0;padding:13px 15px;white-space:nowrap;color:var(--secondary-text-color)}.tabs button.active{border-bottom:3px solid var(--ep-accent);color:var(--ep-accent);font-weight:700}.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:14px}.grow{flex:1}.legend{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:12px;color:var(--secondary-text-color)}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}.green{--state:var(--ep-green)}.amber{--state:var(--ep-amber)}.red{--state:var(--ep-red)}.dot{background:var(--state)}.scroll{overflow-x:auto;padding-bottom:8px;border:1px solid var(--ep-border);border-radius:14px}.week-table{border-collapse:separate;border-spacing:0;width:100%;min-width:1070px;table-layout:fixed}.week-table th,.week-table td{border-bottom:1px solid var(--ep-border);border-right:1px solid var(--ep-border);vertical-align:top;padding:7px}.week-table tr:last-child td,.week-table tr:last-child th{border-bottom:none}.week-table th:last-child,.week-table td:last-child{border-right:none}.week-table th:first-child{width:109px;position:sticky;left:0;z-index:1;background:var(--ep-card);text-align:left}.week-table thead th{border-bottom:4px solid var(--ep-accent)!important}.week-table .day-heading{vertical-align:middle;overflow-wrap:anywhere;font-size:12px}.week-table th.day{text-align:left;padding:10px;background:color-mix(in srgb,var(--state) 11%,var(--ep-card));border-top:4px solid var(--state)}.daytop{display:flex;justify-content:space-between;align-items:center}.daytop strong{font-size:16px}.today{box-shadow:inset 0 0 0 2px var(--ep-accent)}.status{font-size:11px;font-weight:650;color:var(--state);margin-top:5px}.presence{display:grid;gap:4px;margin-bottom:5px}.presence button{width:100%;min-height:34px;padding:4px 5px;font-size:13px;font-weight:600;gap:4px;justify-content:flex-start;border-radius:7px}.presence button ha-icon{--mdc-icon-size:16px}.presence button .person-name{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:1;text-align:left}.presence button .person-status{font-size:12px;flex-shrink:0}.presence .home{color:var(--ep-green);background:color-mix(in srgb,var(--ep-green) 11%,var(--ep-card));border-color:color-mix(in srgb,var(--ep-green) 35%,var(--ep-border))}.presence .away{color:var(--ep-red);background:color-mix(in srgb,var(--ep-red) 7%,var(--ep-card));border-color:color-mix(in srgb,var(--ep-red) 30%,var(--ep-border))}.presence .mixed{color:var(--ep-amber);background:var(--ep-card)}.day-presence{margin-top:7px}.day-presence button{min-height:30px;font-size:12px}.presence-help{margin:0 0 10px}.mealcell{border-top:2px solid color-mix(in srgb,var(--state) 50%,transparent)}.daynote{font-size:11px;display:block;width:100%;margin-top:5px;min-height:30px;text-align:left;background:transparent!important;border:0!important;padding:4px!important;justify-content:start!important;overflow-wrap:anywhere;white-space:normal}.mealcell{height:111px;padding:5px!important}.mealbox{display:flex;flex-direction:column;min-height:100px;border-radius:9px;border:1px solid var(--ep-border);padding:7px;background:var(--ep-soft);gap:4px;position:relative}.mealbox.empty{background:transparent;border-style:dashed;align-items:center;justify-content:center;color:var(--secondary-text-color)}.mealbox.off{opacity:.6;background:repeating-linear-gradient(135deg,transparent 0,transparent 9px,var(--ep-soft) 9px,var(--ep-soft) 18px)}.mealbox.over{outline:2px dashed var(--ep-accent);background:color-mix(in srgb,var(--ep-accent) 12%,var(--ep-card))}.mealbox .mealname{padding:0;text-align:left;border:0;background:transparent;font-size:13px;font-weight:650;line-height:1.3;display:block;min-height:25px;overflow-wrap:anywhere;justify-content:start}.mealbox .mealname:hover{text-decoration:underline}.mealbox .note{font-size:11px;overflow-wrap:anywhere;white-space:pre-wrap}.mealfoot{display:flex;justify-content:space-between;gap:3px;align-items:center;margin-top:auto}.mealfoot button{padding:4px;min-height:25px;border:0;background:transparent}.mealfoot ha-icon{--mdc-icon-size:16px}.lock{color:var(--ep-accent)}.cal{font-size:11px;color:var(--secondary-text-color)}.below{margin-top:20px}.pantry{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:12px}.recipe-col{border:1px solid var(--ep-border);background:var(--ep-soft);border-radius:13px;padding:12px;min-width:0}.recipe-col h3{display:flex;align-items:center;gap:7px;margin-bottom:10px}.chips{display:flex;flex-wrap:wrap;gap:7px}.chip{background:var(--ep-card);border:1px solid var(--ep-border);border-radius:9px;padding:8px 10px;display:flex;align-items:center;gap:5px;cursor:grab;font-size:12px;text-align:left;overflow-wrap:anywhere;min-width:0}.chip:hover{border-color:var(--ep-accent)}.chip:active{cursor:grabbing}.chip.selected{border:2px solid var(--ep-accent)}.pickbar{display:flex;align-items:center;justify-content:space-between;padding:9px 12px;border-radius:9px;background:color-mix(in srgb,var(--ep-accent) 14%,var(--ep-card));margin:10px 0;color:var(--ep-accent);gap:8px}.recipegrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(225px,1fr));gap:12px}.recipe-card{border:1px solid var(--ep-border);border-radius:14px;padding:15px;display:flex;flex-direction:column;gap:10px}.recipe-card .titlebtn{border:0;padding:0;min-height:0;justify-content:start;text-align:left;background:transparent;font-size:16px;overflow-wrap:anywhere;font-weight:700}.tag{display:inline-flex;align-items:center;border-radius:20px;background:var(--ep-soft);padding:4px 8px;font-size:11px;margin:2px 3px 2px 0}.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-bottom:18px}.stat{border:1px solid var(--ep-border);border-radius:13px;padding:13px}.stat strong{font-size:23px;display:block;font-weight:700;color:var(--ep-accent)}.shoplist{display:grid;gap:0;max-width:760px}.shoprow{display:flex;align-items:center;gap:10px;padding:11px 5px;border-bottom:1px solid var(--ep-border);font-size:14px}.shoprow input{accent-color:var(--ep-accent)}.shoprow strong{margin-left:auto;font-size:13px}.shoprow.done span{text-decoration:line-through;color:var(--secondary-text-color)}.warning{border:1px solid color-mix(in srgb,var(--ep-amber) 45%,transparent);padding:12px;border-radius:10px;margin-top:16px;background:color-mix(in srgb,var(--ep-amber) 8%,var(--ep-card));font-size:13px}.statusline{margin:8px 0;font-size:13px;color:var(--ep-accent);min-height:16px;white-space:pre-wrap}.statusline.error,.err{color:var(--ep-red);font-size:13px}.loading{padding:32px;text-align:center}.formfield{display:grid;gap:6px;margin:12px 0;font-size:13px;font-weight:600}.formfield input,.formfield select,.formfield textarea,.search{width:100%;border:1px solid var(--ep-border);background:var(--ep-card);padding:10px;border-radius:8px;min-width:0;font-size:14px}.formfield textarea{min-height:80px;resize:vertical;font-weight:400}.formfield input[type=checkbox]{width:auto}.checks{display:flex;flex-wrap:wrap;gap:12px}.checks label{display:flex;align-items:center;gap:5px;font-size:13px}.checks input{accent-color:var(--ep-accent)}.formgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.dialog{width:min(590px,calc(100vw - 24px));max-height:88vh;overflow:auto;background:var(--ep-card);color:var(--primary-text-color);border:1px solid var(--ep-border);border-radius:17px;padding:22px;box-shadow:0 12px 50px #0005}.dialog::backdrop{background:#101b1980}.dialoghead{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:5px}.dialogfooter{display:flex;gap:8px;justify-content:flex-end;align-items:center;flex-wrap:wrap;margin-top:18px;border-top:1px solid var(--ep-border);padding-top:14px}.detailrow{display:flex;justify-content:space-between;gap:8px;padding:8px 0;border-bottom:1px solid var(--ep-border);font-size:14px}.instructions{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.5;font-size:14px}.photo{width:100%;max-height:350px;object-fit:contain;background:var(--ep-soft);border-radius:9px;margin:10px 0}.drop-photo{border:2px dashed var(--ep-border);border-radius:10px;padding:14px;text-align:center;background:var(--ep-soft);cursor:pointer}.drop-photo.over{border-color:var(--ep-accent)}.history{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}.history .tag{font-size:11px}a{color:var(--ep-accent)}.emptytext{color:var(--secondary-text-color);font-size:13px;padding:10px 0}.diag-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:14px 0}.diag-grid section,.diag-logs{border:1px solid var(--ep-border);border-radius:13px;background:var(--ep-card);padding:14px;min-width:0}.diag-grid h3,.diag-logs h3{margin-bottom:8px}.diag-status{font-weight:700;color:var(--ep-green)}.diag-status.error{color:var(--ep-red)}.diag-events{max-height:350px;overflow:auto}.diag-event{display:grid;grid-template-columns:150px 65px minmax(0,1fr);gap:8px;padding:8px 0;border-bottom:1px solid var(--ep-border);font-size:12px;overflow-wrap:anywhere}.diag-event .error{color:var(--ep-red)}.diag-event .warning-level{color:var(--ep-amber)}.selection-list{display:grid;gap:6px;max-height:42vh;overflow:auto;padding:6px 0}.selection-list label{display:flex;align-items:center;gap:8px;overflow-wrap:anywhere}.selection-list input{accent-color:var(--ep-accent)}@media(max-width:550px){.diag-event{grid-template-columns:1fr 65px}.diag-event span:last-child{grid-column:1/-1}}.mealbox.event{background:color-mix(in srgb,var(--ep-amber) 11%,var(--ep-card));border:1px dashed var(--ep-amber);opacity:1}.event-tag{display:inline-flex;align-items:center;gap:4px;font-size:11px;color:var(--ep-amber);font-weight:650}.linked-recipes{display:grid;gap:3px}.linked-recipes button,.note-link{justify-content:flex-start;text-align:left;overflow-wrap:anywhere;white-space:normal;min-height:26px;font-size:11px;padding:4px 5px;width:100%;border-radius:6px;background:var(--ep-card)}.note-link{margin-top:4px;color:var(--ep-accent)}.linked-recipes button ha-icon,.note-link ha-icon{--mdc-icon-size:14px}.meal-options{border:0;padding:0;margin:0;min-width:0}.recipe-choice{padding:5px 0;border-bottom:1px solid var(--ep-border)}.recipe-choice .sub{display:block}.note-options{display:flex;gap:12px;flex-wrap:wrap;align-items:center;padding:6px 0 6px 23px}.note-options input[type=number]{width:75px;padding:6px;border:1px solid var(--ep-border);border-radius:6px;background:var(--ep-card)}.attendance-page{max-width:1050px}.attendance-sections{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:12px;margin:12px 0}.attendance-section{border:1px solid var(--ep-border);border-radius:13px;background:var(--ep-card);padding:16px;min-width:0}.preview-table{width:100%;border-collapse:collapse;min-width:510px;font-size:13px}.preview-table th,.preview-table td{text-align:center;padding:8px;border-bottom:1px solid var(--ep-border)}.preview-table td:first-child,.preview-table th:first-child{text-align:left}.preview-table .home{color:var(--ep-green)}.preview-table .away{color:var(--ep-red)}.preview-table .unchanged{color:var(--secondary-text-color)}.shop-page{max-width:1100px}.shop-section{margin:18px 0}.shop-group{border:1px solid var(--ep-border);border-radius:11px;padding:12px;margin:9px 0;background:var(--ep-card)}.shop-group h3{margin:0 0 6px;font-size:14px}.shop-item{display:flex;align-items:center;gap:8px;flex-wrap:wrap;border-bottom:1px solid var(--ep-border);padding:9px 0}.shop-item:last-child{border-bottom:0}.shop-item .shop-name{flex:1;min-width:120px;font-size:14px;overflow-wrap:anywhere}.shop-item.done .shop-name{text-decoration:line-through;color:var(--secondary-text-color)}.shop-item .qty{font-weight:650;font-size:13px;margin-left:auto;text-align:right}.shop-item .stock-badge{font-size:10px;color:var(--ep-accent);display:block}.shop-item .shop-actions{display:flex;gap:3px;flex-wrap:wrap;justify-content:flex-end}.shop-item .shop-actions button{min-height:28px;padding:4px 7px;font-size:11px}.shop-filters{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0}.shop-filters select{padding:7px;max-width:100%;background:var(--ep-card);border:1px solid var(--ep-border);border-radius:7px}.person-editor{border:1px solid var(--ep-border);border-radius:10px;padding:10px;margin:10px 0}.season-months{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:9px 0}.season-months label{display:flex;align-items:center;gap:4px;font-size:12px}.reminder-options{border:0;margin:0;padding:0;min-width:0}.footer{margin-top:18px;font-size:11px;color:var(--secondary-text-color)}@media(max-width:700px){.panel-page{padding:13px 10px 24px}.head{gap:14px}.brand-icon{height:38px;width:38px}h1{font-size:22px}.nav{width:100%;justify-content:center}.pantry{grid-template-columns:1fr}.stat{padding:9px}.stat strong{font-size:18px}.tabs button{padding:10px}.formgrid{grid-template-columns:1fr}.week-table th:first-child{width:88px}.dialog{padding:15px}.recipegrid{grid-template-columns:1fr 1fr}.recipe-card{padding:10px}.recipe-card .titlebtn{font-size:14px}}
   .meal-type-tag{display:inline-flex;align-items:center;gap:4px;font-size:11px;font-weight:600;line-height:1.35;color:var(--secondary-text-color);align-self:flex-start;border-radius:5px;padding:2px 5px;background:var(--ep-soft)}.meal-type-tag ha-icon{--mdc-icon-size:13px}.meal-type-tag.type-cook{color:var(--ep-accent)}.meal-type-tag.type-to_go{color:var(--ep-accent)}.plan-conflict{display:inline-block;font-size:11px;color:var(--warning-color,#b98131);padding:3px 0}.pantry.plan-recipe-bank{grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}.recipe-col small{display:block;color:var(--secondary-text-color);margin-bottom:6px}
   .today-page,.pantry-page{max-width:1000px}.today-meal{border:1px solid var(--ep-border);border-radius:13px;background:var(--ep-card);padding:16px;margin:12px 0}.today-meal .row{margin-top:8px}.cook-step{background:var(--ep-soft);padding:16px;border-radius:10px;font-size:18px;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere;min-height:110px}.cook-check{display:flex;gap:8px;align-items:center;padding:8px 0;border-bottom:1px solid var(--ep-border)}.cook-check.done{text-decoration:line-through;color:var(--secondary-text-color)}.timer-row{border-bottom:1px solid var(--ep-border);padding:10px 0}.timer-clock{font-variant-numeric:tabular-nums;font-weight:700;color:var(--ep-accent)}.recipe-info{display:flex;gap:6px;flex-wrap:wrap}.list-card{border:1px solid var(--ep-border);border-radius:10px;background:var(--ep-card);margin:9px 0;padding:12px}.source-list{font-size:11px;color:var(--secondary-text-color);margin:4px 0;overflow-wrap:anywhere}.packed-indicator{font-size:11px;color:var(--ep-accent);margin-bottom:3px}.shop-item{align-items:flex-start}.shop-item .shop-name{min-width:160px}.shop-actions{display:flex;flex-wrap:wrap;gap:5px}.formfield input[type=checkbox]{width:auto}.timer-form{margin:12px 0;padding:12px;border:1px solid var(--ep-border);border-radius:10px}.cook-dialog{width:min(780px,calc(100vw - 24px))}.shop-name small{display:block}.week-table .mealbox.off{opacity:.7}.header-actions{display:flex;gap:6px;flex-wrap:wrap}@media(max-width:600px){.today-meal{padding:12px}.shop-item .qty{margin-left:0}.shop-actions{width:100%}.shop-item .shop-name{flex:1}.dialog{padding:14px}.formgrid{grid-template-columns:1fr}.cook-step{font-size:17px}}
    .leftover-quick{font-size:11px;padding:3px 6px;min-height:24px;color:var(--ep-accent);align-self:flex-start;border-radius:6px}.leftover-quick ha-icon{--mdc-icon-size:14px}.leftover-badge{display:flex;flex-direction:column;gap:4px;padding:5px 7px;background:var(--ep-soft);border-radius:7px;color:var(--ep-accent);font-size:12px}.leftover-badge small{color:var(--secondary-text-color);font-size:11px}.leftover-choices button{width:100%;display:flex;flex-direction:column;align-items:flex-start;text-align:left;margin-bottom:4px}.leftover-choices small{opacity:.9}.leftover-choices .primary small{color:inherit}
    .recipe-view-toggle{display:inline-flex;gap:4px;flex-shrink:0}.recipe-view-toggle button{padding:8px 10px}.recipe-list-scroll{overflow:auto;max-height:70vh;background:var(--ep-card);border:1px solid var(--ep-border);border-radius:12px}.recipe-list{width:100%;border-collapse:separate;border-spacing:0;text-align:left;min-width:790px;font-size:13px}.recipe-list th,.recipe-list td{padding:9px 12px;border-bottom:1px solid var(--ep-border);vertical-align:middle}.recipe-list th{position:sticky;top:0;background:var(--ep-soft);z-index:1;white-space:nowrap;font-size:12px}.recipe-list tr:last-child td{border-bottom:0}.recipe-list tbody tr:hover{background:var(--ep-soft)}.recipe-list .titlebtn{text-align:left;white-space:normal;overflow-wrap:anywhere;justify-content:flex-start}.recipe-list td:nth-child(4),.recipe-list td:nth-child(5){white-space:nowrap}.recipe-list-actions{display:flex;gap:3px;white-space:nowrap}.recipe-list-actions button{padding:6px;min-width:30px}
    .bank-heading{flex-wrap:wrap;gap:8px}.bank-heading h2{margin:0}.bank-filter{display:flex;align-items:center;gap:8px;color:var(--secondary-text-color);font-size:13px}.bank-filter select{width:auto;min-width:145px}.stock-bank{margin:18px 0}.stock-bank-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:10px}.stock-bank-card{display:flex;align-items:center;gap:10px;text-align:left;white-space:normal;min-width:0;background:var(--ep-card);padding:12px;border:1px solid var(--ep-border);border-radius:10px;cursor:grab}.stock-bank-card:hover{border-color:var(--ep-accent)}.stock-card-icon{color:var(--ep-accent);flex:none}.stock-card-body{display:flex;flex-direction:column;gap:3px;min-width:0;flex:1;overflow-wrap:anywhere}.stock-card-body small{color:var(--secondary-text-color);font-size:11px}.stock-card-drag{color:var(--secondary-text-color);flex:none}.stock-bank-grid .emptytext{grid-column:1/-1;margin:4px 0}.stock-bank-card:active{cursor:grabbing}@media(max-width:600px){.bank-heading h2{flex-basis:100%}.bank-heading .grow{display:none}.bank-filter{flex:1}.stock-bank-grid{grid-template-columns:1fr}}
    .help-page{max-width:1020px;margin:0 auto}.help-intro{padding:22px;border:1px solid var(--ep-border);border-radius:14px;background:var(--ep-card);margin-bottom:16px}.help-intro h2{margin:0 0 8px;font-size:23px}.help-intro p{line-height:1.55;margin:0 0 14px;color:var(--secondary-text-color)}.help-actions{display:flex;align-items:center;gap:14px;flex-wrap:wrap}.help-actions a{color:var(--primary-text-color);font-weight:600;text-decoration:underline;text-underline-offset:3px}.help-sections{display:grid;gap:10px}.help-section{background:var(--ep-card);border:1px solid var(--ep-border);border-radius:12px;padding:0 16px 14px}.help-section:not([open]){padding-bottom:0}.help-section summary{cursor:pointer;list-style:none;padding:17px 0;display:flex;justify-content:space-between;align-items:center;gap:12px;font-weight:650;font-size:15px}.help-section summary::-webkit-details-marker{display:none}.help-section[open] summary{border-bottom:1px solid var(--ep-border)}.help-section[open] summary ha-icon{transform:rotate(180deg)}.help-lead{font-weight:600;margin:14px 0 10px}.help-section ol{padding-left:22px;margin-top:8px;line-height:1.6}.help-section li{padding-left:4px;margin:8px 0;overflow-wrap:anywhere}.help-section .small{margin-top:5px}@media(max-width:600px){.help-intro{padding:16px}.help-intro h2{font-size:20px}.help-section{padding-inline:13px}}
`;
  class EssensplanungPanel extends HTMLElement {
    constructor(){
      super();this.attachShadow({mode:'open'}); this.week=monday();this.tab='week';this.data=null;this.busy=false;this.checked=new Set();this.pick=null;this.search='';this.category='all';this.favoriteFilter='all';this.bankFilter='all';try{const saved=window.localStorage.getItem('essensplanung.week.recipeFilter');if(['all','rated','unrated'].includes(saved))this.bankFilter=saved;}catch{}this.recipePool='all';this.recipeView='cards';this.addedFilter='all';this.showArchived=false;this._editor=null;this.diagnostics=null;this.integrityCheck=null;this.attendancePreview=null;this.shopFilter='all';this.shopSort='category';this.notifyDevices=[];this.recipeLabel='all';this.mealTypeFilter='all';this.selectedDay=dstr(new Date());
      this.shadowRoot.addEventListener('click',e=>this.click(e));
      this.shadowRoot.addEventListener('submit',e=>this.submit(e));
      this.shadowRoot.addEventListener('input',e=>this.input(e));
      this.shadowRoot.addEventListener('change',e=>this.change(e));
      this.shadowRoot.addEventListener('dragstart',e=>this.dragStart(e));
      this.shadowRoot.addEventListener('dragover',e=>this.dragOver(e));
      this.shadowRoot.addEventListener('dragleave',e=>{e.target.closest?.('[data-drop],.drop-photo')?.classList.remove('over');});
      this.shadowRoot.addEventListener('drop',e=>this.drop(e));
    }
    set panel(p){this._panel=p;}
    set narrow(value){this._narrow=Boolean(value);}
    set route(value){this._route=value;}
    set hass(h){this._hass=h;if(!this.data&&!this.busy&&this.isConnected&&!this._attempted){this._attempted=true;this.load();}}
    connectedCallback(){this.render();if(this._hass&&!this.data&&!this.busy){this._attempted=true;this.load();}this.timer=setInterval(()=>{if(!this.busy&&!this._editor&&this._hass&&this.tab!=='attendance')this.load(true);},45000);this.clock=setInterval(()=>this.updateClocks(),1000);}
    disconnectedCallback(){clearInterval(this.timer);clearInterval(this.clock);this.releaseWake();}
    allPeople(){return this.data?.settings?.people||PEOPLE.map((id,position)=>({id,name:this.data?.settings?.['person_'+id]||'Person '+id.toUpperCase(),position,active:true,notify:''}));}
    people(){return this.allPeople().filter(p=>p.active).map(p=>p.id);}
    person(k){return this.allPeople().find(p=>p.id===k)?.name||('Person '+String(k).toUpperCase());}
    recipe(id){return this.data?.recipes.find(r=>r.id===Number(id));}
    async api(action,data={},week=this.week){return await this._hass.callWS({type:'essensplanung/request',action,week,data});}
    status(message='',error=false){this.message=message;this.isError=error;const el=this.shadowRoot.querySelector('.statusline');if(el){el.textContent=message;el.classList.toggle('error',error);}const err=this.shadowRoot.querySelector('.err');if(err&&error)err.textContent=message;}
    async load(quiet=false){if(this.tab==='help')return;if(this.tab==='diagnostics')return this.loadDiagnostics(false,quiet);if(!this._hass||this.busy)return;this.busy=true;const wanted=this.week;try{const d=await this.api('get',{},wanted);if(wanted===this.week){this.data=d;if(!quiet||this.isError)this.message='';this.isError=false;this.render();}}catch(e){if(!quiet||!this.data){this.message='Backend nicht erreichbar: '+(e.message||'Verbindung fehlgeschlagen')+'. Installation und Neustart prüfen.';this.isError=true;this.render();}}finally{this.busy=false;}}
    async loadDiagnostics(check=false,quiet=false){
      if(!this._hass||this.busy)return;this.busy=true;
      if(!quiet)this.status(check?'SQLite wird geprüft …':'Diagnose wird geladen …');
      try{this.diagnostics=await this.api('diagnostics',{check});
        if(check)this.integrityCheck={status:this.diagnostics.integrity,time:this.diagnostics.checked_at};
        this.message=this.diagnostics.error||'';this.isError=this.diagnostics.status!=='ok';
      }catch(e){this.diagnostics=null;this.message='Diagnose nicht erreichbar: '+(e.message||'Verbindung fehlgeschlagen');this.isError=true;}
      finally{this.busy=false;this.render();}
    }
    async mutate(action,data={},close=true){if(this.busy)return false;this.busy=true;this.status('Speichern …');try{const result=await this.api(action,data);this.data=result;this.message=result.notice||'Gespeichert.';this.isError=false;if(close){this.releaseWake();this._editor=null;}this.pick=null;this.render();return true;}catch(e){this.status(errorText(e,'Speichern fehlgeschlagen. Verbindung und Diagnose prüfen.'),true);return false;}finally{this.busy=false;}}
    async importBatch(recipes,replace){
      if(this.busy)return false;
      const data={recipes,replace},body=JSON.stringify(data),size=utf8Size(body);
      if(size<=IMPORT_DIRECT_BYTES)return this.mutate('import_recipes',data);
      if(size>MAX_IMPORT_BYTES+65536){this.status('Importdatei zu groß. Bitte auf mehrere Dateien aufteilen.',true);return false;}
      this.busy=true;const week=this.week;
      const progress=this.shadowRoot.querySelector('#import-progress'),start=this.shadowRoot.querySelector('#import-start'),close=this.shadowRoot.querySelector('.dialoghead [data-act="close"]');
      const report=(message,percent)=>{
        this.status(message);
        if(progress){progress.hidden=false;progress.textContent=message+' ('+percent+' %)';}
      };
      if(start)start.disabled=true;if(close)close.disabled=true;
      let token=null,committing=false;
      try{
        report('Import wird vorbereitet …',0);
        const begun=await this.api('import_begin',{bytes:size},week);
        if(typeof begun?.token!=='string')throw Error('Import-Sitzung konnte nicht gestartet werden. Bitte Home Assistant aktualisieren und neu starten.');
        token=begun.token;
        const fragments=importFragments(body);
        let sent=0;
        for(let index=0;index<fragments.length;index++){
          const result=await this.api('import_chunk',{token,index,fragment:fragments[index]},week);
          sent+=utf8Size(fragments[index]);
          if(result?.received!==sent||result?.next!==index+1)throw Error('Eine Importübertragung wurde nicht vollständig bestätigt.');
          report('Rezepte und Bilder werden übertragen …',Math.min(99,Math.round(sent/size*100)));
        }
        committing=true;report('Alle Rezepte werden gespeichert …',100);
        const result=await this.api('import_commit',{token},week);
        token=null;this.data=result;this.message=result.notice||'Import abgeschlossen.';this.isError=false;
        this._editor=null;this.pick=null;this.render();return true;
      }catch(e){
        const reason=errorText(e,'Verbindung zum Home Assistant unterbrochen.');
        const uncertain=committing&&!['invalid_input','database_error'].includes(e?.code||e?.error?.code);
        const message='Import fehlgeschlagen: '+reason+(uncertain?' Bitte Rezeptbestand prüfen und gegebenenfalls ohne Überschreiben erneut starten.':'');
        this.status(message,true);if(progress){progress.hidden=false;progress.textContent=message;}
        if(token){try{await this.api('import_cancel',{token},week);}catch{}}return false;
      }finally{this.busy=false;if(start)start.disabled=false;if(close)close.disabled=false;}
    }
    render(){
      const root=this.shadowRoot, d=this.data, oldScroll=root.querySelector('.scroll')?.scrollLeft||0;
      const nut=root.querySelector('.nutrition-panel');if(nut)this.nutritionOpen=nut.open;
      root.innerHTML=`<style>${CSS}</style><main class="panel-page">
        <header class="head"><div class="brand"><button class="panel-menu" data-act="menu" aria-label="Home Assistant Menü öffnen">${icon('mdi:menu')}</button><div class="brand-icon">${icon('mdi:silverware-fork-knife')}</div><div><h1>Essensplanung</h1><p class="sub">Wochenplan &amp; Rezeptbuch</p></div></div>
        <div class="nav"><button data-act="prev" aria-label="Vorherige Woche">${icon('mdi:chevron-left')}</button><div class="range"><strong>KW ${isoWeek(this.week)} · ${isoYear(this.week)}</strong><p class="sub">${fmt(this.week)} – ${fmt(plus(this.week,6))}</p></div><button data-act="next" aria-label="Nächste Woche">${icon('mdi:chevron-right')}</button><button data-act="today" class="small">Heute</button><button data-act="refresh" class="bare" aria-label="Aktualisieren">${icon('mdi:refresh')}</button><button data-act="timers" class="bare" title="Küchentimer" aria-label="Küchentimer" ${d?'':'disabled'}>${icon('mdi:timer-outline')}</button><button data-act="settings" class="bare" aria-label="Einstellungen" title="Einstellungen" ${d?'':'disabled'}>${icon('mdi:cog-outline')}</button></div></header>
        <nav class="tabs">${[['week','mdi:calendar-week','Wochenplan'],['today-view','mdi:calendar-today','Tagesansicht'],['recipes','mdi:book-open-page-variant-outline','Rezepte'],['shopping','mdi:cart-outline','Einkaufsliste'],['pantry','mdi:package-variant-closed','Vorräte'],['attendance','mdi:calendar-account-outline','Anwesenheit'],['help','mdi:book-open-variant','Anleitung'],['diagnostics','mdi:database-check-outline','Diagnose']].map(([key,i,label])=>`<button data-act="tab" data-key="${key}" class="${this.tab===key?'active':''}">${icon(i)} ${label}</button>`).join('')}</nav>
        <div class="statusline ${this.isError?'error':''}" role="status">${esc(this.message||'')}</div>
        ${this.tab==='help'?this.renderHelp():this.tab==='diagnostics'?this.renderDiagnostics():d?this.tab==='week'?this.renderWeek():this.tab==='today-view'?this.renderToday():this.tab==='pantry'?this.renderPantry():this.tab==='recipes'?this.renderRecipes():this.tab==='attendance'?this.renderAttendance():this.renderShopping():`<div class="loading">${this.message?'Noch keine Verbindung zur Integration.':'Wochenplan wird geladen …'} <button data-act="refresh">Erneut versuchen</button></div>`}
        <div class="footer">Lokal gespeichert · SQLite · Version 1.2.4</div></main>${this._editor?this.renderDialog():''}`;
      const scroll=root.querySelector('.scroll');if(scroll)scroll.scrollLeft=oldScroll;
      const dialog=root.querySelector('dialog');if(dialog){if(this._editor?.type==='cook')dialog.classList.add('cook-dialog');dialog.showModal();const preview=root.querySelector('#photo-preview');if(preview&&safePhoto(this._editor?.photo)){preview.src=this._editor.photo;preview.hidden=false;}dialog.addEventListener('cancel',e=>{e.preventDefault();this.close();});}
    }
    renderWeek(){
      const d=this.data;const scheduled=d.days.reduce((n,x)=>n+SLOTS.filter(s=>x.meals[s].kind!=='event'&&(recipeIds(x.meals[s]).length||x.meals[s].title)&&countEat(x,s)>0).length,0);
      const possible=d.days.reduce((n,x)=>n+SLOTS.filter(s=>countEat(x,s)>0).length,0);
      const totalPeople=this.people().length,together=d.days.reduce((n,x)=>n+SLOTS.filter(s=>countHome(x,s)===totalPeople).length,0);
      return `<div class="stats"><div class="stat"><strong>${scheduled}/${possible}</strong><small>Mahlzeiten geplant</small></div><div class="stat"><strong>${together}/21</strong><small>${totalPeople===1?'Mahlzeiten zu Hause':'Mahlzeiten mit allen'}</small></div><div class="stat"><strong>${d.recipes.filter(r=>!r.archived).length}</strong><small>Gerichte im Bestand</small></div></div>
        <div class="tools"><button class="primary" data-act="generate">${icon('mdi:dice-multiple-outline')} Woche würfeln</button><button class="danger" data-act="clear-week">${icon('mdi:calendar-remove-outline')} Woche leeren</button><button data-act="new-recipe">${icon('mdi:plus')} Gericht anlegen</button><button data-act="seed" class="small">Startwoche</button><button data-act="templates" class="small">${icon('mdi:calendar-multiple')} Vorlagen & Wiederholungen</button><span class="grow"></span><div class="legend"><span><i class="dot green"></i>Alle da</span><span><i class="dot amber"></i>Teilweise da</span><span><i class="dot red"></i>Niemand da</span></div></div>
        ${this.pick?`<div class="pickbar"><span>${esc(this.recipe(this.pick)?.name)} ausgewählt – passende Zelle antippen.</span><button data-act="cancel-pick" class="small">Abbrechen</button></div>`:''}
        <p class="sub presence-help">Namen bei jeder Mahlzeit antippen: ${icon('mdi:home-variant')} da = zu Hause, ${icon('mdi:exit-run')} weg = unterwegs. Oben beim Datum den ganzen Tag umstellen (3/3 = alle Mahlzeiten zu Hause). Beim Würfeln: maximal eine Kochmahlzeit pro Tag, sonst schnell oder To-go.</p>
        <div class="scroll"><table class="week-table"><thead><tr><th class="day-heading" scope="col">${icon('mdi:calendar-clock')}<br>Tages&shy;anwesenheit</th>${d.days.map((x,i)=>{const total=this.people().reduce((n,p)=>n+countDay(x,p),0),cooks=['lunch','dinner'].filter(slot=>{const m=x.meals[slot];return m.kind!=='event'&&!m.source_day&&(m.demand||m.cook_total||countEat(x,slot))&&recipeIds(m).some(id=>(id!==m.prepared_recipe_id||m.prepared_covered<m.demand)&&['cook','prep'].includes(mealType(this.recipe(id))));}).length;return `<th class="day ${total===totalPeople*3?'green':total===0?'red':'amber'} ${x.day===dstr(new Date())?'today':''}"><div class="daytop"><strong>${DAY[i]}</strong><small>${fmt(x.day)}</small></div><div class="status">${total===totalPeople*3?'Alle ganztags da':total===0?'Niemand da':'Teilweise da'}</div><div class="presence day-presence">${this.people().map(p=>this.dayPresenceButton(x,p)).join('')}</div><button class="daynote" data-act="day-note" data-day="${x.day}">${icon('mdi:note-edit-outline')} ${esc(x.note||'Notiz')} ${x.reminder?icon('mdi:bell-ring-outline'):''}</button>${cooks>1?'<span class="plan-conflict" title="Beim Neuwürfeln können nicht fixierte Mahlzeiten angepasst werden.">2 Kochmahlzeiten</span>':''}${(x.note_recipes||[]).map(item=>{const r=this.recipe(item.recipe_id);return r?`<button class="note-link" data-act="detail-note" data-day="${x.day}" data-rid="${r.id}" title="Rezept zur Tagesnotiz öffnen">${icon('mdi:book-open-variant')} ${esc(r.name)} ${item.shopping?icon('mdi:cart-outline'):''}</button>`:'';}).join('')}</th>`;}).join('')}</tr></thead><tbody>
        ${SLOTS.map(s=>`<tr><th><small>${icon(ICON[s])}<br>${LABEL[s]}</small></th>${d.days.map(x=>this.mealCell(x,s)).join('')}</tr>`).join('')}
        </tbody></table></div>
        ${this.renderNutrition(d.days)}
        ${this.renderStockBank()}
        <div class="below"><div class="row bank-heading"><h2>Aus dem Rezeptbestand planen</h2><span class="grow"></span><label class="bank-filter">Rezepte <select id="bank-favorites" aria-label="Rezeptbestand filtern">${[['all','Alle Rezepte'],['rated','★ Favoriten'],['unrated','Ohne Bewertung']].map(([value,label])=>`<option value="${value}" ${this.bankFilter===value?'selected':''}>${label}</option>`).join('')}</select></label><button class="small" data-act="tab" data-key="recipes">Rezeptbuch ${icon('mdi:chevron-right')}</button></div><p class="sub">Rezepte in Mahlzeiten ziehen oder antippen und eine Zelle auswählen. Weitere Rezepte werden ergänzt. Ganze Mahlzeiten können verschoben oder getauscht werden.</p><div class="pantry plan-recipe-bank">${[
          {title:'Frühstück',icon:ICON.breakfast,filter:r=>r.categories.includes('breakfast')&&mealType(r)!=='prep'},
          {title:'To-go / schnell',icon:MEAL_TYPE_ICON.to_go,filter:r=>mealFits(r,'lunch')&&['quick','to_go'].includes(mealType(r))},
          {title:'Kochmahlzeit',icon:MEAL_TYPE_ICON.cook,filter:r=>mealFits(r,'lunch')&&mealType(r)==='cook'},
          {title:'Vorbereitung / Backen',icon:MEAL_TYPE_ICON.prep,prep:true,filter:r=>mealType(r)==='prep'}
        ].map(g=>`<section class="recipe-col"><h3>${icon(g.icon)} ${g.title}</h3>${g.prep?'<small>Über die Tagesnotiz einplanen.</small>':''}<div class="chips">${d.recipes.filter(r=>!r.archived&&g.filter(r)&&this.bankMatches(r)).map(r=>g.prep?`<button class="chip" data-act="detail" data-rid="${r.id}">${icon('mdi:book-open-variant')} ${esc(r.name)}${this.isFavorite(r)?' ★':''}</button>`:`<button draggable="true" class="chip ${this.pick===r.id?'selected':''}" data-act="pick" data-rid="${r.id}" title="Ziehen oder antippen">${icon('mdi:drag')} ${esc(r.name)}${this.isFavorite(r)?' ★':''}</button>`).join('')||'<span class="emptytext">Keine passenden Rezepte.</span>'}</div></section>`).join('')}</div></div>`;
    }
    bankMatches(r){return Boolean(r)&&(this.bankFilter==='all'||(this.bankFilter==='rated')===this.isFavorite(r));}
    stockBankEntries(today=dstr(new Date())){
      const start=this.week>today?this.week:today,end=plus(this.week,6);
      if(start>end)return [];
      const usable=l=>Number(l.available)>0&&l.ready_on<=end&&(!l.best_before||l.best_before>=start);
      const portions=(this.data.prepared_batches||[]).filter(b=>!b.planned&&usable(b)&&this.recipe(b.recipe_id)&&mealType(this.recipe(b.recipe_id))!=='prep').map(b=>({kind:'portion',lot:b,name:this.recipe(b.recipe_id).name}));
      const ingredients=(this.data.food_leftovers||[]).filter(usable).map(l=>({kind:'ingredient',lot:l,name:l.name}));
      return [...portions,...ingredients].sort((a,b)=>(a.lot.best_before||'9999-12-31').localeCompare(b.lot.best_before||'9999-12-31')||a.name.localeCompare(b.name,'de'));
    }
    renderStockBank(){
      const entries=this.stockBankEntries();
      return `<section class="below stock-bank"><div class="row bank-heading"><h2>Aus dem Vorrat planen</h2><span class="grow"></span><button class="small" data-act="tab" data-key="pantry">Vorräte verwalten ${icon('mdi:chevron-right')}</button></div><p class="sub">Fertige Gerichte und Zutatenreste in eine Mahlzeit ziehen oder antippen. Vor der Reservierung werden Ziel, Menge und Eignung geprüft.</p><div class="stock-bank-grid">${entries.map(({kind,lot:l,name})=>`<button class="stock-bank-card" draggable="true" data-act="stock-plan" data-stock-kind="${kind}" data-stock-id="${esc(l.id)}" title="Ziehen oder antippen: ${esc(name)} einplanen"><span class="stock-card-icon">${icon(kind==='portion'?'mdi:package-variant-closed':'mdi:food-takeout-box-outline')}</span><span class="stock-card-body"><strong>${esc(name)}</strong><small>${esc(STORAGE[l.location]||'Vorrat')} · ${kind==='portion'?'Fertiges Gericht':l.state==='prepared'?'Zubereitete Zutat':'Rohe Zutat'}</small><span class="batch-label">${nfmt(l.available)} ${kind==='portion'?'Portionen':esc(l.unit)} frei${l.quantity>l.available?' · '+nfmt(l.quantity-l.available)+' reserviert':''}</span><small>Bereit ab ${fmt(l.ready_on)} · ${l.best_before?'Lagerdatum bis '+fmt(l.best_before):'Kein Lagerdatum hinterlegt'}</small></span><span class="stock-card-drag">${icon('mdi:drag')}</span></button>`).join('')||'<p class="emptytext">Keine freien, für diese Woche zeitlich verfügbaren Restbestände. Alle Bestände findest du unter Vorräte.</p>'}</div></section>`;
    }
    openStockPlan(kind,id,targetDay=null,targetSlot=null){
      const entry=this.stockBankEntries().find(x=>x.kind===kind&&x.lot.id===id);
      if(!entry){this.status('Kein freier, für diese Woche verfügbarer Restbestand. Bitte Vorräte prüfen.',true);return;}
      const l=entry.lot,today=dstr(new Date()),start=[today,this.week,l.ready_on].sort().at(-1);
      const sourceDay=kind==='portion'?l.actual_source_day:l.ready_on,sourceSlot=kind==='portion'?l.actual_source_slot:l.source_slot;
      if(!targetDay){
        targetDay=start;targetSlot='dinner';
        if(sourceDay===targetDay&&sourceSlot==='dinner')targetDay=plus(targetDay,1);
        if(l.best_before&&targetDay>l.best_before)targetDay=l.best_before;
      }
      if(targetDay<today||targetDay<l.ready_on||l.best_before&&targetDay>l.best_before||
          sourceDay===targetDay&&sourceSlot&&SLOTS.indexOf(targetSlot)<=SLOTS.indexOf(sourceSlot)){
        this.status('Ziel liegt außerhalb des eingetragenen Lagerzeitraums oder nicht nach der Ursprungsmahlzeit. Bitte anderen Termin wählen.',true);return;
      }
      this.pick=null;
      this.openLeftoverPlan(kind,id,targetDay,targetSlot);
    }
    renderNutrition(days){
      const people=this.allPeople().filter(p=>p.active&&p.nutrition?.show);
      if(!people.length)return '';
      return `<details class="nutrition-panel" ${this.nutritionOpen===false?'':'open'}><summary>${icon('mdi:chart-box-outline')} Ernährungsübersicht · geplante Portionen</summary><p class="sub">Planungswerte, keine Verzehrmessung. Unbekannte Werte oder nicht eindeutig zugeteilte Portionen fehlen; Tagesnotizen sind keine Mahlzeiten. Richtwerte sind freiwillig und keine Obergrenzen.</p>${people.map(p=>{
        const cfg=p.nutrition;
        const total=days.reduce((a,d)=>{const m=d.nutrition?.[p.id]?.calories;if(m){a.value+=m.value;a.known+=m.known;a.expected+=m.expected;}return a;},{value:0,known:0,expected:0});
        return `<section class="nutrition-person"><div class="row"><h3>${esc(p.name)}</h3><span class="grow"></span><small>${days.length>1?'Wochensumme: '+nutritionValue(total,'kcal'):''}</small></div><div class="nutrition-reference">${cfg.target?'Persönliche Orientierung '+nfmt(cfg.target)+' kcal/Tag'+(cfg.margin?' · Spielraum ± '+nfmt(cfg.margin)+' kcal':''):'Kein persönlicher Richtwert'}${cfg.consider?' · beim Würfeln berücksichtigt':''}</div><div class="nutrition-grid" style="${days.length===1?'grid-template-columns:minmax(160px,1fr)':''}">${days.map(d=>{const values=d.nutrition?.[p.id]||{},m=values.calories;return `<div class="nutrition-day"><span class="sub">${fmt(d.day)}</span><strong>${nutritionValue(m,'kcal')}</strong><small>${m?.known||0}/${m?.expected||0} Rezeptwerte bekannt</small>${cfg.macros?NUTRIENTS.map(([k,label])=>`<small>${label}: ${nutritionValue(values[k],'g')}</small>`).join(''):''}</div>`;}).join('')}</div></section>`;
      }).join('')}</details>`;
    }
    dayPresenceButton(x,p){
      const count=countDay(x,p),name=this.person(p),next=count>0?'alle Mahlzeiten unterwegs':'alle Mahlzeiten zu Hause';
      const label=esc(name+': '+count+' von 3 Mahlzeiten zu Hause am '+fmt(x.day)+'. Antippen: '+next);
      return `<button class="${count===3?'home':count===0?'away':'mixed'}" data-act="attendance-day" data-day="${x.day}" data-person="${p}" title="${label}" aria-label="${label}">${icon(count===3?'mdi:home-variant':count===0?'mdi:exit-run':'mdi:calendar-clock')}<span class="person-name">${esc(name)}</span><span class="person-status">${count}/3</span></button>`;
    }
    mealPresenceButton(x,s,p){
      const home=isHome(x,s,p),name=this.person(p),label=esc(name+' · '+LABEL[s]+' · '+fmt(x.day)+': '+(home?'Zu Hause':'Unterwegs'));
      return `<button class="${home?'home':'away'}" data-act="attendance" data-day="${x.day}" data-slot="${s}" data-person="${p}" aria-label="${label}" title="${label}" aria-pressed="${home}">${icon(home?'mdi:home-variant':'mdi:exit-run')}<span class="person-name">${esc(name)}</span><span class="person-status">${home?'da':'weg'}</span></button>`;
    }
    mealCell(x,s){
      const m=x.meals[s],rs=recipeIds(m).map(id=>this.recipe(id)).filter(Boolean),count=countHome(x,s),eats=countEat(x,s),attrs=`data-day="${x.day}" data-slot="${s}"`,event=m.kind==='event',has=filled(m),group=Boolean(m.title)||rs.length>1;
      const name=m.title||(rs.length>1?LABEL[s]:rs[0]?.name)||m.note||(event?'Ereignis':'Mahlzeit'),action=this.pick?'put':event||group||!rs.length?'edit-meal':'detail-meal';
      const kcal=rs.length&&rs.every(r=>r.calories!=null)?nfmt(rs.reduce((a,r)=>a+Number(r.calories),0))+' kcal':rs.length?'kcal —':'';
      return `<td class="mealcell ${count===0?'red':count===this.people().length?'green':'amber'}"><div class="presence">${this.people().map(p=>this.mealPresenceButton(x,s,p)).join('')}</div><div class="mealbox ${has?'':'empty'} ${event?'event':eats||m.cook_total?'':'off'}" data-drop ${attrs}>${has?
        `${event?`<span class="event-tag">${icon('mdi:calendar-star')} ${esc(EVENT_LABEL[m.event_type]||'Platzhalter')}</span>`:''}<button class="mealname" ${!m.locked&&!m.prepared_id&&!m.food_leftover?'draggable="true" data-planned="true"':''} data-act="${action}" ${attrs}>${esc(name)}${m.locked?' 🔒':''}</button>
         ${!event&&!m.source_day&&rs.length?this.mealBadge(rs.filter(r=>r.id!==m.prepared_recipe_id||m.prepared_covered<m.demand),s):''}
         ${!event&&m.source_day?'<span class="event-tag">'+icon('mdi:food-takeout-box-outline')+' Reste von '+fmt(m.source_day)+'</span>':!event&&m.cook_total>m.demand?'<span class="event-tag">'+icon('mdi:pot-steam-outline')+' '+m.cook_total+' P. kochen</span>':''}
         ${m.prepared_id?`<span class="batch-label">${icon('mdi:package-variant-closed')} ${m.prepared_used?'Entnahme gebucht':'Vorrat: '+(m.prepared_covered||0)+' P.'}${m.prepared_shortfall?' · Bedarf prüfen':''}</span>`:''}
         ${this.leftoverBadge(m,x.day,s)}
         ${!event&&rs.length?`<button class="leftover-quick" data-act="leftover-register" ${attrs} title="Tatsächlich übrig gebliebene Mengen erfassen">${icon('mdi:food-takeout-box-outline')} Reste übrig</button>`:''}
         ${!event&&eats!==count?'<span class="packed-indicator">'+eats+' Portionen trotz '+count+' zu Hause</span>':''}
         ${!event&&group&&rs.length?`<div class="linked-recipes">${rs.map(r=>`<button data-act="${this.pick?'put':'detail-component'}" data-rid="${r.id}" ${attrs}>${icon('mdi:book-open-variant')} ${esc(r.name)}</button>`).join('')}</div>`:''}
         ${m.note&&name!==m.note?`<span class="note">${esc(m.note)}</span>`:''}<div class="mealfoot"><span class="cal">${event?'Platzhalter · keine Einkaufsliste':rs.length?kcal+' · '+(m.demand??(eats?(m.portions||eats):0))+' P.':'Ohne Rezept'}</span><button data-act="edit-meal" ${attrs} title="Mahlzeit bearbeiten">${icon('mdi:pencil-outline')}</button></div>`:
        `<button class="bare" data-act="${this.pick?'put':'edit-meal'}" ${attrs} title="Mahlzeit eintragen">${icon(m.locked?'mdi:lock-outline':eats?'mdi:plus':'mdi:minus')}</button>`}</div></td>`;
    }
    mealBadge(rs,slot){
      if(!rs.length)return '';
      const types=rs.map(mealType),type=types.includes('cook')?'cook':types.includes('prep')?'prep':types.includes('quick')?'quick':'to_go';
      let label=MEAL_SHORT[type];
      if(slot==='breakfast'&&rs.length===1&&type!=='prep')label=breakfastShort[rs[0].effective_breakfast_rule]||label;
      return `<span class="meal-type-tag type-${type}">${icon(MEAL_TYPE_ICON[type])} ${esc(label)}</span>`;
    }
    seasonTag(r){
      if(r.effective_season?.length)return `<span class="tag" title="Saisonregel">${icon('mdi:leaf')} ${esc(monthLabel(r.effective_season))}</span>`;
      if(r.season_detected?.length)return '<span class="tag">Saison prüfen</span>';
      return '';
    }
    async showSettings(){
      if(this.busy)return;this.busy=true;
      try{const r=await this.api('notify_services');this.notifyDevices=r.services||[];}catch{this.notifyDevices=[];}
      finally{this.busy=false;}
      this.show({type:'settings',people:this.allPeople().map(p=>({...p,nutrition:{...p.nutrition}})),planning:{time_budgets:[...(this.data.settings?.planning?.time_budgets||Array(7).fill(null))],reuse_fresh:Boolean(this.data.settings?.planning?.reuse_fresh)}});
    }
    isFavorite(r){return Object.values(r.ratings||{}).some(n=>Number.isInteger(n)&&n>=1&&n<=5);}
    rollPoolOptions(){const pool=this.data.recipes.filter(r=>!r.archived&&mealType(r)!=='prep'),count=pool.filter(r=>this.isFavorite(r)).length;return `<option value="all" ${this.recipePool==='all'?'selected':''}>Alle planbaren Rezepte (${pool.length})</option><option value="rated" ${this.recipePool==='rated'?'selected':''}>Nur Favoriten · bewertet (${count})</option>`;}
    recipeRating(r){const ratings=Object.values(r.ratings||{}).filter(n=>Number.isInteger(n)&&n>=1&&n<=5);return ratings.length?ratings.reduce((a,b)=>a+b,0)/ratings.length:null;}
    addedDate(r){const d=r.created_at?new Date(r.created_at):null;return d&&!Number.isNaN(d.getTime())?d:null;}
    addedMatches(r){const d=this.addedDate(r);if(this.addedFilter==='all')return true;if(this.addedFilter==='unknown')return !d;return Boolean(d&&dstr(d)>=plus(dstr(new Date()),1-Number(this.addedFilter)));}
    addedLabel(r){return this.addedDate(r)?.toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit',year:'numeric'})||'Unbekannt';}
    renderRecipeList(rs){
      const action=(a,r,ic,label,danger=false)=>`<button class="small bare ${danger?'danger':''}" data-act="${a}" data-rid="${r.id}" title="${esc(label)}" aria-label="${esc(r.name+' – '+label)}">${icon(ic)}</button>`;
      return `<div class="recipe-list-scroll"><table class="recipe-list"><thead><tr><th scope="col">Rezept</th><th scope="col">Kategorie</th><th scope="col">Mahlzeitenart</th><th scope="col">Bewertung</th><th scope="col">Hinzugefügt am</th><th scope="col">Aktionen</th></tr></thead><tbody>${rs.map(r=>`<tr data-name="${esc(this.recipeSearchText(r))}" ${this.recipeSearchText(r).includes(this.search.toLowerCase())?'':'hidden'}><td><button class="titlebtn" data-act="detail" data-rid="${r.id}">${esc(r.name)} ${this.isFavorite(r)?'★':''}</button>${r.archived?'<span class="tag">Archiviert</span>':''}</td><td>${r.categories.map(c=>esc(LABEL[c])).join(', ')}</td><td>${this.mealBadge([r])}</td><td><button class="small bare" data-act="rating" data-rid="${r.id}" title="Rezept bewerten" aria-label="${esc(r.name+' bewerten')}">${this.isFavorite(r)?'★ '+nfmt(this.recipeRating(r))+' ('+Object.values(r.ratings).length+')':'☆ Bewerten'}</button></td><td title="${r.created_at?esc(r.created_at):'Vor dem Update ohne Datum angelegt'}">${esc(this.addedLabel(r))}</td><td><div class="recipe-list-actions">${action('edit-recipe',r,'mdi:pencil-outline','Bearbeiten')}${action('export-one',r,'mdi:download','Exportieren')}${action('archive',r,r.archived?'mdi:archive-arrow-up-outline':'mdi:archive-outline',r.archived?'Reaktivieren':'Archivieren')}${action('delete-recipe',r,'mdi:delete-outline','Löschen',true)}</div></td></tr>`).join('')||'<tr><td colspan="6" class="emptytext">Noch keine Rezepte in dieser Auswahl.</td></tr>'}</tbody></table></div>`;
    }
    renderRecipes(){
      let rs=this.data.recipes.filter(r=>(this.showArchived||!r.archived)&&this.addedMatches(r)&&(this.favoriteFilter==='all'||(this.favoriteFilter==='rated')===this.isFavorite(r))&&(this.category==='all'||r.categories.includes(this.category))&&(this.mealTypeFilter==='all'||mealType(r)===this.mealTypeFilter)&&(this.recipeLabel==='all'||[...(r.details?.tags||[]),...(r.details?.tools||[]),...(r.details?.cookbooks||[])].includes(this.recipeLabel)));
      if(this.recipeSort==='unused')rs.sort((a,b)=>(a.stats?.past||0)-(b.stats?.past||0)||a.name.localeCompare(b.name,'de'));
      if(this.recipeSort==='last')rs.sort((a,b)=>(b.stats?.last||'').localeCompare(a.stats?.last||''));
      if(this.recipeSort==='popular')rs.sort((a,b)=>(b.stats?.past||0)-(a.stats?.past||0));
      if(this.recipeSort==='rating')rs.sort((a,b)=>(this.recipeRating(b)??-1)-(this.recipeRating(a)??-1)||a.name.localeCompare(b.name,'de'));
      if(['newest','oldest'].includes(this.recipeSort))rs.sort((a,b)=>{const ad=this.addedDate(a),bd=this.addedDate(b);return !ad&&!bd?a.name.localeCompare(b.name,'de'):!ad?1:!bd?-1:(this.recipeSort==='newest'?bd-ad:ad-bd)||a.name.localeCompare(b.name,'de');});
      return `<div class="tools"><button class="primary" data-act="new-recipe">${icon('mdi:plus')} Neues Rezept</button><button data-act="import-recipe">${icon('mdi:upload')} JSON importieren</button><button data-act="url-import">${icon('mdi:link-variant')} URL importieren</button><button data-act="export-recipes">${icon('mdi:download')} JSON exportieren</button><div class="recipe-view-toggle" role="group" aria-label="Rezeptansicht"><button data-act="recipe-view" data-key="cards" aria-pressed="${this.recipeView==='cards'}" class="${this.recipeView==='cards'?'primary':''}">${icon('mdi:view-grid-outline')} Kacheln</button><button data-act="recipe-view" data-key="list" aria-pressed="${this.recipeView==='list'}" class="${this.recipeView==='list'?'primary':''}">${icon('mdi:view-list-outline')} Liste</button></div><input id="recipe-search" class="search" style="max-width:260px" placeholder="Rezept suchen …" value="${esc(this.search)}"><select id="recipe-favorites" class="search" aria-label="Favoriten filtern" style="width:auto">${[['all','Alle Rezepte'],['rated','★ Favoriten (bewertet)'],['unrated','Ohne Bewertung']].map(([k,v])=>`<option value="${k}" ${this.favoriteFilter===k?'selected':''}>${v}</option>`).join('')}</select><select id="category" class="search" style="width:auto"><option value="all">Alle Kategorien</option>${SLOTS.map(s=>`<option value="${s}" ${this.category===s?'selected':''}>${LABEL[s]}</option>`).join('')}</select><select id="meal-type-filter" class="search" style="width:auto"><option value="all">Alle Mahlzeitenarten</option>${Object.entries(MEAL_TYPES).filter(([k])=>k!=='auto').map(([k,v])=>`<option value="${k}" ${this.mealTypeFilter===k?'selected':''}>${esc(v)}</option>`).join('')}</select><select id="recipe-label" class="search" style="width:auto"><option value="all">Alle Schlagwörter / Geräte / Kochbücher</option>${[...new Set(this.data.recipes.flatMap(r=>[...(r.details?.tags||[]),...(r.details?.tools||[]),...(r.details?.cookbooks||[])]))].sort().map(v=>`<option value="${esc(v)}" ${v===this.recipeLabel?'selected':''}>${esc(v)}</option>`).join('')}</select><select id="recipe-added" class="search" aria-label="Hinzufügedatum filtern" style="width:auto">${[['all','Alle Hinzufügedaten'],['7','Letzte 7 Tage'],['30','Letzte 30 Tage'],['90','Letzte 90 Tage'],['unknown','Datum unbekannt']].map(([k,v])=>`<option value="${k}" ${this.addedFilter===k?'selected':''}>${v}</option>`).join('')}</select><select id="recipe-sort" class="search" aria-label="Rezepte sortieren" style="width:auto">${[['name','Alphabetisch'],['unused','Selten / nie geplant'],['last','Zuletzt geplant'],['popular','Häufig geplant'],['rating','Beste Bewertung'],['newest','Neu hinzugefügt'],['oldest','Älteste zuerst']].map(([k,v])=>`<option value="${k}" ${(this.recipeSort||'name')===k?'selected':''}>${v}</option>`).join('')}</select><label class="sub"><input type="checkbox" id="archived" ${this.showArchived?'checked':''}> Archivierte</label></div>
        ${this.recipeView==='list'?this.renderRecipeList(rs):`<div class="recipegrid">${rs.map(r=>`<article class="recipe-card" data-name="${esc(this.recipeSearchText(r))}" ${this.recipeSearchText(r).includes(this.search.toLowerCase())?'':'hidden'}><button class="titlebtn" data-act="detail" data-rid="${r.id}">${esc(r.name)} ${this.isFavorite(r)?'★':''}</button><div>${r.categories.map(c=>`<span class="tag">${LABEL[c]}</span>`).join('')}${r.archived?'<span class="tag">Archiviert</span>':''}${this.seasonTag(r)}${this.recipeTags(r)}</div><small>${r.calories==null?'kcal nicht gepflegt':nfmt(r.calories)+' kcal / Portion'} · ${r.ingredients.length} Zutaten ${r.has_photo?'· Foto':''} · ${r.stats?.past||0} vergangene Planungen</small><div class="row"><button class="small" data-act="detail" data-rid="${r.id}">Öffnen</button><button class="small bare" data-act="edit-recipe" data-rid="${r.id}">${icon('mdi:pencil-outline')} Bearbeiten</button><button class="small bare" data-act="export-one" data-rid="${r.id}" title="Rezept exportieren" aria-label="${esc(r.name)} exportieren">${icon('mdi:download')}</button><button class="small bare" data-act="archive" data-rid="${r.id}" title="${r.archived?'Reaktivieren':'Archivieren'}">${icon(r.archived?'mdi:archive-arrow-up-outline':'mdi:archive-outline')} ${r.archived?'Reaktivieren':'Archivieren'}</button><button class="small bare danger" data-act="delete-recipe" data-rid="${r.id}" title="Rezept endgültig löschen">${icon('mdi:delete-outline')} Löschen</button></div></article>`).join('')||'<p class="emptytext">Noch keine Rezepte in dieser Auswahl.</p>'}</div>`}`;
    }
    shopItems(){
      return this.data.shopping_grouped||this.data.shopping.map(i=>({key:i.name.toLowerCase(),name:i.name,category:'Sonstiges',stock:false,status:'buy',quantities:i.amount==null?[]:[{amount:i.amount,unit:i.unit}],unknown_count:i.amount==null?1:0}));
    }
    shopGroups(items){
      const categories=this.data.shopping_categories||['Sonstiges'];
      if(this.shopSort==='shop'){const shops=[...new Set(items.map(i=>i.shop||'Kein Einkaufsort'))].sort();return shops.map(c=>[c,items.filter(i=>(i.shop||'Kein Einkaufsort')===c)]);}
      if(this.shopSort==='name')return [['Alphabetisch',[...items].sort((a,b)=>a.name.localeCompare(b.name,'de'))]];
      return categories.map(c=>[c,items.filter(i=>i.category===c)]).filter(x=>x[1].length);
    }
    renderShopping(){
      const d=this.data,all=this.shopItems(),items=all.filter(i=>this.shopFilter==='all'||i.category===this.shopFilter),cats=d.shopping_categories||['Sonstiges'];
      const row=i=>`<div class="shop-item ${i.status==='done'?'done':''}"><div class="shop-name"><strong>${esc(i.name)}</strong>${i.shop?'<small>'+esc(i.shop)+'</small>':''}${i.stock?'<span class="stock-badge">Grundvorrat</span>':''}${i.sources?.length?`<div class="source-list">${i.sources.map(src=>esc((src.day?fmt(src.day)+' '+(LABEL[src.slot]||'')+' · ':'')+src.name)).join(' · ')}</div>`:''}</div><span class="qty">${esc(quantityText(i))}${i.status==='buy'&&buyText(i)!==quantityText(i)?`<small style="display:block">Kaufen: ${esc(buyText(i))}</small>`:''}</span><div class="shop-actions">
      ${i.stock_date_check?'<small class="warning">Lagerdatum vor letzter geplanter Verwendung – Bestand prüfen.</small>':''}
      ${i.status==='buy'?`<button data-act="shop-state" data-key="${esc(i.key)}" data-state="done" title="Gekauft">${icon('mdi:check')} Gekauft</button><button data-act="shop-state" data-key="${esc(i.key)}" data-state="available">Vorhanden</button>`:`<button data-act="shop-state" data-key="${esc(i.key)}" data-state="buy">Auf Einkaufsliste</button>`}
      <button class="bare" data-act="shop-edit" data-key="${esc(i.key)}" title="Produktgruppe, Einkaufsort und Vorrat bearbeiten" aria-label="${esc(i.name)} bearbeiten">${icon('mdi:pencil-outline')}</button>${(i.manual_ids||[]).map(id=>`<button class="small" data-act="manual-edit" data-id="${esc(id)}" title="Manuellen Eintrag ändern">${icon('mdi:pencil-outline')} Manuell</button><button class="small danger" data-act="manual-delete" data-id="${esc(id)}" title="Manuellen Eintrag entfernen">${icon('mdi:delete-outline')} Manuell</button>`).join('')}</div></div>`;
      const section=(state,title,description)=>{const a=items.filter(i=>i.status===state);return `<section class="shop-section"><div class="row"><h2>${title} (${a.length})</h2></div><p class="sub">${description}</p>${this.shopGroups(a).map(([c,group])=>group.length?`<div class="shop-group"><h3>${esc(c)} · ${group.length}</h3>${group.map(row).join('')}</div>`:'').join('')||'<p class="emptytext">Keine Einträge.</p>'}</section>`;};
      return `<div class="shop-page"><div class="row"><div><h2>Einkaufsliste der Woche</h2><p class="sub">${all.length} Produkte · Bedarf aus allen verknüpften Rezepten und Vorbereitungen</p></div><span class="grow"></span><button data-act="manual-add">${icon('mdi:plus')} Produkt hinzufügen</button><button data-act="copy-shop" class="primary">${icon('mdi:content-copy')} Offenen Einkauf kopieren</button></div>
        <div class="shop-filters"><label class="sub">Produktgruppe <select id="shop-filter"><option value="all">Alle Gruppen</option>${cats.map(c=>`<option value="${esc(c)}" ${this.shopFilter===c?'selected':''}>${esc(c)}</option>`).join('')}</select></label><label class="sub">Sortierung <select id="shop-sort"><option value="category" ${this.shopSort==='category'?'selected':''}>Nach Produktgruppe</option><option value="name" ${this.shopSort==='name'?'selected':''}>Alphabetisch</option><option value="shop" ${this.shopSort==='shop'?'selected':''}>Nach Einkaufsort</option></select></label></div>
        ${section('buy','Muss gekauft werden','Die offenen Produkte für euren Wocheneinkauf.') }
        ${section('available','Vorhanden zu Hause','Grundvorräte und vorhandene Produkte; Gesamtbedarf bleibt sichtbar.') }
        ${section('done','Bereits gekauft','Abgehakte Produkte dieser Kalenderwoche.') }
        ${d.missing.length?`<div class="warning"><strong>Rezepte ohne Zutaten (${d.missing.length} Einträge)</strong><p class="sub">Diese fehlen noch auf der Einkaufsliste:</p>${d.missing.map(m=>`<div>${fmt(m.day)} · ${esc(m.name)}</div>`).join('')}</div>`:''}</div>`;
    }
    recipeSearchText(r){return [r.name,MEAL_TYPES[mealType(r)],...(r.details?.tags||[]),...(r.details?.tools||[]),...(r.details?.cookbooks||[]),...(r.ingredients||[]).map(i=>i.name)].join(' ').toLowerCase();}
    recipeTags(r){const d=r.details||{},rating=Object.values(r.ratings||{}),times=[['prep_minutes','Arbeit'],['cook_minutes','Garen'],['rest_minutes','Ruhen']];return this.mealBadge([r])+(r.categories.includes('breakfast')&&mealType(r)!=='prep'&&r.effective_breakfast_rule?`<span class="tag">${esc(breakfastShort[r.effective_breakfast_rule])}</span>`:'')+times.filter(([k])=>d[k]!=null).map(([k,l])=>`<span class="tag">${l}: ${d[k]} min</span>`).join('')+[...(d.tags||[]),...(d.tools||[]),...(d.cookbooks||[])].map(v=>`<span class="tag">${esc(v)}</span>`).join('')+(rating.length?`<span class="tag">★ ${nfmt(rating.reduce((a,b)=>a+b,0)/rating.length)} (${rating.length})</span>`:'');}
    renderToday(){
      const d=this.data.days.find(x=>x.day===this.selectedDay)||this.data.days[0];if(!d)return '';
      this.selectedDay=d.day;
      const name=m=>m.title||recipeIds(m).map(id=>this.recipe(id)?.name||'').join(' + ')||m.note||'Nicht geplant';
      return `<div class="today-page"><div class="row"><h2>${esc(date(d.day).toLocaleDateString('de-DE',{weekday:'long',day:'numeric',month:'long'}))}</h2><span class="grow"></span><button data-act="day-prev" ${d.day===this.data.days[0].day?'disabled':''}>${icon('mdi:chevron-left')}</button><button data-act="today-jump">Heute</button><button data-act="day-next" ${d.day===this.data.days.at(-1).day?'disabled':''}>${icon('mdi:chevron-right')}</button></div>
        ${SLOTS.map(slot=>{const m=d.meals[slot],ids=recipeIds(m);return `<section class="today-meal"><div class="row"><h3>${icon(ICON[slot])} ${LABEL[slot]}</h3><span class="grow"></span><button class="small" data-act="edit-meal" data-day="${d.day}" data-slot="${slot}">${icon('mdi:pencil-outline')} Bearbeiten</button></div><h2 style="margin-top:8px">${esc(name(m))}</h2>${m.kind!=='event'&&!m.source_day?this.mealBadge(ids.filter(id=>id!==m.prepared_recipe_id||m.prepared_covered<m.demand).map(rid=>this.recipe(rid)).filter(Boolean),slot):''}<div class="row">${this.people().map(p=>`<span class="tag">${esc(this.person(p))}: ${isHome(d,slot,p)?'da':'weg'}${!isHome(d,slot,p)&&d.participation?.[slot]?.[p]?' · Portion mitnehmen':''}</span>`).join('')}</div>
        ${this.leftoverBadge(m,d.day,slot,true)}${m.kind!=='event'&&ids.length?`<button class="small" data-act="leftover-register" data-day="${d.day}" data-slot="${slot}">${icon('mdi:food-takeout-box-outline')} Reste übrig</button>`:''}<p class="sub">${m.kind==='event'?'Ereignis · ohne Einkauf':(m.demand??countEat(d,slot))+' Portionen'+(m.source_day?' · Reste von '+fmt(m.source_day):m.prepared_id?' · vorbereiteter Vorrat'+(m.prepared_shortfall?' (Bedarf prüfen)':''):m.cook_total>m.demand?' · '+m.cook_total+' Portionen kochen':'')}</p><div class="row">${ids.map(rid=>`<button data-act="detail-component" data-day="${d.day}" data-slot="${slot}" data-rid="${rid}">${icon('mdi:book-open-variant')} ${esc(this.recipe(rid)?.name)}</button>`).join('')}</div></section>`;}).join('')}
        ${this.renderNutrition([d])}
        <section class="today-meal"><div class="row"><h3>${icon('mdi:note-edit-outline')} Vorbereitung & Notiz</h3><span class="grow"></span><button class="small" data-act="day-note" data-day="${d.day}">Bearbeiten</button></div><p style="margin:8px 0">${esc(d.note||'Keine Notiz')}</p>${(d.note_recipes||[]).map(r=>`<button data-act="detail-note" data-day="${d.day}" data-rid="${r.recipe_id}">${esc(this.recipe(r.recipe_id)?.name)}</button>`).join('')}</section></div>`;
    }
    renderPantry(){
      const rows=this.data.pantry||[];
      const status=r=>r.quantity!=null&&r.minimum!=null&&r.quantity<r.minimum?'Mindestbestand unterschritten':({unknown:'Nicht bewertet',enough:'Ausreichend',low:'Wird knapp',empty:'Leer'})[r.status];
      return `<div class="pantry-page"><div class="row"><div><h2>Vorräte</h2><p class="sub">Freiwillige Bestandspflege. Keine automatische Verbrauchsbuchung.</p></div><span class="grow"></span><button class="primary" data-act="pantry-add">${icon('mdi:plus')} Vorrat hinzufügen</button></div>${rows.map(r=>`<div class="list-card"><div class="row"><strong>${esc(r.name)}</strong><span class="grow"></span><span class="tag">${esc(status(r))}</span><button class="small" data-act="pantry-edit" data-key="${esc(r.product_key)}">Bearbeiten</button></div><p class="sub">${r.quantity==null?'Ohne Mengenbestand':nfmt(r.quantity)+' '+esc(r.unit)}${r.minimum!=null?' · Mindestreserve '+nfmt(r.minimum)+' '+esc(r.unit):''}${r.best_before?' · MHD '+fmt(r.best_before)+r.best_before.slice(0,4):''}</p>${r.quantity>0?`<button class="small" data-act="pantry-consume" data-key="${esc(r.product_key)}">Verbrauch buchen</button>`:''}</div>`).join('')||'<p class="emptytext">Noch keine Vorräte erfasst. Grundvorrat-Einstellungen aus der Einkaufsliste gelten weiterhin.</p>'}${this.renderFoodLeftovers()}${this.renderBatches()}</div>`;
    }
    renderBatches(){
      const rows=this.data.prepared_batches||[];
      return `<section class="prepared-panel"><div class="row"><div><h2>Vorbereitete Portionen</h2><p class="sub">Gefrierfach, Kühlschrank & Brot. Reservierungen zählen wochenübergreifend; Entnahme erst ausdrücklich buchen.</p></div><span class="grow"></span><button class="primary" data-act="batch-add">${icon('mdi:plus')} Charge hinzufügen</button></div>${rows.map(b=>`<div class="list-card"><div class="row"><strong>${esc(this.recipe(b.recipe_id)?.name)}</strong><span class="tag">${STORAGE[b.location]}</span><span class="tag">${b.planned?'Geplant':'Zubereitet'}</span><span class="grow"></span>${!b.planned&&b.available>0?`<button class="small" data-act="leftover-plan" data-kind="portion" data-id="${esc(b.id)}">Einplanen</button>`:''}<button class="small" data-act="batch-edit" data-id="${esc(b.id)}">Bearbeiten</button></div><div class="batch-label">${b.available} frei · ${b.quantity-b.available} reserviert · ${b.quantity} Portionen</div><small>Bereit ab ${esc(b.ready_on)}${b.best_before?' · Lagerdatum bis '+esc(b.best_before):''}${b.origin_day?' · Vorbereitung '+esc(b.origin_day):''}${b.actual_source_day?' · Rest vom '+esc(b.actual_source_day):''}</small>${b.note?'<p>'+esc(b.note)+'</p>':''}</div>`).join('')||'<p class="emptytext">Noch keine vorbereiteten Portionen erfasst.</p>'}</section>`;
    }
    openLeftoverRegister(day,slot){
      const ids=slot?recipeIds(this.meal(day,slot)):[];
      this.show({type:'leftover-register',day,slot,kind:ids.length?'portion':'ingredient',ids});
    }
    openLeftoverPlan(kind,id,targetDay=null,targetSlot=null){
      const lot=kind==='portion'?(this.data.prepared_batches||[]).find(b=>b.id===id):(this.data.food_leftovers||[]).find(b=>b.id===id);
      if(!lot)return;
      const tomorrow=plus(lot.ready_on,1),today=dstr(new Date());
      this.show({type:'leftover-plan',kind,id,lot,targetDay:targetDay||(tomorrow<today?today:tomorrow),targetSlot:targetSlot||'dinner',pool:this.recipePool,result:null,selected:0});
    }
    async registerLeftover(ed,f){
      const payload={operation:'register',kind:ed.kind,source_day:ed.day,source_slot:ed.slot||null,
        quantity:Number(f.get('quantity')),best_before:f.get('best_before')||null,location:f.get('location'),
        note:f.get('note')||''};
      if(ed.kind==='portion')payload.recipe_id=Number(f.get('recipe_id'));
      else Object.assign(payload,{name:f.get('name'),unit:f.get('unit'),state:f.get('state')});
      if(await this.mutate('leftover',payload)){
        const focus=this.data.leftover_focus;
        if(focus)this.openLeftoverPlan(focus.kind,focus.id);
      }
    }
    async previewClearWeek(ed,f){
      if(this.busy||ed.week!==this.week)return;
      ed.includeLocked=f.has('include_locked');ed.includeEvents=f.has('include_events');ed.preview=null;
      this.busy=true;this.render();this.status('Woche prüfen …');
      try{
        const result=await this.api('clear_week',{operation:'preview',include_locked:ed.includeLocked,include_events:ed.includeEvents},ed.week);
        if(this._editor!==ed||ed.week!==this.week)return;
        ed.preview=result;this.message='';this.isError=false;this.render();
      }catch(e){this.status(errorText(e,'Vorschau konnte nicht geladen werden.'),true);}
      finally{this.busy=false;}
    }
    confirmClearWeek(ed,f){
      if(!ed.preview?.remove.length||ed.week!==this.week||!f.has('confirmed'))return;
      this.mutate('clear_week',{operation:'execute',token:ed.preview.token,confirmed:true,include_locked:ed.includeLocked,include_events:ed.includeEvents});
    }
    renderClearWeek(ed){
      const p=ed.preview,describe=item=>fmt(item.day)+' · '+LABEL[item.slot]+' · '+item.name;
      return `<p><strong>KW ${isoWeek(ed.week)} · ${isoYear(ed.week)} · ${fmt(ed.week)} – ${fmt(plus(ed.week,6))}</strong></p><p class="sub">Nur die Mahlzeiten dieser Woche leeren. Rezepte, Anwesenheit, Essens-Teilnahme, Tagesnotizen, Vorratsmengen und manuelle Einkäufe bleiben erhalten. Nicht verbrauchte Restreservierungen der gelöschten Mahlzeiten werden freigegeben.</p><form data-form="clear-week-preview"><div class="checks"><label><input type="checkbox" name="include_locked" ${ed.includeLocked?'checked':''}> Auch fixierte Mahlzeiten leeren</label><label><input type="checkbox" name="include_events" ${ed.includeEvents?'checked':''}> Auch Ereignisse / Platzhalter leeren</label></div><p class="sub">Bereits gebuchte Entnahmen und Quellen erhaltener Restemahlzeiten bleiben geschützt. Automatische Wiederholungen werden in dieser Woche nicht unmittelbar neu eingesetzt.</p><button type="submit">${icon('mdi:clipboard-check-outline')} Vorschau prüfen</button></form>${p?`<div class="list-card"><strong>${p.remove.length} zu löschende Einträge · ${p.retained.length} bleiben erhalten</strong>${p.remove.length?`<details><summary>Zu löschende Einträge anzeigen</summary><ul>${p.remove.map(item=>'<li>'+esc(describe(item))+'</li>').join('')}</ul></details>`:'<p class="sub">In dieser Auswahl gibt es nichts zu leeren.</p>'}${p.retained.length?`<h3>Bleiben erhalten</h3><ul>${p.retained.map(item=>'<li>'+esc(describe(item))+' – '+esc(item.reason)+'</li>').join('')}</ul>`:''}</div>${p.remove.length?`<form data-form="clear-week-confirm"><div class="checks"><label><input name="confirmed" type="checkbox" required> Ich möchte die angezeigten ${p.remove.length} Einträge endgültig leeren.</label></div><div class="dialogfooter"><button type="button" data-act="close">Abbrechen</button><button type="submit" class="danger">Woche jetzt leeren</button></div></form>`:''}`:''}`;
    }
    async searchLeftover(ed,f){
      if(this.busy)return;
      ed.targetDay=f.get('target_day');ed.targetSlot=f.get('target_slot');ed.pool=f.get('recipe_pool')||'all';
      ed.result=null;ed.selected=0;this.busy=true;this.render();this.status('Passende Rezepte suchen …');
      try{
        const result=await this.api('leftover',{operation:'suggest',kind:ed.kind,id:ed.id,target_day:ed.targetDay,target_slot:ed.targetSlot,recipe_pool:ed.pool});
        if(this._editor!==ed)return;
        ed.result=result;this.message='';this.isError=false;this.render();
      }catch(e){this.status(errorText(e,'Suche fehlgeschlagen.'),true);}
      finally{this.busy=false;}
    }
    async applyLeftover(ed,f){
      const c=ed.result?.choices[ed.selected];
      if(!c||!ed.result)return;
      const covered=numberOrNull(f.get('covered_amount'))||0;
      const payload={operation:'plan',kind:ed.kind,id:ed.id,recipe_id:c.recipe_id,ingredient_index:c.ingredient_index,
        target_day:ed.result.target_day,target_slot:ed.result.target_slot,recipe_pool:ed.pool,
        replace:f.has('replace'),confirmed:f.has('confirmed'),expected_choice:c,expected_target:Object.fromEntries(['current','current_ids','demand','requires_replace'].map(k=>[k,ed.result[k]]))};
      if(ed.kind==='ingredient')Object.assign(payload,{quantity:Number(f.get('quantity')),covered_amount:covered,confirm_cover:c.comparable||f.has('confirm_cover')});
      const target=ed.result.target_day;
      if(await this.mutate('leftover',payload)){
        const t=date(target);t.setDate(t.getDate()-(t.getDay()+6)%7);
        const week=dstr(t);
        if(week!==this.week||this.tab!=='week'){
          this.week=week;this.tab='week';this.pick=null;this.data=null;this.render();await this.load();
          this.status('Reste eingeplant · '+target);
        }
      }
    }
    leftoverBadge(m,day,slot,actions=false){
      const f=m.food_leftover;if(!f)return '';
      const remaining=f.remaining_amount;
      return `<div class="leftover-badge"><span>${icon('mdi:food-takeout-box-outline')} ${nfmt(f.quantity)} ${esc(f.leftover_unit)} ${esc(f.leftover_name)} · ${f.used?'verbraucht':'reserviert'}</span>${f.review?'<small class="warning">Rezept, Bedarf oder Lagerdatum prüfen.</small>':remaining!=null&&f.deduct?`<small>Rezeptbedarf: ${nfmt(f.recipe_required)} ${esc(f.ingredient_unit)} · noch ${nfmt(remaining)} ${esc(f.ingredient_unit)}</small>`:'<small>Kein Mengenabzug im Einkauf bestätigt.</small>'}${actions?`<div class="row"><button type="button" class="small" data-act="${f.used?'food-undo':'food-consume'}" data-day="${day}" data-slot="${slot}" ${!f.used&&day>dstr(new Date())?'disabled':''}>${f.used?'Verbrauch zurückbuchen':'Verbrauch bestätigen'}</button>${!f.used?`<button type="button" class="small" data-act="food-release" data-day="${day}" data-slot="${slot}">Reservierung lösen</button>`:''}</div>`:''}</div>`;
    }
    renderFoodLeftovers(){
      const rows=(this.data.food_leftovers||[]).filter(l=>l.quantity>0||l.reservations?.some(u=>!u.used));
      return `<section class="prepared-panel"><div class="row"><div><h2>Zutatenreste</h2><p class="sub">Tatsächliche Mengen, getrennt vom allgemeinen Vorrat. Erst planen, dann Verbrauch bestätigen.</p></div><span class="grow"></span><button class="primary" data-act="leftover-add">${icon('mdi:plus')} Reste erfassen</button></div>${rows.map(l=>`<div class="list-card"><div class="row"><strong>${esc(l.name)}</strong><span class="tag">${l.state==='prepared'?'Zubereitet':'Roh / unverarbeitet'}</span><span class="tag">${esc(STORAGE[l.location])}</span><span class="grow"></span><button class="small" data-act="leftover-plan" data-kind="ingredient" data-id="${l.id}" ${l.available<=0?'disabled':''}>Einplanen</button><button class="small danger" data-act="leftover-discard" data-id="${l.id}" ${l.available<=0?'disabled':''}>Freie Menge entfernen</button></div><div class="batch-label">${nfmt(l.available)} ${esc(l.unit)} frei · ${nfmt(l.quantity-l.available)} reserviert · ${nfmt(l.quantity)} vorhanden</div><small>Vom ${esc(l.ready_on)}${l.best_before?' · Lagerdatum bis '+esc(l.best_before):''}</small>${l.note?`<p>${esc(l.note)}</p>`:''}${(l.reservations||[]).filter(u=>!u.used).map(u=>`<small class="batch-label">${esc(u.day)} · ${LABEL[u.slot]} · ${nfmt(u.quantity)} ${esc(l.unit)}</small>`).join('')}</div>`).join('')||'<p class="emptytext">Keine offenen Zutatenreste.</p>'}</section>`;
    }
    renderLeftoverRegister(e){
      const names=[...new Set(e.ids.flatMap(id=>(this.recipe(id)?.ingredients||[]).map(i=>i.name)))].sort();
      return `<p class="sub">Was ist tatsächlich übrig geblieben? Die Ursprungsmahlzeit wird nicht verändert.</p><div class="row"><button data-act="leftover-kind" data-kind="portion" class="${e.kind==='portion'?'primary':''}" ${!e.ids.length?'disabled':''}>Fertiges Gericht</button><button data-act="leftover-kind" data-kind="ingredient" class="${e.kind==='ingredient'?'primary':''}">Einzelne Zutat</button></div><form data-form="leftover-register"><p class="sub">Herkunft: ${esc(e.day)}${e.slot?' · '+LABEL[e.slot]:''}</p>${e.kind==='portion'?`<label class="formfield">Welches Gericht?<select name="recipe_id" required>${e.ids.map(id=>`<option value="${id}">${esc(this.recipe(id)?.name)}</option>`).join('')}</select></label><label class="formfield">Übrige fertige Portionen<input type="number" name="quantity" min="1" max="1000" step="1" value="1" required></label>`:`<label class="formfield">Zutat / Beilage<input name="name" list="rest-ingredients" maxlength="120" placeholder="z. B. Reis" required><datalist id="rest-ingredients">${names.map(n=>`<option value="${esc(n)}"></option>`).join('')}</datalist></label><div class="formgrid"><label class="formfield">Übrige Menge<input name="quantity" type="number" min="0.001" max="100000" step="any" placeholder="250" required></label><label class="formfield">Einheit<select name="unit">${['g','kg','ml','l','Stk.'].map(u=>`<option>${u}</option>`).join('')}</select></label></div><label class="formfield">Zustand<select name="state"><option value="prepared">Gekocht / zubereitet</option><option value="raw">Roh / unverarbeitet</option></select></label>`}<div class="formgrid"><label class="formfield">Lagerort<select name="location">${Object.entries(STORAGE).map(([v,n])=>`<option value="${v}" ${v==='fridge'?'selected':''}>${n}</option>`).join('')}</select></label><label class="formfield">Eigenes Lagerdatum bis (optional)<input name="best_before" type="date" min="${esc(e.day)}"></label></div><label class="formfield">Notiz (optional)<input name="note" maxlength="250" placeholder="z. B. mit etwas Soße"></label><p class="sub">Lagerfähigkeit wird nicht berechnet. Nur tatsächlich vorhandene, für die spätere Verwendung geeignete Reste erfassen.</p><div class="dialogfooter"><button class="primary" type="submit">Speichern & einplanen</button></div></form>`;
    }
    renderLeftoverPlanning(e){
      const l=e.lot,r=e.result,c=r?.choices[e.selected],portion=e.kind==='portion';
      const name=portion?this.recipe(l.recipe_id)?.name:l.name,unit=portion?'Portionen':l.unit;
      return `<p><strong>${esc(name)} · ${nfmt(l.available)} ${esc(unit)} frei</strong></p><p class="sub">Wähle die Zielmahlzeit – auch in einer anderen Kalenderwoche. Fixierte oder bereits verknüpfte Mahlzeiten werden nicht überschrieben.</p><form data-form="leftover-search"><div class="formgrid"><label class="formfield">Zieltag<input type="date" name="target_day" value="${esc(e.targetDay)}" min="${esc(l.ready_on)}" ${l.best_before?'max="'+esc(l.best_before)+'"':''} required></label><label class="formfield">Mahlzeit<select name="target_slot">${SLOTS.map(s=>`<option value="${s}" ${s===e.targetSlot?'selected':''}>${LABEL[s]}</option>`).join('')}</select></label></div>${!portion?`<label class="formfield">Rezeptbestand<select name="recipe_pool"><option value="all" ${e.pool==='all'?'selected':''}>Alle planbaren Rezepte</option><option value="rated" ${e.pool==='rated'?'selected':''}>Nur Favoriten (bewertet)</option></select></label>`:''}<div class="row"><button type="submit" class="primary">${portion?'Zielmahlzeit prüfen':'Passende Rezepte suchen'}</button><button type="button" data-act="close">Später einplanen</button></div></form>${r?`<div class="list-card"><strong>${esc(r.target_day)} · ${LABEL[r.target_slot]} · ${r.demand} P.</strong><p class="sub">${r.current?'Bisher: '+esc(r.current):'Bisher nicht belegt'}</p>${r.blocked?`<p class="warning">${esc(r.blocked)}</p>`:''}</div>${!r.blocked&&!r.choices.length?'<p class="warning">Kein passendes Rezept gefunden. Andere Mahlzeit, anderen Tag oder alle Rezepte wählen. Der Rest bleibt gespeichert.</p>':''}${c?`<h3>Passende Gerichte (${r.choices.length})</h3><div class="selection-list leftover-choices">${r.choices.map((item,i)=>`<button type="button" data-act="leftover-select" data-index="${i}" class="${e.selected===i?'primary':''}"><span>${esc(item.name)} ${item.rated?'★':''}${item.current?' · bereits geplant':''}</span>${item.ingredient?`<small>${esc(item.ingredient)} · ${item.required==null?'nach Bedarf':nfmt(item.required)+' '+esc(item.recipe_unit)}</small>`:''}</button>`).join('')}</div><form data-form="leftover-apply">${portion?`<p>${c.use} fertige Portion(en) einplanen${c.additional?' · '+c.additional+' Portion(en) zusätzlich frisch zubereiten':''}.</p>`:`<div class="list-card"><strong>${esc(c.name)}</strong><p>Rezeptbedarf: ${c.required==null?'nach Bedarf':nfmt(c.required)+' '+esc(c.recipe_unit)} ${esc(c.ingredient)}</p><label class="formfield">Vom Rest verwenden (${esc(l.unit)})<input id="leftover-use" name="quantity" type="number" min="0.001" max="${r.available}" step="any" value="${c.suggested_use}" required></label>${c.required!=null?`<label class="formfield">Davon angerechneter Rezeptbedarf (${esc(c.recipe_unit)})<input id="leftover-cover" name="covered_amount" type="number" min="0" max="${Number(c.required.toFixed(6))}" step="any" value="${c.suggested_cover}"></label><p class="batch-label" id="leftover-remainder">Noch zuzubereiten / einzukaufen: ${nfmt(Math.max(0,c.required-c.suggested_cover))} ${esc(c.recipe_unit)}</p>${c.comparable?'<small>Gleicher ausdrücklich angegebener Zustand und kompatible Einheit. Menge ggf. anpassen.</small>':'<small>Keine automatische Umrechnung (z. B. gekochter Reis ↔ Trockenreis). Nur selbst geprüfte Anrechnung in der Rezept-Einheit eintragen.</small><div class="checks"><label><input name="confirm_cover" type="checkbox"> Ich bestätige die angegebene Anrechnung.</label></div>'}`:'<p class="sub">Rezept ohne Mengenangabe: keine automatische Mengenanrechnung.</p>'}</div>`}${r.requires_replace?`<div class="checks"><label><input type="checkbox" name="replace" required> Vorhandene Mahlzeit (${esc(r.current||'Notiz')}) bewusst anpassen / ersetzen.</label></div>`:''}<div class="checks"><label><input type="checkbox" name="confirmed" required> Eignung, Transport und Lagerfähigkeit für diesen Zieltag geprüft.</label></div><div class="dialogfooter"><button type="submit" class="primary">Rest & Mahlzeit einplanen</button></div></form>`:''}`:''}`;
    }
    timerRows(){return (this.data.timers||[]).map(t=>`<div class="row timer-row"><strong>${esc(t.name)}</strong><span class="grow"></span><span class="timer-clock" data-timer-due="${t.due}" data-timer-state="${esc(t.state)}">${timerText(t)}</span>${t.state==='running'?'<button class="small" data-act="timer-cancel" data-id="'+esc(t.id)+'">Stoppen</button>':''}<button class="small danger" data-act="timer-delete" data-id="${esc(t.id)}">${icon('mdi:delete-outline')}</button></div>`).join('')||'<p class="sub">Keine Küchentimer.</p>';}
    timerForm(){return `<form data-form="timer" class="timer-form"><h3>Küchentimer starten</h3><div class="formgrid"><label class="formfield">Bezeichnung<input name="name" maxlength="100" value="Küchentimer"></label><label class="formfield">Minuten<input type="number" name="minutes" min="1" max="1440" value="10" required></label></div><div class="checks">${this.allPeople().filter(p=>p.active&&p.notify).map(p=>`<label><input type="checkbox" name="recipients" value="${p.id}"> ${esc(p.name)} benachrichtigen</label>`).join('')}</div><button type="submit" class="primary">${icon('mdi:timer-play-outline')} Timer starten</button></form>`;}
    updateClocks(){this.shadowRoot.querySelectorAll?.('[data-timer-due]').forEach(el=>{el.textContent=timerText({due:Number(el.dataset.timerDue),state:el.dataset.timerState});});}
    async keepAwake(){try{if(typeof navigator!=='undefined'&&navigator.wakeLock?.request){this.wake=await navigator.wakeLock.request('screen');if(this._editor?.type!=='cook')this.releaseWake();}}catch{}}
    releaseWake(){try{this.wake?.release();}catch{}this.wake=null;}
    async fetchRecipeUrl(url){if(this.busy)return;this.busy=true;this.status('Rezeptseite wird gelesen …');try{const result=await this.api('recipe_url',{url});const r=result.recipe;const old=this.data.recipes.find(x=>x.name.trim().toLowerCase()===r.name.trim().toLowerCase());if(old&&!confirm('Vorhandenes Rezept im Editor aktualisieren?'))return;this.show({type:'recipe',imported:true,recipe:{...r,id:old?.id,archived:old?.archived||false,has_photo:old?.has_photo||false,season_mode:old?.season_mode||'auto',season_months:old?.season_months||[],details:{...(old?.details||{}),...(r.details||{})},effective_meal_type:old?.effective_meal_type,effective_breakfast_rule:old?.effective_breakfast_rule}});this.status(r.import_note||'Rezept geladen. Bitte prüfen.');}catch(e){this.status(e.message||'URL-Import fehlgeschlagen.',true);}finally{this.busy=false;}}
    renderAttendance(){
      const p=this.attendancePreview,personOptions=value=>this.people().map(k=>`<option value="${k}" ${value===k?'selected':''}>${esc(this.person(k))}</option>`).join('');
      const cell=v=>v===undefined?'<span class="unchanged">—</span>':v?'<span class="home">da</span>':'<span class="away">weg</span>';
      return `<div class="attendance-page"><h2>Anwesenheit planen</h2><p class="sub">Dienstpläne und Datumsbereiche über mehrere Kalenderwochen eintragen. Bereits geplante Gerichte, Notizen und alle anderen Personen bleiben unverändert.</p>
        <div class="attendance-sections"><section class="attendance-section"><h3>Dienstplan importieren</h3><p class="sub" style="margin:8px 0 14px">Screenshot des Dienstplans im separaten Chat auswerten lassen und die JSON-Datei hier öffnen. Vor dem Speichern alle Tage und Mahlzeiten prüfen.</p><button class="primary" data-act="attendance-file">${icon('mdi:upload')} Anwesenheits-JSON öffnen</button></section>
        <section class="attendance-section"><h3>Ganztägige Anwesenheit für einen Zeitraum</h3><form data-form="attendance-range"><label class="formfield">Person<select name="person" required>${personOptions(this.people()[0])}</select></label><div class="formgrid"><label class="formfield">Von<input type="date" name="from" required value="${this.week}"></label><label class="formfield">Bis einschließlich<input type="date" name="to" required value="${plus(this.week,6)}"></label></div><label class="formfield">Ganztägig<select name="home"><option value="yes">Zu Hause (alle Mahlzeiten)</option><option value="no">Unterwegs (alle Mahlzeiten)</option></select></label><button type="submit">Vorschau erstellen</button></form></section></div>
        ${p?`<section class="attendance-section"><h3>Importvorschau · ${p.days.length} Tage</h3><form data-form="attendance-apply"><label class="formfield">Anwenden auf<select id="attendance-preview-person" name="person" required><option value="">Person wählen …</option>${personOptions(p.person)}</select></label><p class="sub">Nur die dargestellten Werte werden überschrieben. „—“ bedeutet unverändert.</p><div class="scroll" style="margin:12px 0"><table class="preview-table"><thead><tr><th>Datum / Dienst</th>${SLOTS.map(s=>`<th>${LABEL[s]}</th>`).join('')}</tr></thead><tbody>${p.days.map(d=>`<tr><td>${esc(date(d.date).toLocaleDateString('de-DE',{weekday:'short',day:'2-digit',month:'2-digit',year:'numeric'}))}${d.shift?`<br><small>${esc(d.shift)}</small>`:''}</td>${SLOTS.map(s=>`<td>${cell(d[s])}</td>`).join('')}</tr>`).join('')}</tbody></table></div><div class="row"><button type="button" data-act="attendance-cancel">Verwerfen</button><button type="submit" class="primary">Anwesenheit übernehmen</button></div></form></section>`:''}</div>`;
    }
    validateAttendance(raw){
      if(!raw||raw.schemaVersion!==1||raw.type!=='attendance'||!Array.isArray(raw.days)||!raw.days.length||raw.days.length>90)throw Error('Erwartet wird ein Anwesenheits-JSON (Version 1, 1 bis 90 Tage).');
      if(raw.person!=null&&(typeof raw.person!=='string'||raw.person.length>64))throw Error('Ungültige Personen-ID.');
      const seen=new Set(),days=[];
      for(const entry of raw.days){
        const d=entry?.date;
        if(typeof d!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(d)||dstr(date(d))!==d||seen.has(d))throw Error('Ungültiges oder doppeltes Datum: '+d);
        seen.add(d);
        const row={date:d},slots=SLOTS.filter(s=>Object.hasOwn(entry,s));if(!slots.length)throw Error('Keine Mahlzeitwerte am '+d);
        for(const s of slots){if(typeof entry[s]!=='boolean')throw Error('Anwesenheit muss true oder false sein: '+d);row[s]=entry[s];}
        if(typeof entry.shift==='string')row.shift=entry.shift.slice(0,120);
        days.push(row);
      }
      days.sort((a,b)=>a.date.localeCompare(b.date));return {person:this.people().includes(raw.person)?raw.person:'',days};
    }
    importAttendance(){
      const input=document.createElement('input');input.type='file';input.accept='.json,application/json';
      input.onchange=async()=>{try{const f=input.files[0];if(!f)return;this.attendancePreview=null;if(f.size>1000000)throw Error('Dienstplan-Datei zu groß.');this.attendancePreview=this.validateAttendance(JSON.parse(await f.text()));this.render();this.status('Dienstplan geladen. Bitte Vorschau prüfen.');}catch(e){this.attendancePreview=null;this.render();this.status('Dienstplan-Import fehlgeschlagen: '+e.message,true);}};
      input.click();
    }
    async applyAttendance(person){
      const p=this.attendancePreview;if(!p||!this.people().includes(person))return;
      if(!confirm('Anwesenheit von '+this.person(person)+' für '+p.days.length+' Tage übernehmen? Die gezeigten Werte werden überschrieben.'))return;
      if(await this.mutate('attendance_import',{person,days:p.days})){this.attendancePreview=null;this.render();}
    }
    renderHelp(){
      const labels={settings:'Einstellungen',week:'Wochenplan', 'today-view':'Tagesansicht', recipes:'Rezepte', shopping:'Einkaufsliste', pantry:'Vorräte', attendance:'Anwesenheit', diagnostics:'Diagnose'};
      return `<section class="help-page"><div class="help-intro"><h2>So funktioniert die Essensplanung</h2><p>Schritt für Schritt durch alle Funktionen. Die Anleitung ist auch ohne Verbindung zur Datenbank verfügbar.</p><div class="help-actions"><button class="primary" data-act="tab" data-key="week">${icon('mdi:calendar-week')} Zum Wochenplan</button><a href="https://github.com/lukastripp/essensplanung/blob/main/docs/HOWTO.md" target="_blank" rel="noopener noreferrer">Anleitung auf GitHub ${icon('mdi:open-in-new')}</a></div></div><div class="help-sections">${HELP_SECTIONS.map((section,i)=>`<details class="help-section" ${i===0?'open':''}><summary><span>${esc(section.title)}</span>${icon('mdi:chevron-down')}</summary><p class="help-lead">${esc(section.intro)}</p><ol>${section.steps.map(step=>`<li>${esc(step)}</li>`).join('')}</ol><button class="small" data-act="${section.tab==='settings'?'settings':'tab'}" data-key="${esc(section.tab)}" ${section.tab==='settings'&&!this.data?'disabled':''}>Zu ${esc(labels[section.tab])} ${icon('mdi:chevron-right')}</button></details>`).join('')}</div></section>`;
    }
    renderDiagnostics(){
      const d=this.diagnostics;
      const header=`<div class="row"><div><h2>SQLite-Diagnose</h2><p class="sub">Lokale Datenbank · Nur lesende Diagnose</p></div><span class="grow"></span><button data-act="refresh">${icon('mdi:refresh')} Aktualisieren</button><button class="primary" data-act="db-check">${icon('mdi:database-check-outline')} Integrität prüfen</button></div>`;
      if(!d)return header+`<p class="emptytext">${this.isError?'Keine aktuelle Diagnose verfügbar.':'Diagnose wird geladen …'}</p>`;
      const size=d.sizes||{},total=Object.values(size).filter(v=>v!=null).reduce((a,b)=>a+b,0),check=this.integrityCheck;
      const row=(name,value)=>`<div class="detailrow"><span>${esc(name)}</span><strong>${esc(value??'—')}</strong></div>`;
      return header+`<div class="diag-grid">
        <section><h3>Verbindung</h3><div class="diag-status ${d.status==='ok'?'':'error'}">${icon(d.status==='ok'?'mdi:check-circle-outline':'mdi:alert-circle-outline')} ${d.status==='ok'?'Erreichbar':'Fehler'}</div>${row('Datei',d.database)}${row('SQLite-Version',d.sqlite_version)}${row('Schema-Version',d.schema)}${row('Journal-Modus',d.journal_mode)}${row('Letzte Abfrage',dateTime(d.checked_at))}${row('Letzte Integritätsprüfung',check?((check.status==='ok'?'OK':check.status==='error'?'Fehler':'Nicht möglich')+' · '+dateTime(check.time)):'Noch nicht geprüft')}</section>
        <section><h3>Speicher</h3><div class="stat"><strong>${size.database==null?'—':bytes(total)}</strong><small>Gesamtgröße inkl. Nebendateien</small></div>${row('Datenbankdatei',bytes(size.database))}${row('WAL',bytes(size.wal))}${row('SHM',bytes(size.shm))}${row('Rollback-Journal',bytes(size.journal))}${row('Seitengröße',bytes(d.page_size))}${row('Seiten',d.page_count)}${row('Freie Seiten',d.free_pages)}</section>
        <section><h3>Datenbanktabellen</h3>${(d.tables||[]).map(t=>row(({recipe:'Rezepte',attendance:'Tagesanwesenheit',meal_attendance:'Mahlzeiten-Anwesenheit',meal:'Mahlzeiten',meal_extra:'Weitere Mahlzeitenrezepte',day_recipe:'Rezepte in Tagesnotizen',person:'Personen',person_attendance:'Anwesenheit (Personen)',shopping_product:'Vorratseinstellungen',shopping_week:'Einkaufsstatus',day_reminder:'Erinnerungen',meta:'Metadaten'})[t.name]||t.name,nfmt(t.rows))).join('')||'<p class="emptytext">Keine Tabellendaten verfügbar.</p>'}</section>
        </div><section class="diag-logs"><div class="row"><h3>Ereignisprotokoll</h3><span class="grow"></span><small>Letzte ${(d.logs||[]).length} Ereignisse · max. 150 · seit HA-Start</small></div><div class="diag-events">${(d.logs||[]).map(l=>`<div class="diag-event"><span class="sub">${esc(dateTime(l.time))}</span><strong class="${l.level==='error'?'error':l.level==='warning'?'warning-level':''}">${esc(({error:'Fehler',warning:'Warnung',info:'Info'})[l.level]||l.level)}</strong><span>${esc(l.message)}</span></div>`).join('')||'<p class="emptytext">Keine Ereignisse vorhanden.</p>'}</div><p class="sub" style="margin-top:10px">Nur Meldungen der Essensplanung; vollständige HA-Protokolle unter Einstellungen → System → Protokolle.</p></section>`;
    }
    show(e){if(e.type!=='cook')this.releaseWake();this._editor=e;this.render();if(e.type==='detail'&&e.recipe.has_photo){this.api('photo',{id:e.recipe.id}).then(result=>{if(this._editor!==e)return;const el=this.shadowRoot.querySelector('[data-photo-view]');const src=safePhoto(result.photo);if(el&&src){el.src=src;el.hidden=false;}}).catch(()=>{});}}
    close(){if(this.busy&&this._editor?.type==='import-batch')return;this.releaseWake();this._editor=null;this.render();}
    meal(day,slot){return this.data.days.find(x=>x.day===day)?.meals[slot];}
    detail(r,day,slot){if(!r)return;const p=day?this.data.days.find(x=>x.day===day):null;const m=day?this.meal(day,slot):null;this.show({type:'detail',recipe:r,day,slot,portions:m?.cook_total||m?.demand||m?.portions||(p?Math.max(1,countEat(p,slot)):r.servings)});}
    renderDialog(){
      const e=this._editor;let content='',title='';
      if(e.type==='meal'){
        const m=this.meal(e.day,e.slot),ids=recipeIds(m),event=m.kind==='event';title=LABEL[e.slot]+' · '+fmt(e.day);
        const recipes=this.data.recipes.filter(r=>!r.archived||ids.includes(r.id)).sort((a,b)=>Number(mealFits(b,e.slot)&&mealType(b)!=='prep')-Number(mealFits(a,e.slot)&&mealType(a)!=='prep'));
        const choice=r=>`<label class="recipe-choice" data-meal-search="${esc(r.name.toLowerCase())}"><input type="checkbox" name="recipe_ids" value="${r.id}" ${ids.includes(r.id)?'checked':''}><span>${esc(r.name)} <small>${MEAL_TYPES[mealType(r)]} · ${r.categories.map(c=>LABEL[c]).join(', ')}${r.archived?' · Archiviert':''}</small></span></label>`;
        content=`<form data-form="meal">
          <div class="checks"><label><input id="meal-event" name="is_event" type="checkbox" ${event?'checked':''}> Als Ereignis / Platzhalter (kein Rezept)</label></div>
          <label class="formfield">Bezeichnung <small>Optional bei einer Mahlzeit, erforderlich bei einem Platzhalter.</small><input id="meal-title" name="title" maxlength="120" value="${esc(m.title||'')}" ${event?'required':''} placeholder="z. B. DIY-Brötchen + Ei oder Raclette bei Freunden"></label>
          <label id="event-category" class="formfield" ${event?'':'hidden'}>Ereigniskategorie<select name="event_type" ${event?'':'disabled'}>${Object.entries(EVENT_LABEL).map(([v,l])=>`<option value="${v}" ${(m.event_type||'other')===v?'selected':''}>${l}</option>`).join('')}</select><small>Platzhalter bleiben sichtbar, auch wenn beide unterwegs sind; keine Zutaten oder kcal werden berechnet.</small></label>
          <fieldset id="meal-recipe-options" class="meal-options" ${event?'hidden disabled':''}>
          <div class="formfield">Rezepte aus dem Bestand <small>Mehrere Haken möglich. Vorbereitung (z. B. Brot backen) vorzugsweise über Tagesnotizen einplanen. Manuelle Auswahl bleibt frei.</small><input id="meal-recipe-search" placeholder="Rezepte suchen …"><div class="selection-list">${recipes.map(choice).join('')||'<small>Noch keine Rezepte vorhanden.</small>'}</div></div>
          <label class="formfield">Oder weiteres neues Rezept anlegen<input name="new_name" maxlength="120" placeholder="z. B. Brötchen"></label>
          <label class="formfield">Portionen für alle Rezepte (Standard: ${countEat(this.data.days.find(x=>x.day===e.day),e.slot)})<input name="portions" type="number" min="1" max="20" value="${m.portions??''}"></label>
          <div class="formfield">Wer benötigt eine Portion? <small>Unabhängig von der Anwesenheit. Automatisch = Anwesenheit oder persönliche Mitnehm-Regel.</small>${this.people().map(p=>{const val=this.data.days.find(x=>x.day===e.day)?.participation_overrides?.[e.slot]?.[p];return `<label class="formfield">${esc(this.person(p))}<select name="eats_${esc(p)}"><option value="auto" ${val==null?'selected':''}>Automatisch</option><option value="yes" ${val===true?'selected':''}>Portion einplanen</option><option value="no" ${val===false?'selected':''}>Keine Portion</option></select></label>`;}).join('')}</div>
          ${this.leftoverBadge(m,e.day,e.slot,true)}${m.kind!=='event'&&ids.length?`<button type="button" class="small" data-act="leftover-register" data-day="${e.day}" data-slot="${e.slot}">${icon('mdi:food-takeout-box-outline')} Tatsächliche Reste erfassen</button>`:''}
          <label class="formfield">Meal-Prep: Kochmenge insgesamt<input name="cook_portions" type="number" min="1" max="100" value="${m.cook_portions??''}" placeholder="Automatisch nach Bedarf"><small>Mehrere Portionen vorkochen. Verknüpfte Restemahlzeiten erhöhen die Kochmenge bei Bedarf.</small></label>
          <label class="formfield">Reste aus einer früheren Mahlzeit<select name="leftover_source"><option value="">Frisch zubereiten</option>${(this.data.leftover_candidates||[]).filter(c=>c.day>=plus(e.day,-7)&&(c.day<e.day||c.day===e.day&&SLOTS.indexOf(c.slot)<SLOTS.indexOf(e.slot))).map(c=>`<option value="${c.day}|${c.slot}" ${m.source_day===c.day&&m.source_slot===c.slot?'selected':''}>${fmt(c.day)} · ${LABEL[c.slot]} · ${esc(c.recipe_ids.map(id=>this.recipe(id)?.name||'').join(' + '))} (${c.remaining} P. frei)</option>`).join('')}</select><small>Rezept wird aus der Quelle übernommen. Bitte Lagerfähigkeit selbst prüfen.</small></label>
          <label class="formfield">Vorbereitete Portionen aus Vorrat<select name="prepared_id"><option value="">Keine Charge verknüpfen</option>${(this.data.prepared_batches||[]).filter(b=>b.id===m.prepared_id||b.available>0&&b.ready_on<=e.day&&(!b.best_before||b.best_before>=e.day)).map(b=>`<option value="${esc(b.id)}" ${m.prepared_id===b.id?'selected':''}>${esc(this.recipe(b.recipe_id)?.name)} · ${STORAGE[b.location]} · ${b.available} frei${b.planned?' (geplant)':''}</option>`).join('')}</select><small>Das Chargenrezept wird ergänzt. Nur reservierte Portionen dieses Rezepts entfallen beim Einkauf. Andere Rezepte werden normal eingekauft.</small></label><label class="formfield">Portionen aus der Charge (leer = aktueller Bedarf)<input name="prepared_portions" type="number" min="1" max="100" value="${m.prepared_portions??''}"></label>
          ${m.prepared_id?`<p class="sub">${m.prepared_shortfall?'Bedarf hat sich geändert. Reservierung prüfen und neu speichern. ':''}${m.prepared_used?'Entnahme bereits gebucht. Änderungen erst nach Rückbuchung.':'Reservierung reduziert den freien Bestand, nicht die tatsächliche Menge.'}</p><button type="button" class="small" data-act="${m.prepared_used?'batch-undo':'batch-consume'}" data-id="${esc(m.prepared_id)}" data-day="${e.day}" data-slot="${e.slot}" ${!m.prepared_used&&(e.day>dstr(new Date())||m.prepared_portions>m.demand||(this.data.prepared_batches||[]).find(b=>b.id===m.prepared_id)?.planned)?'disabled':''}>${m.prepared_used?'Entnahme rückgängig':'Entnahme bestätigen'}</button>`:''}
          </fieldset><label class="formfield">Notiz<textarea name="note" maxlength="500">${esc(m.note)}</textarea></label>
          <div class="checks"><label><input type="checkbox" name="locked" ${m.locked?'checked':''}> Fixieren (nicht würfeln / verschieben)</label></div>
          <div class="dialogfooter"><button type="button" class="danger" data-act="clear-meal">Leeren</button><button type="button" data-act="roll-one" ${m.locked||protectedMeal(m)||!countEat(this.data.days.find(x=>x.day===e.day),e.slot)?'disabled':''}>${icon('mdi:dice-5-outline')} ${this.recipePool==='rated'?'Favorit würfeln':'Würfeln'}</button><button class="primary" type="submit">Speichern</button></div></form>`;
      }else if(e.type==='leftover-register'){
        title='Reste übrig';content=this.renderLeftoverRegister(e);
      }else if(e.type==='leftover-plan'){
        title='Reste einplanen';content=this.renderLeftoverPlanning(e);
      }else if(e.type==='recipe'){
        const r=e.recipe;title=r.id?'Rezept bearbeiten':'Neues Rezept';
        const ingredients=(r.ingredients||[]).map(i=>[i.amount??'',i.unit||'',i.name].join(' | ')).join('\n');
        content=`<form data-form="recipe">${e.imported?'<p class="warning">JSON-Vorschau / Import: Bitte Angaben, Portionen und Einheiten prüfen. Erst Speichern übernimmt das Rezept.</p>':''}<label class="formfield">Name<input required name="name" maxlength="120" value="${esc(r.name||'')}" placeholder="Hühnerfrikassee"></label><div class="checks">${SLOTS.map(s=>`<label><input name="categories" type="checkbox" value="${s}" ${(r.categories||[]).includes(s)?'checked':''}>${LABEL[s]}</label>`).join('')}</div>
          <div class="formgrid"><label class="formfield">Mahlzeitenart<select name="meal_type">${Object.entries(MEAL_TYPES).map(([k,v])=>`<option value="${k}" ${(r.details?.meal_type||'auto')===k?'selected':''}>${esc(v)}</option>`).join('')}</select><small>${r.effective_meal_type?'Aktuelle Einstufung: '+MEAL_TYPES[r.effective_meal_type]+'. ':''}Mittag und Abend sind flexibel. Backrezepte werden nicht gewürfelt; über Tagesnotiz planen.</small></label><label class="formfield">Frühstücksregel<select name="breakfast_rule">${Object.entries(BREAKFAST_RULES).map(([k,v])=>`<option value="${k}" ${(r.details?.breakfast_rule||'auto')===k?'selected':''}>${esc(v)}</option>`).join('')}</select><small>Nur für Kategorie Frühstück. Ein Alltagsfrühstück darf sich oft wiederholen.</small></label></div>
          <div class="formgrid"><label class="formfield">Grundrezept für Portionen<input required type="number" name="servings" min="1" max="20" value="${r.servings||2}"></label><label class="formfield">kcal pro Portion (optional)<input type="number" min="0" max="10000" step="any" name="calories" value="${r.calories??''}" placeholder="Nicht gepflegt"></label></div>
          <div class="formgrid">${NUTRIENTS.map(([k,v])=>`<label class="formfield">${v} (g pro Portion, optional)<input type="number" min="0" max="10000" step="any" name="${k}" value="${r.details?.[k]??''}"></label>`).join('')}</div>
          <label class="formfield">Vorbereitete Beilage (optional)<select name="prepared_side"><option value="">Keine</option>${[...new Set([...(this.data.recipes||[]).filter(x=>x.id!==r.id&&!x.archived).map(x=>x.name),...(r.details?.prepared_side?[r.details.prepared_side]:[])])].sort().map(name=>`<option value="${esc(name)}" ${r.details?.prepared_side===name?'selected':''}>${esc(name)}</option>`).join('')}</select><small>Wird beim Würfeln mit vorbereiteten Portionen ergänzt, wenn eine freie Charge existiert. Hauptrezept ohne diese Beilage erfassen, sonst werden Nährwerte doppelt gezählt.</small></label><div class="checks"><label><input type="checkbox" name="portable_leftovers" ${r.details?.portable_leftovers?'checked':''}> Vorbereitete Portionen / Reste mitnehmbar</label></div>
          <label class="formfield">Zutaten <small>Pro Zeile: Menge | Einheit | Zutat, z. B. 250 | g | Reis. Ohne Menge: | | Salz.</small><textarea name="ingredients" rows="5" placeholder="250 | g | Reis\n2 | Stk. | Paprika">${esc(ingredients)}</textarea></label>
          <div class="formgrid">${[['prep_minutes','Arbeitszeit'],['cook_minutes','Koch-/Backzeit'],['rest_minutes','Ruhezeit']].map(([key,label])=>`<label class="formfield">${label} (Min.)<input type="number" min="0" max="10080" name="${key}" value="${r.details?.[key]??''}"></label>`).join('')}</div><label class="formfield">Schlagwörter (Komma-getrennt)<input name="tags" value="${esc((r.details?.tags||[]).join(', '))}" placeholder="schnell, vegetarisch"></label><label class="formfield">Geräte<input name="tools" value="${esc((r.details?.tools||[]).join(', '))}" placeholder="Backofen, Airfryer"></label><label class="formfield">Kochbücher<input name="cookbooks" value="${esc((r.details?.cookbooks||[]).join(', '))}" placeholder="Brot, Familienrezepte"></label><label class="formfield">Zubereitung<textarea name="instructions" rows="5" maxlength="16000">${esc(r.instructions||'')}</textarea></label><label class="formfield">Rezeptlink<input type="url" name="url" value="${esc(r.url||'')}" placeholder="https://…"></label>
          <div class="formfield">Rezeptfoto<label class="drop-photo" for="recipe-photo">${icon('mdi:image-plus-outline')} Foto hineinziehen oder auswählen<input id="recipe-photo" type="file" accept="image/jpeg,image/png,image/webp,image/*" hidden></label><small id="photo-status">${e.photo?'Importiertes Foto wird beim Speichern übernommen.':r.has_photo?'Ein Foto ist gespeichert. Neues Foto ersetzt es.':'Optional: Foto aus eurer Rezeptsammlung.'}</small><img class="photo" id="photo-preview" hidden><button type="button" class="small" data-act="remove-photo">Foto entfernen</button></div>
          <label class="formfield">Saisonauswahl<select id="season-mode" name="season_mode"><option value="auto" ${(r.season_mode||'auto')==='auto'?'selected':''}>Automatisch erkennen (regional)</option><option value="all" ${r.season_mode==='all'?'selected':''}>Ganzjährig</option><option value="prefer" ${r.season_mode==='prefer'?'selected':''}>In ausgewählten Monaten bevorzugen</option><option value="only" ${r.season_mode==='only'?'selected':''}>Nur in ausgewählten Monaten würfeln</option></select><small>${r.season_detected?.length?'Automatisch erkannt: '+esc(r.season_detected.join(', '))+' · '+esc(monthLabel(r.effective_season)||'keine gemeinsame Saison'):'Automatisch erkannt werden derzeit Kürbis, Spargel, Erdbeeren und Rhabarber.'}</small></label>
          <div id="season-months" class="season-months" ${['prefer','only'].includes(r.season_mode)?'':'hidden'}>${MONTHS.map((label,i)=>`<label><input type="checkbox" name="season_months" value="${i+1}" ${(r.season_months||[]).includes(i+1)?'checked':''}> ${label}</label>`).join('')}</div>
          <div class="checks"><label><input type="checkbox" name="favorite" ${r.favorite?'checked':''}> Zusätzlich beim Würfeln bevorzugen (manuell)</label></div><div class="dialogfooter">${r.id?`<button type="button" data-act="archive" data-rid="${r.id}" class="danger">${r.archived?'Reaktivieren':'Archivieren'}</button><button type="button" class="danger" data-act="delete-recipe" data-rid="${r.id}">Löschen</button>`:''}<button type="submit" class="primary">Rezept speichern</button></div></form>`;
      }else if(e.type==='detail'){
        const r=e.recipe;title=r.name;
        content=`<div>${r.categories.map(c=>`<span class="tag">${LABEL[c]}</span>`).join('')}${this.isFavorite(r)?'<span class="tag">★ Favorit (bewertet)</span>':''}${r.favorite?'<span class="tag">Manuell bevorzugt</span>':''}${this.seasonTag(r)}</div>
          <div class="recipe-info">${this.recipeTags(r)}</div><div class="formgrid"><label class="formfield">Portionen<input id="detail-portions" type="number" min="1" max="100" value="${e.portions}"></label><div class="stat" style="align-self:center"><strong>${r.calories==null?'—':nfmt(r.calories)}</strong><small>kcal pro Portion</small></div></div>
          <h3>Zutaten für <span id="portion-label">${e.portions}</span> Portion(en)</h3><div id="ingredient-detail">${this.ingredients(r,e.portions)}</div>
          <h3 style="margin-top:16px">Zubereitung</h3><p class="instructions">${esc(r.instructions||'Noch keine Zubereitung hinterlegt.')}</p>${r.url&&/^https?:\/\//.test(r.url)?`<p style="margin-top:12px"><a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">Originalrezept öffnen</a></p>`:''}
          ${r.has_photo?'<h3 style="margin-top:16px">Rezeptfoto</h3><img class="photo" data-photo-view hidden alt="Gespeichertes Rezeptfoto">':''}
          <h3 style="margin-top:16px">Rezeptstatistik</h3><div class="row"><span class="tag">${r.stats?.past||0} vergangene Planungen</span><span class="tag">${r.stats?.upcoming||0} anstehend</span><span class="tag">Zuletzt: ${esc(r.stats?.last||'Noch nie')}</span></div><p class="sub">Geplant, nicht tatsächlich gegessen.</p><div class="row">${NUTRIENTS.filter(([k])=>r.details?.[k]!=null).map(([k,v])=>`<span class="tag">${v}: ${nfmt(r.details[k])} g/P.</span>`).join('')}</div><h3 style="margin-top:16px">Planungshistorie (${r.history.length})</h3><div class="history">${r.history.slice(0,30).map(h=>`<span class="tag">${fmt(h.day)}${h.day.slice(0,4)} · ${LABEL[h.slot]||'Vorbereitung'}</span>`).join('')||'<small>Noch nicht eingeplant.</small>'}</div>
          <div class="row"><button class="primary" data-act="cook" data-rid="${r.id}">${icon('mdi:chef-hat')} Kochmodus</button><button data-act="duplicate" data-rid="${r.id}">${icon('mdi:content-copy')} Duplizieren</button><button data-act="rating" data-rid="${r.id}">${icon('mdi:star-outline')} Bewerten</button></div><div class="dialogfooter"><button data-act="archive" data-rid="${r.id}">${r.archived?'Reaktivieren':'Archivieren'}</button><button class="danger" data-act="delete-recipe" data-rid="${r.id}">Löschen</button><button data-act="export-one" data-rid="${r.id}">${icon('mdi:download')} Exportieren</button>${e.noteDay?`<button data-act="batch-from-note" data-day="${e.noteDay}" data-rid="${r.id}">Als Charge vorbereiten</button><button data-act="day-note" data-day="${e.noteDay}">Tagesnotiz</button>`:''}${e.day?`<button data-act="edit-meal" data-day="${e.day}" data-slot="${e.slot}">Mahlzeit ändern</button>`:''}<button class="primary" data-act="edit-recipe" data-rid="${r.id}">${icon('mdi:pencil-outline')} Rezept bearbeiten</button></div>`;
      }else if(e.type==='export'){
        title='Rezepte exportieren';
        content=`<form data-form="export"><p class="sub">Ein Rezept wird als einzelnes JSON-Objekt exportiert, mehrere als Rezeptsammlung. Auch archivierte Rezepte stehen zur Auswahl.</p><div class="row" style="margin-top:12px"><button type="button" class="small" data-act="export-select-all">Alle auswählen</button><button type="button" class="small" data-act="export-select-none">Auswahl aufheben</button><span class="grow"></span><small id="export-count">${e.ids.size} ausgewählt</small></div><div class="selection-list">${this.data.recipes.map(r=>`<label><input name="export_id" type="checkbox" value="${r.id}" ${e.ids.has(r.id)?'checked':''}> ${esc(r.name)} ${r.archived?'<span class="tag">Archiviert</span>':''}</label>`).join('')||'<small>Keine Rezepte vorhanden.</small>'}</div><div class="checks"><label><input name="photos" type="checkbox" ${e.photos?'checked':''}> Fotos einschließen</label></div><p class="sub">Ohne Fotos bleibt die Datei besonders klein. Der Export enthält keine Wochenplanung.</p><div class="dialogfooter"><button class="primary" type="submit" ${e.ids.size?'':'disabled'}>${icon('mdi:download')} JSON herunterladen</button></div></form>`;
      }else if(e.type==='import-batch'){
        title='Rezeptsammlung importieren';
        const names=new Set(this.data.recipes.map(r=>r.name.trim().toLowerCase()));
        content=`<form data-form="import-batch"><p class="sub">${e.recipes.length} Rezepte erkannt. Vorhandene Rezepte werden standardmäßig übersprungen.</p><div class="selection-list">${e.recipes.map(r=>`<div>${esc(r.name)} ${names.has(r.name.trim().toLowerCase())?'<span class="tag">Vorhanden</span>':'<span class="tag">Neu</span>'}</div>`).join('')}</div><div class="checks"><label><input name="replace" type="checkbox"> Vorhandene Rezepte mit gleichem Namen aktualisieren</label></div><p class="sub">Große Sammlungen werden automatisch in kleinen Paketen übertragen und gemeinsam gespeichert. Wochenpläne bleiben erhalten. Bei einem Validierungsfehler wird der gesamte Import abgebrochen.</p><p id="import-progress" class="sub" role="status" hidden></p><div class="dialogfooter"><button id="import-start" class="primary" type="submit">Import starten</button></div></form>`;
      }else if(e.type==='clear-week'){
        title='Woche leeren';content=this.renderClearWeek(e);
      }else if(e.type==='generate'){
        title='Woche würfeln';content=`<form data-form="generate"><p class="sub">Pro Tag maximal eine aktiv gekochte Hauptmahlzeit, bevorzugt wenn möglichst viele zu Hause sind (bei Gleichstand abends). Die andere ist schnell oder To-go. Bei Abwesenheit wird eine mitnehmbare Mahlzeit bevorzugt bzw. verlangt, soweit Essensbedarf besteht. Alltagsfrühstück darf sich wiederholen; besondere Frühstücke haben am Wochenende Vorrang. Back- und Vorbereitungsrezepte werden nicht gewürfelt. Saison und geschützte Mahlzeiten bleiben berücksichtigt.</p><label class="formfield">Rezept-Auswahl<select name="recipe_pool">${this.rollPoolOptions()}</select><small>Ein Stern von einer Person genügt. Nur Favoriten: keine unbewerteten Mahlzeiten automatisch wählen. Geschützte Einträge, ausdrücklich geplante Wiederholungen und verknüpfte Beilagen bleiben möglich.</small></label><label class="formfield">Planungsprofil<select name="profile"><option value="balanced">Ausgewogen</option><option value="work">Arbeitswoche</option><option value="quick">Schnelle Küche</option><option value="holiday">Urlaub / Zeit zum Kochen</option><option value="pantry">Vorräte aufbrauchen</option></select></label><div class="checks"><label><input type="checkbox" name="apply_recurring" checked> Wiederholungen zuerst einplanen</label><label><input type="checkbox" name="use_leftovers"> Geplante freie Reste vom Vortag verwenden</label><label><input type="checkbox" name="auto_batch"> Beim neuen Kochen gleich Portionen für den Folgetag einplanen</label><label><input type="checkbox" name="use_prepared"> Vorbereitete Portionen & verknüpfte Beilagen verwenden</label><label><input type="checkbox" name="reuse_fresh" ${this.data.settings?.planning?.reuse_fresh?'checked':''}> Frische Zutaten für mehrere Gerichte bevorzugen</label></div><p class="sub">Vorkochen und Vorratsnutzung nur auf Wunsch. Lagerfähigkeit und Transport selbst prüfen. Ernährungsrichtwerte, persönliche Bewertungen und Zeitbudgets beeinflussen die Auswahl nur als Präferenzen.</p><label class="formfield">Modus<select name="mode"><option value="fill">Nur freie Felder füllen</option><option value="all">Einfache, nicht fixierte Mahlzeiten neu würfeln</option></select></label><label class="formfield">Gewünschter Abstand zwischen Wiederholungen<select name="gap">${[0,7,14,21,28,42,60].map(n=>`<option value="${n}" ${n===14?'selected':''}>${n} Tage</option>`).join('')}</select></label><p class="sub">Bei kleinem Rezeptbestand wird nur der Wiederholungsabstand gelockert, nicht die Mahlzeitenart, Saison oder Favoritenauswahl. Wenn passende Rezepte fehlen, bleiben Felder frei; beim Neuwürfeln können unpassende, nicht geschützte Felder geleert werden.</p><div class="dialogfooter"><button class="primary" type="submit">${icon('mdi:dice-multiple-outline')} Würfeln</button></div></form>`;
      }else if(e.type==='url-import'){
        title='Rezept aus URL importieren';content=`<form data-form="url-import"><p class="sub">Öffentliche HTTPS-Rezeptseite mit strukturierten Rezeptdaten. Für HA-Administratoren. Keine Bilder, Logins oder automatische Übernahme.</p><label class="formfield">Rezept-URL<input name="url" type="url" placeholder="https://…" required></label><div class="dialogfooter"><button class="primary" type="submit">Rezeptvorschau laden</button></div></form>`;
      }else if(e.type==='duplicate'){
        title='Rezept duplizieren';content=`<form data-form="duplicate"><label class="formfield">Name der Variante<input name="name" required maxlength="120" value="${esc(e.recipe.name+' – Variante')}"></label><div class="dialogfooter"><button class="primary" type="submit">Kopie anlegen</button></div></form>`;
      }else if(e.type==='rating'){
        title='Rezept bewerten';content=`<form data-form="rating"><p class="sub">${esc(e.recipe.name)} · Jede Bewertung mit 1–5 Sternen macht das Rezept zum gemeinsamen Favoriten. Entfernt ihr die letzte Bewertung, ist es kein Favorit mehr.</p><label class="formfield">Person<select name="person">${this.allPeople().filter(p=>p.active).map(p=>`<option value="${p.id}">${esc(p.name)} (${e.recipe.ratings?.[p.id]||'—'})</option>`).join('')}</select></label><label class="formfield">Bewertung<select name="rating">${[5,4,3,2,1,0].map(n=>`<option value="${n}">${n?'★'.repeat(n)+' '+n+'/5':'Bewertung entfernen'}</option>`).join('')}</select></label><div class="dialogfooter"><button type="submit" class="primary">Speichern</button></div></form>`;
      }else if(e.type==='manual-add'){
        title=e.item?.manual_id?'Manuellen Einkauf ändern':'Produkt zur Einkaufsliste hinzufügen';content=`<form data-form="manual-add"><label class="formfield">Produkt<input name="name" maxlength="120" required value="${esc(e.item?.product_name||'')}"></label><div class="formgrid"><label class="formfield">Menge (optional)<input type="number" step="any" min="0.001" name="quantity" value="${e.item?.quantity??''}"></label><label class="formfield">Einheit<input name="unit" maxlength="30" placeholder="g, kg, ml, Stück" value="${esc(e.item?.unit||'')}"></label></div><div class="dialogfooter"><button class="primary" type="submit">Hinzufügen</button></div></form>`;
      }else if(e.type==='pantry-edit'){
        const r=e.item||{};title=r.product_key?'Vorrat bearbeiten':'Vorrat hinzufügen';content=`<form data-form="pantry-edit"><label class="formfield">Produkt<input name="name" maxlength="120" required value="${esc(r.name||'')}" ${r.product_key?'readonly':''}></label><label class="formfield">Vorratsstatus<select name="status">${Object.entries({unknown:'Nicht bewertet',enough:'Ausreichend',low:'Wird knapp',empty:'Leer'}).map(([k,v])=>`<option value="${k}" ${r.status===k?'selected':''}>${v}</option>`).join('')}</select></label><div class="formgrid"><label class="formfield">Vorhandene Menge (optional)<input name="quantity" type="number" step="any" min="0" value="${r.quantity??''}"></label><label class="formfield">Einheit<input name="unit" maxlength="30" value="${esc(r.unit||'')}" placeholder="g, kg, ml, Stück"></label><label class="formfield">Mindestreserve (optional)<input name="minimum" type="number" step="any" min="0" value="${r.minimum??''}"></label><label class="formfield">MHD (optional)<input type="date" name="best_before" value="${esc(r.best_before||'')}"></label></div><small>Bei gemessener Menge wird nur der fehlende Bedarf plus gewünschte Mindestreserve eingekauft; unvereinbare Einheiten bleiben getrennt.</small><div class="dialogfooter">${r.product_key?`<button type="button" class="danger" data-act="pantry-delete" data-key="${esc(r.product_key)}">Vorrat entfernen</button>`:''}<button class="primary" type="submit">Speichern</button></div></form>`;
      }else if(e.type==='batch'){
        const b=e.item||{},choices=this.data.recipes.filter(r=>!r.archived||r.id===b.recipe_id);
        title=b.id?'Vorbereitete Charge bearbeiten':'Vorbereitete Charge hinzufügen';
        content=`<form data-form="batch"><label class="formfield">Rezept<select name="recipe_id" required><option value="">Wählen …</option>${choices.map(r=>`<option value="${r.id}" ${r.id===b.recipe_id?'selected':''}>${esc(r.name)}</option>`).join('')}</select></label><div class="formgrid"><label class="formfield">Portionen insgesamt (inkl. reservierter)<input required type="number" min="0" max="1000" name="quantity" value="${b.quantity??''}"></label><label class="formfield">Lagerort<select name="location">${Object.entries(STORAGE).map(([k,v])=>`<option value="${k}" ${(b.location||'freezer')===k?'selected':''}>${v}</option>`).join('')}</select></label><label class="formfield">Bereit ab<input required name="ready_on" type="date" value="${esc(b.ready_on||dstr(new Date()))}"></label><label class="formfield">Lagerdatum bis (optional)<input name="best_before" type="date" value="${esc(b.best_before||'')}"></label></div>${b.origin_day?`<p class="sub">Verknüpft mit Tagesnotiz ${esc(b.origin_day)}. Die Zutaten bleiben dort in der Einkaufsliste.</p><label><input type="checkbox" name="planned" ${b.planned?'checked':''}> Noch nicht zubereitet (geplante Charge)</label>`:''}<label class="formfield">Notiz<input name="note" maxlength="250" value="${esc(b.note||'')}"></label><p class="sub">Die Menge ist der erfasste Bestand vor offenen Reservierungen. Zubereitung und Lagerfähigkeit bitte selbst bestätigen. Bei geplanten Chargen erst nach Zubereitung den Haken entfernen.</p><div class="dialogfooter">${b.id?`<button type="button" data-act="batch-delete" data-id="${esc(b.id)}" class="danger">Charge entfernen</button>`:''}<button type="submit" class="primary">Speichern</button></div></form>`;
      }else if(e.type==='pantry-consume'){
        const r=e.item;title='Verbrauch buchen';
        content=`<form data-form="pantry-consume"><p>${esc(r.name)} · ${nfmt(r.quantity)} ${esc(r.unit)} vorhanden</p><label class="formfield">Verbrauch (${esc(r.unit)})<input name="quantity" type="number" min="0.001" max="${r.quantity}" step="any" required></label><div class="dialogfooter"><button class="primary" type="submit">Verbrauch bestätigen</button></div></form>`;
      }else if(e.type==='templates'){
        title='Wochenvorlagen & Wiederholungen';content=`<h3>Wochenvorlagen</h3><p class="sub">Rezepte und Mahlzeiten aus dieser Woche speichern; beim Anwenden nur freie Felder füllen. Keine Anwesenheiten oder Notizen kopieren.</p><form data-form="template-save"><label class="formfield">Vorlagenname<input name="name" required maxlength="100" placeholder="Arbeitswoche"></label><button class="primary" type="submit">Aktuelle Woche speichern</button></form>${(this.data.templates||[]).map(t=>`<div class="row list-card"><strong>${esc(t.name)}</strong><span class="grow"></span><button data-act="template-apply" data-id="${esc(t.id)}">Anwenden</button><button class="danger small" data-act="template-delete" data-id="${esc(t.id)}">Löschen</button></div>`).join('')}
          <h3 style="margin-top:18px">Wiederkehrende Mahlzeiten</h3><p class="sub">Automatisch beim Öffnen aktueller oder zukünftiger Wochen, alternativ beim Anwenden oder Würfeln. Nur freie Zellen werden gefüllt und fixiert.</p><form data-form="recurring-save"><div class="formgrid"><label class="formfield">Wochentag<select name="weekday">${DAY.map((v,i)=>`<option value="${i}">${v}</option>`).join('')}</select></label><label class="formfield">Mahlzeit<select name="slot">${SLOTS.map(sl=>`<option value="${sl}">${LABEL[sl]}</option>`).join('')}</select></label><label class="formfield">Alle X Wochen<input type="number" name="interval" min="1" max="12" value="1" required></label><label class="formfield">Portionen (optional)<input type="number" name="portions" min="1" max="20"></label></div><label class="formfield">Rezept<select name="recipe_id" required><option value="">Wählen …</option>${this.data.recipes.filter(r=>!r.archived).map(r=>`<option value="${r.id}">${esc(r.name)}</option>`).join('')}</select></label><div class="checks"><label><input type="checkbox" name="auto" checked> Automatisch beim Öffnen einer Woche</label></div><button type="submit" class="primary">Wiederholung hinzufügen</button></form>${(this.data.recurring||[]).map(r=>`<div class="row list-card"><div><strong>${esc(this.recipe(r.recipe_id)?.name)}</strong><p class="sub">${DAY[r.weekday]} · ${LABEL[r.slot]} · alle ${r.interval_weeks} Wo. · ${r.auto?'automatisch':'manuell'}</p></div><span class="grow"></span><button class="small danger" data-act="recurring-delete" data-id="${esc(r.id)}">Löschen</button></div>`).join('')}<div class="dialogfooter"><button data-act="recurring-apply" class="primary">Wiederholungen für diese Woche anwenden</button></div>`;
      }else if(e.type==='timers'){
        title='Küchentimer';content=this.timerRows()+this.timerForm();
      }else if(e.type==='cook'){
        const r=e.recipe;title='Kochmodus · '+r.name;
        const steps=String(r.instructions||'Noch keine Zubereitung hinterlegt.').split(/\n+/).map(x=>x.trim()).filter(Boolean),step=Math.min(e.step,steps.length-1);
        const scale=e.portions/r.servings;
        content=`<div class="row"><strong>${e.portions} Portionen</strong><span class="grow"></span><small>Schritt ${step+1} von ${steps.length}</small></div><div class="cook-step" style="margin:12px 0">${esc(steps[step])}</div><div class="row"><button data-act="cook-prev" ${step===0?'disabled':''}>${icon('mdi:chevron-left')} Zurück</button><span class="grow"></span><button class="primary" data-act="cook-next" ${step>=steps.length-1?'disabled':''}>Weiter ${icon('mdi:chevron-right')}</button></div><h3 style="margin-top:16px">Zutaten abhaken</h3>${(r.ingredients||[]).map((ing,i)=>`<label class="cook-check ${e.checked.has(i)?'done':''}"><input type="checkbox" data-cook-ing="${i}" ${e.checked.has(i)?'checked':''}> ${esc(ing.amount==null?'nach Bedarf':nfmt(ing.amount*scale)+' '+ing.unit)} · ${esc(ing.name)}</label>`).join('')}<h3 style="margin-top:16px">Timer</h3>${this.timerRows()}${this.timerForm()}`;
      }else if(e.type==='settings'){
        title='Einstellungen · Personen & Planung';
        const options=p=>[...new Set([...this.notifyDevices,...(p.notify?[p.notify]:[])])].sort();
        content=`<form data-form="settings"><p class="sub">Mindestens eine, bis zu 20 aktive Personen. Deaktivierte Personen behalten ihre bisherigen Anwesenheiten; die aktive Personenzahl gilt für die gesamte Wochenansicht.</p>${e.people.map((p,i)=>`<div class="person-editor"><div class="row"><strong>${p.id?esc(p.name):'Neue Person'}</strong><span class="grow"></span><label class="sub"><input type="checkbox" data-person-index="${i}" data-field="active" ${p.active?'checked':''}> Aktiv</label>${!p.id?`<button type="button" class="small danger" data-act="person-remove" data-index="${i}">Entfernen</button>`:''}</div><label class="formfield">Name<input required name="person-name-${i}" data-person-index="${i}" data-field="name" maxlength="60" value="${esc(p.name)}"></label><label class="formfield">Handy-Benachrichtigungsdienst<select data-person-index="${i}" data-field="notify"><option value="">Kein Handy zugeordnet</option>${options(p).map(n=>`<option value="${esc(n)}" ${p.notify===n?'selected':''}>notify.${esc(n)}${!this.notifyDevices.includes(n)?' (nicht erkannt)':''}</option>`).join('')}</select></label><div class="formfield">Auch unterwegs Portion einplanen <small>Automatisch für diese Mahlzeiten; einzelne Tage im Mahlzeiteneditor überschreiben.</small><div class="checks">${SLOTS.map(s=>`<label><input type="checkbox" data-person-index="${i}" data-field="packed_slots" value="${s}" ${(p.packed_slots||[]).includes(s)?'checked':''}> ${LABEL[s]}</label>`).join('')}</div></div><div class="formfield"><strong>Ernährungsorientierung (freiwillig)</strong><div class="formgrid"><label class="formfield">Persönlicher Richtwert (kcal/Tag)<input type="number" min="1" max="20000" data-person-index="${i}" data-field="nutrition_target" value="${p.nutrition?.target??''}" placeholder="Optional"></label><label class="formfield">Orientierungsspielraum (± kcal)<input type="number" min="0" max="20000" data-person-index="${i}" data-field="nutrition_margin" value="${p.nutrition?.margin??''}" placeholder="Optional"></label></div><div class="checks">${[['show','Übersicht anzeigen'],['consider','Beim Würfeln berücksichtigen'],['macros','Makronährstoffe anzeigen']].map(([k,v])=>`<label><input type="checkbox" data-person-index="${i}" data-field="nutrition_${k}" ${p.nutrition?.[k]?'checked':''}> ${v}</label>`).join('')}</div><small>Keine Diätvorgaben: keine automatisch verkleinerten Portionen oder ausgelassenen Mahlzeiten; fehlende Werte bleiben unbekannt.</small></div>${p.notify?`<button type="button" class="small" data-act="notify-test" data-index="${i}">Testnachricht senden</button>`:''}</div>`).join('')}
        <h3 style="margin-top:18px">Planungsregeln</h3><label class="formfield">Bevorzugte aktive Arbeitszeit pro Tag (Minuten)<small>Nur bekannte Arbeitszeit der Rezepte; keine harte Grenze. Leer = keine Vorgabe.</small></label><div class="planning-budgets">${DAY.map((day,i)=>`<label class="formfield">${day}<input type="number" min="0" max="10080" data-budget="${i}" value="${e.planning?.time_budgets?.[i]??''}"></label>`).join('')}</div><div class="checks"><label><input type="checkbox" data-planning="reuse_fresh" ${e.planning?.reuse_fresh?'checked':''}> Überschneidende frische Zutaten bevorzugen</label></div>
        <div class="row"><button type="button" data-act="person-add">${icon('mdi:account-plus-outline')} Person hinzufügen</button><small id="notify-test-status" role="status"></small></div><p class="sub" style="margin-top:10px">Die Liste zeigt verfügbare notify.mobile_app-Dienste aus Home Assistant. Ist kein Handy vorhanden, die Companion App und Benachrichtigungsberechtigung prüfen und die Einstellungen erneut öffnen.</p><div class="dialogfooter"><button class="primary" type="submit">Speichern</button></div></form>`;
      }else if(e.type==='shop-product'){
        title=e.item.name;
        const cats=this.data.shopping_categories||['Sonstiges'];
        content=`<form data-form="shop-product"><p class="sub">Gesamtbedarf diese Woche: ${esc(quantityText(e.item))}</p><label class="formfield">Produktgruppe<select name="category">${cats.map(c=>`<option value="${esc(c)}" ${e.item.category===c?'selected':''}>${esc(c)}</option>`).join('')}</select></label><div class="checks"><label><input type="checkbox" name="stock" ${e.item.stock?'checked':''}> Dauerhafter Grundvorrat (standardmäßig vorhanden)</label></div><label class="formfield">Einkaufsort<input name="shop" maxlength="100" value="${esc(e.item.shop||'')}" placeholder="Gemüsestand, Supermarkt, Mühle"></label><label class="formfield">Produktname in der Liste<input name="display_name" maxlength="120" value="${esc(e.item.name)}"></label><label class="formfield">Weitere Synonyme (Komma-getrennt)<input name="aliases" value="${esc((e.item.aliases||[]).join(', '))}"><small>Nur wirklich identische Produkte zusammenfassen, keine verschiedenen Sorten.</small></label><p class="sub">Die Produktgruppe und Vorratseinstellung gelten auch in späteren Kalenderwochen. Diese Woche kann separat „Kaufen“ oder „Vorhanden“ gesetzt werden.</p><div class="dialogfooter"><button type="button" data-act="shop-pantry">Vorrat bearbeiten</button><button class="primary" type="submit">Speichern</button></div></form>`;
      }else if(e.type==='note'){
        const d=this.data.days.find(d=>d.day===e.day),links=d.note_recipes||[],byId=new Map(links.map(x=>[x.recipe_id,x]));
        title='Tagesnotiz · '+fmt(e.day);const reminder=d.reminder,targets=this.allPeople().filter(p=>p.active&&p.notify);
        const recipes=this.data.recipes.filter(r=>!r.archived||byId.has(r.id));
        content=`<form data-form="note"><label class="formfield">Notiz<textarea name="note" maxlength="500">${esc(d.note)}</textarea></label><div class="formfield">Rezepte / Vorbereitung <small>Zum Beispiel Brot backen. Ein verknüpftes Rezept kann direkt im Tageskopf geöffnet werden.</small><input id="note-recipe-search" placeholder="Rezepte suchen …"><div class="selection-list">${recipes.map(r=>{const item=byId.get(r.id);return `<div class="recipe-choice" data-note-search="${esc(r.name.toLowerCase())}"><label><input name="note_recipe_ids" type="checkbox" value="${r.id}" ${item?'checked':''}> ${esc(r.name)}</label><div class="note-options" ${item?'':'hidden'}><label><input type="checkbox" name="shopping_${r.id}" ${item?.shopping!==false?'checked':''}> Auf Einkaufsliste</label><label>Portionen <input name="prep_portions_${r.id}" type="number" min="1" max="20" value="${item?.portions??''}" placeholder="${r.servings}"></label></div></div>`;}).join('')||'<small>Noch keine Rezepte vorhanden.</small>'}</div><small>Ohne Portionsangabe gilt das vollständige Grundrezept. Einkaufsliste bei reinem Verweis abwählen, damit nichts doppelt gezählt wird.</small></div><div class="checks"><label><input id="note-reminder" name="reminder_enabled" type="checkbox" ${reminder?'checked':''}> Handy-Erinnerung für diese Tagesnotiz</label></div><fieldset id="reminder-options" class="reminder-options" ${reminder?'':'hidden disabled'}><div class="formgrid"><label class="formfield">Tage vorher<input type="number" name="reminder_days" min="0" max="7" value="${reminder?.days_before??1}"></label><label class="formfield">Uhrzeit<input type="time" name="reminder_time" value="${esc(reminder?.time||'18:00')}"></label></div><div class="checks">${targets.map(p=>`<label><input type="checkbox" name="reminder_recipients" value="${p.id}" ${(reminder?reminder.recipients.includes(p.id):targets.length===1)?'checked':''}> ${esc(p.name)}</label>`).join('')||'<p class="sub">Bitte zuerst ein Handy in den Einstellungen zuordnen.</p>'}</div><small>${reminder?.sent?.length?'Bereits an '+reminder.sent.length+' Empfänger übergeben.':'Standard: ein Tag vorher um 18:00 Uhr.'}</small></fieldset><div class="dialogfooter"><button class="primary" type="submit">Speichern</button></div></form>`;
      }
      return `<dialog class="dialog"><div class="dialoghead"><h2>${esc(title)}</h2><button class="bare" data-act="close" aria-label="Schließen">${icon('mdi:close')}</button></div>${content}<div class="err" role="alert"></div></dialog>`;
    }
    ingredients(r,p){return r.ingredients.map(i=>`<div class="detailrow"><span>${esc(i.name)}</span><strong>${i.amount==null?'nach Bedarf':nfmt(i.amount*p/r.servings)} ${esc(i.unit)}</strong></div>`).join('')||'<p class="emptytext">Noch keine Zutaten hinterlegt.</p>';}
    input(e){const t=e.target;if(['leftover-use','leftover-cover'].includes(t.id)&&this._editor?.type==='leftover-plan'){const ed=this._editor,c=ed.result?.choices[ed.selected],cover=this.shadowRoot.querySelector('#leftover-cover'),out=this.shadowRoot.querySelector('#leftover-remainder');if(c&&cover&&out){if(t.id==='leftover-use'&&c.comparable)cover.value=Number(Math.min(c.required,Math.max(0,Number(t.value)||0)*c.ratio).toFixed(6));out.textContent='Noch zuzubereiten / einzukaufen: '+nfmt(Math.max(0,c.required-(Number(cover.value)||0)))+' '+c.recipe_unit;}return;}if(t.dataset.personIndex!=null&&t.dataset.field==='name'&&this._editor?.type==='settings'){this._editor.people[Number(t.dataset.personIndex)].name=t.value;}if(t.id==='meal-recipe-search'||t.id==='note-recipe-search'){const attr=t.id==='meal-recipe-search'?'mealSearch':'noteSearch';this.shadowRoot.querySelectorAll(t.id==='meal-recipe-search'?'[data-meal-search]':'[data-note-search]').forEach(x=>{x.hidden=!x.dataset[attr].includes(t.value.toLowerCase())&&!x.querySelector('input[type=checkbox]').checked;});}if(t.id==='recipe-search'){this.search=t.value;this.shadowRoot.querySelectorAll('[data-name]').forEach(x=>{x.hidden=!x.dataset.name.includes(this.search.toLowerCase());});}if(t.id==='detail-portions'){const n=Number(t.value);if(Number.isInteger(n)&&n>=1&&n<=100){this._editor.portions=n;this.shadowRoot.querySelector('#portion-label').textContent=n;this.shadowRoot.querySelector('#ingredient-detail').innerHTML=this.ingredients(this._editor.recipe,n);}}}
    change(e){const t=e.target;
      if(this._editor?.type==='clear-week'&&['include_locked','include_events'].includes(t.name)){const ed=this._editor;ed[t.name==='include_locked'?'includeLocked':'includeEvents']=t.checked;ed.preview=null;this.render();return;}
      if(this._editor?.type==='leftover-plan'&&['target_day','target_slot','recipe_pool'].includes(t.name)){
        const k={target_day:'targetDay',target_slot:'targetSlot',recipe_pool:'pool'}[t.name];this._editor[k]=t.value;
        if(this._editor.result){this._editor.result=null;this.render();}return;
      }
      if(this._editor?.type==='settings'&&t.dataset.budget!=null){this._editor.planning.time_budgets[Number(t.dataset.budget)]=numberOrNull(t.value);return;}
      if(this._editor?.type==='settings'&&t.dataset.planning){this._editor.planning[t.dataset.planning]=t.checked;return;}
      if(t.dataset.personIndex!=null&&this._editor?.type==='settings'){const p=this._editor.people[Number(t.dataset.personIndex)];if(t.dataset.field?.startsWith('nutrition_')){const k=t.dataset.field.slice(10);p.nutrition??={};p.nutrition[k]=t.type==='checkbox'?t.checked:numberOrNull(t.value);return;}if(t.dataset.field==='packed_slots'){const vals=new Set(p.packed_slots||[]);t.checked?vals.add(t.value):vals.delete(t.value);p.packed_slots=[...vals];}else p[t.dataset.field]=t.dataset.field==='active'?t.checked:t.value;if(t.dataset.field==='notify')this.render();return;}
      if(t.id==='recipe-added'){this.addedFilter=t.value;this.render();return;}
      if(t.id==='bank-favorites'){if(!['all','rated','unrated'].includes(t.value))return;this.bankFilter=t.value;try{window.localStorage.setItem('essensplanung.week.recipeFilter',t.value);}catch{}if(this.pick&&!this.bankMatches(this.recipe(this.pick)))this.pick=null;this.render();this.shadowRoot.querySelector('#bank-favorites')?.focus();return;}
      if(t.id==='recipe-favorites'){this.favoriteFilter=t.value;this.render();return;}
      if(t.id==='recipe-sort'){this.recipeSort=t.value;this.render();return;}
      if(t.id==='meal-type-filter'){this.mealTypeFilter=t.value;this.render();return;}
      if(t.id==='recipe-label'){this.recipeLabel=t.value;this.render();return;}
      if(t.dataset.cookIng!=null&&this._editor?.type==='cook'){const i=Number(t.dataset.cookIng);t.checked?this._editor.checked.add(i):this._editor.checked.delete(i);t.closest('label')?.classList.toggle('done',t.checked);return;}
      if(t.id==='shop-filter'){this.shopFilter=t.value;this.render();return;}
      if(t.id==='shop-sort'){this.shopSort=t.value;this.render();return;}
      if(t.id==='season-mode'){this.shadowRoot.querySelector('#season-months').hidden=!['prefer','only'].includes(t.value);return;}
      if(t.id==='note-reminder'){const options=this.shadowRoot.querySelector('#reminder-options');options.hidden=!t.checked;options.disabled=!t.checked;return;}
      if(t.id==='meal-event'){const root=this.shadowRoot,o=root.querySelector('#meal-recipe-options'),c=root.querySelector('#event-category'),title=root.querySelector('#meal-title');o.hidden=t.checked;o.disabled=t.checked;c.hidden=!t.checked;c.querySelector('select').disabled=!t.checked;title.required=t.checked;if(t.checked&&!title.value.trim()){const m=this.meal(this._editor.day,this._editor.slot);title.value=recipeIds(m).map(id=>this.recipe(id)?.name).filter(Boolean).join(' + ').slice(0,120)||m.note?.slice(0,120)||'';}const roll=root.querySelector('[data-act="roll-one"]');if(roll){const m=this.meal(this._editor.day,this._editor.slot);roll.disabled=t.checked||m.locked||protectedMeal(m)||!countEat(this.data.days.find(x=>x.day===this._editor.day),this._editor.slot);}}else if(t.name==='note_recipe_ids'){const o=t.closest('.recipe-choice').querySelector('.note-options');o.hidden=!t.checked;}else if(t.id==='attendance-preview-person'){this.attendancePreview.person=t.value;}else if(t.name==='export_id'&&this._editor?.type==='export'){const id=Number(t.value);t.checked?this._editor.ids.add(id):this._editor.ids.delete(id);this.updateExportCount();}else if(t.name==='photos'&&this._editor?.type==='export'){this._editor.photos=t.checked;}else if(t.id==='category'){this.category=t.value;this.render();}else if(t.id==='archived'){this.showArchived=t.checked;this.render();}else if(t.dataset.shop!=null){const key=this.week+':'+t.dataset.shop;t.checked?this.checked.add(key):this.checked.delete(key);t.closest('label').classList.toggle('done',t.checked);}else if(t.id==='recipe-photo'&&t.files[0])this.readPhoto(t.files[0]);}
    async click(e){
      const b=e.target.closest?.('[data-act]');if(!b)return;const a=b.dataset.act, day=b.dataset.day,slot=b.dataset.slot,rid=Number(b.dataset.rid);
      if(a==='menu'){this.dispatchEvent(new Event('hass-toggle-menu',{bubbles:true,composed:true}));return;}
      if(this.busy&&!['close'].includes(a)&&!(a==='tab'&&b.dataset.key==='help'))return;
      if(['prev','next','today','seed'].includes(a)){this.week=a==='prev'?plus(this.week,-7):a==='next'?plus(this.week,7):a==='seed'?'2026-12-28':monday();this.pick=null;this.data=null;this.message='';this.render();this.load();return;}
      if(a==='refresh'){this.load();return;}
      if(a==='tab'){const previous=this.tab;this.tab=b.dataset.key;this.pick=null;if(this.tab==='today-view')this.selectedDay=dstr(new Date());if(previous==='diagnostics'){this.message='';this.isError=false;}this.render();if(this.tab!=='help'&&(this.tab==='diagnostics'||!this.data||previous==='diagnostics'))this.load();return;}
      if(a==='db-check'){this.loadDiagnostics(true);return;}
      if(!this.data)return;
      if(a==='timers'){this.show({type:'timers'});}
      else if(a==='day-prev'||a==='day-next'){this.selectedDay=plus(this.selectedDay,a==='day-prev'?-1:1);this.render();}
      else if(a==='today-jump'){this.selectedDay=dstr(new Date());this.week=monday();this.data=null;this.render();this.load();}
      else if(a==='templates')this.show({type:'templates'});
      else if(a==='template-apply')await this.mutate('template',{operation:'apply',id:b.dataset.id});
      else if(a==='template-delete'){if(confirm('Vorlage löschen?'))await this.mutate('template',{operation:'delete',id:b.dataset.id},false);}
      else if(a==='recurring-apply')await this.mutate('recurring',{operation:'apply'});
      else if(a==='recurring-delete'){if(confirm('Wiederholung löschen? Bestehende Mahlzeiten bleiben erhalten.'))await this.mutate('recurring',{operation:'delete',id:b.dataset.id},false);}
      else if(a==='manual-add')this.show({type:'manual-add',item:{}});
      else if(a==='manual-edit'){const item=this.shopItems().flatMap(i=>i.sources||[]).find(x=>x.manual_id===b.dataset.id);if(item)this.show({type:'manual-add',item});}
      else if(a==='manual-delete'){if(confirm('Manuellen Einkaufsanteil entfernen? Rezeptbedarf bleibt erhalten.'))await this.mutate('shopping_manual',{delete:true,id:b.dataset.id});}
      else if(a==='shop-pantry'){const i=this._editor.item;this.show({type:'pantry-edit',item:i.pantry||{product_key:i.key,name:i.name}});}
      else if(a==='leftover-register')this.openLeftoverRegister(day,slot);
      else if(a==='leftover-add')this.openLeftoverRegister(dstr(new Date()),null);
      else if(a==='leftover-kind'){this._editor.kind=b.dataset.kind;this.render();}
      else if(a==='stock-plan')this.openStockPlan(b.dataset.stockKind,b.dataset.stockId);
      else if(a==='leftover-plan')this.openLeftoverPlan(b.dataset.kind,b.dataset.id);
      else if(a==='leftover-select'){this._editor.selected=Number(b.dataset.index);this.render();}
      else if(a==='leftover-discard'){if(confirm('Freie Restmenge entfernen? Reservierte Mengen bleiben erhalten.'))this.mutate('leftover',{operation:'discard',id:b.dataset.id});}
      else if(['food-release','food-consume','food-undo'].includes(a)){const operation=a.slice(5);if(confirm(operation==='release'?'Restreservierung lösen? Das Rezept bleibt im Plan.':operation==='consume'?'Tatsächlichen Verbrauch bestätigen?':'Verbrauch zurückbuchen?'))this.mutate('leftover',{operation,day,slot});}
      else if(a==='batch-add')this.show({type:'batch',item:{}});
      else if(a==='batch-edit'){const selected=(this.data.prepared_batches||[]).find(x=>x.id===b.dataset.id);if(selected)this.show({type:'batch',item:selected});}
      else if(a==='batch-from-note'){const item=(this.data.prepared_batches||[]).find(x=>x.origin_day===day&&x.recipe_id===rid),note=this.data.days.find(x=>x.day===day)?.note_recipes?.find(x=>x.recipe_id===rid);if(note)this.show({type:'batch',item:item||{recipe_id:rid,quantity:note.portions||this.recipe(rid).servings,ready_on:day,origin_day:day,planned:true,location:'pantry'}});}
      else if(a==='batch-delete'){if(confirm('Charge entfernen? Nur ohne verknüpfte Mahlzeiten möglich.'))await this.mutate('prepared_batch',{operation:'delete',id:b.dataset.id});}
      else if(a==='batch-consume'||a==='batch-undo'){if(confirm(a==='batch-consume'?'Entnahme tatsächlich erfolgt?':'Entnahme zurückbuchen?'))await this.mutate('prepared_batch',{operation:a==='batch-consume'?'consume':'undo',id:b.dataset.id,day,slot});}
      else if(a==='pantry-consume'){const item=(this.data.pantry||[]).find(x=>x.product_key===b.dataset.key);if(item)this.show({type:'pantry-consume',item});}
      else if(a==='pantry-add')this.show({type:'pantry-edit',item:{}});
      else if(a==='pantry-edit'){const item=(this.data.pantry||[]).find(x=>x.product_key===b.dataset.key);if(item)this.show({type:'pantry-edit',item});}
      else if(a==='pantry-delete'){if(confirm('Vorratsdatensatz entfernen?'))await this.mutate('pantry',{delete:true,key:b.dataset.key});}
      else if(a==='url-import')this.show({type:'url-import'});
      else if(a==='duplicate')this.show({type:'duplicate',recipe:this.recipe(rid)});
      else if(a==='recipe-view'){this.recipeView=b.dataset.key==='list'?'list':'cards';this.render();}
      else if(a==='rating')this.show({type:'rating',recipe:this.recipe(rid)});
      else if(a==='cook'){const recipe=this.recipe(rid);if(!recipe)return;this.show({type:'cook',recipe,portions:this._editor?.portions||recipe.servings,step:0,checked:new Set()});this.keepAwake();}
      else if(a==='cook-prev'||a==='cook-next'){this._editor.step+=a==='cook-prev'?-1:1;this.render();}
      else if(a==='timer-cancel'||a==='timer-delete')await this.mutate('kitchen_timer',{operation:a==='timer-cancel'?'cancel':'delete',id:b.dataset.id},false);
      else if(a==='settings')await this.showSettings();
      else if(a==='person-add'){if(this._editor.people.length>=100){this.status('Zu viele Personen.',true);return;}this._editor.people.push({id:null,name:'',active:true,notify:''});this.render();}
      else if(a==='person-remove'){this._editor.people.splice(Number(b.dataset.index),1);this.render();}
      else if(a==='notify-test'){const p=this._editor.people[Number(b.dataset.index)],el=this.shadowRoot.querySelector('#notify-test-status');try{const r=await this.api('notify_test',{service:p.notify});if(el)el.textContent=r.notice;}catch(e){if(el)el.textContent=e.message||'Test fehlgeschlagen.';}}
      else if(a==='shop-state')await this.mutate('shopping_item',{key:b.dataset.key,status:b.dataset.state});
      else if(a==='shop-edit'){const item=this.shopItems().find(i=>i.key===b.dataset.key);if(item)this.show({type:'shop-product',item});}
      else if(a==='attendance'){const p=b.dataset.person,x=this.data.days.find(d=>d.day===day);await this.mutate('attendance',{day,person:p,slot,home:!isHome(x,slot,p)});}
      else if(a==='attendance-day'){const p=b.dataset.person,x=this.data.days.find(d=>d.day===day);await this.mutate('attendance',{day,person:p,home:countDay(x,p)===0});}
      else if(a==='day-note')this.show({type:'note',day});
      else if(a==='edit-meal')this.show({type:'meal',day,slot});
      else if(a==='detail-component')this.detail(this.recipe(rid),day,slot);
      else if(a==='detail-note'){const r=this.recipe(rid),item=(this.data.days.find(d=>d.day===day)?.note_recipes||[]).find(x=>x.recipe_id===rid);if(r&&item)this.show({type:'detail',recipe:r,portions:item.portions||r.servings,noteDay:day});}
      else if(a==='attendance-file')this.importAttendance();
      else if(a==='attendance-cancel'){this.attendancePreview=null;this.render();}
      else if(a==='detail-meal')this.detail(this.recipe(this.meal(day,slot).recipe_id),day,slot);
      else if(a==='detail')this.detail(this.recipe(rid));
      else if(a==='edit-recipe')this.show({type:'recipe',recipe:this.recipe(rid)});
      else if(a==='new-recipe')this.show({type:'recipe',recipe:{categories:['dinner'],servings:2,ingredients:[]}});
      else if(a==='clear-week')this.show({type:'clear-week',week:this.week,includeLocked:false,includeEvents:false,preview:null});
      else if(a==='generate')this.show({type:'generate'});
      else if(a==='close')this.close();
      else if(a==='pick'){this.pick=this.pick===rid?null:rid;this.render();}
      else if(a==='cancel-pick'){this.pick=null;this.render();}
      else if(a==='put'){this.put(this.pick,day,slot);}
      else if(a==='clear-meal'){const ed=this._editor;this.mutate('meal',{day:ed.day,slot:ed.slot,recipe_id:null});}
      else if(a==='roll-one'){const ed=this._editor;this.mutate('generate',{gap:14,fill_only:false,recipe_pool:this.recipePool,target:{day:ed.day,slot:ed.slot}});}
      else if(a==='delete-recipe'){const r=this.recipe(rid);if(!r)return;const links=(r.meal_links||0)+(r.note_links||0);const warning=links?`„${r.name}“ endgültig löschen? Es ist ${r.meal_links||0}× im Wochenplan und ${r.note_links||0}× in Tagesnotizen verknüpft. Die Rezeptverknüpfungen werden entfernt; vorhandene Mahlzeitentitel und Notizen bleiben erhalten. Alternativ archivieren. `:`„${r.name}“ endgültig löschen?`;if(confirm(warning))await this.mutate('delete_recipe',{id:rid,force:links>0});}
      else if(a==='archive'){const r=this.recipe(rid);if(!r.archived&&!confirm('Gericht archivieren? Es bleibt in vorhandenen Wochen erhalten.'))return;this.mutate('archive',{id:rid,archived:!r.archived});}
      else if(a==='remove-photo'){this._editor.photo='';const p=this.shadowRoot.querySelector('#photo-preview');p.hidden=true;this.shadowRoot.querySelector('#photo-status').textContent='Foto wird beim Speichern entfernt.';}
      else if(a==='import-recipe')this.importRecipe();
      else if(a==='export-recipes'||a==='export-one')this.show({type:'export',ids:new Set(a==='export-one'?[rid]:this.data.recipes.map(r=>r.id)),photos:false});
      else if(a==='export-select-all'||a==='export-select-none'){this._editor.ids=new Set(a==='export-select-all'?this.data.recipes.map(r=>r.id):[]);this.shadowRoot.querySelectorAll('input[name="export_id"]').forEach(x=>x.checked=this._editor.ids.has(Number(x.value)));this.updateExportCount();}
      else if(a==='copy-shop'){const items=this.shopItems().filter(i=>i.status==='buy'&&(this.shopFilter==='all'||i.category===this.shopFilter)),text=this.shopGroups(items).filter(x=>x[1].length).map(([cat,group])=>cat+'\n'+group.map(i=>i.name+': '+buyText(i)).join('\n')).join('\n\n');try{await navigator.clipboard.writeText(text);this.status('Offenen Einkauf kopiert.');}catch{this.status('Kopieren nicht möglich. Bitte Liste markieren und kopieren.',true);}}
    }
    put(rid,day,slot){
      const r=this.recipe(rid),m=this.meal(day,slot),d=this.data.days.find(d=>d.day===day);if(!r||!m)return;
      if(mealType(r)==='prep'){this.status('Vorbereitungsrezept: Bitte über eine Tagesnotiz einplanen oder bewusst im Mahlzeiteneditor verknüpfen.',true);return;}
      if(!mealFits(r,slot)){this.status('Dieses Rezept gehört nicht zu '+LABEL[slot]+'. Weitere Kategorien können im Mahlzeiteneditor gewählt werden.',true);return;}
      if(m.locked){this.status('Mahlzeit ist fixiert. Erst in der Bearbeitung entsperren.',true);return;}
      if(m.source_day||m.prepared_id||m.food_leftover||m.allocated){this.status('Resteverknüpfung zuerst bearbeiten.',true);return;}
      if(m.kind==='event'){this.status('Dieser Platzhalter ist geschützt. Erst im Editor als Mahlzeit umstellen.',true);return;}
      const ids=recipeIds(m);if(ids.includes(rid)){this.status('Rezept ist bereits Teil dieser Mahlzeit.');return;}
      if(ids.length>=12){this.status('Maximal 12 Rezepte pro Mahlzeit.',true);return;}
      if(!countEat(d,slot)&&!confirm('Bei dieser Mahlzeit ist niemand zu Hause. Trotzdem ein Rezept hinterlegen?'))return;
      this.mutate('meal',{day,slot,recipe_ids:[...ids,rid],kind:'meal',title:m.title||'',note:m.note,portions:m.portions,cook_portions:m.cook_portions,locked:false});
    }
    dragStart(e){const stock=e.target.closest?.('[draggable][data-stock-id]');if(stock){e.dataTransfer.setData('text/plain',JSON.stringify({stockKind:stock.dataset.stockKind,stockId:stock.dataset.stockId}));e.dataTransfer.effectAllowed='copy';return;}const planned=e.target.closest?.('[data-planned]');if(planned){e.dataTransfer.setData('text/plain',JSON.stringify({day:planned.dataset.day,slot:planned.dataset.slot}));e.dataTransfer.effectAllowed='move';return;}const el=e.target.closest?.('[draggable][data-rid]');if(el){e.dataTransfer.setData('text/plain',el.dataset.rid);e.dataTransfer.effectAllowed='copy';}}
    dragOver(e){const el=e.target.closest?.('[data-drop],.drop-photo');if(el){e.preventDefault();el.classList.add('over');e.dataTransfer.dropEffect=e.dataTransfer.effectAllowed==='move'?'move':'copy';}}
    drop(e){const el=e.target.closest?.('[data-drop],.drop-photo');if(!el)return;e.preventDefault();el.classList.remove('over');if(el.classList.contains('drop-photo')){if(e.dataTransfer.files[0])this.readPhoto(e.dataTransfer.files[0]);return;}if(this.busy)return;const raw=e.dataTransfer.getData('text/plain');if(raw.startsWith('{')){try{const from=JSON.parse(raw),to=el.dataset;if(['portion','ingredient'].includes(from.stockKind)&&typeof from.stockId==='string'){this.openStockPlan(from.stockKind,from.stockId,to.day,to.slot);return;}if(from.day===to.day&&from.slot===to.slot)return;const target=this.data.days.find(x=>x.day===to.day);if(this.meal(from.day,from.slot)?.kind!=='event'&&!countEat(target,to.slot)&&!confirm('Bei dieser Mahlzeit ist niemand zu Hause. Trotzdem verschieben?'))return;this.mutate('move',{from_day:from.day,from_slot:from.slot,to_day:to.day,to_slot:to.slot});}catch{}return;}const id=Number(raw);if(Number.isInteger(id)&&id>0)this.put(id,el.dataset.day,el.dataset.slot);}
    async readPhoto(file){
      const ed=this._editor;if(ed?.type!=='recipe')return;
      const status=this.shadowRoot.querySelector('#photo-status');if(!file.type.startsWith('image/')||file.size>30*1024*1024){status.textContent='Bitte ein Bild bis 30 MB auswählen.';return;}
      status.textContent='Foto wird verarbeitet …';ed.photoBusy=true;let bitmap;
      try{bitmap=await createImageBitmap(file);if(this._editor!==ed)return;const scale=Math.min(1,1800/Math.max(bitmap.width,bitmap.height)),canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));const ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);const photo=canvas.toDataURL('image/jpeg',.78);if(photo.length>2500000)throw Error('Zu groß');ed.photo=photo;const preview=this.shadowRoot.querySelector('#photo-preview');preview.src=photo;preview.hidden=false;status.textContent='Foto bereit – mit Rezept speichern.';}catch{status.textContent='Bild konnte nicht geöffnet werden. Bitte JPEG, PNG oder WebP verwenden.';}finally{bitmap?.close();ed.photoBusy=false;}
    }
    updateExportCount(){
      const n=this._editor.ids.size, label=this.shadowRoot.querySelector('#export-count'),button=this.shadowRoot.querySelector('form[data-form="export"] button[type="submit"]');
      if(label)label.textContent=n+' ausgewählt';if(button)button.disabled=!n;
    }
    async exportRecipes(ids,photos){
      if(this.busy||!ids.length)return;if(ids.length>500){this.status('Bitte maximal 500 Rezepte je Export auswählen.',true);return;}this.busy=true;
      try{
        const result=await this.api('export_recipes',{ids,photos});
        const recipes=result.recipes, payload=recipes.length===1?recipes[0]:{schemaVersion:1,recipes};
        const blob=new Blob([JSON.stringify(payload,null,2)],{type:'application/json'});
        if(blob.size>MAX_IMPORT_BYTES)throw Error('Export größer als 8 MiB. Bitte Fotos abwählen oder kleinere Auswahl exportieren.');
        const filename=recipes.length===1?'rezept-'+recipes[0].name.replace(/[^\p{L}\p{N}_-]+/gu,'-').slice(0,80)+'.json':'rezepte-'+dstr(new Date())+'.json';
        const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=filename;
        document.body.appendChild(link);
        try{link.click();}finally{link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
        this._editor=null;this.render();this.status(recipes.length+' Rezept(e) exportiert.');
      }catch(e){this.status('Export fehlgeschlagen: '+(e.message||'Unbekannter Fehler'),true);}
      finally{this.busy=false;}
    }
    importRecipe(){
      const input=document.createElement('input');input.type='file';input.accept='.json,application/json';
      input.onchange=async()=>{try{
        const f=input.files[0];if(!f)return;if(f.size>MAX_IMPORT_BYTES)throw Error('Datei größer als 8 MiB.');
        const raw=JSON.parse(await f.text());
        if(raw?.schemaVersion!=null&&raw.schemaVersion!==1)throw Error('Nicht unterstützte Importformat-Version.');
        const batch=Array.isArray(raw)||Array.isArray(raw?.recipes),rs=batch?(Array.isArray(raw)?raw:raw.recipes):[raw];
        if(!rs.length||rs.length>500)throw Error('Bitte 1 bis 500 Rezepte pro Datei.');
        const seen=new Set();
        for(const r of rs){
          if(!r||typeof r.name!=='string'||!r.name.trim()||r.name.length>120||!Array.isArray(r.categories)||!r.categories.length||r.categories.some(c=>!SLOTS.includes(c))||!Array.isArray(r.ingredients)||r.ingredients.length>100)throw Error('Format entspricht nicht der JSON-Vorlage.');
          if(r.ingredients.some(i=>!i||typeof i.name!=='string'||!i.name.trim()||i.name.length>120||(i.amount!=null&&(typeof i.amount!=='number'||!Number.isFinite(i.amount)||i.amount<=0||i.amount>100000))||(i.unit!==undefined&&(typeof i.unit!=='string'||i.unit.length>30))))throw Error('Ungültige Zutaten in '+r.name);
          if(r.servings!==undefined&&(!Number.isInteger(r.servings)||r.servings<1||r.servings>20))throw Error('Ungültige Portionszahl in '+r.name);
          if(r.calories!=null&&(typeof r.calories!=='number'||!Number.isFinite(r.calories)||r.calories<0||r.calories>10000))throw Error('Ungültige kcal-Angabe in '+r.name);
          if(r.details!==undefined&&(!r.details||typeof r.details!=='object'||Array.isArray(r.details)||(r.details.meal_type!==undefined&&!Object.hasOwn(MEAL_TYPES,r.details.meal_type))||(r.details.breakfast_rule!==undefined&&!Object.hasOwn(BREAKFAST_RULES,r.details.breakfast_rule))))throw Error('Ungültige Mahlzeitenart / Frühstücksregel in '+r.name);
          if(r.season_mode!==undefined&&!['auto','all','prefer','only'].includes(r.season_mode))throw Error('Ungültige Saisonregel in '+r.name);if(r.season_months!==undefined&&(!Array.isArray(r.season_months)||r.season_months.some(m=>!Number.isInteger(m)||m<1||m>12)))throw Error('Ungültige Saisonmonate in '+r.name);if(['favorite','archived'].some(k=>r[k]!==undefined&&typeof r[k]!=='boolean'))throw Error('Ungültiger Favoriten-/Archivstatus in '+r.name);
          if(['instructions','url'].some(k=>r[k]!==undefined&&typeof r[k]!=='string'))throw Error('Ungültiges Textfeld in '+r.name);
          const key=r.name.trim().toLowerCase();if(seen.has(key))throw Error('Doppelter Rezeptname in der Datei: '+r.name);seen.add(key);
          if(r.photo!==undefined&&r.photo!==''&&(!safePhoto(r.photo)||r.photo.length>2500000))throw Error('Ungültiges oder zu großes Rezeptfoto in '+r.name+'.');
        }
        if(batch){this.show({type:'import-batch',recipes:rs});return;}
        const r=rs[0],existing=this.data.recipes.find(x=>x.name.trim().toLowerCase()===r.name.trim().toLowerCase());
        if(existing&&!confirm('„'+existing.name+'“ existiert bereits. Inhalt im Rezepteditor prüfen und bei Bedarf aktualisieren?'))return;
        this.show({type:'recipe',imported:true,photo:r.photo,importArchived:r.archived,recipe:{id:existing?.id,name:r.name,categories:r.categories,servings:r.servings??2,calories:r.calories??null,ingredients:r.ingredients,instructions:r.instructions??'',url:r.url??'',favorite:r.favorite??existing?.favorite??false,archived:existing?.archived??false,has_photo:existing?.has_photo??false,season_mode:r.season_mode??existing?.season_mode??'auto',season_months:r.season_months??existing?.season_months??[],effective_season:existing?.effective_season??[],season_detected:existing?.season_detected??[],details:{...(existing?.details||{}),...(r.details||{})},effective_meal_type:existing?.effective_meal_type,effective_breakfast_rule:existing?.effective_breakfast_rule}});
      }catch(e){this.status('Import fehlgeschlagen: '+e.message,true);}};
      input.click();
    }
    submit(e){e.preventDefault();if(this.busy)return;const form=e.target,f=new FormData(form),ed=this._editor,t=form.dataset.form;
      if(t==='attendance-range'){
        try{const from=f.get('from'),to=f.get('to'),person=f.get('person'),home=f.get('home')==='yes',days=[];
          if(!from||!to||from>to||dstr(date(from))!==from||dstr(date(to))!==to)throw Error('Ungültiger Zeitraum.');
          for(let d=from;d<=to;d=plus(d,1)){if(days.length>=90)throw Error('Maximal 90 Tage pro Zeitraum.');days.push({date:d,breakfast:home,lunch:home,dinner:home,shift:home?'Ganztägig zu Hause':'Ganztägig unterwegs'});}
          this.attendancePreview=this.validateAttendance({schemaVersion:1,type:'attendance',person,days});this.render();
        }catch(e){this.status(e.message,true);}return;
      }
      if(t==='attendance-apply'){this.applyAttendance(f.get('person'));return;}
      if(!ed)return;
      if(t==='url-import'){this.fetchRecipeUrl(f.get('url'));return;}
      if(t==='duplicate'){this.mutate('duplicate_recipe',{id:ed.recipe.id,name:f.get('name')});return;}
      if(t==='rating'){this.mutate('recipe_rating',{id:ed.recipe.id,person:f.get('person'),rating:Number(f.get('rating'))});return;}
      if(t==='manual-add'){this.mutate('shopping_manual',{id:ed.item?.manual_id||null,name:f.get('name'),quantity:numberOrNull(f.get('quantity')),unit:f.get('unit')||''});return;}
      if(t==='leftover-register'){this.registerLeftover(ed,f);return;}
      if(t==='clear-week-preview'){this.previewClearWeek(ed,f);return;}
      if(t==='clear-week-confirm'){this.confirmClearWeek(ed,f);return;}
      if(t==='leftover-search'){this.searchLeftover(ed,f);return;}
      if(t==='leftover-apply'){this.applyLeftover(ed,f);return;}
      if(t==='batch'){this.mutate('prepared_batch',{operation:'save',id:ed.item.id||null,recipe_id:Number(f.get('recipe_id')),quantity:Number(f.get('quantity')),location:f.get('location'),ready_on:f.get('ready_on'),best_before:f.get('best_before')||null,origin_day:ed.item.origin_day||null,planned:f.has('planned'),note:f.get('note')||''});return;}
      if(t==='pantry-consume'){this.mutate('pantry_consume',{key:ed.item.product_key,quantity:Number(f.get('quantity'))});return;}
      if(t==='pantry-edit'){this.mutate('pantry',{key:ed.item.product_key||'',name:f.get('name'),status:f.get('status'),quantity:numberOrNull(f.get('quantity')),unit:f.get('unit')||'',minimum:numberOrNull(f.get('minimum')),best_before:f.get('best_before')||null});return;}
      if(t==='template-save'){this.mutate('template',{operation:'save',name:f.get('name')},false);return;}
      if(t==='recurring-save'){this.mutate('recurring',{operation:'save',weekday:Number(f.get('weekday')),slot:f.get('slot'),recipe_id:Number(f.get('recipe_id')),interval_weeks:Number(f.get('interval')),portions:numberOrNull(f.get('portions')),auto:f.has('auto')},false);return;}
      if(t==='timer'){this.mutate('kitchen_timer',{operation:'start',name:f.get('name'),minutes:Number(f.get('minutes')),recipients:f.getAll('recipients')},false);return;}
      if(t==='meal'){
        const event=f.has('is_event'),title=String(f.get('title')||'').trim(),selected=f.getAll('recipe_ids').map(Number),old=recipeIds(this.meal(ed.day,ed.slot)),ids=[...old.filter(id=>selected.includes(id)),...selected.filter(id=>!old.includes(id))];
        if(event&&!title){this.status('Bitte einen Titel für den Platzhalter eingeben.',true);return;}
        const source=String(f.get('leftover_source')||'').split('|'),useSource=!event&&Boolean(source[0]),participation=Object.fromEntries(this.people().filter(p=>['yes','no'].includes(f.get('eats_'+p))).map(p=>[p,f.get('eats_'+p)==='yes']));
        this.mutate('meal',{day:ed.day,slot:ed.slot,kind:event?'event':'meal',title,event_type:event?f.get('event_type'):'',recipe_ids:event?[]:ids,new_name:event||useSource?'':f.get('new_name')||'',note:f.get('note')||'',locked:f.has('locked'),portions:!event&&f.get('portions')?Number(f.get('portions')):null,participation:event?{}:participation,cook_portions:event||useSource?null:numberOrNull(f.get('cook_portions')),source_day:useSource?source[0]:null,source_slot:useSource?source[1]:null,prepared_id:event||useSource?null:f.get('prepared_id')||null,prepared_portions:numberOrNull(f.get('prepared_portions'))});
      }
      else if(t==='generate'){this.recipePool=f.get('recipe_pool')==='rated'?'rated':'all';this.mutate('generate',{recipe_pool:this.recipePool,fill_only:f.get('mode')==='fill',gap:Number(f.get('gap')),profile:f.get('profile')||'balanced',apply_recurring:f.has('apply_recurring'),use_leftovers:f.has('use_leftovers'),auto_batch:f.has('auto_batch'),use_prepared:f.has('use_prepared'),reuse_fresh:f.has('reuse_fresh')});}
      else if(t==='settings'){this.mutate('settings',{people:ed.people.map(p=>({id:p.id,name:p.name,active:p.active,notify:p.notify,packed_slots:p.packed_slots||[],nutrition:p.nutrition||{}})),planning:ed.planning});}
      else if(t==='shop-product'){this.mutate('shopping_product',{key:ed.item.key,category:f.get('category'),stock:f.has('stock'),shop:f.get('shop')||'',display_name:f.get('display_name')||ed.item.name,aliases:splitList(f.get('aliases')),week:this.week});}
      else if(t==='note'){const recipes=f.getAll('note_recipe_ids').map(Number).map(id=>({recipe_id:id,shopping:f.has('shopping_'+id),portions:f.get('prep_portions_'+id)?Number(f.get('prep_portions_'+id)):null}));const reminder=f.has('reminder_enabled')?{enabled:true,days_before:Number(f.get('reminder_days')),time:f.get('reminder_time'),recipients:f.getAll('reminder_recipients')}:null;this.mutate('day_note',{day:ed.day,note:f.get('note')||'',recipes,reminder});}
      else if(t==='export'){this.exportRecipes(f.getAll('export_id').map(Number),f.has('photos'));}
      else if(t==='import-batch'){this.importBatch(ed.recipes,f.has('replace'));}
      else if(t==='recipe'){
        if(ed.photoBusy){this.status('Bitte warten, das Foto wird noch verarbeitet.',true);return;}
        try{const categories=f.getAll('categories');if(!categories.length)throw Error('Bitte mindestens eine Kategorie auswählen.');
          const ingredients=String(f.get('ingredients')).split(/\r?\n/).filter(x=>x.trim()).map(line=>{const parts=line.split('|').map(x=>x.trim());if(parts.length!==3||!parts[2])throw Error('Zutaten im Format Menge | Einheit | Zutat eintragen.');const n=parts[0]?Number(parts[0].replace(',','.')):null;if(n!==null&&(!Number.isFinite(n)||n<=0))throw Error('Ungültige Zutatenmenge: '+parts[0]);return {amount:n,unit:parts[1],name:parts[2]};});
          const data={id:ed.recipe.id??null,name:f.get('name'),categories,servings:Number(f.get('servings')),calories:f.get('calories')===''?null:Number(f.get('calories')),ingredients,instructions:f.get('instructions'),url:f.get('url'),favorite:f.has('favorite'),season_mode:f.get('season_mode')||'auto',season_months:f.getAll('season_months').map(Number),details:{meal_type:f.get('meal_type')||'auto',breakfast_rule:f.get('breakfast_rule')||'auto',prep_minutes:numberOrNull(f.get('prep_minutes')),cook_minutes:numberOrNull(f.get('cook_minutes')),rest_minutes:numberOrNull(f.get('rest_minutes')),tags:splitList(f.get('tags')),tools:splitList(f.get('tools')),cookbooks:splitList(f.get('cookbooks')),prepared_side:f.get('prepared_side')||'',portable_leftovers:f.has('portable_leftovers'),...Object.fromEntries(NUTRIENTS.map(([key])=>[key,numberOrNull(f.get(key))]))}};if(ed.photo!==undefined)data.photo=ed.photo;if(ed.importArchived!==undefined)data.archived=ed.importArchived;this.mutate('recipe',data);
        }catch(err){this.status(err.message,true);}
      }
    }
  }
  customElements.define(TAG, EssensplanungPanel);
})();
