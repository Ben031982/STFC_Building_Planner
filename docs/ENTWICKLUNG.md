# Entwicklung

Der Planner wird als **eine einzige HTML-Datei** verteilt. Bearbeitet wird er aber im lesbaren Quellcode unter `src/`; ein Build-Skript setzt daraus die Datei zusammen.

## Aufbau

```
src/
  VERSION              Versionsnummer, z. B. 2.1.0
  index.html           Seitengerüst mit den Platzhaltern /* @@CSS@@ */ und /* @@JS@@ */
  css/NN-*.css         Stile, in Dateinamen-Reihenfolge zusammengefügt (Reihenfolge = Kaskade)
  js/NN-*.js           Skript, in Dateinamen-Reihenfolge zu einem Skript zusammengefügt
  assets/fonts/        Schriften (woff2), eingebunden über url("../assets/fonts/…")
  assets/img/          Gebäudebilder (webp), eingebunden über asset("img/…")
tools/build.py         Build: eine HTML-Datei nach dist/
tools/guide/           Userguide: Beispielstand (demo.py), Bilder (shots.py), PDF (build_pdf.py)
docs/userguide/        Userguide-Quellen: de.html, en.html, guide.css, demo_state.json, img/de, img/en
tools/release_notes.py Release-Text aus dem CHANGELOG
.github/workflows/     GitHub-Action „Release erstellen“
tests/run_tests.py     automatische Tests (Playwright)
tests/fixtures/        erfundene Testdaten
```

Die JS-Dateien sind **klassische Skripte ohne Module**: Sie teilen sich einen gemeinsamen Gültigkeitsbereich, so wie früher in der einen Datei. Funktionen dürfen also Funktionen aus anderen Dateien aufrufen; Variablen mit `let`/`const` müssen aber in einer Datei mit kleinerer Nummer stehen, wenn sie beim Laden schon gebraucht werden.

| Datei | Inhalt |
|---|---|
| `00-i18n` | Sprachen: Erkennung der Browsersprache, `_t("schlüssel", {werte})`, `applyLang()` für `data-i18n`-Attribute, Umschalter |
| `00-lang-de`, `00-lang-en` | Texte je Sprache (`langDe()`, `langEn()`), Schlüssel nach Bereich; Platzhalter `{x}` müssen in beiden gleich sein |
| `00-assets` | Gebäude- und Schiffsbilder, Material- und Schiffsteil-IDs, Schiffsliste, Konstanten |
| `01-store` | Laden, Speichern, Migration, Speicher-Absicherung |
| `02-util` | Hilfsfunktionen, Σ-Werte, Snapshot-Zeiten |
| `03-plan-model` | Planressourcen, Fortschritt, Planhistorie |
| `04-forecast-packs` | Prognose (ab 5.3: Durchschnitt der zählenden Abschnitte, Band aus 7-Tage-Blöcken; Verbautes nur bei Baufortschritt, Packkäufe abgezogen), Qualität, Engpass, Packs, Engpass-Karte |
| `05-plan-order-sequence` | Reihenfolge von Plänen und Bauschritten |
| `06-import-page` | Seite „Daten & Import“ |
| `07-weekly` | Wochenbericht mit Vorwochen-Vergleich und Ausblick |
| `08-what-if` | Rechenkern `wifCalc` (Packs sofort/pro Woche, Zuwachs) für Engpass-Karte und Szenario der Übersicht; die Seite Was-wäre-wenn entfällt ab 5.7 |
| `09-outdated-events` | Veraltete Pläne, Ereignisse, Packkäufe (ab 5.3, `s.packBuys`) |
| `10-care` | Datenpflege-Hinweise |
| `11-export-scan` | Spock's-Exporte einlesen und prüfen, Bestand aus dem neuesten Snapshot |
| `12-backup` | Backups, Wiederherstellen, Belegungsanzeige |
| `13-build-sequence` | Bau-Reihenfolge berechnen |
| `14-dashboard` | Übersicht und Tabs |
| `15-chart` | Ressourcendiagramm mit Werteanzeige beim Darüberfahren |
| `16-plan-dialog-parsers` | Plandialog, Einlesen der Spock's-Texte |
| `17-import-wizard` | Import-Assistent in drei Schritten |
| `18-update-assistant` | Leiste „Pläne brauchen ein Update“, nacheinander durch den Import-Assistenten |
| `19-wiring` | Knöpfe verdrahten, Start |
| `20-tutorial` | Einführung beim ersten Öffnen |
| `21-nav` | Navigation |
| `22-setup-help` | Einrichtungs-Karte, Begriffserklärungen (ⓘ), Exportsuche beim Öffnen, Aufleuchten geänderter Kennzahlen |
| `23-target-date` | Zieltermin prüfen mit Plan-Karten (ab 5.7 im Tab Prognose), Datum je Plan in `targetDate` |
| `24-efficiency` | Effizienzen: Wirkung und Verlauf (Seite Ressourcen & Effizienzen) |
| `25-ships` | Schiffe: Schiffsplan anlegen, Schiffswerft-Stufe (Gebäude 15) |
| `26-chain` | Schiffswerft-Plan (ab 3.1, vorher „Startet nach“): Kosten der Schiffswerft zuerst vom Bestand abziehen, Kasten in der Übersicht |
| `27-ship-packs` | Schiffs-Packs je Klasse: Daten, Editor-Anbindung, Daten & Import; `planPack(p)` liefert Stationspack oder Schiffs-Pack |
| `28-verlauf` | Seite Verlauf: Zeitleiste (ab 5.9 erreichte Ziele in einer Zeile „Erreicht“), Einkommen je Woche, Treffsicherheit |
| `29-share` | Als Bild teilen: Karten für Plan, alle Ziele, Wochenbericht, Ziel erreicht |
| `30-reputation` | Fraktionsruf (Seite Verlauf) |
| `31-multiphasics` | Multiphasics: Paketdatei, Credit-Bestand, Verteilung der Pulls (`mpAllocate`), Karte im Prognose-Tab |
| `32-ov-scenario` | Rechnung „Mit 1 Pack / 1 Pull“ für die Fußzeile der Engpass-Karte und Karte „Multiphasics bis zum Ziel“; die Leiste „Engpass rechnen mit“ entfällt ab 5.8 |
| `33-shop` | Seite Beschaffen (bis 5.6 „Shop“): Import der Shop-Datei (Format 1/2, ersetzt den Stand, Änderungen), Namen-Datei, Bewertung gegen den aktiven Plan, Ketten kumuliert, Credits über `mpAllocate` |
| `34-ui57` | Aufteilung ab 5.7: Kurzzeile „Bis zum Ziel“ im Hero (`renderHeroGet`), ⋯-Menü am Plan |
| `35-beschaffen` | Beschaffen ab 5.8: Auswahl (`getSel`, nicht gespeichert), Wirkung (`getCalc`), Katalog gruppiert nach Wirkung, Zeile für die Übersicht (`getHeroLine`) |
| `36-journal` | Protokoll ab 5.9: Journal aus `allEvents` aller Pläne + Snapshots (`journalEntries`), Filter, Details/Löschen, Snapshot-Vergleich; `journalFilter()` |
| `37-hud` | ab 5.10: mobile Leiste unten (`#mobNav`) – leitet auf die Menüknöpfe weiter, „Mehr“ öffnet das Menü als Schublade (`body.navOpen`). Optik „Kommando-HUD“ steht in `css/27-hud.css` (zuletzt geladen, überschreibt Farben, Karten mit `::before` = Schräge, `::after` = Eck-Klammern) |

**Texte:** Feste Texte im Seitengerüst tragen `data-i18n="schlüssel"` (bzw. `-html`, `-title`, `-ph`, `-aria`), Texte aus dem Programm kommen aus `_t("schlüssel")`. Ein Test prüft, dass jeder benutzte Schlüssel auf Deutsch und Englisch existiert und die Platzhalter übereinstimmen. Gespeicherte Daten bleiben intern deutsch (z. B. Pack-Standardnamen), angezeigt wird über `shipPackName()`, `histKindLabel()` usw.

## Bauen

```
python tools/build.py
```

Ergebnis: `dist/Bens_G7_STFC_Progress_Planner_v<VERSION>.html`. Nötig ist nur Python 3.8 oder neuer.

## Testen

```
pip install playwright
python -m playwright install chromium
python tests/run_tests.py
```

Ohne Argument wird zuerst gebaut. Mit `python tests/run_tests.py datei.html` lässt sich jede fertige Datei prüfen, mit `-k name` nur ein Teil der Tests.

Die Tests decken ab: leerer Start mit Einführung, alle Seiten, Exporte einlesen, Plan importieren und Prognose, Backup und Wiederherstellen, Übernahme von Daten aus 1.0, die Speicher-Absicherung, die Zielerkennung (Operations als Voraussetzung, Planname bleibt), das kopierte Effizienz-Format, den Update-Assistenten, die Engpass-Karte, die Prognose-Qualität samt Gewichtung, die Einrichtungs-Karte, die Begriffserklärungen, die Exportsuche beim Öffnen, den Optik-Feinschliff (Symbole, Diagramm, Bewegung, Markierung der Engpass-Materialien) sowie ab 2.1 Datenintegrität (ältere, doppelte, ungültige und kaputte Exporte, Snapshot löschen, Importreihenfolge), Prognose-Grenzfälle (ein Snapshot, Stillstand, negativ, über 3 Jahre, Ausreißer) und Zielplan-Konsistenz (Zielwechsel, erledigte Bauten, Plan löschen), Zieltermin und Wochenbericht (Vorwoche, Ausblick), ab 3.0 Schiffe (Schiffsteile aus dem Export, Nachtragen, Schiffsplan, Neubau, keine Packs), Schiffswerft-Plan und „Schiffswerft fehlt“, ab 3.1 „Ziel erreicht“ und das Auflösen alter Gebäudeketten, ab 3.2 Schiffs-Packs und Startwerte im eigenen Build, ab 3.3 „Erreichte Ziele“ und der Hinweis bei „Gedeckt“, ab 3.4 Gebäudenamen aus dem Export, Ziel laut Export und Fortschritt aus dem Export.

Hinweise für neue Tests: Die Uhr steht im Test fest (25.10.2026, 09:00 UTC) – Plan-IDs enthalten die Uhrzeit, für einen zweiten Plan die Uhr vorstellen (`second_plan`). Kein `reload()` nach dem Speichern: Headless-Chromium verliert dabei manchmal den localStorage einer lokalen Datei; stattdessen `reopen()`.

## Neue Version veröffentlichen

1. `src/VERSION` hochzählen (z. B. `2.1.0`).
2. Im `CHANGELOG.md` den Abschnitt `## [2.1.0] – <Datum>` fertig schreiben (nicht „in Arbeit“).
3. Userguide aktualisieren (siehe unten), die gebaute Datei aus `dist/` ins Hauptverzeichnis kopieren, die alte Version entfernen, Links in `README.md` und `README.en.md` anpassen. Alles auf `main` pushen.
4. Auf GitHub: **Actions › Release erstellen › Run workflow**. Die Action baut, lässt alle Tests laufen, setzt den Tag `v<VERSION>` und legt das Release mit Planner-Datei und beiden Userguides an. Der Text kommt aus dem CHANGELOG-Abschnitt.

Die Action bricht ohne Release ab, wenn ein Test fehlschlägt, der Tag schon existiert oder der CHANGELOG-Abschnitt fehlt bzw. noch „in Arbeit“ ist.


## Eigener Build mit Startwerten

`python tools/build.py --seed pfad/zu/schiffs-packs.json --out pfad.html` setzt Startwerte für die Schiffs-Packs ein (Format wie `s.shipPacks`: je Klasse `name`, `priceEUR`, `validFrom`, `contents`). Sie greifen nur, solange noch kein Schiffs-Pack gepflegt ist. Die veröffentlichte Datei und die Release-Action bauen ohne `--seed`.


## Userguide

Der Userguide (Deutsch und Englisch) entsteht aus Quelltext, damit er sich mit jeder Version neu bauen lässt:

```
python tools/guide/demo.py       # nur wenn sich der Beispielstand ändern soll: docs/userguide/demo_state.json
python tools/guide/shots.py      # Bilder nach docs/userguide/img/de und img/en (Playwright, ca. 5 Minuten)
python tools/guide/build_pdf.py  # STFC_Planner_Userguide.pdf und STFC_Planner_Userguide_EN.pdf
```

`demo.py` spielt sechs Wochen erfundenen Spielbetrieb im Planner nach (Exporte, zwei Events, ein Packkauf, drei Bauten, Plan-Importe, ein erreichtes Ziel). Alle Werte sind erfunden. Den Text pflegst du in `docs/userguide/de.html` und `en.html`: Kapitel sind `<section class="chapter">` mit `<h2>`, Nummern, Titelseite und Inhaltsverzeichnis setzt `build_pdf.py`. Die README-Bilder kommen ebenfalls aus `docs/userguide/img/`.
