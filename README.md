<p align="center">
  <img src="docs/images/banner.png" alt="Ben's G7 STFC Progress Planner" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-5.3.0-46C2EE?style=flat-square" alt="Version 5.3.0">
  <img src="https://img.shields.io/badge/l%C3%A4uft-offline%20im%20Browser-5BD2A0?style=flat-square" alt="läuft offline im Browser">
  <img src="https://img.shields.io/badge/Browser-Chrome%20%7C%20Edge-F4A53A?style=flat-square" alt="Chrome oder Edge">
  <img src="https://img.shields.io/badge/Sprache-Deutsch%20%7C%20English-93A7B9?style=flat-square" alt="Deutsch und Englisch">
</p>

<p align="center"><b>Deutsch</b> · <a href="README.en.md">English</a></p>

**Ben's G7 STFC Progress Planner** zeigt dir für *Star Trek Fleet Command*, **wann du ein Ziel erreichst** – ein Gebäude wie Operations 76 oder ein G7-Schiff wie die Snakehead auf Tier 3 – und **welches Material dich am meisten bremst**. Er rechnet nicht mit Schätzwerten, sondern mit deinen echten Daten aus [Spock's Club](https://next.spocks.club): deinem Ressourcenstand aus regelmäßigen Exporten und den Kosten deines Upgrade-Plans.

Der Planner ist **eine einzige HTML-Datei**. Kein Server, keine Anmeldung, kein Internet nötig – alles, was du einliest, bleibt in deinem Browser auf deinem PC.

<p align="center">
  <img src="docs/userguide/img/de/uebersicht.jpg" alt="Übersicht des Planners (Beispieldaten)" width="100%">
</p>

## Neu in Version 5.3

<p align="center">
  <img src="docs/userguide/img/de/abschnitte.jpg" alt="Abschnitte mit „vermutlich Bau“ und „Sprung nach oben“" width="100%">
</p>

- **Prognose mit deinem Durchschnittseinkommen:** Realistisch ist jetzt der Durchschnitt deiner letzten 6 Wochen – Event-Belohnungen zählen mit. Bisher fielen Event-Abschnitte als „Pack“ heraus, und die Termine lagen viel zu spät. Konservativ und optimistisch zeigen deine schwachen und starken Wochen.
- **Packkäufe eintragen** (Protokoll): Zeitpunkt, Pack und Anzahl. Der Planner zieht den Packinhalt vom Einkommen ab, damit ein gekaufter Pack nicht wie Einkommen aussieht.
- **Verbautes nur bei Baufortschritt:** Verbrauchte Ressourcen rechnet der Planner heraus, wenn ein Plan-Import mehr erledigte Stufen zeigt – für alle Pläne gleich. Große ungeklärte Rückgänge markiert er als „vermutlich Bau“, Event-Sprünge als „Sprung nach oben“.
- **Gegenprobe mit echten Daten:** Die Prognose lag im Mittel um Faktor 1,75 statt 2,6 neben dem tatsächlichen Einkommen.

## Neu in Version 5.2

- **Englisch:** Der Planner startet in der Sprache deines Browsers – Deutsch bei deutschem Browser, sonst Englisch. Umstellen unter *Daten & Import › Sprache*. Gebäude- und Materialnamen bleiben englisch wie im Spiel, die Bildkarten zum Teilen folgen der Sprache.
- **Hängender Ordnerzugriff:** Antwortet der gemerkte Backup- oder Export-Ordner nicht mehr, meldet sich der Planner und empfiehlt „Ordner ändern“, statt stumm zu bleiben.

## Neu in Version 5.1

- **Kosten gedeckt** (Seite „Bau-Reihenfolge“): Neue Spalte mit ✓ (mit dem Bestand gedeckt), ! (hier geht der Bestand aus) und ✗ (danach nicht gedeckt), jeweils mit „ab Datum“ aus Bestand plus Einkommen. Ändert sich die Reihenfolge, wird neu gerechnet. Es ist eine Schätzung, weil die Kosten je Schritt nicht bekannt sind – der Planner verteilt die Gesamtkosten nach Level und zeigt die Spanne.
- **Wochenbericht als Bild:** Wochenkarte für den Hauptplan mit Stufen der Woche, Fertigdatum im Vergleich zum Wochenbeginn, Engpass und Einkommen mit Trend zur Vorwoche.
- **„Ziel erreicht“ als Bild:** Karte mit Datum, Dauer und Prognose zur Halbzeit; Knopf „Bild“ unter „Verlauf“ › „Erreichte Ziele“.
- **Protokoll:** Ereignisse und Plan-Verlauf haben einen eigenen Menüpunkt, der Verlauf zeigt nur noch Auswertungen.

## Neu in Version 5.0

- **Treffsicherheit der Prognose** (Tab „Verlauf“ › „Erreichte Ziele“): Beim Abschließen eines Ziels werden die Prognosen zu Planstart und zur Hälfte der Bauzeit mitgespeichert. Kennzahlen und Tabelle zeigen, wie viele Tage das tatsächliche Datum von der Prognose abwich und ob sie eher zu optimistisch oder zu vorsichtig war (ab zwei Zielen).
- **Effizienzrechner:** In „Ressourcen & Effizienzen“ zusätzliche Effizienz in %-Punkten eintragen – Fehlt, Effizienz und Termin ändern sich sofort, gespeichert wird nichts.
- **Aufgeräumte Oberfläche:** schmaler Kopf auf den Unterseiten, Ressourcen und Effizienzen in einer Tabelle, Datenstand als Zeile im Kopf der Übersicht, „Packs bis zum Ziel“ am Ende von „Prognose & Packs“, kürzerer Verlauf-Tab.

<details>
<summary><b>Ältere Versionen (2.0 bis 4.0)</b></summary>

### Version 4.0

<p align="center">
  <img src="docs/images/zeitleiste.jpg" alt="Zeitleiste aller Ziele" width="100%">
</p>

- **Zeitleiste aller Ziele** (Tab „Verlauf“): jeder aktive Plan eine Reihe – erreichte Ziele mit ✓, aktive mit Fortschritt, Fertigdatum und Band von konservativ bis optimistisch, noch nicht aktive gestrichelt.
- **Einkommen je Woche:** Tageseinkommen je Kalenderwoche für Σ-Tritanium, Σ-Parsteel, Σ-Dilithium und 7★ Rare/Uncommon. Wochen mit Nebengebäuden sind als „Wert unsicher“ blass und zählen nicht in Durchschnitt und Trend.
- **Verlauf der Prognose:** Fertigdatum je Tag mit Band, Plan-Importen und Pack-Änderungen als Marker und Vergleich zur Vorwoche. Das Protokoll läuft jetzt für jeden aktiven Plan.
- **Als Bild teilen:** quadratische Karte für den Allianz-Chat, komplett im Browser gezeichnet. Wählbar sind ein Plan oder „Alle Ziele“, genaue Zahlen oder nur Prozent und grobes Datum, der Inhalt per Häkchen und der Spielername.

<p align="center">
  <img src="docs/images/teilen-karte.jpg" alt="Karte zum Teilen" width="48%">
  <img src="docs/images/teilen-alle.jpg" alt="Übersichtskarte Alle Ziele" width="48%">
</p>

### Version 3.4

- **Gebäude beim Namen:** Hinweise und Ereignisse nennen das Gebäude, der Datenpflege-Hinweis kommt nur noch für Gebäude deiner Pläne.
- **Ziel erreicht laut Export:** grüner Kasten mit „Plan abschließen“, sobald der Export das Zielgebäude auf der Zielstufe zeigt.
- **Fortschritt aus dem Export:** „N von M Stufen“ läuft mit jedem Export mit.

### Version 3.3

- **Erreichte Ziele:** dauerhafte Liste unter „Verlauf“, Einträge löschbar.
- **Hinweis bei „Gedeckt“:** Sobald alle Ressourcen da sind, erinnert die Übersicht ans Abschließen nach dem Bau.

### Version 3.2

- **Schiffs-Packs:** je ein Pack für Kampfschiff, Abfangjäger, Forschungsschiff und Miner. Schiffspläne zeigen damit „Packs bis zum Ziel“, was ein Pack bringt und „1 Pack pro Woche“ – inklusive dem, was der Schiffswerft-Plan noch braucht.

### Version 3.1

- **Ziel erreicht:** Gebaut? Unter „Plandaten verwalten“ schließt du den Plan ab – im Wochenbericht steht dann „Ziel erreicht“.
- **Schiffswerft-Plan statt „Startet nach“:** Nur noch ein Schiff kann auf einen Schiffswerft-Plan folgen. Gebäudeketten sind weg, weil sie gemeinsame Vorstufen doppelt zählten.

### Version 3.0

<p align="center">
  <img src="docs/images/schiff.jpg" alt="Schiffsplan Praefortis T9 mit Prognose und Engpass" width="100%">
</p>

- **Schiffe planen:** Neben Gebäuden plant der Planner jetzt G7-Schiffe – Tier-Aufstieg oder Neubau. Zur Wahl stehen zehn G7-Schiffe mit ihrer Schiffswerft-Voraussetzung oder ein anderes Schiff mit frei gewählter Klasse (Kampfschiff, Abfangjäger, Forschungsschiff, Miner).
- **Schiffsteile zählen mit:** Common, Uncommon und Rare Parts der Klasse kommen aus dem JSON-Export und laufen durch Prognose, Engpass und Zieltermin wie jedes andere Material.
- **Voraussetzung auf einen Blick:** Der Planner prüft beim Anlegen, ob deine Schiffswerft laut Export hoch genug ist.
- **Startet nach** (ab 3.1 „Schiffswerft-Plan“): erst Schiffswerft 76, dann die Snakehead. Was die Schiffswerft kostet, ist vorgemerkt; das Schiff rechnet mit dem Rest.
- **Schiffsteile nachtragen:** Liest du ältere Exporte noch einmal ein, ergänzt der Planner ihre Schiffsteile, ohne Snapshots doppelt anzulegen – so gibt es sofort eine Prognose.
- **Einfacher Import:** Für Schiffe reichen zwei Texte aus dem Upgrade-Planer (*Total resources* und *Item costs & efficiencies*).

Deine Daten aus früheren Versionen übernimmt 3.0 automatisch. Alle Änderungen im Detail: [CHANGELOG.md](CHANGELOG.md).

### Version 2.1

<p align="center">
  <img src="docs/images/zieltermin.jpg" alt="Zieltermin prüfen mit Plan-Karten" width="100%">
</p>

- **Zieltermin prüfen:** Unter Was-wäre-wenn hat jeder Zielplan ein eigenes „Fertig bis“. Die Karte zeigt sofort, ob dein Einkommen reicht – sicher, realistisch, knapp oder nicht –, ein Klick zeigt je Material, wie viel du pro Tag bräuchtest.
- **Effizienzen: Wirkung und Verlauf:** was deine Effizienzen sparen (Kosten statt Grundkosten), welche seit dem letzten Import gestiegen sind und wie viele Tage dich das früher ans Ziel bringt.
- **Wochenbericht:** Einkommen im Vergleich zur Vorwoche, Effizienzänderungen und ein Ausblick auf die kommende Woche.
- **Abschnitte ab 20 Stunden:** Wer täglich etwa zur gleichen Zeit exportiert, verliert keine Tage mehr, wenn es einmal 23 Stunden sind.
- **Sicherer Import:** Ältere Exporte ändern den aktuellen Bestand nicht mehr, Dateien mit ungültigen Werten werden abgelehnt.
- **Lesbare Langzeit-Termine:** über ein Jahr als „ca. Mai 2032 (~5,5 Jahre)“, über 100 Jahre „nicht absehbar“.
- **Neuer Name:** Der Planner ist ganz auf die 7★-Materialien (G7) zugeschnitten und heißt jetzt *Ben's G7 STFC Progress Planner*.

### Version 2.0

<p align="center">
  <img src="docs/images/engpass.jpg" alt="Engpass-Karte mit den drei langsamsten Materialien und dem Effekt eines Stationspacks" width="100%">
</p>

- **Engpass-Karte als Entscheidungshilfe:** die drei Materialien, die zuletzt gedeckt sind, und was ein Stationspack am Fertigstellungsdatum ändert – ohne Kaufempfehlung.
- **Prognose-Qualität:** vorläufig, brauchbar oder stabil, je nach Zahl der Abschnitte und abgedecktem Zeitraum. Längere Abschnitte zählen mehr als kurze.
- **Update-Assistent:** „N Pläne brauchen ein Update“ führt nacheinander durch den Import aller veralteten Pläne.
- **Einrichtung und Erklärungen:** fünf Schritte, die der Planner selbst abhakt, und ⓘ-Erklärungen zu Engpass, Abschnitt, Snapshot & Co.
- **Bessere Zielerkennung:** Operations auf gleicher Stufe gilt als Voraussetzung, nicht als Ziel; dein Planname bleibt erhalten.
- **Weniger Handarbeit:** Erlaubt der Browser den Ordnerzugriff, sucht der Planner beim Öffnen selbst nach neuen Exporten.
- **Sicherer Speicher:** Speicherfehler werden gemeldet statt still zu scheitern, mit Belegungsanzeige und Warnung ab 70 %.
- **Feinschliff:** Symbole, Diagramm mit Werten beim Darüberfahren, dezente Übergänge.

</details>

---

## Was der Planner kann

| | |
|---|---|
| 🚀 **Schiffe** | Tier-Aufstieg oder Neubau von G7-Schiffen mit Schiffsteilen, Prognose, Engpass und Prüfung der Schiffswerft-Voraussetzung. |
| ⛓️ **Schiffswerft-Plan** | Ein Schiff rechnet nach dem nötigen Schiffswerft-Plan: Was die Schiffswerft kostet, wird zuerst vom Bestand abgezogen. |
| ✅ **Ziel erreicht** | Gebaute Ziele abschließen – sie erscheinen im Wochenbericht. |
| 🎯 **Fertigstellungsprognose** | Realistisch, konservativ und optimistisch – berechnet aus deinem Durchschnittseinkommen der letzten 6 Wochen inklusive Events, mit Anzeige, wie belastbar das Datum ist (vorläufig, brauchbar, stabil). |
| 🧾 **Packkäufe** | Gekaufte Packs eintragen; ihr Inhalt wird vom Einkommen abgezogen, damit die Prognose ehrlich bleibt. |
| 🧱 **Engpass** | Die drei Materialien, die bei deinem Einkommen zuletzt gedeckt sind – und um wie viele Tage dich ein Stationspack früher ans Ziel bringt. |
| 📦 **Packs bis zum Ziel** | Wie viele Packs nötig wären – Stationspack bei Gebäuden, Schiffs-Pack der Klasse bei Schiffen – inklusive Kosten und „Was wäre, wenn ich jede Woche einen kaufe?“. |
| 🏗️ **Bau-Reihenfolge** | Alle Pflichtgebäude nach OPS-Stufen gegliedert, per Ziehen anpassbar, mit Fortschritt seit Planbeginn. |
| 🗂️ **Mehrere Zielpläne** | Beliebig viele Ziele parallel; erledigte Schritte setzen betroffene Pläne auf „Veraltet“, und ein Update-Assistent führt nacheinander durch sie. |
| 📅 **Wochenbericht** | Fortschritt, Fertigstellung und Einkommen im Vergleich zur Vorwoche, Effizienzänderungen, Ereignisse und ein Ausblick auf die kommende Woche. |
| 🔮 **Was-wäre-wenn** | Packs sofort oder pro Woche, anderer Packinhalt, einmalige Zuwächse – und ein Zieltermin je Plan: reicht dein Einkommen bis zum Wunschdatum? |
| ⚙️ **Effizienzen** | Was deine Effizienzen sparen, wie sich Änderungen auf den Termin auswirken – und ein Rechner für zusätzliche Effizienz. |
| 🎯 **Treffsicherheit** | Wie weit lagen deine Prognosen bei Planstart, zur Hälfte der Bauzeit und kurz vor Ende neben dem tatsächlichen Datum? |
| 💾 **Backups** | Automatisch nach jedem Import in einen Ordner deiner Wahl, Wiederherstellen mit einem Klick; Anzeige der Speicherbelegung und Warnung, bevor der Browser-Speicher voll ist. |
| 🌐 **Deutsch und Englisch** | Startet in der Sprache deines Browsers, umstellbar unter Daten & Import. |
| 🧭 **Einrichtung & Erklärungen** | Fünf Schritte bis zur ersten Prognose, die der Planner selbst abhakt, und kurze Erklärungen zu jedem Fachbegriff. |

## So funktioniert es

<p align="center">
  <img src="docs/images/flow.png" alt="Datenfluss: STFC → Spock's Club → Export und Texte → Planner" width="100%">
</p>

## Schnellstart

1. **Spock's Club einrichten** – Konto auf [next.spocks.club](https://next.spocks.club) anlegen und dein Spielkonto synchronisieren: am PC über den [STFC Community Mod](https://github.com/netniv/stfc-mod/releases) (Sync-Token unter *Syncing › Community Mod*) oder mit der Spock's-Club-App.
2. **Planner herunterladen** – [`Bens_G7_STFC_Progress_Planner_v5.3.0.html`](Bens_G7_STFC_Progress_Planner_v5.3.0.html) öffnen, rechts oben auf *Download raw file* klicken und die Datei an einem festen Ort speichern (oder die Datei aus dem neuesten [Release](https://github.com/Ben031982/STFC_Building_Planner/releases) nehmen). Dann per Doppelklick in **Chrome oder Edge** öffnen – eine kurze Einführung und die Einrichtung in der Übersicht führen dich durch die ersten Schritte.
3. **Account-Snapshot einlesen** – in Spock's Club unter *Syncing › Export Data* mindestens *Buildings* und *Resources* als **JSON** herunterladen und im Planner mit **„Neue Exporte einlesen“** übernehmen.
4. **Zielplan anlegen** – im Spock's-Upgrade-Planer genau **ein** Ziel anlegen, die drei Texte *Included upgrades*, *Total resources* und *Item costs & efficiencies* kopieren und im Planner unter **„Plandaten verwalten › Upgrade-Plan importieren“** einfügen. Prüfen, bestätigen – fertig. Für ein Schiff wählst du beim Anlegen *Schiff* und brauchst nur *Total resources* und *Item costs & efficiencies*.

> [!TIP]
> Exportiere **mehrmals pro Woche**. Für die erste Prognose braucht der Planner drei Abschnitte mit je mindestens 20 Stunden Abstand – also Exporte an vier verschiedenen Tagen. Gekaufte Packs trägst du unter *Protokoll › Packkäufe* ein.

📘 **Die ausführliche Anleitung mit Screenshots steht im [Userguide (PDF)](STFC_Planner_Userguide.pdf)** – auf Englisch im [User Guide (PDF)](STFC_Planner_Userguide_EN.pdf).

## Einblicke

<table>
  <tr>
    <td width="50%"><img src="docs/userguide/img/de/schiff_anlegen.jpg" alt="Schiffsplan anlegen"><br><sub><b>Schiffsplan anlegen</b> – Schiff, Klasse, Tier und Voraussetzung</sub></td>
    <td width="50%"><img src="docs/userguide/img/de/schiff_uebersicht.jpg" alt="Schiff nach Schiffswerft-Plan"><br><sub><b>Schiffsplan</b> – nach dem Schiffswerft-Plan, mit Schiffsteilen im Engpass</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/de/prognose.jpg" alt="Prognose je Material"><br><sub><b>Prognose &amp; Packs</b> – drei Szenarien je Material mit Datenbasis</sub></td>
    <td width="50%"><img src="docs/userguide/img/de/wochenbericht.jpg" alt="Wochenbericht"><br><sub><b>Wochenbericht</b> – was sich in dieser Woche getan hat, mit Ausblick</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/de/bau_reihenfolge.jpg" alt="Bau-Reihenfolge"><br><sub><b>Bau-Reihenfolge</b> – Pflichtgebäude nach OPS-Stufen, mit „Kosten gedeckt“</sub></td>
    <td width="50%"><img src="docs/userguide/img/de/import_seite.jpg" alt="Daten und Import"><br><sub><b>Daten &amp; Import</b> – Snapshots, Upgrade-Pläne, Sprache, Sicherung, Packs</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/de/import_schritt1.jpg" alt="Upgrade-Plan importieren"><br><sub><b>Upgrade-Plan importieren</b> – geführt in drei Schritten</sub></td>
    <td width="50%"><img src="docs/userguide/img/de/packkaeufe.jpg" alt="Packkäufe"><br><sub><b>Packkäufe</b> – im Protokoll eintragen, der Inhalt wird vom Einkommen abgezogen</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/userguide/img/de/zeitleiste.jpg" alt="Zeitleiste aller Ziele"><br><sub><b>Zeitleiste</b> – alle Ziele mit Fortschritt und Band von konservativ bis optimistisch</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/de/teilen_karte.jpg" alt="Karte zum Teilen"><br><sub><b>Als Bild teilen</b> – Karte für den Allianz-Chat</sub></td>
    <td width="50%"><img src="docs/userguide/img/de/teilen_woche.jpg" alt="Wochenkarte"><br><sub><b>Wochenkarte</b> – der Wochenbericht als Bild</sub></td>
  </tr>
</table>

<sub>Alle Bilder zeigen erfundene Beispieldaten.</sub>

## Voraussetzungen

- Ein Konto bei **Spock's Club** (next.spocks.club) mit synchronisiertem Spielkonto
- **Chrome oder Edge** auf dem PC – nur dort funktionieren das Einlesen direkt aus dem Download-Ordner und automatische Backups. Andere Browser gehen auch, dann per Ziehen und Download.
- Sonst nichts: keine Installation, keine Anmeldung im Planner, kein Internet

## Deine Daten

- Alle Daten liegen im **Speicher deines Browsers** – nicht in der Datei und nicht im Internet.
- Eine neue Version der Datei übernimmt deine Daten automatisch, solange du denselben Browser verwendest.
- „Browserdaten löschen“ löscht auch die Planner-Daten. Richte deshalb gleich zu Beginn das **Backup** ein (*Daten & Import › Sicherung*).
- Der **Stationspack** startet leer: Trag einmal ein, was dein Pack enthält – der Inhalt hängt von deiner OPS-Stufe ab.

## Häufige Fragen

<details>
<summary><b>„Alle Werte sind identisch zum letzten Snapshot“ – was heißt das?</b></summary>
Du hast exportiert, bevor Spock's Club synchronisiert hat. Spiel starten (Community Mod) bzw. Sync in der App ausführen, auf der Syncing-Seite „Last sync“ prüfen und dann neu exportieren.
</details>

<details>
<summary><b>Im Upgrade-Planer fehlen Materialien – ist das ein Problem?</b></summary>
Nein. Spock's Club listet nur Materialien, die für dein Ziel noch gebraucht werden. Was im Text fehlt, wertet der Planner als bereits erfüllt.
</details>

<details>
<summary><b>Warum nur ein Ziel im Upgrade-Planer?</b></summary>
Bei mehreren Zielen gilt „Total resources“ für alle zusammen, und der Planner kann die Kosten nicht mehr einem Plan zuordnen. Für jedes Ziel legst du im Planner einen eigenen Plan an.
</details>

<details>
<summary><b>Warum zeigt der Planner noch keine Prognose?</b></summary>
Er braucht mindestens drei Abschnitte zwischen Exporten mit je 20 Stunden Abstand. Exportiere an mehreren Tagen – die Einrichtung in der Übersicht zeigt dir, wie viele noch fehlen. Danach zeigt die Plakette neben dem Datum, wie belastbar es ist: brauchbar ab 6 Abschnitten über 14 Tage, stabil ab 10 Abschnitten über 28 Tage.
</details>

<details>
<summary><b>Zählen Event-Belohnungen und gekaufte Packs zum Einkommen?</b></summary>
Event-Belohnungen ja – sie sind Teil dessen, was du tatsächlich bekommst, und stecken im Durchschnitt der letzten 6 Wochen. Gekaufte Packs nein: Trag sie unter <i>Protokoll › Packkäufe</i> ein, dann zieht der Planner ihren Inhalt ab. Packs rechnet er separat unter „Packs bis zum Ziel“.
</details>

<details>
<summary><b>„Backup jetzt speichern“ oder „Neue Exporte einlesen“ reagiert nicht.</b></summary>
Die im Browser gemerkte Ordnerfreigabe hängt. Der Planner meldet das nach wenigen Sekunden. Klicke „Ordner ändern“ und wähle den Ordner neu.
</details>

<details>
<summary><b>Warum zeigt ein Schiffsplan bei den Schiffsteilen „zu wenig Daten“?</b></summary>
Exporte, die vor Version 3.0 eingelesen wurden, enthalten im Planner noch keine Schiffsteile. Lies die alten Export-Dateien noch einmal ein („Neue Exporte einlesen“ oder per Ziehen) – der Planner trägt die Schiffsteile nach.
</details>

<details>
<summary><b>Die Bestände im Planner weichen vom Spiel ab – warum?</b></summary>
Bestände und Kosten kommen aus Spock's Club. Sie können abweichen, etwa wenn Spock's Club eine Effizienz nicht abzieht oder der letzte Sync schon älter ist. Vor dem Export im Spiel synchronisieren und auf der Syncing-Seite „Last sync“ prüfen.
</details>

## Für Entwickler

Der Planner wird als eine Datei verteilt, aber im lesbaren Quellcode unter [`src/`](src) gepflegt. `python tools/build.py` setzt daraus die HTML-Datei zusammen (nur Python nötig), `python tests/run_tests.py` prüft sie automatisch im Browser (Playwright). Aufbau, Build und Tests beschreibt [`docs/ENTWICKLUNG.md`](docs/ENTWICKLUNG.md).

Der Userguide liegt als Quelltext unter [`docs/userguide/`](docs/userguide): `python tools/guide/shots.py` nimmt die Bilder aus einem erfundenen Beispielstand auf (Deutsch und Englisch), `python tools/guide/build_pdf.py` baut daraus die beiden PDFs.

Neue Versionen entstehen per GitHub-Action **Release erstellen** (Actions › Run workflow): bauen, alle Tests, Release mit Planner-Datei und Userguide.

## Danke

- [**Spock's Club**](https://next.spocks.club) – für Synchronisierung, Export und Upgrade-Planer, auf denen dieser Planner aufbaut
- [**STFC Community Mod**](https://github.com/netniv/stfc-mod) von netniV und Mitwirkenden – für die automatische Synchronisierung am PC

---

<sub>Ein privates Fan-Projekt. Nicht verbunden mit Scopely, CBS Studios / Paramount oder Spock's Club. *Star Trek* und *Star Trek Fleet Command* sind Marken ihrer jeweiligen Inhaber. Die Gebäude- und Schiffsbilder im Planner sind eigene KI-generierte Grafiken.</sub>
