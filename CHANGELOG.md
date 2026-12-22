# Changelog

## [5.10.0] – in Arbeit

Neue Optik „Kommando-HUD“ – Teil 1: Grundgerüst für alle Seiten.

### Geändert
- **Farben und Karten:** dunkleres Navy mit feinem Raster im Hintergrund, Karten mit abgeschrägten Ecken und Eck-Klammern, kräftigeres Cyan als Akzentfarbe; Orange bleibt für den Engpass.
- **Schrift:** Überschriften, Menü und kleine Beschriftungen in Großbuchstaben (Oxanium), Fließtext und Tabellen unverändert. Hilfstexte etwas heller für besseren Kontrast.
- **Leuchten** nur am Fertigdatum, an Kennzahlen und an Fortschrittsbalken.
- **Knöpfe und Felder** kantiger; Hauptknöpfe als Umriss in Cyan.
- **Zielpläne-Reiter** so breit wie ihr Inhalt, mit Statuspunkt (Orange = Hauptplan, Grün = in Arbeit, Grau = noch nichts erledigt) und ★ statt „★ Hauptplan“. Die Knöpfe ◀ ▶ entfallen – Reihenfolge per Ziehen.

- **Übersicht:** Ist alles gedeckt, stehen „Gedeckt“ und die Karte „Kein Engpass“ in Grün statt Cyan/Orange. „Nächste Bauschritte“ steht oben, die Ressourcenentwicklung darunter über die volle Breite.
- **Ressourcenentwicklung neu:** öffnet mit dem Engpass des Plans (ohne Engpass: was noch fehlt, sonst das knappste Material; eigene Wahl bleibt je Plan bis zum Neuladen). Vier Kennzahlen: Bestand, Bedarf (fehlt/gedeckt), Ø pro Tag, Gedeckt am (mit konservativ/optimistisch). Legende über dem Diagramm, Ereignisse als Leiste unter der Achse – ein Punkt pro Tag mit Anzahl, Details beim Darüberfahren – statt senkrechter Linien. Prognose als Linie (realistisch) plus Band (konservativ bis optimistisch) mit Datum am Ziel, „heute“-Linie, Wochen-Achse, größere Schrift, große Zahlen als Mio./Mrd. „Letzte Änderung“ und „Ø pro Woche“ entfallen.

### Behoben
- Kopfzeile „Bis zum Ziel“: Nach einem Planwechsel blieben die Pulls des vorigen Plans stehen (z. B. „Keine nötig · 1.140 Pulls“ bei einem gedeckten Plan). Ist alles gedeckt, entfällt die Zeile jetzt, statt „Keine nötig · Keine nötig“ zu zeigen.
- Mobil: Ohne Seitenmenü landete der Inhalt in der schmalen Menüspalte, Seiten wurden dadurch breiter als der Bildschirm.

- **Shop:** „Fehlt danach“ zeigt „Alles gedeckt“, wenn nichts mehr fehlt. Angebote ohne Euro-Preis heißen „Preis unbekannt“ statt „€ offen“. Latinum-Materialien stehen oben als ein gedämpfter Hinweis statt einzeln mit „(per Latinum, zählt nicht)“. Restzeiten sind grau und werden erst unter 24 Stunden orange.
- **Checkboxen** im HUD-Stil im ganzen Planner.
- **Shop – Aufbau:** Erklärtexte der Auswahl stehen unter dem Namen, Bedienung rechts; Wirkung als drei Kennzahlen (Fertig mit Auswahl, Gewinn, Kosten) mit Unterzeile; gewählte Angebote im Katalog mit Streifen und Marke „in Auswahl“; „Fertig nur mit Einkommen“ groß wie in der Übersicht. Shop-Datei, Packs/Multiphasics im Detail und Pack-Pflege stehen zusammen in der Karte „Daten & Pflege“ (Import-Details eingeklappt).

- **Prognose:** Raten ab 1.000 ohne Nachkommastelle (ab 1 Mio. weiter als „Mio.“). Bei Schiffen steht unter der Tabelle „Bauzeit: Bei Schiffen nicht berücksichtigt“ wie in der Übersicht (vorher „0 Min.“). Veralteter Hinweis „Band erst ab 4.0“ entfernt.
- **Prognose – Aufbau:** Szenarien als drei Kennzahlen (Realistisch hervorgehoben, Engpass darunter). Die Material-Tabelle zeigt nur noch offene Materialien, gedeckte sind eingeklappt. Abschnitte: Markierungen als Chips („Sprung · zählt mit“ gelb, „Bau · zählt nicht“ orange) statt rotem Text, Listen brechen um, nur die letzten 8, ältere zum Aufklappen. „Verlauf der Prognose“ im Stil des neuen Ressourcen-Diagramms: Ereignisse (Plan-Import, Packs geändert) als Leiste unter der Achse, „heute“, Werte und Band beim Darüberfahren, Kennzahlen neu.
- **Verlauf:** In der Zeitleiste steht bei gedeckten Plänen „gedeckt seit …“ statt „voraussichtlich“ mit vergangenem Datum. Band und „heute“-Linie wie in den Diagrammen (Cyan statt Gelb). Kennzahlen der Treffsicherheit im neuen Stil.
- **Verlauf – Aufbau:** Zeitleiste: erreichte Ziele kurz beschriftet („14.11. · 3“), nur bei nahen Nachbarn versetzt, Namen im Tooltip; gedeckte Pläne grün. „Einkommen je Woche“ und „Fraktionsruf“ stehen jeweils über die volle Breite. Einkommen je Woche: lesbare Schrift, Ausbauten als Leiste unter der Achse (Details beim Darüberfahren), unsichere Wochen schraffiert, Ø-Linie. Fraktionsruf: Prognose groß rechts, vier Kennzahlen (neu: Fortschritt), beide Diagramme nebeneinander im neuen Stil. Treffsicherheit „stark daneben“ orange statt rot.
- **Protokoll:** Snapshot-Zeilen zeigen die drei größten Änderungen statt „24 von 24 Werten geändert“. Sprünge und Bau ohne Liste aller heutigen Pläne (sie betreffen das ganze Konto). Plan-Import zeigt beim Aufklappen Stufen vorher/nachher statt der kontoweiten Σ-Bestände. „(laut JSON)“ bei Gebäudeänderungen entfällt. Häkchen zum Vergleichen erst nach „Vergleichen“. Art als farbiger Chip, Filter kantig.
- **Bau-Reihenfolge:** Art als Chip, Pfeile ↑ ↓ erscheinen erst beim Darüberfahren (Ziehen geht weiter), erledigte Schritte ohne Pfeile und ab drei am Stück eingeklappt. Regeltext unter „ⓘ So wird sortiert“.
- **Ressourcen & Effizienzen:** Chip „knapp“ (mit Erklärung) statt eines unerklärten Strichs bei den Materialien, die nach dem Engpass als Nächstes knapp werden. Materialien ohne Bedarf zeigen „nicht nötig“ statt „0 · gedeckt · 100 %“. Stand-Zeile nur einmal, wenn 7★ und Σ aus demselben Import kommen. Zahlen in Mono, „Effizienzen: Wirkung“ als Kennzahlen, Entwicklungs-Hinweis „ab Version 2.1“ entfernt.
- **Wochenbericht:** Karten als Kennzahlen; in der Engpass-Karte „Bis zum Ziel: ca. n Packs“ mit Link zum Shop statt „Packs bis zum Ziel“. Ø-Werte ab 1.000 ohne Nachkommastelle, Zahlen in Mono. Ereignisse mit farbigem Chip und kurzem Datum („Mi., 16.12. 10:11“). Entwicklungs-Hinweis „ab 1.8.4“ entfernt.
- **Daten & Import:** Seitentitel heißt wie im Menü. Unten zwei kleine Karten nebeneinander: Sprache und „Letzte Änderungen“ (vorher in „Dateien aus der Mod“). Zeitstempel bei Import, Snapshots und Upgrade-Plänen in Mono, Import-Kasten in derselben Schriftgröße wie die Sicherung. Text zur Namen-Datei gekürzt.

### Behoben (Bau-Reihenfolge)
- „Kosten gedeckt“ rundete die Tage auf – der letzte Schritt lag dadurch bis zu einen Tag hinter dem Fertigdatum im Kopf.

### Behoben (Prognose)
- Abschnitte: Die Spalte „Behandlung“ (Automatisch/Nicht mitrechnen) lag rechts außerhalb des sichtbaren Bereichs, weil lange Markierungen die Tabelle verbreiterten.

### Neu
- **Mobil:** Leiste unten mit Übersicht, Prognose, Shop, Protokoll und „Mehr“ (öffnet das volle Menü). Bisher war das Menü auf schmalen Bildschirmen ausgeblendet.

## [5.9.0] – 2026-12-19

Neue Aufteilung der Oberfläche in drei Schritten (5.7 Umzüge, 5.8 Shop neu, 5.9 Protokoll und Verlauf) – alle drei sind in diesem Release enthalten, Details in den Abschnitten unten.

### Hinweis
- Userguide und README beschreiben die neue Aufteilung, Fraktionsruf, Multiphasics und den neuen Shop noch nicht; das folgt nach der Überarbeitung der Optik.


### Neu – Protokoll als Journal (Teil 3 der neuen Aufteilung)
- **Ein Journal statt drei Tabellen:** Snapshots, Plan-Messpunkte, Gebäudeänderungen laut Export, Sprünge und vermutliche Bauten, erreichte Ziele, Packkäufe und eigene Ereignisse stehen chronologisch in einer Liste, nach Tagen gegliedert.
- **Filter** nach Art (mit Anzahl) und nach Plan; der Planfilter zeigt die Einträge des Plans plus alles, was fürs ganze Konto gilt. Gleiche Sprünge oder Bau-Markierungen mehrerer Pläne erscheinen als ein Eintrag („4 Pläne: …“).
- **Einträge aufklappbar:** Snapshot mit den größten Änderungen und „Snapshot löschen“, Plan-Messpunkt mit Stufen und Σ-Beständen, Packkäufe und eigene Ereignisse löschbar.
- **Snapshot-Vergleich:** zwei Snapshots anhaken, der Vergleich erscheint darunter. Beim Filter „Packkäufe“ steht eine Summenzeile.
- „+ Packkauf“ und „+ Ereignis“ öffnen das Formular über der Liste. Ab 60 Einträgen lassen sich ältere nachladen.

### Geändert
- **Shop:** Die Seite heißt wieder „Shop“ (in den Testständen 5.7/5.8 „Beschaffen“). Bei Multiphasics steht jetzt dabei, in welche Pakete die Pulls gehen – in der Auswahl und bei „allein bis zum Ziel“.
- **Verlauf:** Erreichte Ziele haben in der Zeitleiste keine eigene Zeile mehr, sondern stehen als ✓ in einer Zeile „Erreicht“; am selben Tag erreichte sind zusammengefasst. Einkommen je Woche und Fraktionsruf stehen nebeneinander, „Erreichte Ziele und Treffsicherheit“ ist eingeklappt.
- Die eigene Ansicht „Snapshot-Historie“ entfällt; der Knopf unter Daten & Import öffnet das Protokoll mit dem Filter „Snapshots“.
- Protokoll zeigt wie Verlauf und Shop keine Zielpläne-Reiter mehr (eigener Planfilter). Verlauf und Protokoll sind auch ohne Zielplan erreichbar.

### Ebenfalls enthalten (5.7 und 5.8, nicht einzeln veröffentlicht – Details in den Abschnitten unten)
- **Menü neu gegliedert:** Plan (Übersicht, Bau-Reihenfolge, Ressourcen & Effizienzen, Prognose) · Konto (Shop, Verlauf, Protokoll) · Auswertung · Daten. Was-wäre-wenn entfällt, „Zieltermin prüfen“ steht im Tab Prognose.
- **Shop neu aufgebaut** (in 5.7/5.8 zwischenzeitlich „Shop“ genannt): Auswahl aus eigenen Pulls, Packs und Shop-Angeboten mit live gerechneter Wirkung (Fertigdatum, Tage früher, Kosten); Katalog nach Tagen sortiert, gleiche Wirkung zusammengefasst, Kleinkram eingeklappt, „zusätzlich“ bei bestehender Auswahl; bei Ketten „Inhalt je Stufe“ zum Aufklappen.
- **Übersicht schlanker:** zwei Karten (Engpass, Bauzeit), Zeile mit der Wirkung deiner Auswahl, „Plandaten verwalten“ und „Als Bild teilen“ im Menü ⋯, Zielpläne als kompakte Reiter; „Engpass rechnen mit“ entfällt.
- **Daten & Import:** Kasten „Dateien aus der Mod“ (Shop-Datei, Namen-Datei, Multiphasic-Pakete); Stationspack und Schiffs-Packs pflegst du unter Shop.

## [5.8.0] – nicht einzeln veröffentlicht, enthalten in 5.9.0

### Neu – Beschaffen (Teil 2 der neuen Aufteilung)
- **Deine Auswahl:** Pulls aus deinem Credit-Bestand, Packs und Shop-Angebote zusammenstellen. Mit „+“ kommt ein Angebot in die Auswahl, mit ✕ wieder heraus; Ketten kommen bis zur letzten Stufe, die für den Plan etwas bringt, die Stufe ist änderbar. Die Auswahl startet bei jedem Öffnen leer.
- **Wirkung live:** neues Fertigdatum, Tage früher, Kosten (Euro, wo bekannt, sonst „€ offen“), was danach noch fehlt und wie viele Pulls aus dem Bestand bzw. aus den Credits der Pakete kommen; eigene Pulls, die nichts mehr bringen, werden genannt. Je Quelle steht, was sie allein bis zum Ziel braucht.
- **Katalog „Passende Angebote“:** nach den Tagen sortiert, die ein Angebot allein bringt; Angebote mit gleicher Wirkung sind zusammengefasst (aufklappbar), unter einer wählbaren Schwelle (Standard 1 Tag) eingeklappt. Ist etwas ausgewählt, zeigt jedes Angebot zusätzlich, was es noch dazubringt – Wirkungen addieren sich nicht. Inhalt je Angebot aufklappbar, Abgelaufenes und im Spiel nicht Angezeigtes steht gesammelt darunter.
- Eigene Planwahl oben auf der Seite; Pulls und Packs lassen sich auch ohne Shop-Datei durchrechnen.

### Geändert
- **Übersicht:** Die Leiste „Engpass rechnen mit …“ entfällt. Die Zeile unter den Karten zeigt die Wirkung deiner Auswahl („Mit deiner Auswahl ≈ x Tage früher“), ohne Auswahl wie bisher „Bis zum Ziel: …“.
- Die bisherige Shop-Ansicht (Gesamtsicht mit Häkchen, Rangliste, Karten je Gruppe, Materialwahl) ist durch Auswahl und Katalog ersetzt. „Packs bis zum Ziel“, „Mit Multiphasics“ und die Pflege von Stationspack und Schiffs-Packs stehen eingeklappt unten auf der Seite.

## [5.7.0] – nicht einzeln veröffentlicht, enthalten in 5.9.0

### Geändert – neue Aufteilung (Teil 1: Umzüge)
- **Menü neu gegliedert:** Plan (Übersicht, Bau-Reihenfolge, Ressourcen & Effizienzen, Prognose) · Konto (Beschaffen, Verlauf, Protokoll) · Auswertung (Wochenbericht) · Daten (Daten & Import).
- **Seite „Shop“ heißt jetzt „Beschaffen“** und bündelt alles, was dir außer dem Einkommen hilft: oben „Bis zum Ziel“ (Packs und Multiphasics), darunter „Packs bis zum Ziel“ und „Mit Multiphasics“ (vorher im Prognose-Tab), dann die Shop-Angebote und unten die Pflege von Stationspack und Schiffs-Packs (vorher Daten & Import).
- **Prognose** (vorher „Prognose & Packs“) zeigt nur noch Fertigstellungsprognose, Verlauf der Prognose, Abschnitte und neu **Zieltermin prüfen**.
- **Was-wäre-wenn entfällt.** Packs rechnest du unter Beschaffen durch, den Wunschtermin im Tab Prognose.
- **Übersicht schlanker:** Die Karten „Packs bis zum Ziel“ und „Multiphasics bis zum Ziel“ sind nach Beschaffen umgezogen; im Kopf steht dafür eine Zeile „Bis zum Ziel: …“ mit Link. „Plandaten verwalten“ und „Als Bild teilen“ stecken im Menü ⋯ am Plan.
- **Zielpläne als kompakte Reiter** (Name, Prozent, Status) statt großer Kacheln; Reihenfolge weiter per Ziehen oder ◀ ▶.
- **Verlauf** gilt fürs ganze Konto und zeigt keinen Plan-Kopf mehr; die Ressourcenentwicklung bleibt in der Übersicht.
- **Daten & Import:** neuer Kasten „Dateien aus der Mod“ mit Shop-Datei (Stand, einlesen), Namen-Datei und Multiphasic-Paketen.

## [5.6.0] – 2026-12-19

### Neu
- **Seite „Shop“** (Navigation unter „Prognose & Packs“): aktuelle Shop-Angebote aus der Datei `store_offers_planner.json` (Lesetest der Mod), nach den Gruppen Empfohlen, Verbundene Angebote und Begrenzte Zeit. Je Paket Name, Preisart und Preisstufe (Euro nur, wo er im Spiel gesehen wurde, sonst „€ offen“), Ablaufzeit mit Restzeit, Inhalt mit Seltenheit. Abgelaufene und im Spiel nicht angezeigte Pakete zählen nicht und sind ausgeblendet oder deutlich markiert – auch ohne neuen Import.
- **Bezug zum Bauziel** (aktiver Plan): Restbedarf wie unter „Prognose & Packs“, Gesamtsicht über eine wählbare Auswahl (Paketinhalt, über Credits, Deckung, Überschuss, Echtgeld-Käufe, Tage früher) und eine Rangliste aller Angebote. Sortiert wird nach der Deckung für ein wählbares Material (Standard: Engpass), daneben „Tage früher“. 7★ Common wird gezeigt, zählt aber nicht.
- **Verkettete Angebote:** Stufen nur der Reihe nach, je Stufe einmal; bewertet wird kumuliert („bis Stufe 1“ … „ganze Kette“) mit Summe, Echtgeld-Stufen und Deckung. Läuft eine Stufe ab, ist die Kette nur bis zur Stufe davor erreichbar. In der Rangliste werden Stufen, die für das Ziel nichts ändern (z. B. Gratis-Stufen nur mit Offiziers-Splittern), mit der Zeile davor zusammengelegt.
- **Mehrphasige Credits aus Paketen** werden auf Wunsch eingerechnet: nach dem direkten Inhalt Pull für Pull über die Multiphasics-Pakete auf den verbleibenden Engpass verteilt (gleiche Logik wie „Mit Multiphasics“).
- **Import:** Knopf auf der Shop-Seite oder einfach unter „Daten & Import“ mitauswählen. Der Import ersetzt den alten Stand vollständig (Schlüssel bundle_id) und zeigt neue, weggefallene und geänderte Pakete. Format 1 und 2 der Datei werden gelesen. Eine kaputte oder falsche Datei lässt den bisherigen Stand stehen. Stand und OPS-Stufe stehen oben, ab 3 Tagen Alter mit Hinweis.
- **Namen-Datei:** `resource_names.json` oder `resource_names_all.json` getrennt einlesbar; bleibt gespeichert und liefert Namen für IDs ohne Namen.

### Ebenfalls enthalten (5.4 und 5.5, nicht einzeln veröffentlicht – Details in den Abschnitten unten)
- **Fraktionsruf (Seite Verlauf):** Fraktion wählbar, Stufe, Verlauf und Schätzung bis zur nächsten Stufe.
- **Multiphasics:** Credit-Bestand aus dem Spock's-Export, Paketdatei `multiphasic_bundles.json`, Karte „Mit Multiphasics“ im Prognose-Tab (Pull für Pull auf den größten Engpass).
- **Übersicht: „Engpass rechnen mit“** (Nur Einkommen / + Packs / + Multiphasics / beides) und Karte „Multiphasics bis zum Ziel“.

### Hinweis
- Userguide und README beschreiben Fraktionsruf, Multiphasics und Shop noch nicht; das folgt.

## [5.5.1] – nicht einzeln veröffentlicht, enthalten in 5.6.0

### Neu
- **Übersicht: „Engpass rechnen mit“** – Nur Einkommen / + Packs / + Multiphasics / + Packs & Multiphasics. Engpass-Karte und eine Zeile unter dem Fertigdatum zeigen das Szenario (Wert mit nur Einkommen durchgestrichen davor, gedeckte Materialien grün); unten steht, was die jeweils andere Quelle zusätzlich bringen würde. Packs und Pulls lassen sich eintippen oder mit −/+ ändern und starten bei jedem Öffnen bei 1; bei der Mischung kommen erst die Packs, dann verteilen sich die Pulls auf den Rest. Die Einstellung wirkt nur auf die Übersicht und gilt für alle Pläne; das große Fertigdatum bleibt bei „nur Einkommen“.
- **Karte „Multiphasics bis zum Ziel“** neben „Packs bis zum Ziel“: Pulls und Credits für den ganzen Bedarf und wie weit der eigene Bestand reicht. Die Karte der gewählten Quelle ist blau umrandet.

### Behoben
- 5.5.0 stürzte beim Öffnen ab, wenn Multiphasic-Pakete gespeichert waren (Werte wurden beim Start benutzt, bevor sie definiert waren).

### Geändert
- Fußzeile der Engpass-Karte: „Mit 1 Pack“ statt des Pack-Namens, damit Schiffs-Packs nicht mit gleichnamigen Multiphasic-Paketen verwechselt werden.

## [5.5.0] – nicht einzeln veröffentlicht, enthalten in 5.6.0

### Neu
- **Mit Multiphasics (Prognose-Tab, optional):** Der Planner rechnet aus, was deine Multiphasic Credits für den aktiven Plan bringen. Jeder Pull geht in das Paket aus dem Shop „Mehrphasisch“, das den aktuell größten Engpass am stärksten verkürzt; danach wird neu gerechnet, bis der Bestand aufgebraucht ist oder kein Pull das Datum mehr vorzieht. Die Karte zeigt Pulls und Credits je Paket, das neue Fertigdatum (realistisch), den Gewinn in Tagen, die Wirkung je Material und was es kostet, den Bedarf komplett zu decken. Gilt für Gebäude- und Schiffspläne. Jeder Plan rechnet mit dem ganzen Bestand – die Credits sind für alle Pläne gemeinsam, Ergebnisse nicht addieren.
- **Credit-Bestand aus dem Export:** Die Multiphasic Credits (Ressource 1546490552) werden aus jedem Spock's-Export gelesen; „Neue Exporte einlesen“ trägt sie für schon eingelesene Exporte nach.
- **Paketdatei einlesen:** `multiphasic_bundles.json` aus dem Lesetest der Mod über „Daten & Import › Multiphasic-Pakete“ oder einfach mit den Exporten auswählen/ziehen. Gespeichert wird, was die Pakete an 7★-Materialien, Schiffsteilen und Σ-Ressourcen (Tokens aufgelöst) bringen, und die OPS-Stufe beim Auslesen. Passt die OPS-Stufe im neuesten Export nicht mehr, erscheint eine Warnung.

### Hinweis
- 7★ Common zählt wie bisher nicht (per Latinum kaufbar); das Latinum aus den Pulls ist nicht eingerechnet; die Bauzeit bleibt unverändert.

## [5.4.0] – nicht einzeln veröffentlicht, enthalten in 5.6.0

### Neu
- **Fraktionsruf (Seite Verlauf):** Fraktion wählbar (Romulaner voreingestellt), Stufe, Fortschritt, Verlauf und Schätzung bis zur nächsten Stufe; „Neue Exporte einlesen“ trägt den Ruf in ältere Snapshots nach.

## [5.3.0] – 2026-11-29

Dieses Release enthält auch alle Änderungen aus 5.2.0 – vor allem: **Den Planner gibt es jetzt auch auf Englisch.** Er startet in der Sprache des Browsers, umstellbar unter Daten & Import › Sprache. Details im CHANGELOG, Abschnitt 5.2.0.

### Neu
- **Packkäufe eintragen (Protokoll):** Zeitpunkt, Pack (Stationspack oder Schiffs-Pack) und Anzahl. Der Planner zieht den gepflegten Packinhalt im passenden Abschnitt vom Einkommen ab. Käufe erscheinen als Ereignis „Pack gekauft“ und lassen sich wieder löschen.

### Geändert
- **Prognose rechnet mit deinem tatsächlichen Durchschnittseinkommen.** Bisher galten Abschnitte mit mehr als dem Dreifachen des Medians als „Pack“ und zählten nicht – bei Einkommen aus Events fiel so der Großteil heraus (in Bens Daten bis zu 96 % bei 7★ Uncommon Gas), die Termine lagen viel zu spät. Jetzt: realistisch = Durchschnitt der zählenden Abschnitte der letzten 6 Wochen, Event-Sprünge zählen mit („Sprung nach oben“), nur eingetragene Packkäufe werden abgezogen. Konservativ = schwache Wochen (unteres Viertel gleitender 7-Tage-Blöcke), optimistisch = starke Wochen (oberstes Zehntel).
- **Verbautes nur noch bei Baufortschritt:** Sinkt die Cost beim Neuimport, ohne dass mehr Stufen erledigt sind (z. B. weil erstmals Effizienzen dabei sind), zählt das nicht mehr als verbaut. Der Bau wird dem Export vor dem Plan-Import zugeordnet und gilt für alle Pläne gleich – vorher rechnete jeder Plan mit eigenen Raten für dasselbe Material.
- **„Immer mitrechnen“ entfällt:** Die Einstellung galt für alle Materialien eines Abschnitts und holte so auch Bau-Abschnitte herein. Vorhandene Einstellungen dieser Art werden entfernt (mit Protokolleintrag), „Nicht mitrechnen“ bleibt.
- **Wochenbericht:** Einkommen = Bestandsänderung + Verbautes − eingetragene Packkäufe.
- Gegenprobe mit Bens echten Daten (Oktober/November 2026): Abweichung zwischen Prognose und tatsächlichem Einkommen bis Datenende im Mittel Faktor 1,75 statt 2,6; das tatsächliche Einkommen lag in 15 statt 8 von 26 Fällen im Band konservativ–optimistisch.

### Dokumentation
- **Userguide neu, auf Deutsch und Englisch** (`STFC_Planner_Userguide.pdf`, `STFC_Planner_Userguide_EN.pdf`): mit den Kapiteln zu Sprache, Packkäufen und der neuen Prognose-Rechnung. Die Quellen liegen jetzt im Repository (`docs/userguide/`), die Bilder entstehen automatisch aus einem erfundenen Beispielstand (`tools/guide/`).
- **README auf Englisch** (`README.en.md`), deutsche README auf 5.3 aktualisiert.

### Behoben
- Englische Oberfläche: Im Import-Assistenten stand bei Schritt 1 noch „SCHRITT 1 VON 3“, auf der Bildkarte „geschafft“, und Schiffs-Packs erschienen in Übersicht und Prognose mit dem deutschen Standardnamen.

## [5.2.0] – 2026-11-29 (nicht einzeln veröffentlicht, enthalten in 5.3.0)

### Neu
- **Mehrsprachigkeit, Etappe 1 (Fundament):** Sprachdatei mit Textfunktion, Erkennung der Browsersprache, Umschalter unter „Daten & Import“ (erscheint, sobald mehr als eine Sprache fertig ist) und Datum/Zahlen nach Sprache. Noch ohne sichtbare Änderung: Es gilt weiterhin Deutsch, die englischen Texte folgen in den nächsten Etappen.
- **Mehrsprachigkeit, Etappe 2 (Oberfläche):** Alle festen Texte der Oberfläche (Menü, Überschriften, Knöpfe, Hinweise) stammen jetzt aus den Sprachdateien, englische Übersetzung liegt bereit. Texte, die der Planner erst beim Rechnen erzeugt (Dashboard, Prognose, Dialoge, Bildkarten), folgen in den nächsten Etappen. Deutsch sieht unverändert aus (per Pixelvergleich geprüft); Test sichert ab, dass jeder Schlüssel Deutsch und Englisch hat.
- **Mehrsprachigkeit, Etappe 3 (Texte aus dem Programm):** Alle Texte, die der Planner beim Rechnen erzeugt – Dashboard, Prognose, Bau-Reihenfolge, Wochenbericht, Was-wäre-wenn, Zieltermin, Effizienzen, Verlauf, Protokoll, Hinweise, Dialoge, Meldungen, Import-Prüfungen, Einführung, Begriffserklärungen und die Bildkarten – kommen jetzt aus den Sprachdateien (rund 1.200 Texte, Deutsch und Englisch). Datum und Zahlen folgen der Sprache. Gespeicherte Einträge (Protokoll, Plannamen, Pack-Namen) bleiben in der Sprache, in der sie entstanden sind. Englisch ist weiterhin noch nicht wählbar.
- **Mehrsprachigkeit, Etappe 4 (Feinschliff):** Geprüft mit einer englischen Spock's-Kopie: Spock's Club zeigt Prozente auch im englischen Browser mit Punkt als Tausendertrennzeichen („3.370 %“) – der Effizienz-Import funktioniert damit unverändert, Hinweis und Fehlermeldung erklären das jetzt. Die Standardnamen der Schiffs-Packs folgen der Sprache (eigene Namen bleiben), Dateinamen der Bildkarten ebenso. Texte, die der Planner beim Öffnen von Dialogen selbst setzt, werden beim Sprachwechsel nicht mehr überschrieben.
- **Englisch freigeschaltet:** Der Planner startet in der Sprache des Browsers – Deutsch bei deutschem Browser, sonst Englisch. Umstellen unter Daten & Import › Sprache („Automatisch“, Deutsch, English); die Wahl wird gespeichert. Gebäude- und Materialnamen bleiben englisch wie im Spiel.

### Behoben
- **Backup und „Neue Exporte einlesen“ blieben stumm hängen**, wenn die im Browser gemerkte Ordnerfreigabe nicht mehr antwortete: kein Dialog, keine Meldung. Jetzt meldet sich der Planner nach kurzer Zeit und empfiehlt „Ordner ändern“. Speichert er ein Backup ersatzweise als Download, nennt er den Grund, statt ihn zu verschlucken.

## [5.1.0] – 2026-11-19

### Neu
- **Protokoll-Tab:** „Ereignisse“ und „Plan-Verlauf“ sind aus dem Verlauf-Tab in einen eigenen Menüpunkt „Protokoll“ gewandert. Der Verlauf zeigt jetzt nur noch die Auswertungen (Zeitleiste, Einkommen je Woche, Ressourcenentwicklung, erreichte Ziele).
- **„Ziel erreicht“-Karte als Bild:** Bei jedem erreichten Ziel gibt es unter „Erreichte Ziele“ einen Knopf **Bild**. Die Karte nennt das Datum, die Dauer und – falls gespeichert – wie die Prognose zur Hälfte der Bauzeit lag. Die Karte ist auch im Dialog „Als Bild teilen“ unter „Erreichte Ziele“ wählbar.
- **Wochenbericht als Bild:** Im Wochenbericht und im Dialog „Als Bild teilen“ gibt es eine Wochenkarte für den Hauptplan: Stufen der Woche, Fertigdatum mit Vergleich zum Wochenbeginn, Engpass und Einkommen pro Tag mit Trend zur Vorwoche (bei „Nur Prozent & Datum“ ohne Einkommen). Der Planname steht auf der Karte; ist die Stufenzahl nicht vergleichbar (z. B. nach einem neuen Plan-Import), zeigt der Ring nur den Prozentwert.
- **„Kosten gedeckt“ in der Bau-Reihenfolge (Schätzung):** Neue Spalte in der Tabelle. ✓ = mit dem aktuellen Bestand gedeckt, ! = hier geht der Bestand vermutlich aus, ✗ = danach nicht gedeckt; bei ! und ✗ steht „ab“ mit Datum, berechnet aus Bestand plus Einkommen der Prognose. Die Kosten je Schritt sind nicht bekannt – sie werden nach Level verteilt (Spanne von „alle Level gleich“ bis „+30 % je Level“), daher nur eine Schätzung. Ändert sich die Reihenfolge, wird neu gerechnet.

## [5.0.0] – 2026-11-15

### Neu
- **Treffsicherheit der Prognose** (Tab „Verlauf“ › „Erreichte Ziele“): Beim Abschluss eines Plans mit „Ziel erreicht“ werden jetzt die Prognosen zu Planstart und zur Hälfte der Bauzeit mitgespeichert. Drei Kennzahlen (Treffsicherheit bei 50 %, Tendenz, Treffsicherheit bei Planstart) und eine Tabelle zeigen, wie weit das tatsächliche Datum von der damaligen Prognose abwich (+ = später). Die Kennzahlen erscheinen ab zwei Zielen mit gespeicherter Prognose; ältere Ziele zeigen nur die letzte Prognose.
- **Effizienzrechner:** In „Ressourcen und Effizienzen“ lassen sich zusätzliche Effizienzen in %-Punkten eintragen (addieren sich auf die bisherigen, wie im Spiel). Der Rechner zeigt je Material Fehlt und Effizienz vorher/nachher, den Einfluss auf den Termin, die Ersparnis und was danach bremst. Es wird nichts gespeichert.

### Geändert (Aufräumen)
- **Schmaler Kopf** auf allen Unterseiten: Engpass, Packs, Bauzeit und Fortschrittsring stehen nur noch in der Übersicht.
- **Ressourcen und Effizienzen** sind eine gemeinsame Tabelle (Rechner eingebaut); die Ressourcentabelle der Übersicht entfällt.
- **Prognose & Packs:** neu geordnet, „Packs bis zum Ziel“ stehen unten, Prognose-Qualität ist eingeklappt.
- **Datenstand** steht in der Übersicht im Kopfbereich („✓ alles aktuell“ / „⚠ n Hinweise“), „Neue Exporte einlesen“ neben dem Datenstand.
- **Verlauf** gekürzt und neu geordnet; die Tabelle „Einkommen zwischen Messpunkten“ entfällt (der Wochenverlauf zeigt dasselbe). Ressourcenentwicklung nutzt die volle Breite, das Bau-Label im Wochendiagramm überdeckt keine Werte mehr.
- Fertigdatum-Vergleiche nennen ihren Bezugspunkt („vor 7 Tagen“, „zum Wochenbeginn (Datum)“), damit Wochenbericht und Prognose nicht widersprüchlich wirken.
- Leere Panels und der „Was ist fällig“-Kasten sind kompakter.

### Technik
- Neue Tests: Tab-Reihenfolge und schmaler Kopf, Effizienzrechner, Treffsicherheit (insgesamt 74).
- Hinweis: Ändern sich Grundkosten (z. B. durch ein Spiel-Update), sind gespeicherte Prognosen und die Treffsicherheit betroffener Ziele nicht mehr vergleichbar. Betroffene Einträge unter „Erreichte Ziele“ lassen sich löschen.

## [4.0.0] – 2026-11-06

### Neu (Teil 1: Verlauf)
- **Zeitleiste aller Ziele** (Tab „Verlauf“, über „Erreichte Ziele“): jeder aktive Plan eine Reihe, einzeln gerechnet (nicht nacheinander); Achse höchstens 3 Jahre. Erreichte Ziele mit ✓ und Datum, aktive Pläne mit Fortschritt, Fertigdatum und Band konservativ bis optimistisch, noch nicht aktive Pläne gestrichelt („wartet auf …“).
- **Einkommen je Woche** (Tab „Verlauf“): Tageseinkommen je Kalenderwoche für Σ-Tritanium, Σ-Parsteel, Σ-Dilithium und 7★ Rare/Uncommon. Linien nur für Ausbauten, die das Material betreffen. Wochen mit Nebengebäuden sind blass („Wert unsicher“) und zählen nicht in Ø und Trend; ein Klick zählt sie trotzdem mit.
- **Verlauf der Prognose** (Tab „Prognose & Packs“): Fertigdatum je Tag mit Band, Markern für Plan-Importe und geänderte Packs und Vergleich zur Vorwoche. Das Band (konservativ/optimistisch) wird ab jetzt täglich mitgespeichert, und zwar für jeden aktiven Plan (bisher nur Hauptplan).

### Neu (Teil 2: Teilen)
- **Als Bild teilen** (Übersicht, neben „Plandaten verwalten“): quadratische Karte (PNG, 1080 × 1080) für den Allianz-Chat, komplett im Browser gezeichnet. Wählbar: ein Plan oder „Alle Ziele“ (eine Zeile je aktivem Plan), Detailgrad „Genaue Zahlen“ oder „Nur Prozent & Datum“ (grobes Datum wie „Mitte Dez.“, ab einem Jahr „später als Q4 27“) und der Inhalt per Häkchen: Ziel & Fortschritt, Fertigdatum, Engpass, Fehlmengen, Packs bis zum Ziel, Mini-Zeitleiste. Spielername ist standardmäßig an. Bild speichern oder in die Zwischenablage kopieren (wo der Browser es erlaubt). Die Auswahl wird gemerkt.
- Fertigdatum mit Vergleich zur Vorwoche („1 Tag früher als vor einer Woche“), sobald das Prognose-Protokoll genug Tage hat.

### Technik
- Neue Dateien src/js/28-verlauf.js, src/js/29-share.js, src/css/18-verlauf.css, src/css/19-share.css.
- Zeitleiste und Prognose-Protokoll berechnen den Plan-Status je Plan selbst (render() tut das nur für den gewählten Plan). Das Protokoll wird vor dem Zeichnen des Verlaufs geschrieben, damit der Verlauf den heutigen Eintrag schon enthält.
- Tests: Zeitleiste und Prognoseband, Zeitleiste mit mehreren aktiven Plänen, Einkommen je Woche mit Nebengebäuden, Teilen (Modell, Dialog, Speichern der Auswahl) – insgesamt 71.

## [3.4.0] – 2026-10-27

### Neu
- **Gebäude beim Namen:** Der Planner kennt die Gebäudenummern im Spock's-Export (Liste von Ben, gegen seine Daten geprüft). Der Datenpflege-Hinweis nennt das gestiegene Gebäude und kommt nur noch, wenn es in einem Plan steht („Shipyard 73 → 74 – gehört zu Operations 76“). „Gehört nicht zum Plan“ bleibt nur für unbekannte Nummern.
- **Ereignisse mit Namen:** Statt „+2 Gebäudestufen“ steht dort etwa „Drydock G 65 → 66, Tritanium Generator E 56 → 57“.
- **Ziel erreicht laut Export:** Zeigt der Export das Zielgebäude eines Gebäudeplans auf der Zielstufe, erscheint in der Übersicht ein grüner Kasten mit „Plan abschließen“ (bei Schiffen nicht möglich).
- **Fortschritt aus dem Export:** „N von M Stufen“ und die Bau-Reihenfolge laufen mit jedem Export mit, nicht erst beim nächsten Plan-Import.

### Technik
- Tests: Gebäude-Hinweis mit Namen und unbekannten Nummern, Ziel laut Export erreicht samt Fortschritt (insgesamt 66).

## [3.3.0] – 2026-10-27

### Neu
- **Erreichte Ziele unter Verlauf:** Alle mit „Ziel erreicht“ abgeschlossenen Pläne stehen dauerhaft in einer Liste (erreicht am, geplant seit, letzte Prognose). Ein Eintrag lässt sich nach Rückfrage löschen; der Plan kommt dadurch nicht zurück.
- **Hinweis bei „Gedeckt“:** Sind alle Ressourcen da, zeigt die Übersicht „Sobald gebaut: Plandaten verwalten › Ziel erreicht“ – ein Klick öffnet die Plandaten.

### Technik
- Tests: Liste „Erreichte Ziele“ samt Löschen, Hinweis bei „Gedeckt“ (insgesamt 65).
- Test „Backup und Wiederherstellen“ stabil: Er prüft jetzt den Stand, den der Planner beim Wiederherstellen in den Speicher schreibt (mitgeschnitten beim Schreiben), statt ihn nach dem Neuladen auszulesen. Das Neuladen war die wahrscheinliche Ursache der seltenen Ausfälle (etwa jeder achte Lauf): Headless-Chromium verliert dabei bei file://-Seiten gelegentlich den localStorage, wie schon bei einem früheren Test belegt. Im echten Browser tritt das nicht auf. Zusätzlich prüft der Test, dass nach dem Wiederherstellen nichts den Speicher noch einmal überschreibt.

## [3.2.0] – 2026-10-27

### Neu
- **Schiffs-Packs:** ein Pack je Klasse (Kampfschiff, Abfangjäger, Forschungsschiff, Miner), gepflegt unter „Daten & Import“ › „Schiffs-Packs“ mit Σ-Tritanium, 7★ Materialien und den 7★ Teilen der Klasse. Der Inhalt hängt von der OPS-Stufe ab und wird von Hand aktualisiert. Schiffspläne rechnen damit wie Gebäudepläne mit dem Stationspack: „Packs bis zum Ziel“, Effekt von 1 Pack in der Engpass-Karte, „1 Pack pro Woche“, Pack-Stellschrauben in Was-wäre-wenn und Wochenbericht. Ein Schiffswerft-Plan zählt mit („inkl. Schiffswerft 76“). „Anderes Schiff“ hat bewusst keinen Pack.

### Technik
- Neue Quelldatei `27-ship-packs.js`. `tools/build.py --seed <json>` baut eine eigene Datei mit Startwerten für die Schiffs-Packs; sie greifen nur, solange noch kein Schiffs-Pack gepflegt ist. Die veröffentlichte Datei startet leer.
- Tests: Schiffs-Pack je Klasse, Startwerte nur im eigenen Build (insgesamt 64).

## [3.1.0] – 2026-10-27

### Geändert
- **Ketten nur noch für Schiffe:** Statt „Startet nach“ mit beliebigen Plänen hat ein Schiff jetzt das Feld „Schiffswerft-Plan“. Zur Wahl stehen nur Pläne, die die nötige Schiffswerft-Stufe erreichen, oder keiner. Reicht deine Schiffswerft schon, erscheint das Feld nicht. Gebäudepläne haben kein Vorgänger-Feld mehr – verkettete Gebäudepläne zählten gemeinsame Vorstufen doppelt. Bestehende Ketten, die nicht mehr erlaubt sind, löst der Planner beim Öffnen auf.

### Neu
- **Ziel erreicht:** Unter „Plandaten verwalten“ schließt „Ziel erreicht – Plan abschließen“ einen Plan nach einer Rückfrage ab. Er verschwindet aus den Zielplänen, unter „Ereignisse der Woche“ im Wochenbericht steht „Ziel erreicht“ mit „geplant seit“ und letzter Prognose. War es der Hauptplan, rückt der nächste nach. Snapshots und Einkommen bleiben erhalten.

### Technik
- Tests: Schiff → Schiffswerft-Plan, Auflösen alter Gebäudeketten, Ziel erreicht (insgesamt 62).

## [3.0.0] – 2026-10-27

### Neue Funktionen: Schiffe

**Schiffsplan anlegen**
- „Neuer Plan“ unterscheidet Gebäude und Schiff. Zur Auswahl stehen die zehn G7-Schiffe (gruppiert nach Schiffswerft) und „Anderes Schiff“ mit Name, Schiffswerft-Stufe und Klasse.
- Klasse mit eigenen Grafiken: Kampfschiff, Abfangjäger, Forschungsschiff, Miner. Sie bestimmt, welche Schiffsteile zählen.
- Ziel: Tier-Aufstieg (Tier von → bis) oder Neubau eines Schiffs (Bau → Tier).
- Voraussetzung Schiffswerft: Der Planner liest deine Stufe aus dem Export und zeigt „erfüllt“ oder „noch nicht erfüllt“ – im Dialog und in der Übersicht.
- Ist die Schiffswerft zu niedrig und kein bestätigter Schiffswerft-Plan als Vorgänger eingetragen, gibt es kein Fertigdatum: Die Übersicht zeigt „Schiffswerft 76 fehlt“ und wann die Ressourcen gedeckt wären, Zieltermin und Wochenbericht „nicht bewertbar“, der Dialog einen Hinweis. Mit aktivem Schiffswerft-Plan unter „Startet nach“ kommt das Datum zurück.

**Schiffsteile**
- Die zwölf Schiffsteile (Common, Uncommon, Rare je Klasse) kommen aus dem Spock's-Export und fließen in Prognose, Engpass, Zieltermin, Effizienzen und Wochenbericht ein. Common-Teile zählen voll; nur 7★ Common Ore, Gas und Crystal bleiben wie bisher außen vor (per Latinum kaufbar).
- Ältere Snapshots erhalten die Schiffsteile beim nächsten „Neue Exporte einlesen“ automatisch aus den Original-Exportdateien – so hat ein neuer Schiffsplan sofort eine Prognose.

**Import für Schiffe**
- Der Import-Assistent startet bei Schiffen direkt mit „Total resources“; „Included upgrades“ entfällt. Tier-Up-Zeit und Schiffsbauzeit werden bewusst nicht berücksichtigt, die Spalte „Hypothetical“ beim Neubau stört nicht.

**Startet nach**
- Ein Plan kann auf einen anderen folgen („Plandaten verwalten“ › „Startet nach“, auch beim Anlegen). Was die Vorgänger kosten, wird zuerst vom Bestand abgezogen; „fehlt“ heißt dann Kosten der Vorgänger + eigene Kosten − Bestand.
- Braucht ein Schiff eine höhere Schiffswerft, schlägt der Planner den passenden Schiffswerft-Plan als Vorgänger vor.
- In der Übersicht zeigt eine Tabelle Bestand, Vorgemerktes, Verfügbares und was fehlt; die Plankarte trägt den Hinweis „⛓ nach …“. Pläne ohne Vorgänger rechnen wie bisher jeder für sich.

### Verbesserungen
- Datenpflege: Der Hinweis „Gebäudestufen seit dem letzten Plan-Import dazugekommen“ hat einen Knopf „Gehört nicht zum Plan“. Er blendet den Hinweis aus, bis wieder eine Stufe dazukommt; gemeldet werden dann nur die neuen Stufen. Der Text sagt jetzt, dass neu importieren nur nötig ist, falls eines der Gebäude zum Plan gehört (der Export nennt Gebäude nur als Nummern).
- Fehlen für ein Material noch Abschnitte, zeigen Prognose-Karten, Zieltermin und Wochenbericht „zu wenig Daten“ statt „nicht absehbar“ (das bleibt Terminen über 100 Jahre vorbehalten). In der Materialtabelle stehen konservativ und optimistisch dann auf „–“.

### Hinweise
- Packs werden für Schiffe nicht berechnet – der Stationspack gilt nur für Gebäude. Schiffsspezifische Packs folgen später.
- Kompatibilität: Daten aus 2.x übernimmt 3.0 automatisch. Öffnest du nach Schiffsplänen wieder eine 2.x-Datei, kennt diese die Schiffsangaben nicht – vorher ein Backup speichern.

### Technik
- Neue Quelldateien `25-ships.js` (Schiffe), `26-chain.js` (Startet nach), `17-ships.css`; Schiffsteil-Nummern und die Gebäudenummer der Schiffswerft (15) mit Bens Daten bestätigt.
- 12 neue Tests (Schiffe, Schiffsteile, Nachtragen, Packs, Startet nach, Schiffswerft fehlt, Gebäude-Hinweis), insgesamt 60.

## [2.1.1] – 2026-10-27

### Fehlerbehebungen
- Im Import-Assistenten blieb die Liste der erkannten Effizienzen (Schritt 3) leer, sobald die Seite „Ressourcen & Effizienzen“ einmal angezeigt worden war. Ursache: Die neue Effizienz-Tabelle hatte dieselbe interne Kennung wie diese Liste. Die Effizienzen wurden trotzdem richtig übernommen, nur nicht angezeigt.

### Technik
- Neuer Test: keine doppelten Element-Kennungen auf allen Seiten, Effizienzen im Import-Assistenten sichtbar (51 Tests).

## [2.1.0] – 2026-10-27

### Neuer Name
- Der Planner heißt jetzt **Ben's G7 STFC Progress Planner** – er ist ganz auf die 7★-Materialien (G7) zugeschnitten. Die Datei heißt `Bens_G7_STFC_Progress_Planner_v2.1.0.html`. Deine Daten übernimmt er wie gewohnt.

### Neue Funktionen (Phase 3)

**Effizienzen: Wirkung und Verlauf** (Seite Ressourcen & Effizienzen)
- Je Material Effizienz, Grundkosten, Kosten und Ersparnis (Kosten = Grundkosten ÷ (1 + Effizienz)).
- Ab 2.1 merkt sich der Planner die Effizienzen bei jedem Plan-Import. Ab dem zweiten Import: welche Effizienzen gestiegen oder gesunken sind und wie viele Tage das am Termin ausmacht.
- Wochenbericht: Zeile „Effizienzen diese Woche“.

### Neue Funktionen (Phase 2)

**Zieltermin prüfen** (Seite Was-wäre-wenn)
- Alle Zielpläne als Karten wie im Dashboard, jeder mit eigenem „Fertig bis“ und der Bewertung direkt auf der Karte; ein Klick zeigt die Details: je Material „fehlt“, „benötigt pro Tag“ (fehlt ÷ verbleibende Tage), „bisher pro Tag“ (realistisches Einkommen), Differenz und Bewertung.
- Bewertung mit den drei Prognose-Szenarien: reicht sicher (auch konservativ), reicht (realistisch), knapp (nur optimistisch), reicht nicht.
- Gesamtbewertung, verbleibende Tage und das kritische Material (kleinstes Verhältnis von bisherigem zu benötigtem Einkommen).
- Das Datum wird je Plan gespeichert. Bauzeit und Stellschrauben fließen nicht ein; vergangene Daten und fehlende Daten werden gekennzeichnet.

**Wochenbericht**
- Spalten „Ø Vorwoche“ und „Trend“: Einkommen pro Tag im Vergleich zur Vorwoche, „kein Vergleich“ wenn Daten fehlen.
- Ausblick auf die kommende Woche (nur in der laufenden Woche): welche Materialien voraussichtlich gedeckt werden, Engpass und nächster Engpass, Fertigstellung.


### Verbesserungen
- Ein Abschnitt zählt schon ab 20 Stunden Abstand zwischen zwei Exporten (vorher 24). Wer täglich etwa zur gleichen Zeit exportiert, verliert so keine Tage mehr, wenn es einmal 23 Stunden sind. Alle Hinweise nennen jetzt 20 Stunden.

### Fehlerbehebungen (Phase 1)
- Ein älterer Export im Einzelimport überschrieb den gespeicherten Bestand. Der Bestand folgt jetzt immer dem zeitlich neuesten Snapshot; der Einzelimport zeigt bei älteren Exporten den Hinweis „Älter als dein neuester Snapshot“.
- Nach dem Löschen eines Snapshots wurde der Bestand vom zuletzt eingefügten statt vom zeitlich neuesten Snapshot übernommen.
- Exporte mit leeren, negativen oder Text-Werten wurden still übernommen. Solche Dateien werden jetzt abgelehnt („Ungültiger Wert bei …“), die vorhandenen Daten bleiben unverändert.
- Bei extrem kleinem Zuwachs konnte die Prognose „Invalid Date“ zeigen. Termine über 1 Jahr erscheinen jetzt als „ca. Mai 2032 (~5,5 Jahre)“, über 100 Jahre als „nicht absehbar“ – in Prognose, Engpass-Karte, Stationspack, Was-wäre-wenn und Wochenbericht.

### Technik
- 18 neue Tests (Datenintegrität, Prognose-Grenzfälle, Zielplan-Konsistenz, Zieltermin, Wochenbericht, 20-Stunden-Abschnitte, Effizienzen), insgesamt 50. Die Tests laufen mit fester Zeitzone und damit überall gleich.
- GitHub-Action „Release erstellen“: baut den Planner, lässt alle Tests laufen und legt das Release mit Planner-Datei und Userguide an – auf Knopfdruck unter Actions.
- Ursache des gelegentlich fehlschlagenden Tests aus 2.0 behoben: Headless-Chromium verliert beim Neuladen einer lokalen Datei manchmal den Browser-Speicher. Der Test öffnet die Seite jetzt neu statt sie neu zu laden. Kein Fehler im Planner.

## [2.0] – 2026-10-25

### Neue Funktionen

**Engpass-Karte als Entscheidungshilfe**
- Zeigt die drei Materialien, die laut Prognose zuletzt gedeckt sind, mit Balken und „gedeckt in N T. · Datum“.
- Fußzeile „Mit 1 Stationspack: fertig N Tage früher (Datum) – danach bremst X“, in ganzen Kalendertagen gerechnet. Liegen mehrere Materialien gleichauf: „kein ganzer Tag früher“. Keine Kaufempfehlung.
- Bei leerem Stationspack Hinweis mit Knopf „Stationspack pflegen“.
- Ohne Prognose bleibt die bisherige Anzeige („vorläufig“), die Karte ist dann schmal.

**Prognose-Qualität**
- Plakette VORLÄUFIG / BRAUCHBAR / STABIL neben „Voraussichtlich fertig“, darunter Abschnitte, Zeitraum und was zur nächsten Stufe fehlt.
- Schwellen: brauchbar ab 6 Abschnitten über 14 Tage, stabil ab 10 Abschnitten über 28 Tage.
- Erklärender Kasten unter Prognose & Packs.

**Update-Assistent**
- Leiste „N Pläne brauchen ein Update“ in der Übersicht und unter Daten & Import.
- Ein Klick öffnet nacheinander den geführten Import für jeden veralteten Plan („UPDATE 1 VON 2“), einzelne Pläne lassen sich überspringen.

**Einrichtung**
- Ersetzt die Willkommens-Karte: fünf Schritte (Export, Zielplan aktiv, Stationspack, Backup, Prognose), die der Planner selbst abhakt.
- Der nächste Schritt ist hervorgehoben und hat einen eigenen Knopf.
- Ausblenden „bis zum nächsten Öffnen“ oder „dauerhaft“; unter Daten & Import „Einrichtung wieder einblenden“.

**Begriffe erklärt**
- ⓘ mit Kurzerklärung an Zielplan/Hauptplan, Engpass, Prognose-Qualität, Abschnitt, Snapshot und Plan-Status.

**Exportsuche beim Öffnen**
- Erlaubt der Browser den Zugriff auf den Export-Ordner, bietet der Planner neue Exporte beim Öffnen direkt an. Ohne neue Exporte keine Meldung.

**Speicher-Absicherung**
- Speicherfehler erzeugen eine rote Leiste mit „Backup jetzt speichern“, statt still zu scheitern.
- Belegung des Browser-Speichers unter Daten & Import › Sicherung (ca. 5 MB).
- Ab 70 % Hinweis in der Datenpflege und Punkt an „Daten & Import“.
- Wiederherstellen bricht bei vollem Speicher mit Meldung ab; die bisherigen Daten bleiben unverändert.

### Verbesserungen

**Prognose**
- Abschnitte werden nach ihrer Länge gewichtet: längere zählen mehr als kurze. Bei gleich langen Abschnitten ergibt sich dasselbe wie in 1.0.

**Zielerkennung beim Import**
- Steht Operations auf derselben Stufe wie ein anderes Gebäude, gilt Operations als Voraussetzung und das andere Gebäude als Ziel (z. B. Academy 76).
- Bei mehreren möglichen Zielgebäuden Vorschlag passend zum Plannamen (auch deutsche Namen) und Warnung.
- Der Planname bleibt beim Import erhalten; nur eine Levelzahl am Ende folgt einem neuen Ziellevel („Operations 75“ → „Operations 76“).

**Effizienzen**
- Texte mit der Überschrift „Cost efficiencies“ werden ohne Warnung gelesen.

**Optik**
- Liniensymbole in der Navigation und in den Kennzahl-Karten.
- Diagramm mit Hilfslinie und Werten beim Darüberfahren (Datum, Bestand, Veränderung pro Tag).
- Seiten blenden kurz ein, Balken füllen sich beim Öffnen, geänderte Kennzahlen leuchten einmal auf. Bei „Animationen reduzieren“ im System keine Bewegung.
- Die zwei weiteren Engpass-Materialien sind in der Ressourcentabelle dezent markiert.
- „Exporte-Ordner“ und „Ordner ändern“ stehen nebeneinander.

**Hinweise**
- Hinweis, dass Werte aus Spock's Club vom Spiel abweichen können, unter den Kennzahlen und auf der Seite Ressourcen.
- Stationspack-Hinweise verweisen auf „Daten & Import › Stationspack“ statt auf den alten Menüpunkt „Packs“.

### Fehlerbehebungen
- Das Ereignisprotokoll wuchs unbegrenzt; jetzt auf 200 Einträge begrenzt.
- Speicherfehler blieben ohne Meldung.
- Bei Zielen wie Akademie 76 wurde Operations als Zielgebäude erkannt und der Plan umbenannt.

### Technik
- Lesbarer, aufgeteilter Quellcode unter `src/`; `tools/build.py` erzeugt daraus weiter genau eine Offline-HTML-Datei.
- Automatische Testsuite mit 32 Tests (`tests/run_tests.py`, Playwright, erfundene Testdaten).
- Entwickler-Anleitung in `docs/ENTWICKLUNG.md`.

### Dokumentation
- Userguide 2.0 (20 Seiten) mit neuen Screenshots und Abschnitten zu allen neuen Funktionen.
- README mit „Neu in Version 2.0“, neuen Screenshots und Abschnitt „Für Entwickler“.

### Kompatibilität
- Daten aus 1.0 werden automatisch übernommen – die neue Datei im selben Browser öffnen.

## [1.0] – 2026-10-24

Erste veröffentlichte Version.
