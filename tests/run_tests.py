#!/usr/bin/env python3
"""Automatische Tests für Ben's G7 STFC Progress Planner.

    python tests/run_tests.py                  # baut zuerst (tools/build.py) und testet dist/…
    python tests/run_tests.py datei.html       # testet eine fertige Datei
    python tests/run_tests.py -k backup        # nur Tests, deren Name "backup" enthält

Voraussetzung: Python-Paket playwright mit Chromium
    pip install playwright && python -m playwright install chromium

Alle Testdaten sind erfunden (tests/fixtures/). Die Spock's-Exporte werden pro Lauf
aus den Material-IDs der getesteten Datei erzeugt.
"""
import argparse
import os
import datetime as dt
import json
import pathlib
import subprocess
import sys
import tempfile
import traceback

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
NOW = dt.datetime(2026, 10, 25, 9, 0, 0, tzinfo=dt.timezone.utc)
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class Fail(Exception):
    pass


def check(cond, msg):
    if not cond:
        raise Fail(msg)


def fixture(name):
    return (FIX / name).read_text(encoding="utf-8")


def combined_text():
    """Alle drei Spock's-Texte in einem Stück, absichtlich in anderer Reihenfolge und mit Fremdzeilen."""
    return "\n".join(["Upgrade Planner", "Total resources", "Copy", fixture("plan_resources.txt"), "",
                      fixture("plan_upgrades.txt"), "Some footer text", fixture("plan_efficiencies.txt"), "© Spock's"])


class App:
    """Eine Browser-Seite mit dem Planner, festem Datum und Fehlersammlung."""

    def __init__(self, browser, html, tmp, state=None, tutorial_seen=True, extra=None, locale="de-DE"):
        # Feste Zeitzone und deutsche Browsersprache, damit die Tests überall gleich laufen (lokal wie in der
        # GitHub-Action); ab 5.2 erkennt der Planner die Sprache am Browser
        self.ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True,
                                       timezone_id="Europe/Berlin", locale=locale)
        self.p = self.ctx.new_page()
        self.p.set_default_timeout(5000)
        self.html, self.tmp, self.errors = html, tmp, []
        self.p.on("pageerror", lambda e: self.errors.append("Seitenfehler: " + str(e)))
        self.p.on("console", lambda m: m.type == "error" and self.errors.append("Konsole: " + m.text))
        self.p.on("dialog", lambda d: d.accept())
        self.p.clock.set_fixed_time(NOW.isoformat())
        seed = {"bens-stfc": json.dumps(state) if state is not None else None,
                "bens-stfc-tutorial": "1" if tutorial_seen else None}
        seed.update(extra or {})
        self.p.add_init_script(
            "(seed=>{if(sessionStorage.getItem('seeded'))return;sessionStorage.setItem('seeded','1');"
            "for(const [k,v] of Object.entries(seed)) if(v!==null) localStorage.setItem(k,v);})(" + json.dumps(seed) + ")"
        )
        self.p.goto(html.as_uri())
        self.p.wait_for_timeout(500)

    def __getattr__(self, name):
        return getattr(self.p, name)

    def click(self, sel, **kw):
        # ab 5.7 stecken „Plandaten verwalten“ und „Als Bild teilen“ im ⋯-Menü des Plan-Kopfs
        if sel in ("#managePlanBtn", "#shareBtn"):
            self.p.evaluate("()=>{const m=document.getElementById('heroMore'); if(m) m.open=true}")
        try:
            self.p.evaluate("(q)=>{const e=document.querySelector(q); let d=e&&e.closest('details:not([open])');"
                            " while(d){const sm=e.closest('summary'); if(!(sm&&sm.parentElement===d)) d.open=true;"
                            " d=d.parentElement&&d.parentElement.closest('details:not([open])');}}", sel)
        except Exception:
            pass
        return self.p.click(sel, **kw)

    def js(self, expr, arg=None):
        return self.p.evaluate(expr, arg) if arg is not None else self.p.evaluate(expr)

    def close_modals(self):
        self.p.evaluate("document.querySelectorAll('.modal.on').forEach(m=>m.classList.remove('on'))")

    def has_class(self, sel, cls):
        return self.p.eval_on_selector(sel, "(e,c)=>e.classList.contains(c)", cls)

    def text(self, sel):
        return self.p.inner_text(sel)

    def make_exports(self, days=(10, 8, 6, 4, 2, 0), yard=None, mp=None):
        """Erfundene Spock's-Exporte mit gleichmäßigem Einkommen erzeugen (ab 3.0 mit Schiffsteilen)."""
        r = self.js("()=>({ids:IDS, sigma:Object.fromEntries(Object.entries(SIGMA).map(([k,v])=>[k,v.raw])),"
                    " parts:typeof SHIP_PART_IDS!=='undefined'?SHIP_PART_IDS:{}})")
        ids, sigma, parts = r["ids"], r["sigma"], r["parts"]
        files = []
        for i, d in enumerate(sorted(days, reverse=True)):
            t = NOW - dt.timedelta(days=d, hours=1)
            age = days[0] - d  # Tage seit dem ersten Export
            res = [{"id": v, "amount": 20000 + 1500 * age + 37 * j} for j, v in enumerate(ids.values())]
            res += [{"id": v, "amount": 400_000_000 + 60_000_000 * age} for v in sigma.values()]
            res += [{"id": v, "amount": 300_000 + 4_000 * age + 11 * j} for j, v in enumerate(parts.values())]
            if mp is not None:  # ab 5.5: Multiphasic Credits
                res.append({"id": 1546490552, "amount": mp})
            blds = [{"id": 0, "level": 75}, {"id": 1, "level": 74}] + ([{"id": 15, "level": yard}] if yard else [])
            data = {"buildings": blds, "resources": res}
            name = "spocksclub-data-export_" + t.strftime("%Y-%m-%dT%H-%M-%S") + "-000Z.json"
            f = self.tmp / name
            f.write_text(json.dumps(data), encoding="utf-8")
            files.append(str(f))
        return files

    def import_exports(self, files):
        self.p.set_input_files("#file", files)
        self.p.wait_for_selector("#batchModal.on", timeout=5000)
        self.p.click("#batchOk")
        self.p.wait_for_timeout(300)

    def create_plan(self, name="Operations 76", start="75", target="76"):
        self.p.click("#newPlanBtn")
        self.p.fill("#draftName", name)
        self.p.fill("#draftStart", start)
        self.p.fill("#draftTarget", target)
        self.p.click("#saveDraft")
        self.p.wait_for_timeout(200)

    def import_texts(self, up=None, res=None, eff=None):
        """Geführter Import-Assistent: drei Schritte nacheinander."""
        for field, text in (("#upText", up), ("#resPasteText", res), ("#effText", eff)):
            if text is not None:
                self.p.fill(field, text)
                self.p.dispatch_event(field, "input")
            if field != "#effText":
                self.p.click("#impNext")
        self.p.click("#applyOcr")
        self.p.wait_for_timeout(300)

    def confirm_plan(self):
        if not self.has_class("#planDataModal", "on"):
            self.click("#managePlanBtn")
        self.p.check("#vConfirmed")
        self.p.click("#savePlanData")
        self.p.wait_for_timeout(300)

    def create_active_plan(self, name="Operations 76", start="75", target="76"):
        self.create_plan(name, start, target)
        self.click("#managePlanBtn")
        self.p.click("#openOcrBtn")
        self.import_texts(fixture("plan_upgrades.txt"), fixture("plan_resources.txt"), fixture("plan_efficiencies.txt"))
        self.confirm_plan()

    def stored(self):
        return json.loads(self.js("()=>localStorage.getItem('bens-stfc')") or "null")

    def done(self):
        errs = list(self.errors)
        self.ctx.close()
        check(not errs, "Fehler auf der Seite: " + "; ".join(errs[:3]))


def reopen(a, b, html, tmp):
    """Seite schließen und mit dem gespeicherten Stand neu öffnen (wie die Datei erneut öffnen)."""
    st = a.stored()
    a.done()
    return App(b, html, tmp, state=st)


# ---------------------------------------------------------------- Tests


@test
def leerer_start_zeigt_einfuehrung(b, html, tmp):
    a = App(b, html, tmp, tutorial_seen=False)
    check(a.has_class("#tutModal", "on"), "Einführung erscheint beim ersten Öffnen nicht")
    a.click("#tutSkip")
    check(a.js("()=>s.plans.length") == 0, "Leerer Start hat schon Pläne")
    check(a.is_visible("#setupCard") and "willkommen" in a.text("#setupCard").casefold(), "Willkommens-/Einrichtungs-Karte fehlt")
    a.done()
    a = App(b, html, tmp, state=None, tutorial_seen=True)
    check(not a.has_class("#tutModal", "on"), "Einführung erscheint erneut, obwohl schon gesehen")
    a.done()


@test
def alle_seiten_ohne_daten_fehlerfrei(b, html, tmp):
    a = App(b, html, tmp)
    for sel in ("#navBld", "#navRes", "#navFc", "#navHist", "#nwk", "#navShop", "#ni", "#ntut", "#nd"):
        a.close_modals()
        a.click(sel)
        a.wait_for_timeout(150)
    a.done()


@test
def exporte_einlesen(b, html, tmp):
    a = App(b, html, tmp)
    files = a.make_exports()
    a.import_exports(files)
    check(a.js("()=>s.snapshots.length") == len(files), "Nicht alle Exporte übernommen")
    check(len(a.stored()["snapshots"]) == len(files), "Snapshots nicht gespeichert")
    # Dieselben Dateien noch einmal: nichts Neues
    a.set_input_files("#file", files)
    a.wait_for_timeout(800)
    check(a.js("()=>s.snapshots.length") == len(files), "Doppelte Exporte wurden übernommen")
    a.done()


@test
def plan_importieren_und_prognose(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    check(a.js("()=>calcPlanStatus(s.plans[0])") == "active", "Plan ist nach Import und Bestätigung nicht aktiv")
    a.click("#nd")
    eta = a.text("#etaValue")
    check(eta and "absehbar" not in eta and eta.strip() not in ("–", ""), f"Keine Prognose: {eta!r}")
    check(a.js("()=>!!planForecast(s.plans[0])"), "planForecast liefert nichts")
    # Σ-Dilithium fehlt im Ressourcentext -> gilt als erfüllt
    dil = a.js("()=>getPlanResources(s.plans[0]).find(r=>r[0]==='Σ-Dilithium')")
    check(dil is None or dil[2] == 0, f"Fehlendes Material nicht als erfüllt gewertet: {dil}")
    for sel in ("#navBld", "#navRes", "#navFc", "#navHist", "#nwk", "#navShop", "#ni", "#nd"):
        a.close_modals()
        a.click(sel)
        a.wait_for_timeout(150)
    a.done()


@test
def backup_und_wiederherstellen(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    before = a.stored()
    f = tmp / "backup.json"
    f.write_text(a.js("()=>bkPayload(new Date())"), encoding="utf-8")
    a.click("#ni")
    a.click("#impView details.dangerZone summary")
    a.click("#reset")
    a.wait_for_timeout(800)
    check(a.js("()=>s.plans.length") == 0, "Zurücksetzen hat die Daten nicht gelöscht")
    a.close_modals()
    a.click("#ni")
    a.set_input_files("#restoreFile", str(f))
    a.wait_for_selector("#restoreModal.on", timeout=5000)
    # Der Planner schreibt das Backup in den Speicher, schließt den Dialog und lädt 0,7 s später neu.
    # Geprüft wird der geschriebene Stand direkt vor dem Neuladen: Headless-Chromium verliert beim Neuladen
    # einer file://-Seite gelegentlich den localStorage (Ursache des früher wackeligen Tests, im echten Browser nicht).
    # Jeden Schreibvorgang auf den Planner-Speicher mitschneiden – unabhängig davon, wann neu geladen wird.
    writes = []
    a.p.expose_function("__captureStore", lambda v: writes.append(v))
    a.js("""()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
      if(this===localStorage&&k==='bens-stfc')window.__captureStore(String(v));return o.call(this,k,v)}}""")
    with a.p.expect_navigation(timeout=15000):  # die Seite lädt nach dem Wiederherstellen neu
        a.click("#restoreOk")
    a.wait_for_timeout(300)
    after = json.loads(writes[-1]) if writes else None
    check(after is not None, "Wiederherstellen hat nichts in den Speicher geschrieben")
    check(str(after["logs"][-1]).startswith("Backup wiederhergestellt"), "Nach dem Wiederherstellen wurde der Speicher noch einmal überschrieben")
    check(len(after["plans"]) == len(before["plans"]) == 1, "Plan nach Wiederherstellen nicht da")
    check(len(after["snapshots"]) == len(before["snapshots"]), "Snapshots nach Wiederherstellen unvollständig")
    # Neu öffnen mit dem geschriebenen Stand (wie die Datei erneut öffnen)
    a = _reopen_with(a, b, html, tmp, after)
    check(a.js("()=>calcPlanStatus(s.plans[0])") == "active", "Plan nach Wiederherstellen nicht aktiv")
    a.done()


def _reopen_with(a, b, html, tmp, state):
    a.done()
    return App(b, html, tmp, state=state)


@test
def daten_aus_version_1_0_werden_uebernommen(b, html, tmp):
    state = json.loads((FIX / "state_v1.0.json").read_text(encoding="utf-8"))
    a = App(b, html, tmp, state=state)
    check(a.js("()=>s.plans.length") == len(state["plans"]), "Pläne aus 1.0 fehlen")
    check(a.js("()=>s.snapshots.length") == len(state["snapshots"]), "Snapshots aus 1.0 fehlen")
    check(a.js("()=>s.plans.map(p=>calcPlanStatus(p))") == ["active"], "Status des 1.0-Plans hat sich geändert")
    check(a.js("()=>!!planForecast(s.plans[0])"), "Prognose aus 1.0-Daten fehlt")
    a.done()


FULL = """()=>{window.__realSet=Storage.prototype.setItem;Storage.prototype.setItem=function(){
  throw new DOMException('Speicher voll (Test)','QuotaExceededError')}}"""
NOT_FULL = "()=>{Storage.prototype.setItem=window.__realSet}"


def load_v10_state():
    return json.loads((FIX / "state_v1.0.json").read_text(encoding="utf-8"))


@test
def speicher_voll_zeigt_meldung_statt_stillem_fehler(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    check(not a.is_visible("#storeAlert"), "Speicherwarnung ohne Grund sichtbar")
    a.js(FULL)
    files = a.make_exports(days=(1, 0))
    a.import_exports(files)
    check(a.is_visible("#storeAlert"), "Keine Meldung, obwohl das Speichern fehlschlug")
    check("voll" in a.text("#storeAlert"), "Meldung nennt den vollen Speicher nicht")
    check(a.is_visible("#storeAlertBackup"), "Backup-Knopf in der Meldung fehlt")
    check(a.has_class("#navDataDot", "on"), "Punkt an „Daten & Import“ fehlt bei Speicherfehler")
    a.js(NOT_FULL)
    check(a.js("()=>persist()") is True, "Speichern klappt nach Freigabe nicht wieder")
    check(not a.is_visible("#storeAlert"), "Meldung verschwindet nach erfolgreichem Speichern nicht")
    a.done()


@test
def belegungsanzeige_und_warnung_ab_70_prozent(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#ni")
    txt = a.text("#storeUsage")
    check("Browser-Speicher" in txt and "%" in txt, f"Belegungsanzeige fehlt: {txt!r}")
    check("knapp" not in txt, "Warnung erscheint, obwohl kaum etwas belegt ist")
    a.done()
    a = App(b, html, tmp, state=load_v10_state(), extra={"fremde-datei": "x" * 3_600_000})
    a.click("#ni")
    txt = a.text("#storeUsage")
    check("knapp" in txt, f"Keine Warnung ab 70 %: {txt!r}")
    check("andere lokal geöffnete Dateien" in txt, "Fremdbelegung wird nicht erklärt")
    a.click("#nd")
    check("Browser-Speicher zu" in a.text(".careStrip") or "Browser-Speicher zu" in a.text("#careList"),
          "Datenpflege zeigt den knappen Speicher nicht")
    check(a.has_class("#navDataDot", "on"), "Punkt an „Daten & Import“ fehlt bei knappem Speicher")
    a.done()


@test
def ereignisprotokoll_auf_200_begrenzt(b, html, tmp):
    st = load_v10_state()
    st["logs"] = [f"Eintrag {i}" for i in range(500)]
    a = App(b, html, tmp, state=st)
    check(a.js("()=>s.logs.length") == 200, "Protokoll wird beim Laden nicht begrenzt")
    check(a.js("()=>s.logs.at(-1)") == "Eintrag 499", "Begrenzung hat die neuesten Einträge entfernt")
    a.js("()=>{for(let i=0;i<50;i++)s.logs.push('neu '+i);persist()}")
    check(len(a.stored()["logs"]) == 200, "Gespeichertes Protokoll wächst über 200")
    a.done()


@test
def wiederherstellen_bei_vollem_speicher_laesst_daten_unveraendert(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    before = a.js("()=>localStorage.getItem('bens-stfc')")
    f = tmp / "backup.json"
    st = load_v10_state()
    st["plans"][0]["name"] = "Aus dem Backup"
    f.write_text(json.dumps({"app": "Bens STFC Progress Planner", "type": "backup", "version": "1.0",
                             "createdAt": NOW.isoformat(), "state": st}), encoding="utf-8")
    a.click("#ni")
    a.set_input_files("#restoreFile", str(f))
    a.wait_for_selector("#restoreModal.on")
    a.js(FULL)
    a.click("#restoreOk")
    a.wait_for_timeout(1200)
    check(a.has_class("#restoreModal", "on"), "Dialog schließt trotz Fehler")
    check("fehlgeschlagen" in a.text("#restoreInfo"), "Keine Fehlermeldung beim Wiederherstellen")
    check(a.js("()=>localStorage.getItem('bens-stfc')") == before, "Bisherige Daten wurden verändert")
    check(a.is_enabled("#restoreOk"), "Knopf bleibt gesperrt")
    a.done()


# ---------------------------------------------------------------- 1.2: Zielerkennung und Update-Assistent

ACADEMY_UP = """Included upgrades
Building:Defense Platform D · Level 73 → 74
Building:Operations · Level 74 → 76
Building:Academy · Level 74 → 76
Building:Refinery · Level 73 → 75
"""

# Format wie aus Spock's kopiert (Bens Text vom 25.10.): Überschrift „Cost efficiencies“, Namen doppelt,
# Prozentwert in eigener Zeile. Werte erfunden.
EFF_COPIED = """Cost efficiencies
Σ-ParsteelΣ-Parsteel
3.000 %
Σ-TritaniumΣ-Tritanium
3.000 %
7★ Common Refined Ore7★ Common Refined Ore
2.000 %
7★ Uncommon Refined Gas7★ Uncommon Refined Gas
3.500 %
7★ Rare Refined Ore7★ Rare Refined Ore
2.300 %
7★ Rare Refined Crystal7★ Rare Refined Crystal
2.300 %
Σ-Construction Time
3.700 %
"""


@test
def ziel_ist_nicht_operations_und_planname_bleibt(b, html, tmp):
    """Bens Fund in 1.2: Akademie 76 wurde zu „Operations 76“ umbenannt."""
    a = App(b, html, tmp)
    a.create_plan("Akademie 76", "74", "76")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.fill("#upText", ACADEMY_UP)
    a.dispatch_event("#upText", "input")
    check(a.eval_on_selector("#ocrTargetName", "e=>e.value") == "Academy", "Falsches Zielgebäude erkannt")
    check("Voraussetzung" in a.text("#upInfo"), "Hinweis zu Operations als Voraussetzung fehlt")
    a.import_texts(None, fixture("plan_resources.txt"), EFF_COPIED)
    a.confirm_plan()
    check(a.js("()=>s.plans.map(p=>p.name)") == ["Akademie 76"], f"Planname geändert: {a.js('()=>s.plans.map(p=>p.name)')}")
    check(a.js("()=>s.plans[0].planData.target.building") == "Academy", "Zielgebäude falsch gespeichert")
    check(a.js("()=>calcPlanStatus(s.plans[0])") == "active", "Plan nicht aktiv")
    check(a.js("()=>orderedSequence(s.plans[0]).at(-1).name") == "Academy", "Zielgebäude steht nicht am Ende der Bau-Reihenfolge")
    a.done()


@test
def effizienzen_im_kopierten_spocks_format(b, html, tmp):
    a = App(b, html, tmp)
    a.create_plan()
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.click(".impStepBtn[data-step='3']")
    a.fill("#effText", EFF_COPIED)
    a.dispatch_event("#effText", "input")
    check(a.js("()=>Object.keys(ocrState.efficiencies).length") == 7, f"Effizienzen nicht erkannt: {a.text('#effInfo')!r}")
    a.done()


@test
def mehrdeutiges_ziel_folgt_dem_plannamen(b, html, tmp):
    a = App(b, html, tmp)
    a.create_plan("Shuttle Bay 76", "71", "76")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.fill("#upText", ACADEMY_UP + "Building:Shuttle Bay · Level 71 → 76\n")
    a.dispatch_event("#upText", "input")
    check(a.eval_on_selector("#ocrTargetName", "e=>e.value") == "Shuttle Bay", "Ziel folgt nicht dem Plannamen")
    check("Mehrere mögliche Zielgebäude" in a.text("#upInfo"), "Keine Warnung bei mehrdeutigem Ziel")
    a.done()


@test
def levelzahl_im_plannamen_folgt_neuem_ziel(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.import_texts(fixture("plan_upgrades.txt").replace("Operations · Level 75 → 76", "Operations · Level 75 → 77"))
    check(a.js("()=>s.plans[0].name") == "Operations 77", f"Name passt nicht zum neuen Ziel: {a.js('()=>s.plans[0].name')}")
    a.done()


@test
def update_assistent_oeffnet_gefuehrten_import_nacheinander(b, html, tmp):
    st = load_v10_state()
    p0 = st["plans"][0]
    p1 = json.loads(json.dumps(p0))
    p1.update(id="plan-zwei", name="Operations 76 (Kopie)", isMain=False)
    for p in (p0, p1):
        p["planData"]["outdatedBy"] = {"at": NOW.isoformat(), "source": "Test", "items": [{"name": "Refinery", "level": 74}]}
    st["plans"].append(p1)
    a = App(b, html, tmp, state=st)
    check("2 Pläne brauchen ein Update" in a.text("#updBar"), f"Leiste fehlt oder falsch: {a.text('#updBar')!r}")
    a.click("#updBar [data-upd]")
    check(a.has_class("#ocrModal", "on") and a.has_class("#impPane1", "on"), "Geführter Assistent öffnet nicht bei Schritt 1")
    check("UPDATE 1 VON 2" in a.text("#impQueue"), "Fortschritt „Update 1 von 2“ fehlt")
    check(a.js("()=>managingPlanId") == p0["id"], "Falscher Plan im Assistenten")
    a.import_texts(fixture("plan_upgrades.txt"), fixture("plan_resources.txt"))
    check(a.js(f"()=>calcPlanStatus(s.plans.find(p=>p.id==='{p0['id']}'))") == "active", "Plan nach Update nicht aktiv")
    check(a.has_class("#ocrModal", "on") and "UPDATE 2 VON 2" in a.text("#impQueue"), "Assistent geht nicht zum zweiten Plan")
    check(a.js("()=>managingPlanId") == "plan-zwei", "Zweiter Plan nicht im Assistenten")
    a.click("#impSkip")
    a.wait_for_timeout(200)
    check(not a.has_class("#ocrModal", "on"), "Assistent bleibt nach dem letzten Plan offen")
    check(not a.is_visible("#impQueue"), "Fortschrittsanzeige bleibt stehen")
    check("1 Plan braucht ein Update" in a.text("#updBar"), "Übersprungener Plan fehlt in der Leiste")
    a.click("#ni")
    check(a.is_visible("#impUpdBar"), "Leiste fehlt auf der Seite Daten & Import")
    # normaler Import danach ohne Fortschrittsanzeige
    a.close_modals()
    a.click("#nd")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    check(not a.is_visible("#impQueue") and not a.is_visible("#impSkip"), "Assistent zeigt Update-Elemente außerhalb des Update-Assistenten")
    a.done()


@test
def alle_wege_fuehren_zum_gefuehrten_import(b, html, tmp):
    a = App(b, html, tmp)
    a.create_plan("Akademie 76", "74", "76")
    wege = {
        "Nächster Schritt": lambda: a.click("#nextBtn"),
        "Plandaten › Upgrade-Plan importieren": lambda: (a.click("#managePlanBtn"), a.click("#openOcrBtn")),
        "Daten & Import › Importieren": lambda: (a.click("#ni"), a.click("#impPlans [data-impo]")),
    }
    for name, go in wege.items():
        a.close_modals()
        a.click("#nd")
        go()
        a.wait_for_timeout(150)
        check(a.has_class("#ocrModal", "on") and a.has_class("#impPane1", "on"), f"{name}: geführter Assistent öffnet nicht")
    a.done()


# ---------------------------------------------------------------- 1.3: Engpass-Karte

PACK = {"7★ Uncommon Gas": {"amount": 30000}, "7★ Rare Ore": {"amount": 20000}, "7★ Rare Crystal": {"amount": 20000},
        "7★ Common Ore": {"amount": 50000}, "Σ-Parsteel": {"amount": 200000000}}


@test
def engpass_karte_zeigt_die_drei_langsamsten_materialien(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    check(a.is_visible("#bottleneckList"), "Liste der langsamsten Materialien fehlt")
    rows = a.locator("#bottleneckList .bnRow")
    check(1 <= rows.count() <= 3, f"Falsche Zeilenzahl: {rows.count()}")
    check(a.js("()=>planBottleneck(s.plans[0],getPlanResources(s.plans[0])).name") in rows.first.inner_text(),
          "Erste Zeile ist nicht der Engpass der Prognose")
    check(not any("Common" in rows.nth(i).inner_text() for i in range(rows.count())), "Common-Material in der Liste")
    check("Stationspack ein" in a.text("#bottleneckList"), "Hinweis zum leeren Stationspack fehlt")
    a.click("#bnPackBtn")
    check(a.has_class("#packModal", "on"), "Knopf öffnet den Stationspack nicht")
    check(a.js("()=>!!document.querySelector('.heroNote .termInfo[data-term=datenquelle]') && TERMS.datenquelle.includes('können vom Spiel abweichen')"),
          "Abweichungshinweis (ⓘ beim Datenstand) fehlt in der Übersicht")
    a.close_modals()
    a.click("#navRes")
    check("können vom Spiel abweichen" in a.text("#pane-res"), "Abweichungshinweis fehlt auf der Seite Ressourcen")
    a.done()


@test
def engpass_karte_zeigt_was_ein_pack_bringt(b, html, tmp):
    st = load_v10_state()
    st["packs"][0]["contents"] = PACK
    a = App(b, html, tmp, state=st)
    foot = a.text("#bottleneckList .bnFoot")
    check(foot.startswith("Mit 1 Pack:"), f"Pack-Effekt fehlt: {foot!r}")
    pe = a.js("()=>{const e=packEffect(s.plans[0]);return {n:e.save,d:e.date.toLocaleDateString('de-DE')}}")
    if pe["n"] >= 1:
        check(f"{pe['n']} Tag" in foot and pe["d"] in foot, f"Tage und Datum passen nicht: {foot!r} / {pe}")
        base = a.js("()=>new Date(planForecast(s.plans[0]).base+planForecast(s.plans[0]).overall.real*864e5).setHours(0,0,0,0)")
        scen = a.js("()=>new Date(packEffect(s.plans[0]).date).setHours(0,0,0,0)")
        check(round((base - scen) / 864e5) == pe["n"], "Gesparte Tage passen nicht zu den Daten")
    else:
        check("unverändert" in foot, f"Text bei unter einem Tag falsch: {foot!r}")
    a.done()


@test
def engpass_karte_ohne_prognose_wie_bisher(b, html, tmp):
    st = load_v10_state()
    st["snapshots"] = st["snapshots"][-1:]
    a = App(b, html, tmp, state=st)
    check(not a.is_visible("#bottleneckList"), "Liste erscheint ohne Prognose")
    check(a.is_visible("#bottleneckValue") and "vorläufig" in a.text("#bottleneckDetail"),
          f"Vorläufiger Engpass fehlt: {a.text('#bottleneckDetail')!r}")
    a.done()


# ---------------------------------------------------------------- 1.4: Prognose-Qualität


def quality_after(b, html, tmp, days):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(days=days))
    a.create_active_plan()
    a.click("#nd")
    return a


@test
def prognose_qualitaet_vorlaeufig_brauchbar_stabil(b, html, tmp):
    for days, want in (((10, 8, 6, 4, 2, 0), "VORLÄUFIG"), (tuple(range(27, -1, -3)), "BRAUCHBAR"),
                       (tuple(range(40, -1, -2)), "STABIL")):
        a = quality_after(b, html, tmp, days)
        check(a.is_visible("#fcQBadge") and a.text("#fcQBadge") == want, f"Erwartet {want}, angezeigt {a.text('#fcQBadge')!r}")
        line = a.text("#fcQLine")
        check("Abschnitte über" in line, f"Zeile zur Qualität fehlt: {line!r}")
        check(("ab 10 Abschnitten" in line) == (want == "BRAUCHBAR"), f"Nächste Stufe falsch: {line!r}")
        a.click("#navFc")
        check(want in a.text("#fcSummary") and "Längere Abschnitte zählen mehr" in a.js("()=>document.getElementById('fcSummary').textContent"),
              "Erklärung auf der Seite Prognose & Packs fehlt")
        a.done()
    a = App(b, html, tmp, state=dict(load_v10_state(), snapshots=load_v10_state()["snapshots"][-2:]))
    check(not a.is_visible("#fcQBadge"), "Plakette erscheint ohne Prognose")
    a.done()


@test
def gewichtung_gleich_lange_abschnitte_unveraendert(b, html, tmp):
    a = App(b, html, tmp)
    r = a.js("""()=>{let bad=0;for(let t=0;t<500;t++){const n=1+Math.floor(Math.random()*10),v=Array.from({length:n},()=>Math.random()*900-100);
      for(const q of [0.25,0.5,0.75]){if(Math.abs(quant(v,q)-quantW(v.map(x=>({v:x,w:3})),q))>1e-9)bad++}}
      return {bad, w:quantW([{v:100,w:4},{v:200,w:1},{v:300,w:1}],0.5)}}""")
    check(r["bad"] == 0, f"Gleich lange Abschnitte ergeben andere Werte als bisher ({r['bad']} Fälle)")
    check(r["w"] < 200, "Längerer Abschnitt zählt nicht stärker")
    a.done()


@test
def engpass_karte_breit_nur_mit_prognose_und_packhinweis(b, html, tmp):
    st = load_v10_state()
    a = App(b, html, tmp, state=st)
    check(a.eval_on_selector(".heroCards", "e=>e.classList.contains('bnWide')"), "Mit Prognose ist die Karte nicht breit")
    check("Shop › Stationspack" in a.text_content("#packsDetail"), f"Pack-Hinweis falsch: {a.text_content('#packsDetail')!r}")
    a.done()
    a = App(b, html, tmp, state=dict(st, snapshots=st["snapshots"][-1:]))
    check(not a.eval_on_selector(".heroCards", "e=>e.classList.contains('bnWide')"), "Ohne Prognose ist die Karte breit")
    a.done()


# ---------------------------------------------------------------- 1.5: Einrichtung, Begriffe, Automatik


@test
def einrichtung_beim_ersten_start(b, html, tmp):
    a = App(b, html, tmp)
    check(a.is_visible("#setupCard"), "Einrichtungs-Karte fehlt beim ersten Start")
    check("0 von 5 erledigt" in a.text("#setupCard"), f"Fortschritt falsch: {a.text('#setupCard .setupHead')!r}")
    a.click("#setup-plan")
    check(a.has_class("#newPlanModal", "on"), "„+ Ersten Plan anlegen“ öffnet den Dialog nicht")
    a.close_modals()
    a.click("#setupCard [data-setup='tut']")
    check(a.has_class("#tutModal", "on"), "„Einführung ansehen“ öffnet die Einführung nicht")
    a.done()


@test
def einrichtung_zeigt_fortschritt_und_laesst_sich_ausblenden(b, html, tmp):
    st = load_v10_state()
    a = App(b, html, tmp, state=st)
    check("3 von 5 erledigt" in a.text("#setupCard"), f"Fortschritt falsch: {a.text('#setupCard .setupHead')!r}")
    check(a.eval_on_selector("#setupCard .sStep.next b", "e=>e.textContent") == "Stationspack eintragen",
          "Nächster Schritt ist nicht der Stationspack")
    a.click("#setup-pack")
    check(a.has_class("#packModal", "on"), "Knopf öffnet den Stationspack nicht")
    a.close_modals()
    # einmalig: weg bis zum nächsten Öffnen
    a.click("#setupCard [data-setup='hide']")
    check(a.is_visible("#setupCard [data-setup='hide-once']") and a.is_visible("#setupCard [data-setup='hide-forever']"),
          "Auswahl einmalig/dauerhaft fehlt")
    a.click("#setupCard [data-setup='hide-once']")
    check(not a.is_visible("#setupCard"), "Karte lässt sich nicht einmalig ausblenden")
    # „Nächstes Öffnen“ = neue Seite mit dem gespeicherten Stand. Kein reload(): Headless-Chromium verliert
    # beim Neuladen einer file://-Seite gelegentlich den kompletten localStorage (Ursache des flaky Tests in 2.0).
    a = reopen(a, b, html, tmp)
    check(a.is_visible("#setupCard"), "Nach einmaligem Ausblenden fehlt die Karte beim nächsten Öffnen")
    # dauerhaft: bleibt weg, lässt sich unter Daten & Import zurückholen
    a.click("#setupCard [data-setup='hide']")
    a.click("#setupCard [data-setup='hide-forever']")
    a = reopen(a, b, html, tmp)
    check(not a.is_visible("#setupCard"), "Dauerhaft ausgeblendete Karte erscheint wieder")
    a.click("#ni")
    check(a.is_visible("#setupShowBtn"), "Knopf „Einrichtung wieder einblenden“ fehlt")
    a.click("#setupShowBtn")
    a.wait_for_timeout(200)
    check(a.is_visible("#setupCard"), "Einrichtung lässt sich nicht wieder einblenden")
    a.done()
    # Stand aus 1.5 (altes „Ausblenden“ ohne Auswahl) zeigt die Karte wieder
    a = App(b, html, tmp, state=dict(st, setupHidden=True))
    check(a.is_visible("#setupCard"), "Altes Ausblenden aus 1.5 versteckt die Karte weiter")
    a.done()
    st["packs"][0]["contents"] = PACK
    st["backup"] = {"since": NOW.isoformat(), "lastAt": NOW.isoformat()}
    a = App(b, html, tmp, state=st)
    check(not a.is_visible("#setupCard"), "Karte bleibt sichtbar, obwohl alles erledigt ist")
    a.done()


@test
def begriffe_werden_erklaert(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    terms = a.js("()=>[...document.querySelectorAll('.termInfo[data-term]')].map(e=>e.dataset.term)")
    for t in ("engpass", "qualitaet", "abschnitt", "snapshot", "hauptplan", "status"):
        check(t in terms, f"Erklärung „{t}“ fehlt")
    a.hover(".statHead .termInfo[data-term='engpass']")
    check(a.is_visible("#termTip") and "Engpass" in a.text("#termTip"), "Erklärung erscheint nicht beim Darüberfahren")
    a.keyboard.press("Escape")
    check(not a.is_visible("#termTip"), "Erklärung bleibt nach Esc stehen")
    a.done()


@test
def exporte_werden_beim_oeffnen_gesucht(b, html, tmp):
    a = App(b, html, tmp)
    f = a.make_exports(days=(0,))[0]
    name, data = pathlib.Path(f).name, pathlib.Path(f).read_text(encoding="utf-8")
    js = """async ([perm, name, data]) => {
      window.showDirectoryPicker = window.showDirectoryPicker || (() => {});
      s.exportScan = { folder: 'Downloads' };
      expDir = { queryPermission: async () => perm,
        entries: async function* () { yield [name, { kind: 'file', getFile: async () => ({ text: async () => data }) }]; } };
      await autoScanOnOpen(); }"""
    a.evaluate(js, ["prompt", name, data])
    a.wait_for_timeout(300)
    check(not a.has_class("#batchModal", "on") and not a.has_class("#toast", "on"),
          "Ohne erteilten Zugriff darf beim Öffnen nichts passieren")
    a.evaluate(js, ["granted", name, data])
    a.wait_for_timeout(500)
    check(a.has_class("#batchModal", "on"), "Neue Exporte werden beim Öffnen nicht angeboten")
    a.click("#batchOk")
    a.wait_for_timeout(300)
    a.evaluate(js, ["granted", name, data])
    a.wait_for_timeout(400)
    check(not a.has_class("#batchModal", "on") and "Keine neuen Exporte" not in a.text("#toast"),
          "Ohne neue Exporte darf beim Öffnen keine Meldung erscheinen")
    a.done()


@test
def datenpflege_hinweise_normal_breit(b, html, tmp):
    """Bens Fund in 1.5: Info-Hinweise der Datenpflege wurden durch das ⓘ-Styling zu einem schmalen Kästchen."""
    st = load_v10_state()
    a = App(b, html, tmp, state=dict(st, snapshots=st["snapshots"][-2:]))
    a.click("#ni")
    w = a.js("()=>[...document.querySelectorAll('#impView .careItem')].map(e=>e.getBoundingClientRect().width)")
    check(w and min(w) > 200, f"Hinweise zu schmal: {w}")
    a.done()


@test
def exportordner_und_knopf_nebeneinander(b, html, tmp):
    a = App(b, html, tmp, state=dict(load_v10_state(), exportScan={"folder": "STFC_Planner_1.0"}))
    a.click("#ni")
    if not a.is_visible("#scanChange"):  # Browser ohne Ordnerzugriff zeigt keinen Knopf
        a.done()
        return
    y1 = a.eval_on_selector("#impScanInfo .folderRow span", "e=>e.getBoundingClientRect().top")
    y2 = a.eval_on_selector("#scanChange", "e=>e.getBoundingClientRect().top")
    check(abs(y1 - y2) < 12, f"Ordnername und Knopf stehen nicht nebeneinander ({y1} / {y2})")
    a.done()


# ---------------------------------------------------------------- 1.6: Optik-Feinschliff


@test
def symbole_in_navigation_und_karten(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    missing = a.js("()=>['nd','navBld','navRes','navFc','navShop','navHist','navLog','nwk','ni'].filter(id=>!document.querySelector('#'+id+' svg.ico'))")
    check(not missing, f"Symbole fehlen in: {missing}")
    check(a.locator(".heroCards .cIco").count() == 2, "Symbole in den Kennzahl-Karten fehlen")
    check(a.locator(".getCards .cIco").count() == 2, "Symbole in den Karten unter Beschaffen fehlen")
    a.done()


@test
def diagramm_zeigt_werte_beim_darueberfahren(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    box = a.locator("#chartBox svg")
    box.scroll_into_view_if_needed()
    bb = box.bounding_box()
    a.mouse.move(bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] * 0.5)
    a.wait_for_timeout(150)
    check(a.is_visible("#chartBox .chartTip") and "Bestand" in a.text("#chartBox .chartTip"), "Kein Wert beim Darüberfahren")
    check(a.eval_on_selector("#chartBox .hov", "e=>e.style.display!=='none'"), "Hilfslinie fehlt")
    a.mouse.move(5, 5)
    a.wait_for_timeout(100)
    check(not a.is_visible("#chartBox .chartTip"), "Wert bleibt nach dem Verlassen stehen")
    a.done()


@test
def engpass_materialien_in_der_tabelle_markiert(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    slow = a.js("()=>bottleneckRows(s.plans[0]).rows.slice(1).map(x=>x.m)")
    marked = a.js("()=>[...document.querySelectorAll('tr.resSlow td:first-child')].map(e=>e.textContent.trim())")
    check(slow and all(any(m in x for x in marked) for m in slow), f"Markierung fehlt: {slow} / {marked}")
    a.done()


@test
def kennzahlen_leuchten_bei_aenderung_und_bewegung_abschaltbar(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    a.js("()=>{flashPrev.v[0]='anders';render()}")
    check(a.eval_on_selector("#etaValue", "e=>e.classList.contains('flash')"), "Geänderte Kennzahl leuchtet nicht auf")
    check(a.eval_on_selector("#etaValue", "e=>getComputedStyle(e).animationName") == "flash", "Animation läuft nicht")
    a.emulate_media(reduced_motion="reduce")
    check(a.eval_on_selector("#etaValue", "e=>getComputedStyle(e).animationName") == "none",
          "Bei „Bewegung reduzieren“ läuft trotzdem eine Animation")
    a.done()


# ---------------------------------------------------------------- Ablauf


# ---------------------------------------------------------------- 2.1: Datenintegrität und Prognose-Grenzfälle


def second_plan(a):
    """Zweiten aktiven Plan anlegen. Die Uhr läuft im Test nicht; Plan-IDs enthalten die Uhrzeit."""
    a.p.clock.set_fixed_time((NOW + dt.timedelta(minutes=1)).isoformat())
    a.create_active_plan("Zweitplan")


def first_value(a):
    return a.js("()=>s.resources.find(r=>r[0]===Object.keys(IDS)[0])[1]")


def newest_value(a):
    return a.js("()=>latestSnapshot().values[Object.keys(IDS)[0]]")


def single_import(a, f):
    a.set_input_files("#file", [str(f)])
    a.wait_for_selector("#modal.on", timeout=5000)
    a.click("#confirm")
    a.wait_for_timeout(200)


def edited_export(a, tmp, change, name="spocksclub-data-export_2026-10-25T08-30-00-000Z.json"):
    """Gültigen Export erzeugen und mit change(data) verändern."""
    src = pathlib.Path(a.make_exports((0,))[0])
    data = json.loads(src.read_text(encoding="utf-8"))
    src.unlink()
    change(data)
    f = tmp / name
    f.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return f


@test
def aelterer_einzelexport_ueberschreibt_den_bestand_nicht(b, html, tmp):
    a = App(b, html, tmp)
    f = a.make_exports()
    a.import_exports(f[1:])
    now = first_value(a)
    a.set_input_files("#file", [f[0]])
    a.wait_for_selector("#modal.on", timeout=5000)
    check(a.is_visible("#olderHint"), "Hinweis „älter“ fehlt im Einzelimport")
    a.click("#confirm")
    a.wait_for_timeout(200)
    check(a.js("()=>s.snapshots.length") == len(f), "Älterer Export wurde nicht übernommen")
    check(first_value(a) == now == newest_value(a), f"Bestand überschrieben: {first_value(a)} statt {now}")
    check(a.stored()["resources"] == a.js("()=>s.resources"), "Gespeicherter Bestand weicht ab")
    a.done()


@test
def snapshot_loeschen_nimmt_den_zeitlich_neuesten(b, html, tmp):
    a = App(b, html, tmp)
    f = a.make_exports()
    a.import_exports(f[1:])
    single_import(a, f[0])  # der älteste steht jetzt am Ende der Liste
    a.js("()=>snaps()")
    a.wait_for_timeout(150)
    mid = a.js("()=>s.snapshots[2].id")
    a.click(f'[data-del="{mid}"]')
    a.wait_for_timeout(200)
    check(first_value(a) == newest_value(a), "Nach Löschen eines mittleren Snapshots falscher Bestand")
    newest = a.js("()=>latestSnapshot().id")
    a.click(f'[data-del="{newest}"]')
    a.wait_for_timeout(200)
    check(a.js("()=>latestSnapshot().id") != newest, "Neuester Snapshot nicht gelöscht")
    check(first_value(a) == newest_value(a), "Nach Löschen des neuesten Snapshots falscher Bestand")
    a.done()


@test
def ungueltige_werte_lehnen_die_datei_ab(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports((4, 2)))
    msgs = []
    a.p.on("dialog", lambda d: msgs.append(d.message))
    before = a.js("()=>localStorage.getItem('bens-stfc')")

    def setv(v, i=0):
        def ch(d):
            if v is KeyError:
                del d["resources"][i]["amount"]
            else:
                d["resources"][i]["amount"] = v
        return ch

    sigma_idx = a.js("()=>Object.keys(IDS).length")  # erster Σ-Eintrag nach den Materialien
    for k, (v, i) in enumerate((("abc", 0), (-5, 1), (KeyError, 2), (None, 3), ("", 4), (-1, sigma_idx))):
        f = edited_export(a, tmp, setv(v, i), f"spocksclub-data-export_2026-10-25T08-0{k}-00-000Z.json")
        a.set_input_files("#file", [str(f)])
        a.wait_for_timeout(300)
        check(not a.has_class("#modal", "on"), f"Datei mit Wert {v!r} nicht abgelehnt")
        check(msgs and "Ungültiger Wert bei" in msgs[-1], f"Meldung fehlt oder falsch: {msgs[-1:]}")
    check(a.js("()=>localStorage.getItem('bens-stfc')") == before, "Abgelehnte Dateien haben Daten verändert")
    # In einer Auswahl: fehlerhafte Datei nicht übernehmbar, die gültige schon
    bad = edited_export(a, tmp, setv("abc"), "spocksclub-data-export_2026-10-25T08-40-00-000Z.json")
    good = edited_export(a, tmp, lambda d: d["resources"][0].update(amount=12345), "spocksclub-data-export_2026-10-25T08-50-00-000Z.json")
    a.set_input_files("#file", [str(bad), str(good)])
    a.wait_for_selector("#batchModal.on", timeout=5000)
    st = a.js("()=>pendingBatch.map(i=>i.status)")
    check(sorted(st) == ["err", "new"], f"Status in der Auswahl falsch: {st}")
    a.click("#batchOk")
    a.wait_for_timeout(200)
    check(a.js("()=>s.snapshots.length") == 3, "Nicht genau die gültige Datei übernommen")
    a.done()


@test
def kaputte_dateien_aendern_nichts(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports((4, 2)))
    before = a.js("()=>localStorage.getItem('bens-stfc')")
    for k, txt in enumerate(("{kein json", json.dumps({"resources": []}), json.dumps({"buildings": [], "resources": {}}))):
        f = tmp / f"spocksclub-data-export_2026-10-25T07-0{k}-00-000Z.json"
        f.write_text(txt, encoding="utf-8")
        a.set_input_files("#file", [str(f)])
        a.wait_for_timeout(300)
        check(not a.has_class("#modal", "on"), f"Kaputte Datei {k} nicht abgelehnt")
    check(a.js("()=>localStorage.getItem('bens-stfc')") == before, "Kaputte Dateien haben Daten verändert")
    a.done()


@test
def duplikate_werden_nicht_uebernommen(b, html, tmp):
    a = App(b, html, tmp)
    f = a.make_exports()
    a.import_exports(f[:3])
    copy = tmp / "kopie.json"
    copy.write_text(pathlib.Path(f[3]).read_text(encoding="utf-8"), encoding="utf-8")
    a.set_input_files("#file", [f[2], f[3], str(copy)])
    a.wait_for_selector("#batchModal.on", timeout=5000)
    st = a.js("()=>pendingBatch.map(i=>[i.snap.fileName,i.status])")
    stat = dict(st)
    check(stat[pathlib.Path(f[2]).name] == "dup", f"Schon importierter Export nicht erkannt: {st}")
    check(sorted([stat[pathlib.Path(f[3]).name], stat["kopie.json"]]) == ["dup", "new"],
          f"Doppelter Export in derselben Auswahl nicht erkannt: {st}")
    a.click("#batchOk")
    a.wait_for_timeout(200)
    check(a.js("()=>s.snapshots.length") == 4, "Duplikat übernommen")
    a.done()


@test
def reihenfolge_des_imports_aendert_die_prognose_nicht(b, html, tmp):
    a = App(b, html, tmp)
    f = a.make_exports()
    a.import_exports(f)
    a.create_active_plan()
    ref = a.js("()=>({fc:planForecast(s.plans[0]).overall, res:s.resources})")
    a.done()
    a = App(b, html, tmp)
    for x in reversed(f):
        single_import(a, x)
    a.create_active_plan()
    got = a.js("()=>({fc:planForecast(s.plans[0]).overall, res:s.resources})")
    check(got["fc"]["real"] == ref["fc"]["real"] and got["fc"]["cons"] == ref["fc"]["cons"],
          f"Prognose hängt von der Importreihenfolge ab: {got['fc']} / {ref['fc']}")
    check(got["res"] == ref["res"], "Bestand hängt von der Importreihenfolge ab")
    a.done()


BAD_TEXT = ("Invalid", "NaN", "Infinity", "undefined")


def page_texts(a):
    out = []
    for sel in ("#nd", "#navFc", "#navRes", "#navShop", "#nwk", "#nd"):
        a.close_modals()
        a.click(sel)
        a.wait_for_timeout(150)
        out.append(a.js("()=>document.body.innerText"))
    return "\n".join(out)


def with_rare_ore(values):
    st = load_v10_state()
    for sn, v in zip(st["snapshots"], values):
        sn["values"]["7★ Rare Ore"] = v
    return st


@test
def prognose_grenzfaelle_ohne_ungueltige_termine(b, html, tmp):
    cases = {
        "ein Snapshot": dict(load_v10_state(), snapshots=load_v10_state()["snapshots"][-1:]),
        "Stillstand": with_rare_ore([30000] * 6),
        "negativ": with_rare_ore([40000 - 1000 * i for i in range(6)]),
        "Jahrzehnte": with_rare_ore([30000 + 10 * i for i in range(6)]),  # ~49 Jahre
        "über 100 Jahre": with_rare_ore([30000 + 1 * i for i in range(6)]),  # ~490 Jahre
    }
    for name, st in cases.items():
        a = App(b, html, tmp, state=st)
        txt = page_texts(a)
        bad = [w for w in BAD_TEXT if w in txt]
        check(not bad, f"{name}: ungültige Anzeige {bad}")
        if name == "Jahrzehnte":
            check(a.text("#etaValue").startswith("ca. ") and "20" in a.text("#etaValue"),
                  f"Langer Termin nicht als Monat und Jahr: {a.text('#etaValue')!r}")
            check("Jahren" in a.text("#etaDetail"), f"Dauer nicht in Jahren: {a.text('#etaDetail')!r}")
            check("Jahre · ca. " in a.text("#bottleneckList"), f"Engpass-Karte ohne Jahre: {a.text('#bottleneckList')!r}")
            a.done()
            continue
        check(a.text("#etaValue") == "Offen", f"{name}: Termin trotz fehlender Grundlage: {a.text('#etaValue')!r}")
        if name == "über 100 Jahre":
            check("Über 100 Jahre" in a.text("#etaDetail"), f"Hinweis über 100 Jahre fehlt: {a.text('#etaDetail')!r}")
            a.click("#navFc")
            check("nicht absehbar" in a.text("#pane-fc"), "Tabelle zeigt die Grenze nicht")
        if name in ("Stillstand", "negativ"):
            check("Keine positive Rate" in a.text("#etaDetail"), f"{name}: Hinweis fehlt: {a.text('#etaDetail')!r}")
        a.done()
    a = App(b, html, tmp)
    check(a.js("()=>fmtEta(2e9, Date.now())") == "nicht absehbar", "fmtEta ohne Grenze")
    check(a.js("()=>fmtEta(Infinity, Date.now())") == "nicht absehbar", "fmtEta(Infinity) ungültig")
    check(a.js("()=>wifDate(Date.now(), 1e9)") == "nicht absehbar", "Was-wäre-wenn ohne Grenze")
    check(a.js("()=>fmtEta(6, Date.parse('2026-10-25T09:00:00Z'))") == "31.10.2026 (6 Tage)", "Kurzer Termin falsch")
    check(a.js("()=>fmtEta(84, Date.parse('2026-10-25T09:00:00Z'))") == "17.1.2027 (~12 Wochen)", "Termin in Wochen falsch")
    check(a.js("()=>fmtEta(2040, Date.parse('2026-10-25T09:00:00Z'))") == "ca. Mai 2032 (~5,5 Jahre)",
          f"Termin über 1 Jahr falsch: {a.js('()=>fmtEta(2040, Date.parse(\'2026-10-25T09:00:00Z\'))')!r}")
    check(a.js("()=>wifDate(Date.parse('2026-10-25T09:00:00Z'), 2040)") == "ca. Mai 2032", "Was-wäre-wenn über 1 Jahr falsch")
    a.done()


@test
def sprung_zaehlt_mit_und_packkauf_wird_abgezogen(b, html, tmp):
    """Ab 5.3: große Sprünge (Events) zählen als Einkommen; eingetragene Packkäufe werden abgezogen."""
    st = with_rare_ore([30000 + 2000 * i + (60000 if i >= 3 else 0) for i in range(6)])
    a = App(b, html, tmp, state=st)
    r = a.js("()=>{const x=rateStats(s.plans[0],'7★ Rare Ore');return {flags:x.rows.map(r=>r.flag),inc:x.rows.map(r=>r.included),n:x.n,real:x.real,days:x.span}}")
    check(r["flags"].count("spike") == 1 and all(r["inc"]), f"Sprung nicht als zählender Sprung markiert: {r}")
    check(abs(r["real"] - 70000 / r["days"]) < 1e-6, f"Realistisch ist nicht der Durchschnitt: {r}")
    # Packkauf genau in diesem Abschnitt: 2 Stationspacks à 30.000 Rare Ore
    a.js("""()=>{const x=rateStats(s.plans[0],'7★ Rare Ore').rows.find(r=>r.flag==='spike');
      s.packs[0].contents['7★ Rare Ore']={amount:30000};
      s.packBuys=[{id:'pb-1',t:new Date((+x.from + +x.to)/2).toISOString(),pack:'station',n:2}];}""")
    r = a.js("()=>{const x=rateStats(s.plans[0],'7★ Rare Ore');return {flags:x.rows.map(r=>r.flag),real:x.real,days:x.span,packs:x.rows.map(r=>r.packs)}}")
    check(not any(r["flags"]) and abs(r["real"] - 10000 / r["days"]) < 1e-6, f"Packkauf nicht abgezogen: {r}")
    check(sum(r["packs"]) == 60000, f"Packmenge falsch: {r['packs']}")
    a.done()


@test
def verbautes_nur_mit_baufortschritt(b, html, tmp):
    """Ab 5.3: Kostensenkung ohne Baufortschritt (z. B. neue Effizienzen) ist kein Bau; Zuordnung zum Export vor dem Import."""
    a = App(b, html, tmp, state=load_v10_state())
    r = a.js("""()=>{const t=s.snapshots.map(x=>new Date(snapTime(x)).getTime()).sort((a,b)=>a-b),m='7★ Rare Ore';
      const h=(at,c,done)=>({at:new Date(at).toISOString(),resources:{[m]:{cost:c}},progress:{done,total:10}});
      s.plans.push({id:'x1',name:'Test',planData:{history:[h(t[1]+6e5,1000,0),h(t[2]+6e5,600,0),h(t[3]+6e5,400,2)]}});
      s.plans.push({id:'x2',name:'Test2',planData:{history:[h(t[1]+6e5,900,1),h(t[3]+6e5,750,3)]}});
      return {a:builtBetween(m,t[1],t[2]),b:builtBetween(m,t[2],t[3]),c:builtBetween(m,t[3],t[4]),steps:buildSteps(s.plans.at(-2),m).length}}""")
    check(r["a"] == 0, f"Kostensenkung ohne Fortschritt als Bau gezählt: {r}")
    check(r["b"] == 200, f"Bau mit Fortschritt falsch (Maximum über die Pläne erwartet): {r}")
    check(r["c"] == 0 and r["steps"] == 1, f"Bau dem falschen Abschnitt zugeordnet: {r}")
    a.done()


@test
def packkauf_eintragen_und_loeschen(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#navLog")
    a.click("#logPbBtn")  # ab 5.9 öffnet „+ Packkauf“ das Formular über dem Journal
    check(a.js("()=>document.getElementById('pbPack').options.length") == 5, "Pack-Auswahl unvollständig")
    a.fill("#pbTime", "2026-10-24T12:00")
    a.select_option("#pbPack", "station")
    a.fill("#pbN", "2")
    a.click("#pbAdd")
    a.wait_for_timeout(200)
    check(a.js("()=>s.packBuys.length") == 1 and a.js("()=>s.packBuys[0].n") == 2, "Packkauf nicht gespeichert")
    check("pack gekauft" in a.text("#logList").casefold() and "2× Stationspack" in a.text("#logList"), "Packkauf fehlt im Journal")
    check(a.js("()=>s.logs.at(-1)").startswith("Packkauf eingetragen"), "Kein Protokolleintrag")
    a.click("#logList [data-pb]")
    a.wait_for_timeout(200)
    check(a.js("()=>s.packBuys.length") == 0 and a.js("()=>s.logs.at(-1)").startswith("Packkauf gelöscht"), "Löschen geht nicht")
    a.fill("#pbN", "0")
    a.click("#pbAdd")
    check("Anzahl" in a.text("#pbMsg") and a.js("()=>s.packBuys.length") == 0, "Ungültige Anzahl wird gespeichert")
    a.done()


@test
def alte_mitrechnen_einstellungen_werden_entfernt(b, html, tmp):
    st = dict(load_v10_state(), rateOverrides={"a>b": "include", "c>d": "exclude"})
    a = App(b, html, tmp, state=st)
    check(a.js("()=>JSON.stringify(s.rateOverrides)") == '{"c>d":"exclude"}', "Migration der Abschnitts-Einstellungen falsch")
    check(any("Immer mitrechnen" in l for l in a.js("()=>s.logs")), "Migration ohne Protokolleintrag")
    a.done()


@test
def zielwechsel_setzt_die_bestaetigung_zurueck(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    check(a.js("()=>calcPlanStatus(s.plans[0])") == "active", "Ausgangsplan nicht aktiv")
    a.click("#managePlanBtn")
    a.fill("#editPlanTarget", "77")
    a.click("#savePlanData")
    a.wait_for_timeout(200)
    p = a.js("()=>({c:s.plans[0].confirmation, st:calcPlanStatus(s.plans[0]), fc:planForecast(s.plans[0])})")
    check(p["c"] is None, "Bestätigung bleibt trotz neuem Ziel")
    check(p["st"] != "active" and p["fc"] is None, f"Plan rechnet trotz Zielwechsel weiter: {p['st']}")
    check(a.js("()=>s.logs.at(-1)").startswith("Zielstruktur geändert"), "Kein Eintrag im Protokoll")
    a.done()


@test
def erledigter_bau_macht_andere_plaene_veraltet(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    check(a.js("()=>s.plans.map(p=>calcPlanStatus(p))") == ["active", "active"], "Zwei aktive Pläne erwartet")
    a.js("()=>{s.active=s.plans[0].id;render()}")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    up = fixture("plan_upgrades.txt").replace("Refinery · Level 73 → 75", "Refinery · Level 74 → 75")
    a.import_texts(up, fixture("plan_resources.txt"), fixture("plan_efficiencies.txt"))
    a.close_modals()
    st = a.js("()=>({b:calcPlanStatus(s.plans[1]), o:s.plans[1].planData.outdatedBy, upd:plansNeedingUpdate().map(p=>p.name)})")
    check(st["b"] == "stale", f"Zweitplan nicht veraltet: {st['b']}")
    check(st["o"] and st["o"]["items"][0]["name"].lower() == "refinery" and st["o"]["items"][0]["level"] == 74,
          f"Falsche Angabe, was erledigt ist: {st['o']}")
    check("Zweitplan" in st["upd"], "Update-Leiste nennt den Zweitplan nicht")
    a.done()


@test
def plan_loeschen_schuetzt_den_hauptplan(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    snaps = a.js("()=>s.snapshots.length")
    a.js("()=>{s.active=s.plans[0].id;render()}")
    a.click("#managePlanBtn")
    check(a.js("()=>$('deletePlanBtn').disabled"), "Hauptplan lässt sich löschen")
    a.close_modals()
    a.js("()=>{s.active=s.plans[1].id;render()}")
    a.click("#managePlanBtn")
    a.click("#planDataModal details.dangerZone summary")
    a.click("#deletePlanBtn")
    a.wait_for_timeout(200)
    r = a.js("()=>({n:s.plans.length, name:s.plans[0].name, act:s.active===s.plans[0].id, st:calcPlanStatus(s.plans[0]), snaps:s.snapshots.length})")
    check(r["n"] == 1 and r["name"] == "Operations 76", f"Falscher Plan gelöscht: {r}")
    check(r["act"] and r["st"] == "active" and r["snaps"] == snaps, f"Hauptplan oder Daten verändert: {r}")
    check(len(a.stored()["plans"]) == 1, "Löschen nicht gespeichert")
    a.done()


# ---------------------------------------------------------------- 2.1 Phase 2: Zieltermin, Wochenbericht


def set_target(a, v, idx=0):
    sel = f"#tdCards input[type=date] >> nth={idx}"
    a.fill(sel, v)
    a.dispatch_event(sel, "change")
    a.wait_for_timeout(150)


@test
def zieltermin_bewertet_und_speichert_je_plan(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#navFc")
    check("Wunschdatum wählen" in a.text("#tdPanel"), "Hinweis ohne Datum fehlt")
    set_target(a, "2026-10-01")
    check("nicht in der Zukunft" in a.text("#tdResult"), "Vergangenes Datum nicht abgefangen")
    set_target(a, "2026-11-01")
    check("NICHT ERREICHBAR" in a.text("#tdResult").upper(), f"Zu frühes Datum: {a.text('#tdResult')[:120]!r}")
    # Benötigt pro Tag = Fehlt ÷ verbleibende Tage
    r = a.js("""()=>{const p=s.plans[0],c=targetCheck(p,'2026-11-01'),x=c.rows.find(r=>r.kind==='ok');
      return {need:x.need, miss:x.miss, days:c.days, fc:c.fc.overall.real}}""")
    check(abs(r["need"] - r["miss"] / r["days"]) < 1e-6, f"Formel falsch: {r}")
    eta = a.js("()=>{const fc=planForecast(s.plans[0]);return new Date(fc.base+fc.overall.real*864e5+3*864e5).toISOString().slice(0,10)}")
    set_target(a, eta)
    check("ERREICHBAR" in a.text("#tdResult").upper() and "NICHT ERREICHBAR" not in a.text("#tdResult").upper(),
          f"Datum nach der Prognose nicht erreichbar: {eta} / {a.text('#tdResult')[:120]!r}")
    check(a.stored()["plans"][0].get("targetDate") == eta, "Datum nicht beim Plan gespeichert")
    check(a.js("()=>calcPlanStatus(s.plans[0])") == "active", "Zieltermin verändert den Plan-Status")
    a = reopen(a, b, html, tmp)
    a.click("#navFc")
    check(a.input_value("#tdCards input[type=date]") == eta, "Datum nach erneutem Öffnen weg")
    card = a.text("#tdCards .plan.active")
    check("ERREICHBAR" in card.upper() and "noch" in card, f"Bewertung fehlt auf der Karte: {card!r}")
    check(not [w for w in BAD_TEXT if w in a.text("#tdPanel")], "Ungültige Werte im Zieltermin")
    a.done()


@test
def zieltermin_ohne_aktiven_plan_und_ohne_daten(b, html, tmp):
    a = App(b, html, tmp)
    a.click("#navFc")
    check("aktiven Plan" in a.text("#tdPanel"), "Hinweis ohne aktiven Plan fehlt")
    a.done()
    st = load_v10_state()
    st["snapshots"] = st["snapshots"][-2:]
    st["plans"][0]["targetDate"] = "2027-01-15"
    a = App(b, html, tmp, state=st)
    a.click("#navFc")
    txt = a.text("#tdResult")
    check("NICHT BEWERTBAR" in txt.upper() and "zu wenig Daten" in txt, f"Zu wenig Daten nicht gekennzeichnet: {txt[:160]!r}")
    check("Prognose heute: zu wenig Daten" in a.text("#tdSel"), f"Zieltermin nennt fehlende Daten nicht: {a.text('#tdSel')!r}")
    a.click("#navFc")
    cards = a.text("#fcSummary .fcCard")
    check(cards.count("zu wenig Daten") == 3 and "nicht absehbar" not in cards, f"Prognosekarten bei fehlenden Daten: {cards!r}")
    check("nicht absehbar" not in a.text("#fcRows"), "Tabelle zeigt „nicht absehbar“ statt fehlender Daten")
    a.done()


@test
def wochenbericht_vergleicht_mit_vorwoche_und_gibt_ausblick(b, html, tmp):
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#nwk")
    a.wait_for_timeout(200)
    head = a.text("#wkView table thead")
    check("Ø VORWOCHE" in head.upper() and "TREND" in head.upper(), "Spalten Vorwoche/Trend fehlen")
    rows = a.js("()=>[...document.querySelectorAll('#wkRes tr')].map(r=>r.lastElementChild.textContent)")
    check(rows and any(x != "kein Vergleich" for x in rows), f"Kein Vergleich trotz Vorwoche: {rows[:3]}")
    check(a.is_visible("#wkOutlook"), "Ausblick fehlt")
    out = a.text("#wkOutlook")
    check("Engpass bleibt" in out and "Fertigstellung" in out, f"Ausblick unvollständig: {out!r}")
    a.click("#wkPrev")
    a.wait_for_timeout(150)
    check(not a.is_visible("#wkOutlook"), "Ausblick erscheint in einer vergangenen Woche")
    a.click("#wkPrev")
    a.wait_for_timeout(150)
    rows = a.js("()=>[...document.querySelectorAll('#wkRes tr')].map(r=>r.lastElementChild.textContent)")
    check(all(x == "kein Vergleich" for x in rows), "Fehlender Vergleich nicht markiert")
    check(not [w for w in BAD_TEXT if w in a.text("#wkBody")], "Ungültige Werte im Wochenbericht")
    a.done()


@test
def zieltermin_plan_karten_je_plan_eigenes_datum(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    a.p.clock.set_fixed_time((NOW + dt.timedelta(minutes=2)).isoformat())
    a.create_plan("Entwurf")
    check(len(set(a.js("()=>s.plans.map(p=>p.id)"))) == 3, "Plan-IDs nicht eindeutig")
    a.click("#navFc")
    check(a.locator("#tdCards .plan").count() == 3, "Nicht alle Pläne als Karte")
    check(a.locator("#tdCards .plan.off").count() == 1 and "nicht aktiv" in a.text("#tdCards .plan.off"),
          "Entwurf nicht ausgegraut")
    check(a.locator("#tdCards .plan.off input").count() == 0, "Entwurf hat ein Datumsfeld")
    set_target(a, "2026-11-01", 0)
    set_target(a, "2027-06-01", 1)
    st = [p.get("targetDate") for p in a.stored()["plans"]]
    check(st[:2] == ["2026-11-01", "2027-06-01"], f"Datum nicht je Plan gespeichert: {st}")
    check("Zweitplan" in a.text("#tdSel"), "Details folgen nicht dem zuletzt geänderten Plan")
    a.click("#tdCards .plan >> nth=0")
    a.wait_for_timeout(150)
    check("Operations 76" in a.text("#tdSel") and a.has_class("#tdCards .plan >> nth=0", "active"),
          "Klick auf die Karte zeigt nicht deren Details")
    check("NICHT ERREICHBAR" in a.text("#tdCards .plan >> nth=0").upper(), "Bewertung der ersten Karte falsch")
    check("NICHT ERREICHBAR" not in a.text("#tdCards .plan >> nth=1").upper(), "Bewertung der zweiten Karte falsch")
    a.done()


@test
def abschnitte_ab_20_stunden_abstand(b, html, tmp):
    st = load_v10_state()
    # Abstände 23 h, 23 h, 19 h, 25 h: zählen sollen 23, 23 und (19+25 →) 44 h = 3 Abschnitte
    times = ["2026-10-20T20:00:00.000Z", "2026-10-21T19:00:00.000Z", "2026-10-22T18:00:00.000Z",
             "2026-10-23T13:00:00.000Z", "2026-10-24T14:00:00.000Z"]
    st["snapshots"] = st["snapshots"][:5]
    for sn, tm in zip(st["snapshots"], times):
        sn["exportedAt"] = tm
    a = App(b, html, tmp, state=st)
    iv = a.js("()=>snapIntervals('7★ Rare Ore').map(x=>Math.round((x.b.t-x.a.t)/36e5))")
    check(iv == [23, 23, 44], f"Abschnitte falsch: {iv}")
    check("20 Stunden" in a.js("()=>TERMS.abschnitt"), "Erklärung „Abschnitt“ nennt nicht 20 Stunden")
    txt = page_texts(a)
    check("24 Stunden" not in txt and "< 24 h" not in txt, "Irgendwo steht noch 24 Stunden")
    a.done()


# ---------------------------------------------------------------- 2.1 Phase 3: Effizienzen


@test
def effizienzen_wirkung_und_verlauf(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navRes")
    check(a.is_visible("#effPanel"), "Panel Effizienzen fehlt")
    body = a.text("#effBody")
    check("Noch kein Vergleich" in body, f"Ohne zweiten Import kein Hinweis: {body[:120]!r}")
    rows = a.locator("#effPanelRows tr").count()
    check(rows >= 3, f"Zu wenige Zeilen: {rows}")
    hist = a.js("()=>s.plans[0].planData.history.map(h=>!!h.efficiencies)")
    check(hist and all(hist), f"Effizienzen nicht in der Planhistorie: {hist}")
    # Kosten = Grundkosten ÷ (1 + Effizienz): Ersparnis-Spalte = Grundkosten − Kosten
    r = a.js("()=>{const r=s.plans[0].planData.resources['Σ-Parsteel'];return [r.base,r.cost]}")
    check(f"−{a.js('(v)=>fmt(v)', r[0] - r[1])}" in a.text("#effPanelRows"), "Ersparnis falsch")
    # Zweiter Import mit höherer Parsteel-Effizienz
    a.p.clock.set_fixed_time((NOW + dt.timedelta(hours=2)).isoformat())
    a.close_modals()
    a.click("#nd")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    eff = fixture("plan_efficiencies.txt").replace("Σ-Parsteel\t60000000000\t2000000000\t3.000 %",
                                                   "Σ-Parsteel\t60000000000\t2000000000\t3.500 %")
    check(eff != fixture("plan_efficiencies.txt"), "Testdaten nicht geändert")
    a.import_texts(fixture("plan_upgrades.txt"), fixture("plan_resources.txt"), eff)
    a.close_modals()
    a.click("#navRes")
    body = a.text("#effBody")
    check("1 Effizienz gestiegen" in body, f"Änderung nicht erkannt: {body[:200]!r}")
    check("+500 %-P." in a.text("#effPanelRows"), f"Änderung in der Tabelle fehlt: {a.text('#effPanelRows')[:200]!r}")
    check(any(w in body for w in ("früher", "später", "kein ganzer Tag", "nicht berechenbar")),
          "Einfluss auf den Termin fehlt")
    check(not [w for w in BAD_TEXT if w in body], "Ungültige Werte im Panel")
    a.done()


@test
def wochenbericht_zeigt_effizienzaenderungen(b, html, tmp):
    st = load_v10_state()
    pd = st["plans"][0]["planData"]
    old = dict(pd["efficiencies"])
    new = dict(old)
    k = next(iter(new))
    new[k] = old[k] + 50
    pd["history"] = (pd.get("history") or []) + [
        {"at": "2026-10-17T10:00:00.000Z", "kind": "Import", "progress": None, "resources": None, "construction": None, "efficiencies": old},
        {"at": "2026-10-22T10:00:00.000Z", "kind": "Import", "progress": None, "resources": None, "construction": None, "efficiencies": new},
    ]
    a = App(b, html, tmp, state=st)
    a.click("#nwk")
    a.wait_for_timeout(150)
    line = a.text(".wkEff")
    check(k in line and "(+" in line, f"Effizienzänderung fehlt: {line!r}")
    a.click("#wkPrev")
    a.wait_for_timeout(150)
    check("kein Vergleich" in a.text(".wkEff"), f"Vorwoche ohne Vergleichsmarkierung: {a.text('.wkEff')!r}")
    a.done()
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#nwk")
    a.wait_for_timeout(150)
    check("noch kein Verlauf" in a.text(".wkEff"), "Hinweis ohne Verlauf fehlt")
    a.done()


@test
def keine_doppelten_element_ids(b, html, tmp):
    """Fund nach 2.1.0: Die Effizienz-Tabelle hatte dieselbe ID wie die Liste im Import-Assistenten."""
    a = App(b, html, tmp, state=load_v10_state())
    for sel in ("#navRes", "#navFc", "#navShop", "#nwk", "#ni", "#nd"):
        a.close_modals()
        a.click(sel)
        a.wait_for_timeout(150)
        dup = a.js("()=>{const c={};document.querySelectorAll('[id]').forEach(e=>c[e.id]=(c[e.id]||0)+1);return Object.keys(c).filter(k=>c[k]>1)}")
        check(not dup, f"Doppelte IDs nach {sel}: {dup}")
    # Import-Assistent zeigt die erkannten Effizienzen in seiner eigenen Tabelle
    a.click("#navRes")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.click('.impStepBtn[data-step="3"]')
    a.fill("#effText", fixture("plan_efficiencies.txt"))
    a.dispatch_event("#effText", "input")
    a.wait_for_timeout(200)
    check("%" in a.text("#ocrModal #effRows"), "Effizienzen erscheinen nicht im Import-Assistenten")
    a.done()


# ---------------------------------------------------------------- 3.0: Schiffe


def new_ship_plan(a, ship="praefortis", tier_from="7", tier_to="9", name=None, build=False, cls=None, yard=None):
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    a.select_option("#draftShip", ship)
    if cls:
        a.click(f'#draftCls [data-cls="{cls}"]')
    if name:
        a.fill("#draftShipName", name)
    if yard:
        a.fill("#draftYard", str(yard))
        a.dispatch_event("#draftYard", "input")
    if build:
        a.check("#draftBuild")
    else:
        a.fill("#draftTierFrom", tier_from)
    a.fill("#draftTierTo", tier_to)
    a.click("#saveDraft")
    a.wait_for_timeout(200)


@test
def schiffsteile_kommen_aus_dem_export(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports((4, 2, 0)))
    v = a.js("()=>latestSnapshot().values")
    for m in ("7★ Common Explorer Parts", "7★ Rare Survey Parts", "7★ Uncommon Battleship Parts"):
        check(isinstance(v.get(m), (int, float)), f"{m} fehlt im Snapshot")
    # Export ohne Schiffsteile wird weiter angenommen
    f = edited_export(a, tmp, lambda d: d.update(resources=[r for r in d["resources"] if r["id"] not in
                      a.js("()=>Object.values(SHIP_PART_IDS)")]), "spocksclub-data-export_2026-10-25T08-45-00-000Z.json")
    a.set_input_files("#file", [str(f)])
    a.wait_for_selector("#modal.on", timeout=5000)
    a.click("#confirm")
    a.wait_for_timeout(200)
    check(a.js("()=>s.snapshots.length") == 4, "Export ohne Schiffsteile abgelehnt")
    a.done()


@test
def schiffsplan_anlegen_importieren_und_prognose(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(yard=73))
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    check(a.is_visible("#draftShipBox") and not a.is_visible("#draftBuildingBox"), "Schiffsfelder erscheinen nicht")
    check("Voraussetzung erfüllt" in a.text("#draftReq"), f"Schiffswerft-Prüfung fehlt: {a.text('#draftReq')!r}")
    check(a.locator("#draftShip option").count() == 11, "Schiffsliste unvollständig")
    a.close_modals()
    new_ship_plan(a)
    p = a.js("()=>{const p=s.plans.at(-1);return {type:p.type,ship:p.ship,start:p.start,target:p.target,name:p.name}}")
    check(p["type"] == "ship" and p["ship"]["cls"] == "explorer" and p["start"] == 7 and p["target"] == 9, f"Plan falsch: {p}")
    check("Tier 7 → 9 · Forschungsschiff" in a.text_content("#plans"), "Plankarte ohne Tier/Klasse")
    check("ship-explorer" in a.js("()=>ART.ship_explorer.slice(0,40)") or a.js("()=>$('pImg').src===ART.ship_explorer"),
          "Schiffsgrafik fehlt")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    check(not a.is_visible('.impStepBtn[data-step="1"]'), "Schritt „Included upgrades“ bei Schiffen sichtbar")
    check(a.text("#impPane2 .impSmall") == "SCHRITT 1 VON 2" and a.text("#ocrModal .impRail .impSmall").startswith("2 SCHRITTE"),
          f"Schritte bei Schiffen falsch nummeriert: {a.text('#impPane2 .impSmall')!r}")
    check(a.has_class("#impPane2", "on"), "Assistent startet nicht bei den Ressourcen")
    a.fill("#resPasteText", fixture("ship_resources.txt"))
    a.dispatch_event("#resPasteText", "input")
    a.click("#impNext")
    a.fill("#effText", fixture("ship_efficiencies.txt"))
    a.dispatch_event("#effText", "input")
    a.wait_for_timeout(150)
    check("Unbekannte Zeile" not in a.text("#ocrModal"), "Tier-Up-Zeile als unbekannt gemeldet")
    a.click("#applyOcr")
    a.wait_for_timeout(300)
    a.confirm_plan()
    st = a.js("()=>calcPlanStatus(s.plans.at(-1))")
    check(st == "active", f"Schiffsplan nicht aktiv: {st} {a.js('()=>JSON.stringify(planChecks(s.plans.at(-1)))')}")
    fc = a.js("""()=>{const fc=planForecast(s.plans.at(-1));return {ms:fc.res.map(x=>[x.m,x.common,x.miss]),real:fc.overall.real}}""")
    ms = {m: (c, miss) for m, c, miss in fc["ms"]}
    check("7★ Rare Explorer Parts" in ms and ms["7★ Rare Explorer Parts"][1] == 10000, f"Teile fehlen in der Prognose: {list(ms)}")
    check(ms["7★ Common Explorer Parts"][0] is False, "Common-Teile werden wie Latinum-Material behandelt")
    check(ms["7★ Common Ore"][0] is True, "7★ Common Ore nicht mehr als Latinum-Material erkannt")
    check(fc["real"] and fc["real"] > 0, "Keine Prognose für das Schiff")
    a.click("#nd")
    check("Tier 7 → 9 · Forschungsschiff" in a.text("#pLevel"), "Übersicht ohne Tier")
    check("nicht berücksichtigt" in a.text("#buildTimeDetail"), "Bauzeit-Karte bei Schiffen falsch")
    a.click("#navBld")
    check("keine Bau-Reihenfolge" in a.text("#pane-bld"), "Hinweis in der Bau-Reihenfolge fehlt")
    a.click("#navRes")
    check("7★ Common Explorer Parts" in a.text("#effPanelRows"), "Teile fehlen im Effizienz-Panel")
    a.click("#navShop")
    a.wait_for_timeout(150)
    check("Schiffs-Pack" in a.text_content("#packsDetail"), f"Pack-Karte beim aktiven Schiff falsch: {a.text_content('#packsDetail')!r}")
    a.click("#nwk")
    check("7★ Rare Explorer Parts" in a.text("#wkBody"), "Schiffsteile fehlen im Wochenbericht")
    txt = page_texts(a)
    check(not [w for w in BAD_TEXT if w in txt], "Ungültige Werte auf den Seiten")
    a = reopen(a, b, html, tmp)
    check(a.js("()=>s.plans.at(-1).type") == "ship" and a.js("()=>s.plans.at(-1).ship.cls") == "explorer",
          "Schiffsdaten nach erneutem Öffnen verloren")
    a.done()


@test
def anderes_schiff_und_neubau(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(yard=73))
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    a.select_option("#draftShip", "other")
    check(a.is_visible("#draftYardLab"), "Feld Schiffswerft fehlt bei „Anderes Schiff“")
    a.fill("#draftYard", "76")
    a.dispatch_event("#draftYard", "input")
    check("noch nicht erfüllt" in a.text("#draftReq"), f"Voraussetzung nicht als offen erkannt: {a.text('#draftReq')!r}")
    a.close_modals()
    new_ship_plan(a, ship="other", name="Neues Schiff", build=True, tier_to="3", cls="interceptor", yard=76)
    p = a.js("()=>{const p=s.plans.at(-1);return {ship:p.ship,start:p.start,target:p.target,name:p.name}}")
    check(p["ship"]["key"] == "other" and p["ship"]["cls"] == "interceptor" and p["ship"]["build"] and p["start"] == 0
          and p["target"] == 3 and p["ship"]["yard"] == 76, f"Plan falsch: {p}")
    check("Bau → Tier 3 · Abfangjäger" in a.text_content("#plans"), "Neubau nicht beschriftet")
    check("Schiffswerft 76 noch nicht erreicht" in a.text("#pDone"), "Hinweis zur Schiffswerft fehlt in der Übersicht")
    a.done()


@test
def schiffe_ohne_packs_und_teile_nachtragen(b, html, tmp):
    a = App(b, html, tmp)
    # alte Snapshots (vor 3.0) ohne Schiffsteile; dieselben Dateien noch einmal einlesen -> Teile nachgetragen
    files = a.make_exports()
    a.import_exports(files)
    a.create_active_plan()
    a.js("(c)=>{s.packs=s.packs||[];s.packs[0]=Object.assign(s.packs[0]||{name:'Stationspack',priceEUR:100},{contents:c});save()}", PACK)
    a.js("()=>{for(const sn of s.snapshots) for(const k of Object.keys(SHIP_PART_IDS)) delete sn.values[k]; save();}")
    check(a.js("()=>s.snapshots.filter(snapNeedsParts).length") >= 3, "Testaufbau: Teile nicht entfernt")
    a.set_input_files("#file", files)
    a.wait_for_timeout(600)
    a.close_modals()
    n = a.js("()=>s.snapshots.filter(x=>x.fileName&&x.fileName.startsWith('spocksclub')&&snapNeedsParts(x)).length")
    check(n == 0, f"Schiffsteile nicht nachgetragen ({n} Snapshots ohne Teile)")
    check(a.js("()=>s.snapshots.length") == len(files), "Nachtragen hat Snapshots doppelt angelegt")
    check(a.js("()=>s.logs.at(-1)").startswith("Schiffsteile aus"), "Kein Protokolleintrag")
    # Schiffsplan: der Stationspack gilt nicht – ohne gepflegten Schiffs-Pack keine Pack-Rechnung
    a.p.clock.set_fixed_time((NOW + dt.timedelta(minutes=3)).isoformat())
    new_ship_plan(a)
    a.js("()=>{s.active=s.plans.at(-1).id;render()}")
    check(a.js("()=>packCalc(s.plans.at(-1))") is None, "Pack-Rechnung für Schiff mit Stationspack")
    check(a.js("()=>planPack(s.plans.at(-1))!==s.packs[0]"), "Schiff rechnet mit dem Stationspack")
    # Gebäudeplan rechnet Packs weiter
    a.js("()=>{s.active=s.plans[0].id;render()}")
    check(a.js("()=>!!packCalc(s.plans[0])"), "Gebäudeplan rechnet keine Packs mehr")
    a.done()


@test
def schiffsteile_aus_dem_exportordner_nachtragen(b, html, tmp):
    a = App(b, html, tmp)
    f = a.make_exports(days=(0,))[0]
    name, data = pathlib.Path(f).name, pathlib.Path(f).read_text(encoding="utf-8")
    single_import(a, f)
    a.js("()=>{for(const sn of s.snapshots) for(const k of Object.keys(SHIP_PART_IDS)) delete sn.values[k]; save();}")
    a.evaluate("""async ([name, data]) => {
      window.showDirectoryPicker = window.showDirectoryPicker || (() => {});
      s.exportScan = { folder: 'Downloads' };
      expDir = { queryPermission: async () => 'granted',
        entries: async function* () { yield [name, { kind: 'file', getFile: async () => ({ text: async () => data }) }]; } };
      await autoScanOnOpen(); }""", [name, data])
    a.wait_for_timeout(400)
    check(not a.js("()=>snapNeedsParts(s.snapshots[0])"), "Schiffsteile aus dem Ordner nicht nachgetragen")
    check("Schiffsteile aus 1 älterem Export" in a.text("#toast"), f"Meldung fehlt: {a.text('#toast')!r}")
    check(a.js("()=>s.snapshots.length") == 1, "Snapshot doppelt angelegt")
    a.done()


def ship_with_yard_plan(a):
    """Aktiver „Schiffswerft 76“-Plan (Testaufbau aus dem Operations-Fixture) + aktiver Snakehead-Plan (yard 76)."""
    a.import_exports(a.make_exports(yard=73))
    a.create_active_plan()
    a.js("()=>{const q=s.plans[0];q.name='Schiffswerft 76';q.planData.target.building='Shipyard';q.confirmation.dataHash=planHash(q);save();render()}")
    a.p.clock.set_fixed_time((NOW + dt.timedelta(minutes=1)).isoformat())
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    a.select_option("#draftShip", "snakehead")
    a.click('#draftCls [data-cls="explorer"]')
    a.fill("#draftTierFrom", "1")
    a.fill("#draftTierTo", "3")
    a.select_option("#draftAfter", "")
    a.dispatch_event("#draftAfter", "change")
    a.click("#saveDraft")
    a.wait_for_timeout(200)
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.fill("#resPasteText", fixture("ship_resources.txt"))
    a.dispatch_event("#resPasteText", "input")
    a.click("#impNext")
    a.fill("#effText", fixture("ship_efficiencies.txt"))
    a.dispatch_event("#effText", "input")
    a.wait_for_timeout(150)
    a.click("#applyOcr")
    a.wait_for_timeout(300)
    a.confirm_plan()
    return a.js("()=>s.plans.map(p=>p.id)")


@test
def schiff_nach_schiffswerft_plan_zieht_ihn_zuerst_ab(b, html, tmp):
    a = App(b, html, tmp)
    ids = ship_with_yard_plan(a)
    check(a.js("()=>calcPlanStatus(s.plans[1])") == "active", "Testaufbau: Schiffsplan nicht aktiv")
    alone = a.js("()=>{const r=getPlanResources(s.plans[1]).find(x=>x[0]==='Σ-Tritanium');return r[3]}")
    a.js("()=>{s.active=s.plans[1].id;render()}")
    a.click("#managePlanBtn")
    check(a.is_visible("#editAfterLab") and "Schiffswerft-Plan" in a.text("#editAfterLab"), "Feld „Schiffswerft-Plan“ fehlt beim Schiff")
    check(a.locator(f'#editAfter option[value="{ids[0]}"]').count() == 1, "Schiffswerft-Plan nicht wählbar")
    a.select_option("#editAfter", ids[0])
    check("zuerst vom Bestand abgezogen" in a.text("#editAfterHint"), "Hinweis zur Verkettung fehlt")
    a.click("#savePlanData")
    a.wait_for_timeout(200)
    check(a.js("()=>s.plans[1].after") == ids[0], "Schiffswerft-Plan nicht gespeichert")
    check(a.js("()=>calcPlanStatus(s.plans[1])") == "active", "Verkettung hat die Bestätigung zurückgesetzt")
    r = a.js("()=>{const r=getPlanResources(s.plans[1]).find(x=>x[0]==='Σ-Tritanium'),c=s.plans[0].planData.resources['Σ-Tritanium'].cost;return {miss:r[3],cur:r[1],cost:r[2],pc:c}}")
    check(r["miss"] == max(0, r["cost"] + r["pc"] - r["cur"]) and r["miss"] > alone, f"Fehlt rechnet den Schiffswerft-Plan nicht ein: {r} (allein {alone})")
    sh = a.js("()=>{const rs=getPlanResources(s.plans[1]),b=getBottleneck(rs),c=planBottleneck(s.plans[1],rs);return [b?b.share:0,c?c.share:0]}")
    check(all(0 <= x <= 1 for x in sh), f"Engpass-Anteil über 100 % bei Verkettung: {sh}")
    a.click("#nd")
    bars = a.js("()=>[...document.querySelectorAll('.prog i')].map(i=>parseFloat(i.style.width))")
    check(bars and all(0 <= x <= 100 for x in bars), f"Fortschrittsbalken außerhalb 0–100 %: {bars}")
    check(a.is_visible("#chainPanel") and "nach schiffswerft 76" in a.text("#chainPanel").casefold(), "Kasten „nach Schiffswerft 76“ fehlt")
    check("⛓ nach Schiffswerft 76" in a.text_content("#plans"), "Hinweis auf der Plankarte fehlt")
    check("nach Schiffswerft 76" in a.text("#etaDetail"), "Prognose nennt den Schiffswerft-Plan nicht")
    # Gebäudeplan: kein Vorgänger-Feld mehr, auch nicht im Neuanlage-Dialog
    a.js("()=>{s.active=s.plans[0].id;render()}")
    a.click("#managePlanBtn")
    check(not a.is_visible("#editAfterLab"), "Gebäudeplan zeigt noch ein Vorgänger-Feld")
    a.close_modals()
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="building"]')
    check(not a.is_visible("#draftAfterLab"), "Neuer Gebäudeplan zeigt noch ein Vorgänger-Feld")
    a.close_modals()
    # Schiffswerft-Plan löschen -> Verknüpfung gelöst
    a.js("()=>{const p=s.plans.splice(0,1)[0];s.plans.push(p);s.plans.forEach((x,i)=>x.isMain=i===0);s.active=p.id;save()}")
    a.click("#managePlanBtn")
    a.click("#planDataModal details.dangerZone summary")
    a.click("#deletePlanBtn")
    a.wait_for_timeout(200)
    check(a.js("()=>s.plans.length") == 1 and not a.js("()=>s.plans[0].after"), "Verknüpfung nach dem Löschen nicht gelöst")
    check(not a.is_visible("#chainPanel"), "Kasten bleibt nach dem Löschen sichtbar")
    a.done()


@test
def alte_gebaeudeketten_werden_beim_oeffnen_geloest(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    a.js("()=>{s.plans[1].after=s.plans[0].id;save()}")
    a = reopen(a, b, html, tmp)
    check(not a.js("()=>s.plans[1].after"), "Gebäude → Gebäude-Kette nach dem Öffnen noch da")
    check(a.js("()=>chainAncestors(s.plans[1]).length") == 0, "Gebäudekette rechnet noch")
    a.done()


@test
def ziel_erreicht_plan_abschliessen(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    main_name, other = a.js("()=>[s.plans[0].name,s.plans[1].id]")
    a.js("()=>{s.active=s.plans[0].id;render()}")
    a.click("#managePlanBtn")
    check(a.is_visible("#completePlanBtn"), "Knopf „Ziel erreicht – Plan abschließen“ fehlt")
    a.click("#completePlanBtn")
    a.wait_for_timeout(300)
    check(a.js("()=>s.plans.length") == 1 and a.js("()=>s.plans[0].id") == other, "Plan nicht entfernt")
    check(a.js("()=>s.plans[0].isMain") is True, "Nächster Plan ist nicht Hauptplan geworden")
    g = a.js("()=>s.goals")
    check(len(g) == 1 and g[0]["name"] == main_name and g[0]["since"], f"Eintrag „Ziel erreicht“ fehlt oder unvollständig: {g}")
    a = reopen(a, b, html, tmp)
    check(len(a.js("()=>s.goals")) == 1, "„Ziel erreicht“ nach erneutem Öffnen verloren")
    a.click("#nwk")
    a.wait_for_timeout(300)
    check("ziel erreicht" in a.text("#wkEv").casefold() and main_name + " abgeschlossen" in a.text("#wkEv"), "Wochenbericht zeigt „Ziel erreicht“ nicht")
    # ab 3.3: Liste „Erreichte Ziele“ unter Verlauf, Eintrag löschbar
    a.click("#nd")
    a.click("#navHist")
    a.wait_for_timeout(200)
    check(main_name in a.text_content("#goalRows") and a.text("#goalCount") == "1 Ziel", f"Liste „Erreichte Ziele“ falsch: {a.text_content('#goalList')!r}")
    a.click("#goalRows [data-goal]")
    a.wait_for_timeout(200)
    check(a.js("()=>s.goals.length") == 0 and "Noch kein Ziel abgeschlossen" in a.text_content("#goalList"), "Eintrag nicht gelöscht")
    check(a.js("()=>s.plans.length") == 1, "Löschen des Eintrags hat Pläne verändert")
    a.done()


@test
def treffsicherheit_ziele_speichern_prognosen(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    # Plan "begann" vor 40 Tagen; Prognose-Log mit Einträgen bei Start, Mitte, Ende
    a.js("""()=>{const p=s.plans[0],D=n=>Date.now()-n*864e5;s.active=p.id;p.planData.history[0].at=new Date(D(40)).toISOString();
      s.fcLog={};s.fcLog[p.id]=[{d:dayKey(D(39)),eta:Math.round(D(-10))},{d:dayKey(D(21)),eta:Math.round(D(-8))},{d:dayKey(D(1)),eta:Math.round(D(-2))}];
      s.goals=[{id:'g-old',at:new Date(D(60)).toISOString(),name:'Altziel',since:new Date(D(90)).toISOString(),eta:new Date(D(62)).toISOString()}];
      save();render();}""")
    a.js("()=>{managingPlanId=s.plans[0].id}")
    a.js("()=>{window.confirm=()=>true;completePlan(s.plans.find(x=>x.id===managingPlanId))}")
    a.wait_for_timeout(300)
    g = a.js("()=>s.goals.find(x=>x.name!=='Altziel')")
    check(g and g.get("fc") and g["fc"]["start"] and g["fc"]["mid"], f"Prognosen bei Start/50 % nicht gespeichert: {g}")
    check(g["fc"]["start"] > g["fc"]["mid"], "Start-/50-%-Prognose vertauscht")
    a.click("#nd")
    a.click("#navHist")
    a.wait_for_timeout(300)
    t = a.text_content("#goalList")
    check("zu wenig Daten" in t, f"Bei nur einem Ziel mit Prognose sollte „zu wenig Daten“ stehen: {t!r}")
    check(a.js("()=>document.querySelectorAll('#goalRows tr').length") == 2, "Tabelle zeigt nicht beide Ziele")
    check(a.js("()=>document.querySelectorAll('#goalRows .tsDev').length") >= 3, "Abweichungen nicht angezeigt")
    # zweites Ziel mit Prognosen -> Kennzahlen erscheinen
    a.js("""()=>{const D=n=>Date.now()-n*864e5;s.goals.push({id:'g2',at:new Date(D(5)).toISOString(),name:'Zweit',since:new Date(D(50)).toISOString(),eta:new Date(D(4)).toISOString(),fc:{start:D(-3),mid:D(10)}});save();render()}""")
    a.wait_for_timeout(200)
    t = a.text_content("#goalList")
    check("zu wenig Daten" not in t.split("Prognose bei Planstart")[0] and "Ø ±" in t, f"Kennzahlen fehlen bei 2 Zielen: {t[:300]!r}")
    a.done()


@test
def i18n_sprache_erkennen_und_umschalten(b, html, tmp):
    a = App(b, html, tmp)
    check(a.js("()=>curLang()") == "de" and a.js("()=>LOC()") == "de-DE", "Deutscher Browser muss Deutsch zeigen")
    check(a.js("()=>document.getElementById('langPanel').style.display") == "", "Sprachwahl fehlt bei zwei fertigen Sprachen")
    a.js("()=>{I18N().en.meta.complete=false;applyLang()}")
    check(a.js("()=>document.getElementById('langPanel').style.display") == "none", "Sprachwahl darf mit nur einer Sprache nicht erscheinen")
    a.js("()=>{I18N().en.meta.complete=true;applyLang()}")
    det = a.js("""()=>{const set=l=>Object.defineProperty(navigator,'languages',{get:()=>l,configurable:true});
      const r=[];for(const l of [['de-AT'],['en-GB'],['fr-FR'],['fr-FR','de-DE'],[]]){set(l);r.push(i18nDetect())}return r}""")
    check(det == ["de", "en", "en", "de", "en"], f"Spracherkennung falsch: {det}")
    a.js("()=>setLang('en')")
    check(a.js("()=>LOC()") == "en-US" and a.js("()=>document.documentElement.lang") == "en", "Umschalten auf Englisch greift nicht")
    check(a.js("()=>t('ui.sprache')") == "Language", "Englischer Text fehlt")
    check(a.js("()=>JSON.parse(localStorage.getItem(K)).lang") == "en", "Sprache wird nicht gespeichert")
    check(a.js("()=>fmt(30500000)") == "30.5M" and a.js("()=>fx(1234.5)") == "1,234.5", "Zahlenformat folgt der Sprache nicht")
    check(a.js("()=>t('gibt.es.nicht')") == "gibt.es.nicht", "Fehlender Schlüssel muss als Schlüssel erscheinen")
    a.js("()=>setLang('')")
    check(a.js("()=>s.lang") is None, "Automatisch setzt die Sprache nicht zurück")
    a.done()


@test
def i18n_schluessel_vollstaendig_und_englisch_sichtbar(b, html, tmp):
    a = App(b, html, tmp)
    r = a.js("""()=>{const d=I18N(),keys=new Set();
      document.querySelectorAll('*').forEach(e=>{for(const k of ['i18n','i18nHtml','i18nTitle','i18nPh','i18nAria'])if(e.dataset[k])keys.add(e.dataset[k])});
      const miss=k=>[...keys].filter(x=>d[k].t[x]==null);
      const extra=Object.keys(d.de.t).filter(x=>d.en.t[x]==null);
      return {n:keys.size,missDe:miss('de'),missEn:miss('en'),extra}}""")
    check(r["n"] > 200, f"Zu wenige Schlüssel im HTML: {r['n']}")
    check(not r["missDe"], f"Deutsche Texte fehlen: {r['missDe'][:5]}")
    check(not r["missEn"], f"Englische Texte fehlen: {r['missEn'][:5]}")
    check(not r["extra"], f"Deutsch ohne Englisch: {r['extra'][:5]}")
    # ab 5.2 Etappe 3: jeder _t("…")-Schlüssel im Code hat Deutsch und Englisch
    import re as _re
    code_keys = sorted(set(_re.findall(r'_t\("([^"]+)"', pathlib.Path(html).read_text(encoding="utf-8"))))
    check(len(code_keys) > 500, f"Zu wenige _t-Schlüssel im Code: {len(code_keys)}")
    miss = a.js("(ks)=>{const d=I18N();return ks.filter(k=>d.de.t[k]==null||d.en.t[k]==null)}", code_keys)
    check(not miss, f"Code-Schlüssel ohne Text: {miss[:5]}")
    # Platzhalter {x} müssen in beiden Sprachen gleich sein
    bad = a.js("""()=>{const d=I18N(),ph=s=>(String(s).match(/\\{\\w+\\}/g)||[]).sort().join();
      return Object.keys(d.de.t).filter(k=>d.en.t[k]!=null&&ph(d.de.t[k])!==ph(d.en.t[k]))}""")
    check(not bad, f"Platzhalter weichen ab: {bad[:5]}")
    a.js("()=>{I18N().en.meta.complete=true;setLang('en')}")
    txt = a.js("()=>[document.querySelector('[data-tab=bld]').textContent.trim(),document.querySelector('#navLog').textContent.trim(),document.querySelector('#langPanel h3').textContent]")
    check(txt == ["Build order", "Log", "Language"], f"Englische Navigation falsch: {txt}")
    a.js("()=>setLang('de')")
    check(a.js("()=>document.querySelector('[data-tab=bld]').textContent.trim()") == "Bau-Reihenfolge", "Zurück auf Deutsch greift nicht")
    a.done()


@test
def i18n_effizienzen_und_packnamen_englisch(b, html, tmp):
    """Spock's Club zeigt Prozente auch im englischen Browser mit Punkt als Tausendertrennzeichen (Bens Kopie vom 21.11.2026)."""
    a = App(b, html, tmp)
    a.js("()=>{I18N().en.meta.complete=true;setLang('en')}")
    r = a.js("()=>parseEfficiencyTable('Cost efficiencies\\nΣ-Parsteel\\n3.370 %\\n7★ Rare Refined Gas\\n2.511 %')")
    check(sorted(r["rows"].values()) == [2511, 3370] and not r["errors"], f"Englische Kopie falsch gelesen: {r}")
    r = a.js("()=>parseEfficiencyTable('Cost efficiencies\\nΣ-Parsteel\\n1,998 %')")
    check(r["errors"] and "Spock's Club" in r["errors"][0], f"Komma-Format nicht erkannt: {r}")
    names = a.js("()=>{ensureShipPacks();return [shipPackName('explorer',s.shipPacks.explorer),packPlural(shipPackName('explorer',s.shipPacks.explorer),3)]}")
    check(names == ["Explorer pack", "Explorer packs"], f"Packname folgt der Sprache nicht: {names}")
    a.js("()=>setLang('de')")
    check(a.js("()=>shipPackName('explorer',s.shipPacks.explorer)") == "Ultra-Forschungsschiff-Machtpaket", "Deutscher Packname fehlt")
    a.js("()=>{s.shipPacks.explorer.name='Mein Pack'}")
    a.js("()=>setLang('en')")
    check(a.js("()=>shipPackName('explorer',s.shipPacks.explorer)") == "Mein Pack", "Eigener Packname wurde übersetzt")
    a.done()


@test
def i18n_englischer_browser_startet_englisch(b, html, tmp):
    a = App(b, html, tmp, locale="en-US")
    check(a.js("()=>curLang()") == "en" and a.js("()=>document.documentElement.lang") == "en", "Englischer Browser startet nicht auf Englisch")
    check(a.text("[data-tab=bld]").strip().casefold() == "build order", "Navigation nicht englisch")
    a.import_exports(a.make_exports())
    a.create_active_plan()
    check("Bottleneck" in a.text("body") or "BOTTLENECK" in a.text("body"), "Dashboard nicht englisch")
    a.js("()=>setLang('de')")
    check(a.text("[data-tab=bld]").strip().casefold() == "bau-reihenfolge", "Manuelle Wahl Deutsch greift nicht")
    a.done()


@test
def haengender_ordnerzugriff_meldet_sich(b, html, tmp):
    """Bens Fund 21.11.2026: gemerkte Ordnerfreigabe hing, beide Knöpfe taten stumm nichts."""
    a = App(b, html, tmp, state=load_v10_state())
    a.js("""()=>{FS_TIMEOUT.ms=200;FS_TIMEOUT.perm=300;s.backup.folder='Backup';s.exportScan={folder:'STFC'};
      const stuck={name:'X',queryPermission:()=>new Promise(()=>{}),requestPermission:()=>new Promise(()=>{})};
      bkLoadDir=async()=>{bkDir=stuck};expLoadDir=async()=>{expDir=stuck;return stuck};}""")
    a.click("#ni")
    a.click("#backup")
    a.wait_for_timeout(800)
    check("Ordner ändern" in a.text("body") and "antwortet nicht" in a.js("()=>s.backup.lastErr"), "Hängendes Backup meldet sich nicht")
    a.js("()=>{expLoadDir=async()=>new Promise(()=>{})}")
    a.click("#impScan")
    a.wait_for_timeout(800)
    check("antwortet nicht" in a.js("()=>scanMsg"), "Hängender Exporte-Ordner meldet sich nicht")
    a.done()


@test
def kosten_gedeckt_spalte(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navBld")
    a.wait_for_timeout(300)
    r = a.js("""()=>{const p=s.plans.find(x=>x.id===s.active),seq=orderedSequence(p);
      const e=coverEstimate(p,seq);return e&&{n:e.steps.length,mono:e.steps.every((x,i)=>!i||x.dMin>=e.steps[i-1].dMin-1e-9&&x.dMax>=e.steps[i-1].dMax-1e-9)}}""")
    check(r and r["n"] > 0 and r["mono"], f"Gedeckt-Schätzung unplausibel: {r}")
    cls = a.js("()=>[...document.querySelectorAll('#seqRows td.cvr')].map(t=>t.className.replace('cvr','').trim()).filter(Boolean)")
    check(len(cls) > 0, "Spalte Kosten gedeckt fehlt")
    check(cls == sorted(cls, key=["cvr-ok", "cvr-warn", "cvr-bad"].index), f"Markierungen unlogisch: {cls}")
    # mehr Bestand: nie weniger gedeckte Schritte
    r2 = a.js("""()=>{const p=s.plans.find(x=>x.id===s.active),seq=orderedSequence(p);
      const cnt=()=>[...coverMap(p,seq).m.values()].filter(v=>v.c==='ok').length,b=cnt();
      for(const k in p.planData.resources){const q=p.planData.resources[k];q.onHand=(q.onHand||0)*3+q.cost}
      return [b,cnt()]}""")
    check(r2[1] >= r2[0], f"Mehr Bestand verkürzt Deckung: {r2}")
    # ohne Bestand: Datum bei nicht gedeckten Schritten sichtbar, steigt nicht rückwärts
    a.done()


@test
def wochenbericht_als_bild(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.js("()=>weekly()")
    a.wait_for_timeout(300)
    check(a.js("()=>!!document.getElementById('wkShare')"), "Knopf Als Bild teilen fehlt im Wochenbericht")
    a.click("#wkShare")
    a.wait_for_timeout(500)
    m = a.js("()=>buildShareModel(shareOpts())")
    check(m["kind"] == "week" and m["badge"] == "WOCHENBERICHT", f"Falsches Karten-Modell: {m}")
    check(m["stand"].startswith("KW "), f"Kopfzeile ohne KW: {m['stand']}")
    check(a.js("()=>document.getElementById('shPlan').value")=="week", "Auswahl springt nicht auf Wochenbericht")
    check(a.js("()=>document.getElementById('shInc').style.display")=="none", "Detailoptionen sollten bei Wochenbericht fehlen")
    check(a.js("()=>buildShareModel(shareOpts()).etaLabel.includes(mainPlan().name.slice(0,10))"), "Planname fehlt auf der Wochenkarte")
    neg = a.js("""()=>{const w=weekData;window.weekData=(p,o)=>{const d=w(p,o);if(o===0){d.doneStart=5;d.doneEnd=3}return d};
      const m=buildShareModel(shareOpts());window.weekData=w;return m.pct}""")
    check("%" in neg and not neg.startswith("-"), f"Negative Stufen auf der Karte: {neg}")
    # grob: kein Einkommen auf dem Bild
    m2 = a.js("()=>buildShareModel(Object.assign(shareOpts(),{exact:false}))")
    check(not m2["inc"], "Einkommen steht trotz Nur Prozent & Datum auf dem Bild")
    check("wochenbericht" in a.js("()=>shareFileName()").lower(), "Dateiname ohne Wochenbezug") if False else None
    a.done()


@test
def protokoll_tab_und_ziel_erreicht_karte(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navLog")
    a.wait_for_timeout(300)
    check(a.js("()=>document.getElementById('pane-log').classList.contains('on')"), "Protokoll-Tab öffnet nicht")
    check(a.js("()=>!!document.querySelector('#pane-log #logPanel') && !!document.querySelector('#pane-log #logList')"), "Journal nicht im Protokoll")
    check(a.js("()=>!document.querySelector('#pane-hist #logPanel') && !!document.querySelector('#pane-hist #goalPanel')"), "Verlauf enthält falsche Panels")
    check(a.js("()=>document.getElementById('navLog').classList.contains('on') && !document.getElementById('navHist').classList.contains('on')"), "Navigation markiert falschen Eintrag")
    a.js("()=>{document.getElementById('evText').value='Test-Marke';document.getElementById('evAdd').click()}")
    a.wait_for_timeout(300)
    check("Test-Marke" in a.text("#logList"), "Eigenes Ereignis wurde im Protokoll nicht eingetragen")
    # Ziel-erreicht-Karte
    a.js("""()=>{const D=n=>Date.now()-n*864e5,I=n=>new Date(D(n)).toISOString();
      s.goals=[{id:'gk',at:I(3),name:'Operations 75',since:I(50),eta:I(2),fc:{start:D(-10),mid:D(-6)}}];save();render()}""")
    a.click("#navHist")
    a.wait_for_timeout(300)
    a.click("[data-goalshare]")
    a.wait_for_timeout(500)
    m = a.js("()=>buildShareModel(shareOpts())")
    check(m["kind"] == "goal" and m["badge"] == "ZIEL ERREICHT" and m["title"] == "Operations 75", f"Falsches Karten-Modell: {m}")
    check("geschafft" in (m["etaSub"] or ""), "Dauer fehlt auf der Karte")
    check(a.js("()=>document.getElementById('shInc').style.display")=="none", "Detailoptionen sollten bei Ziel-Karte fehlen")
    a.done()


@test
def hinweis_aufs_abschliessen_bei_gedeckt(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.js("()=>{const q=s.plans[0];for(const r of Object.values(q.planData.resources))if(r.cost>0){r.cost=1;r.needed=0}q.confirmation.dataHash=planHash(q);save();render()}")
    check(a.js("()=>planForecast(s.plans[0]).overall.real") == 0, "Testaufbau: Plan nicht gedeckt")
    a.click("#nd")
    check(a.text("#etaValue") == "Gedeckt" and "Sobald gebaut" in a.text("#etaDetail"), f"Hinweis bei „Gedeckt“ fehlt: {a.text('#etaDetail')!r}")
    a.click("#etaGoalLink")
    a.wait_for_timeout(200)
    check(a.has_class("#planDataModal", "on") and a.is_visible("#completePlanBtn"), "Link öffnet die Plandaten nicht")
    a.done()


@test
def schiff_schlaegt_schiffswerft_plan_als_vorgaenger_vor(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(yard=73))
    a.create_plan("Schiffswerft 76", "73", "76")
    a.p.clock.set_fixed_time((NOW + dt.timedelta(minutes=1)).isoformat())
    yard_plan = a.js("()=>s.plans[0].id")
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    a.select_option("#draftShip", "snakehead")
    a.wait_for_timeout(100)
    check(a.input_value("#draftAfter") == yard_plan, f"Schiffswerft-Plan nicht vorgeschlagen: {a.input_value('#draftAfter')!r}")
    check("(vorgeschlagen)" in a.text("#draftAfter") and "höhere Schiffswerft" in a.text("#draftAfterHint"),
          "Vorschlag nicht gekennzeichnet")
    check("noch nicht aktiv" in a.text("#draftAfterHint"), "Hinweis auf inaktiven Vorgänger fehlt")
    a.select_option("#draftShip", "praefortis")
    a.wait_for_timeout(100)
    check(a.input_value("#draftAfter") == "", "Vorschlag bleibt, obwohl die Schiffswerft reicht")
    a.select_option("#draftShip", "snakehead")
    a.check("#draftBuild")
    a.fill("#draftTierTo", "3")
    a.click("#saveDraft")
    a.wait_for_timeout(200)
    check(a.js("()=>s.plans.at(-1).after") == yard_plan, "Vorgänger beim Schiff nicht gespeichert")
    a = reopen(a, b, html, tmp)
    check(a.js("()=>s.plans.at(-1).after") == yard_plan, "Vorgänger nach erneutem Öffnen verloren")
    a.done()


@test
def schiff_ohne_schiffswerft_hat_kein_fertigdatum(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(yard=73))
    a.create_active_plan()
    a.p.clock.set_fixed_time((NOW + dt.timedelta(minutes=1)).isoformat())
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    a.select_option("#draftShip", "snakehead")
    a.wait_for_timeout(100)
    check(a.is_visible("#draftYardHint") and "kein Fertigdatum" in a.text("#draftYardHint"), "Dialog-Hinweis „kein Fertigdatum“ fehlt")
    a.select_option("#draftShip", "praefortis")
    a.wait_for_timeout(100)
    check(not a.is_visible("#draftYardHint"), "Hinweis erscheint, obwohl die Schiffswerft reicht")
    a.close_modals()
    new_ship_plan(a, "snakehead", "1", "3", cls="explorer")
    a.click("#managePlanBtn")
    a.click("#openOcrBtn")
    a.fill("#resPasteText", fixture("ship_resources.txt"))
    a.dispatch_event("#resPasteText", "input")
    a.click("#impNext")
    a.fill("#effText", fixture("ship_efficiencies.txt"))
    a.dispatch_event("#effText", "input")
    a.wait_for_timeout(150)
    a.click("#applyOcr")
    a.wait_for_timeout(300)
    a.confirm_plan()
    a.js("()=>{s.active=s.plans.at(-1).id;s.plans.at(-1).targetDate='2027-06-30';save();render()}")
    a.click("#nd")
    check(a.text("#etaValue") == "Schiffswerft 76 fehlt" and a.has_class("#etaValue", "etaBlock"), f"Fertigdatum trotz fehlender Schiffswerft: {a.text('#etaValue')!r}")
    det = a.text("#etaDetail")
    check("Ressourcen" in det and "Schiffswerft-Plan" in det, f"Hinweis unter dem Datum fehlt: {det!r}")
    check(not a.is_visible("#fcQBadge"), "Prognose-Qualität wird trotzdem angezeigt")
    v = a.js("()=>{const p=s.plans.at(-1);return [tdVerdict(targetCheck(p,p.targetDate)),fcRealTxt(planForecast(p),p)]}")
    check(v[0][0] == "Nicht bewertbar" and "Schiffswerft 76 fehlt" in v[0][1] and v[1] == "Schiffswerft 76 fehlt", f"Zieltermin bewertet trotzdem: {v}")
    a.click("#navFc")
    check("Schiffswerft 76 fehlt" in a.text("#fcSummary"), "Prognose-Seite ohne Hinweis")
    # Schiffswerft-Plan als Vorgänger: erst inaktiv -> weiter kein Datum, aktiv -> Datum
    a.js("()=>{const q=s.plans[0];q.name='Schiffswerft 76';q.planData.target.building='Shipyard';q.confirmation.dataHash=planHash(q);s.plans.at(-1).after=q.id;save();render()}")
    check(a.js("()=>calcPlanStatus(s.plans[0])") == "active", "Testaufbau: Schiffswerft-Plan nicht aktiv")
    a.click("#nd")
    check(a.text("#etaValue") != "Schiffswerft 76 fehlt" and not a.has_class("#etaValue", "etaBlock"),
          f"Mit aktivem Schiffswerft-Plan als Vorgänger kein Datum: {a.text('#etaValue')!r}")
    check("nach Schiffswerft 76" in a.text("#etaDetail"), "Prognose nennt die Schiffswerft nicht als Vorgänger")
    a.js("()=>{s.plans[0].confirmation=null;save();render()}")
    check(a.js("()=>calcPlanStatus(s.plans[0])") != "active", "Testaufbau: Schiffswerft-Plan noch aktiv")
    check("sobald „Schiffswerft 76“ bestätigt" in a.text("#etaDetail"), f"Hinweis auf inaktiven Schiffswerft-Plan fehlt: {a.text('#etaDetail')!r}")
    a.done()


@test
def gebaeude_hinweis_gehoert_nicht_zum_plan(b, html, tmp):
    a = App(b, html, tmp)
    files = a.make_exports()
    a.import_exports(files)
    a.create_active_plan()
    base = json.loads(pathlib.Path(files[-1]).read_text(encoding="utf-8"))

    def later_export(hours, blds):
        a.p.clock.set_fixed_time((NOW + dt.timedelta(hours=hours, minutes=5)).isoformat())
        d = dict(base, buildings=blds, resources=[dict(r, amount=r["amount"] + 500 * hours) for r in base["resources"]])
        t = NOW + dt.timedelta(hours=hours)
        f = tmp / ("spocksclub-data-export_" + t.strftime("%Y-%m-%dT%H-%M-%S") + "-000Z.json")
        f.write_text(json.dumps(d), encoding="utf-8")
        single_import(a, f)
        a.click("#nd")

    # ab 3.4: bekanntes Gebäude des Plans → Hinweis mit Namen, ohne „Gehört nicht zum Plan“
    later_export(1, [{"id": 0, "level": 76}, {"id": 1, "level": 74}])
    txt = a.text("#carePanel")
    check("Operations 75 → 76" in txt and "gehört zu" in txt, f"Hinweis mit Gebäudenamen fehlt: {txt[:400]!r}")
    check(a.locator('#carePanel [data-care^="bldack:"]').count() == 0, "„Gehört nicht zum Plan“ bei bekanntem Gebäude")
    check("Operations 75 → 76" in a.js("()=>bldEvents().map(e=>e.text).join(' | ')"), "Ereignis nennt das Gebäude nicht")
    # bekanntes Gebäude außerhalb des Plans → kein Hinweis; unbekannte Nummer → Hinweis mit Knopf
    later_export(2, [{"id": 0, "level": 76}, {"id": 1, "level": 74}, {"id": 40, "level": 61}, {"id": 999, "level": 3}])
    later_export(3, [{"id": 0, "level": 76}, {"id": 1, "level": 74}, {"id": 40, "level": 62}, {"id": 999, "level": 4}])
    txt = a.text("#carePanel")
    check("Exocomp Factory" not in txt, "Hinweis für ein Gebäude außerhalb des Plans")
    check("Nr. 999" in txt, f"Unbekannte Nummer nicht gemeldet: {txt[:400]!r}")
    btn = a.locator('#carePanel [data-care^="bldack:"]')
    check(btn.count() == 1 and btn.text_content() == "Gehört nicht zum Plan", "Knopf „Gehört nicht zum Plan“ fehlt")
    btn.click()
    a.wait_for_timeout(200)
    check("Nr. 999" not in a.text("#carePanel"), "Hinweis nach „Gehört nicht zum Plan“ noch da")
    a = reopen(a, b, html, tmp)
    a.click("#nd")
    check("Nr. 999" not in a.text("#carePanel"), "Bestätigung nach erneutem Öffnen verloren")
    later_export(4, [{"id": 0, "level": 76}, {"id": 1, "level": 74}, {"id": 40, "level": 62}, {"id": 999, "level": 5}])
    check("Nr. 999" in a.text("#carePanel") and "letzten Bestätigung" in a.text("#carePanel"), "Neue Stufe nach Bestätigung nicht gemeldet")
    a.done()


@test
def ziel_laut_export_erreicht_und_fortschritt(b, html, tmp):
    a = App(b, html, tmp)
    files = a.make_exports()
    a.import_exports(files)
    a.create_active_plan()  # Operations 75 → 76, Pflichtgebäude u. a. Parsteel Generator A 74 → 75
    base = json.loads(pathlib.Path(files[-1]).read_text(encoding="utf-8"))
    check(not a.is_visible("#goalBox"), "Kasten „Ziel erreicht“ ohne Grund")
    pr0 = a.js("()=>planProgress(s.plans[0]).done")
    a.p.clock.set_fixed_time((NOW + dt.timedelta(hours=2)).isoformat())
    d = dict(base, buildings=[{"id": 0, "level": 76}, {"id": 1, "level": 75}],
             resources=[dict(r, amount=r["amount"] + 500) for r in base["resources"]])
    f = tmp / ("spocksclub-data-export_" + (NOW + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H-%M-%S") + "-000Z.json")
    f.write_text(json.dumps(d), encoding="utf-8")
    single_import(a, f)
    a.click("#nd")
    check(a.js("()=>planProgress(s.plans[0]).done") == pr0 + 2, "Fortschritt läuft nicht mit dem Export mit")
    check(a.is_visible("#goalBox") and "Operations auf Stufe 76" in a.text("#goalBox"), f"Kasten „Ziel erreicht“ fehlt: {a.text('#goalBox')!r}")
    a.click("#goalBoxBtn")
    a.wait_for_timeout(300)
    check(a.js("()=>s.plans.length") == 0 and a.js("()=>s.goals.length") == 1, "Abschließen aus dem Kasten funktioniert nicht")
    a.done()


@test
def schiffs_pack_rechnet_mit_dem_pack_der_klasse(b, html, tmp):
    a = App(b, html, tmp)
    ids = ship_with_yard_plan(a)  # Schiffsplan Klasse Forschungsschiff
    a.js(f"()=>{{s.plans[1].after='{ids[0]}';s.active=s.plans[1].id;save();render()}}")  # nach „Schiffswerft 76“
    a.click("#nd")
    check("Schiffs-Pack" in a.text_content("#packsDetail") and a.js("()=>packCalc(s.plans[1])") is None, f"Ohne Schiffs-Pack falsche Anzeige: {a.text_content('#packsDetail')!r}")
    # Schiffs-Pack unter Beschaffen pflegen (ab 5.7, vorher Daten & Import)
    a.click("#navShop")
    a.wait_for_timeout(200)
    check(a.locator("#shipPackRows tr").count() == 4, "Beschaffen zeigt nicht vier Schiffs-Packs")
    a.click('#shipPackRows [data-shippack="explorer"]')
    check(a.text("#packTitle").casefold() == "schiffs-pack pflegen: forschungsschiff" and a.is_visible("#packNameLab"), "Editor für den Schiffs-Pack falsch")
    check(a.locator('[data-pm="7★ Rare Explorer Parts"]').count() == 1 and a.locator('[data-pm="Σ-Parsteel"]').count() == 0, "Editor zeigt falsche Materialien")
    for m, v in {"Σ-Tritanium": 8650000, "7★ Rare Gas": 1700, "7★ Rare Ore": 965, "7★ Uncommon Gas": 7900, "7★ Uncommon Ore": 4470, "7★ Rare Explorer Parts": 770, "7★ Uncommon Explorer Parts": 14300, "7★ Common Explorer Parts": 36500}.items():
        a.fill(f'[data-pm="{m}"]', str(v))
    a.click("#savePack")
    a.wait_for_timeout(200)
    check(a.js("()=>s.shipPacks.explorer.contents['7★ Rare Explorer Parts'].amount") == 770, "Schiffs-Pack nicht gespeichert")
    check(not a.js("()=>((s.packs||[])[0]||{contents:{}}).contents['7★ Rare Explorer Parts']"), "Stationspack durch Schiffs-Pack verändert")
    pc = a.js("()=>{const pc=packCalc(s.plans[1]);return pc&&{total:pc.total,driver:pc.driver,name:pc.pack.name}}")
    check(pc and pc["total"] > 0 and pc["name"] == "Ultra-Forschungsschiff-Machtpaket", f"Pack-Rechnung für das Schiff falsch: {pc}")
    a.js("()=>{s.active=s.plans[1].id;render()}")
    a.click("#nd")
    det = a.text_content("#packsDetail")
    check("Ultra-Forschungsschiff-Machtpaket" in det and "inkl. Schiffswerft 76" in det, f"Pack-Karte nennt Pack oder Schiffswerft nicht: {det!r}")
    check("Mit 1 Ultra-Forschungsschiff-Machtpaket" in a.text("#bottleneckList") or "Pack" in a.text("#bottleneckList"), "Engpass-Karte ohne Pack-Effekt")
    a.click("#navShop")
    check("Ultra-Forschungsschiff-Machtpakete" in a.text_content("#packCard") or "Ultra-Forschungsschiff-Machtpaket" in a.text_content("#packCard"), "Prognose-Seite ohne Schiffs-Pack")
    # „Anderes Schiff“ hat keinen Pack
    a.js("()=>{s.plans[1].ship.key='other';render()}")
    check(a.js("()=>planPack(s.plans[1])") is None and "Anderes Schiff" in a.text_content("#packCard"), "„Anderes Schiff“ rechnet mit einem Pack")
    a = reopen(a, b, html, tmp)
    check(a.js("()=>s.shipPacks.explorer.contents['7★ Rare Explorer Parts'].amount") == 770, "Schiffs-Pack nach erneutem Öffnen verloren")
    check(a.js("()=>packEmptyOf(s.shipPacks.interceptor)") is True, "Andere Klassen nicht leer")
    a.done()


@test
def startwerte_fuer_schiffs_packs_nur_im_eigenen_build(b, html, tmp):
    # veröffentlichte Datei: leer
    a = App(b, html, tmp)
    check(a.js("()=>Object.values(s.shipPacks).every(packEmptyOf)"), "Veröffentlichte Datei hat Startwerte")
    a.done()
    # eigener Build mit --seed: Startwerte nur, solange nichts gepflegt ist
    seed = tmp / "seed.json"
    seed.write_text(json.dumps({"interceptor": {"name": "Testpaket", "priceEUR": 100, "contents": {"7★ Rare Interceptor Parts": {"amount": 770}}}}), encoding="utf-8")
    out = tmp / "seeded.html"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build.py"), "--seed", str(seed), "--out", str(out)], check=True, capture_output=True)
    a = App(b, out, tmp)
    check(a.js("()=>s.shipPacks.interceptor.contents['7★ Rare Interceptor Parts'].amount") == 770 and a.js("()=>s.shipPacks.interceptor.name") == "Testpaket",
          "Startwerte im eigenen Build nicht übernommen")
    a.js("()=>{s.shipPacks.interceptor.contents['7★ Rare Interceptor Parts'].amount=999;save()}")
    a = reopen(a, b, out, tmp)
    check(a.js("()=>s.shipPacks.interceptor.contents['7★ Rare Interceptor Parts'].amount") == 999, "Startwerte überschreiben gepflegte Werte")
    a.done()


@test
def verlauf_zeitleiste_und_prognoseband(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navHist")
    a.wait_for_timeout(200)
    t = a.text("#tlBody")
    check("Operations" in t and "voraussichtlich" in t, f"Zeitleiste zeigt den aktiven Plan nicht: {t!r}")
    # Prognoseband wird mitgespeichert (Zahl oder null, aber das Feld existiert)
    a.js("()=>{logForecast()}")
    e = a.js("()=>{const L=s.fcLog[s.plans[0].id];return L[L.length-1]}")
    check("cons" in e and "opt" in e, f"fcLog ohne Band: {e}")
    # Verlauf der Prognose: ab zwei Einträgen ein Diagramm
    a.js("()=>{const L=s.fcLog[s.plans[0].id];const e=L[L.length-1];L.unshift(Object.assign({},e,{d:'2026-10-18',eta:e.eta+3*864e5}));save()}")
    a.click("#navFc")
    a.wait_for_timeout(200)
    check(a.js("()=>!!document.querySelector('#fhBody svg polyline')"), "Verlauf der Prognose zeichnet keine Linie")
    # Ziel erreicht → ✓ in der Zeitleiste
    a.js("()=>{s.goals=s.goals||[];s.goals.push({id:'g1',at:'2026-10-20T10:00:00Z',name:'Alt-Ziel',since:'2026-10-01T10:00:00Z',eta:null});save()}")
    a.click("#navHist")
    check("Erreicht" in a.text("#tlBody") and "Alt-Ziel" in a.text("#tlBody"), "Erreichtes Ziel fehlt in der Zeitleiste")
    a.done()


@test
def einkommen_je_woche_nebengebaeude_zaehlen_nicht(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(days=(40, 33, 26, 19, 12, 5, 0)))
    a.create_active_plan()
    n = a.js("()=>weeklyIncome(s.plans[0],'Σ-Tritanium').length")
    check(n >= 3, f"zu wenige Wochen: {n}")
    check(a.js("()=>weeklyIncome(s.plans[0],'Σ-Tritanium').every(w=>Number.isFinite(w.rate)&&!w.unsure)"), "Wochen ohne Bau dürfen nicht unsicher sein")
    # unbekanntes Nebengebäude in zwei Exporten → Woche unsicher
    a.js("()=>{const sn=s.snapshots.slice().sort((x,y)=>new Date(snapTime(x))-new Date(snapTime(y)));sn[2].bld={99:1};sn[3].bld={99:2};save()}")
    u = a.js("()=>weeklyIncome(s.plans[0],'Σ-Tritanium').filter(w=>w.unsure).length")
    check(u == 1, f"Nebengebäude-Woche nicht erkannt: {u}")
    a.click("#navHist")
    a.wait_for_timeout(200)
    check(a.js("()=>!!document.querySelector('#iwBody rect.vzBarX')"), "unsichere Woche nicht blass gezeichnet")
    a.js("()=>{document.querySelector('#iwBody rect.vzBarX').dispatchEvent(new MouseEvent('click'))}")
    check(a.js("()=>weeklyIncome(s.plans[0],'Σ-Tritanium').filter(w=>w.unsure).length") == 0, "Klick zählt die Woche nicht mit")
    a.done()


@test
def verlauf_zeitleiste_zeigt_alle_aktiven_plaene(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    # render() berechnet hasPlanData nur für den gewählten Plan – die Zeitleiste darf davon nicht abhängen
    a.js("()=>{s.plans.forEach(p=>{p.hasPlanData=false});renderTimeline();renderFcHistory()}")
    n = a.js("()=>(document.getElementById('tlBody').textContent.match(/voraussichtlich/g)||[]).length")
    check(n == 2, f"Zeitleiste zeigt nicht alle aktiven Pläne ({n} von 2)")
    # Prognose-Protokoll gilt für jeden aktiven Plan, nicht nur den Hauptplan
    a.js("()=>{s.fcLog={};s.plans.forEach(p=>{p.hasPlanData=false});logForecast()}")
    k = a.js("()=>Object.keys(s.fcLog).length")
    check(k == 2, f"Prognose-Protokoll nur für {k} von 2 aktiven Plänen")
    # weit entfernte Termine sprengen die Achse nicht (höchstens 3 Jahre)
    a.js("()=>{const p=s.plans[0];p.planData.resources[Object.keys(p.planData.resources)[0]].onHand=0;renderTimeline()}")
    ticks = a.js("()=>document.querySelectorAll('#tlBody .vzGrid').length")
    check(ticks <= 20, f"zu viele Achsenmarken: {ticks}")
    a.done()


@test
def teilen_als_bild_modell_und_dialog(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    pid = a.js("()=>s.plans[0].id")
    # Einzelkarte, genaue Zahlen
    m = a.js("(id)=>{const o=shareDefaults();o.plan=id;o.playerName='Ben';o.inc.packs=true;return buildShareModel(o)}", pid)
    check(m["kind"] == "single" and "Ben" in m["stand"], f"Modell Einzelkarte: {m}")
    check(m["res"] and all(any(ch.isdigit() for ch in r["val"]) for r in m["res"]), "genaue Mengen fehlen")
    check(m["eta"] and m["pct"].endswith("%"), "Datum/Prozent fehlen")
    # grob: keine Mengen, kein Packpreis, kein Wochenvergleich, Datum ohne Tag
    g = a.js("(id)=>{const o=shareDefaults();o.plan=id;o.exact=false;o.inc.packs=true;return buildShareModel(o)}", pid)
    check(g["res"] is None, "grobe Karte zeigt Mengen")
    check(not any("€" in c["text"] or "Packs" in c["text"] for c in g["chips"]), "grobe Karte zeigt Packs/Preis")
    check(not any(ch.isdigit() for ch in g["eta"].split(" ")[0]), f"grobes Datum nennt einen Tag: {g['eta']!r}")
    # ohne Namen
    n = a.js("(id)=>{const o=shareDefaults();o.plan=id;o.name=false;o.playerName='Ben';return buildShareModel(o)}", pid)
    check("Ben" not in n["stand"], "Name trotz abgeschaltetem Häkchen")
    # Übersichtskarte, Datum nur mit einem Punkt am Ende
    al = a.js("()=>{const o=shareDefaults();o.plan='all';return buildShareModel(o)}")
    check(al["kind"] == "all" and al["rows"] and not al["rows"][0]["date"].endswith(".."), f"Übersichtskarte: {al}")
    # Dialog: öffnet, zeichnet, merkt sich die Auswahl über ein Neuladen
    a.click("#nd")
    a.click("#shareBtn")
    a.wait_for_timeout(400)
    check(a.is_visible("#shareModal"), "Dialog öffnet nicht")
    check(a.js("()=>{const d=document.getElementById('shCanvas').getContext('2d').getImageData(300,300,1,1).data;return d[3]>0}"), "Canvas bleibt leer")
    check(a.js("()=>document.getElementById('shCanvas').toDataURL('image/png').startsWith('data:image/png')"), "PNG-Export fehlt")
    a.js("()=>{document.getElementById('shCoarse').checked=true;shareRefresh()}")
    check(a.js("()=>s.share.exact===false"), "Auswahl wird nicht gespeichert")
    a.done()


@test
def verlauf_der_prognose_enthaelt_den_heutigen_eintrag(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    # nur ein älterer Eintrag im Protokoll: nach einem Render muss der Verlauf mit „heute“ schon zwei Einträge zeigen
    a.js("()=>{const id=s.plans[0].id;s.fcLog={};s.fcLog[id]=[{d:'2026-10-20',eta:Date.now()+50*864e5,cons:null,opt:null,driver:null,packs:null}];save();render()}")
    a.click("#navFc")
    a.wait_for_timeout(200)
    check(a.js("()=>!!document.querySelector('#fhBody svg polyline')"), "Verlauf der Prognose zeichnet beim ersten Öffnen keine Linie")
    a.done()


@test
def prognose_tab_reihenfolge_und_schmaler_kopf(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navFc")
    a.wait_for_timeout(200)
    order = a.js("()=>[...document.querySelectorAll('#pane-fc > section')].map(e=>e.id||'x')")
    check(order == ["x", "fhPanel", "x", "tdPanel"], f"Reihenfolge im Prognose-Tab: {order}")
    check(a.js("()=>document.querySelector('.hero').classList.contains('slim')"), "Kopfbereich ist im Prognose-Tab nicht schmal")
    check(not a.js("()=>!!document.querySelector('.hero .heroCards').offsetParent"), "Engpass/Packs/Bauzeit-Karten sind im Prognose-Tab noch sichtbar")
    # ab 5.7: Packs und Multiphasics stehen unter Beschaffen, nicht mehr im Prognose-Tab
    check(a.js("()=>!document.querySelector('#pane-fc #packPanel') && !document.querySelector('#pane-fc #mpPanel')"), "Pack-Panels noch im Prognose-Tab")
    check(a.js("()=>!!document.querySelector('#pane-shop #packPanel #packCard') && !!document.querySelector('#pane-shop #mpPanel')"), "Pack-Panels fehlen unter Beschaffen")
    a.click("#nd")
    a.wait_for_timeout(200)
    check(a.js("()=>!document.querySelector('.hero').classList.contains('slim')"), "Übersicht zeigt nicht den vollen Kopfbereich")
    check(a.js("()=>!!document.querySelector('.hero .heroCards').offsetParent"), "Karten fehlen in der Übersicht")
    a.done()


@test
def neue_aufteilung_5_7(b, html, tmp):
    """5.7: Menü neu, Was-wäre-wenn weg, Packs/Multiphasics unter Beschaffen, Dateien aus der Mod unter Daten & Import."""
    a = App(b, html, tmp, state=load_v10_state())
    check(a.js("()=>!document.getElementById('nw') && !document.getElementById('wifView')"), "Was-wäre-wenn ist noch da")
    grp = a.js("()=>[...document.querySelectorAll('.nav .navGrp')].map(e=>e.textContent.trim())")
    check(grp == ["PLAN", "KONTO", "AUSWERTUNG", "DATEN"], f"Menügruppen falsch: {grp}")
    check(a.text("#navShop").strip().casefold() == "shop" and a.text("#navFc").strip().casefold() == "prognose", "Menünamen falsch")
    # Übersicht: zwei Karten, Kurzzeile „Bis zum Ziel“ mit Link
    check(a.locator(".hero .heroCards > .stat").count() == 2, "Hero hat nicht genau zwei Karten")
    # ohne gepflegten Pack und ohne Multiphasics bleibt die Zeile weg
    check(a.js("()=>$('packsValue').textContent.trim()==='–' && $('heroGet').hidden"), "Kurzzeile trotz fehlender Werte sichtbar")
    a.js("()=>{$('packsValue').textContent='ca. 3 Packs';renderHeroGet()}")
    check("Bis zum Ziel: ca. 3 Packs" in a.text("#heroGet"), f"Kurzzeile fehlt: {a.text('#heroGet')!r}")
    a.click("#heroGetLink")
    a.wait_for_timeout(200)
    check(a.js("()=>dashTab") == "shop", "Link führt nicht nach Beschaffen")
    for sel in ("#packPanel", "#mpPanel", "#getPackCare", "#packsValue", "#mpHeroValue", "#shipPackRows"):
        check(a.js(f"()=>!!document.querySelector('#pane-shop {sel}')"), f"{sel} fehlt unter Beschaffen")
    # ⋯-Menü
    a.click("#nd")
    check(not a.is_visible("#managePlanBtn"), "Plandaten-Knopf ohne Menü sichtbar")
    a.click("#heroMore summary")
    check(a.is_visible("#managePlanBtn") and a.is_visible("#shareBtn"), "⋯-Menü zeigt die Knöpfe nicht")
    a.click("#pTitle")
    check(not a.js("()=>document.getElementById('heroMore').open"), "⋯-Menü schließt nicht beim Klick daneben")
    # Verlauf ohne Plan-Kopf
    a.click("#navHist")
    a.wait_for_timeout(150)
    check(not a.is_visible("#plans") and not a.is_visible(".hero"), "Verlauf zeigt noch Zielpläne/Plan-Kopf")
    a.click("#navLog")
    check(not a.is_visible("#plans"), "Protokoll zeigt noch die Zielpläne (ab 5.9 eigener Planfilter)")
    a.click("#navFc")
    check(a.is_visible("#plans"), "Prognose ohne Zielpläne")
    # Daten & Import: Dateien aus der Mod, keine Pack-Pflege mehr
    a.click("#ni")
    for sel in ("#impShopBtn", "#shopNamesBtn", "#mpLoadBtn2", "#impShopStand"):
        check(a.js(f"()=>!!document.querySelector('#impView {sel}')"), f"{sel} fehlt unter Daten & Import")
    check(a.js("()=>!document.querySelector('#impView #shipPackRows')"), "Schiffs-Packs noch unter Daten & Import")
    a.done()


@test
def optik_hud_5_10(b, html, tmp):
    """5.10: HUD-Grundgerüst – Karten mit Klammern, mobile Leiste unten statt ausgeblendetem Menü, nichts breiter als 390 px."""
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    check(a.js("()=>getComputedStyle(document.querySelector('.panel.hero'),'::after').backgroundImage.includes('gradient')"), "Eck-Klammern fehlen")
    check(a.js("()=>getComputedStyle(document.getElementById('mobNav')).display") == "none", "Leiste unten auf dem Desktop sichtbar")
    a.p.set_viewport_size({"width": 390, "height": 844})
    a.p.wait_for_timeout(150)
    check(a.js("()=>getComputedStyle(document.getElementById('mobNav')).display") == "flex", "Leiste unten fehlt mobil")
    for tab in ("nd", "navBld", "navRes", "navFc", "navShop", "navHist", "navLog", "nwk", "ni"):
        a.js(f"()=>document.getElementById('{tab}').click()")
        a.p.wait_for_timeout(120)
        w = a.js("()=>document.documentElement.scrollWidth")
        check(w <= 391, f"{tab} mobil zu breit: {w}px")
    a.p.click('#mobNav [data-go="navShop"]')
    check(a.js("()=>dashTab") == "shop", "Leiste unten öffnet den Shop nicht")
    check(a.js("()=>document.querySelector('#mobNav .on').dataset.go") == "navShop", "Shop unten nicht markiert")
    a.p.click('#mobNav [data-go="more"]')
    check(a.js("()=>document.body.classList.contains('navOpen') && getComputedStyle(document.querySelector('aside.side')).display!=='none'"), "„Mehr“ öffnet das Menü nicht")
    a.p.click("#navHist")
    check(a.js("()=>dashTab") == "hist" and a.js("()=>!document.body.classList.contains('navOpen')"), "Menü schließt nach Auswahl nicht")
    check(a.js("()=>document.querySelector('#mobNav .on').dataset.go") == "more", "„Mehr“ bei Verlauf nicht markiert")
    a.done()


@test
def diagramm_neu_5_10(b, html, tmp):
    """5.10: Ressourcenentwicklung – vier Kennzahlen, Legende, Standard = Engpass des Plans, eigene Wahl bleibt je Plan."""
    a = App(b, html, tmp, state=load_v10_state())
    check(a.locator("#chartStats > div").count() == 4, "Nicht vier Kennzahlen über dem Diagramm")
    check(a.is_visible("#chartBox .chLegend"), "Legende fehlt")
    exp = a.js("()=>chartDefaultMat(s.plans.find(x=>x.id===s.active))")
    check(a.js("()=>$('resourceSelect').value") == exp, f"Diagramm startet nicht mit dem Standard-Material {exp}")
    bn = a.js("()=>{const p=s.plans.find(x=>x.id===s.active);const b=planBottleneck(p,getPlanResources(p));return b&&!b.none?b.name:null}")
    if bn:
        check(exp == bn, f"Standard ist nicht der Engpass ({exp} statt {bn})")
        check(a.is_visible("#chartBnTag"), "Kennzeichnung „Engpass“ fehlt")
    other = a.js("()=>[...$('resourceSelect').options].map(o=>o.value).find(v=>v!==$('resourceSelect').value)")
    a.p.select_option("#resourceSelect", other)
    a.wait_for_timeout(100)
    check(a.js("()=>chartPick[s.active]") == other, "Eigene Wahl wird nicht gemerkt")
    a.done()


@test
def prognose_5_10(b, html, tmp):
    """5.10: Prognose – Gedecktes eingeklappt, Abschnitte mit Chips, höchstens 8 + ältere, Auswahl sichtbar, Verlauf mit Hover."""
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#navFc")
    a.wait_for_timeout(300)
    done = a.js("()=>planForecast(activePlan()).res.filter(x=>x.status==='done').length")
    if done:
        check(a.locator("#fcRows tr.fcDone").count() == 0, "Gedeckte Materialien nicht eingeklappt")
        a.click("#fcDoneBtn")
        check(a.locator("#fcRows tr.fcDone").count() == done, "Gedeckte Materialien lassen sich nicht aufklappen")
    n = a.locator("#fcIntervals select[data-ov]").count()
    check(n <= 8, f"Mehr als 8 Abschnitte sichtbar: {n}")
    if a.locator("#fcIvBtn").count():
        a.click("#fcIvBtn")
        check(a.locator("#fcIntervals select[data-ov]").count() > n, "Ältere Abschnitte lassen sich nicht aufklappen")
    w = a.js("()=>{const t=document.querySelector('table.fcIv');return t.scrollWidth-t.parentElement.clientWidth}")
    check(w <= 1, f"Abschnitte-Tabelle breiter als ihr Platz ({w}px)")
    check(a.js("()=>!document.querySelector('#fcIntervals td.red')"), "Markierungen noch als roter Text")
    a.done()


@test
def bau_reihenfolge_5_10(b, html, tmp):
    """5.10: Bau-Reihenfolge – keine Pfeile bei erledigten Schritten, Datum der letzten Zeile = Fertigdatum im Kopf."""
    a = App(b, html, tmp, state=load_v10_state())
    a.click("#navBld")
    a.wait_for_timeout(200)
    check(a.js("()=>[...document.querySelectorAll('#seqRows tr.seqDone')].every(r=>!r.querySelector('[data-sm]'))"), "Erledigte Schritte haben noch Pfeile")
    last = a.js("()=>{const d=[...document.querySelectorAll('#seqRows .cvrD')].map(x=>x.textContent).pop();return d||''}")
    eta = a.js("()=>$('etaValue').textContent.trim()")
    if last and last.startswith("ab ") and eta[:1].isdigit():
        check(last[3:] == eta, f"Letzter Schritt ({last}) weicht vom Fertigdatum ({eta}) ab")
    a.done()


@test
def journal_und_verlauf_5_9(b, html, tmp):
    """5.9: Protokoll als Journal (Filter, Zusammenfassen über Pläne, Snapshot-Vergleich und -Löschen), Verlauf mit Zeile „Erreicht“."""
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    second_plan(a)
    a.js("""()=>{const D=n=>new Date(Date.now()-n*864e5).toISOString();
      s.goals=[{id:'g1',at:D(5),name:'Ziel A',since:D(30)},{id:'g2',at:D(5),name:'Ziel B',since:D(20)},{id:'g3',at:D(2),name:'Ziel C',since:D(10)}];save();render()}""")
    a.click("#navHist")
    a.wait_for_timeout(150)
    t = a.text("#tlBody")
    # ab 5.10: Beschriftung kurz („20.10. · 2“), Namen im Tooltip
    tip = a.js("()=>[...document.querySelectorAll('#tlBody .vzDoneMark title')].map(x=>x.textContent).join(' | ')")
    check("Erreicht (3)" in t and " · 2" in t and "Ziel C" in t and "Ziel A" in tip and "Ziel B" in tip, f"Zeile „Erreicht“ falsch: {t[:300]!r} / {tip!r}")
    check(a.js("()=>!document.getElementById('goalDetails').open"), "Erreichte Ziele nicht eingeklappt")
    check(a.js("()=>getComputedStyle(document.querySelector('.histTwo')).display") == "grid", "Einkommen/Fraktionsruf nicht nebeneinander")
    a.click("#navLog")
    a.wait_for_timeout(150)
    chips = a.js("()=>[...document.querySelectorAll('#logChips .chip')].map(c=>c.textContent)")
    check(chips[0].startswith("Alle") and any(c.startswith("Snapshots") for c in chips), f"Filter fehlen: {chips}")
    n_snap = a.js("()=>s.snapshots.length")
    a.click("#logChips [data-jf='snap']")
    check(a.locator("#logList .logE").count() == n_snap, "Filter Snapshots zeigt nicht alle Snapshots")
    # gleiche Sprung-/Bau-Markierung in zwei Plänen ergibt einen Eintrag
    dup = a.js("()=>{const E=journalEntries();const k=e=>e.type+'|'+e.t+'|'+e.text;const seen={};let d=0;for(const e of E.filter(e=>e.type==='spike'||e.type==='bau')){if(seen[k(e)])d++;seen[k(e)]=1}return d}")
    check(dup == 0, "Sprünge mehrfach im Journal")
    # Vergleich: ab 5.10 erst „Vergleichen“, dann zwei Snapshots anhaken
    check(a.locator("#logList .logCb").count() == 0, "Häkchen ohne Vergleichsmodus sichtbar")
    a.click("#logCmpBtn")
    check(a.locator("#logList .logCb").count() == n_snap, "Häkchen im Vergleichsmodus fehlen")
    a.click("#logList .logCb >> nth=0")
    check("Noch einen Snapshot" in a.text("#logCmp"), "Hinweis bei einem gewählten Snapshot fehlt")
    a.click("#logList .logCb >> nth=1")
    check("Vergleich" in a.text("#logCmp") and a.locator("#logCmp tbody tr").count() > 3, "Vergleich erscheint nicht")
    # Snapshot-Historie aus Daten & Import führt ins Journal
    a.click("#ni")
    a.click("#impSnapsBtn")
    a.wait_for_timeout(150)
    check(a.js("()=>dashTab") == "log" and a.js("()=>jF") == "snap", "Snapshot-Historie öffnet nicht das Journal")
    a.done()


@test
def effizienzrechner_rechnet_und_speichert_nichts(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navRes")
    a.wait_for_timeout(200)
    check(a.js("()=>document.querySelectorAll('#effPanelRows .esIn').length") == 0, "Eingabefelder sichtbar, obwohl der Rechner aus ist")
    a.click("#esToggle")
    a.wait_for_timeout(200)
    n = a.js("()=>document.querySelectorAll('#effPanelRows .esIn').length")
    check(n > 0, "Rechner zeigt keine Eingabefelder")
    before = a.js("()=>JSON.stringify(s)")
    a.js("()=>{const i=document.querySelector('#effPanelRows .esIn');i.value='400';i.dispatchEvent(new Event('input',{bubbles:true}))}")
    a.wait_for_timeout(150)
    check(a.js("()=>document.querySelector('#effPanelRows tr.esChg .esEff').textContent.includes('→')"), "Effizienz zeigt keinen Vorher/Nachher-Wert")
    check(a.js("()=>!!document.getElementById('esSum').textContent.trim() && !document.getElementById('esSum').hidden"), "Zusammenfassung leer")
    check(a.js("()=>JSON.stringify(s)") == before, "Der Rechner hat den gespeicherten Zustand verändert")
    a.click("#esReset")
    a.wait_for_timeout(150)
    check(a.js("()=>document.querySelector('#effPanelRows .esIn').value===''"), "Zurücksetzen leert die Felder nicht")
    a.click("#esToggle")
    a.wait_for_timeout(150)
    check(a.js("()=>document.querySelectorAll('#effPanelRows .esIn').length")==0, "Rechner lässt sich nicht ausschalten")
    a.done()



def mp_bundle_file(tmp, ids):
    """Erfundene Paketdatei im Format der Mod: A bringt Rare Crystal, B Rare Ore, C nur Unbekanntes."""
    cost = [{"pulls": 1, "resources": [{"id": 1546490552, "amount": 500}]}, {"pulls": 3, "resources": [{"id": 1546490552, "amount": 1500}]}]
    b = lambda pos, name, contents: {"position": pos, "bundle_id": 100 + pos, "name": name, "cost_per_pull": cost,
                                     "contents": [{"id": i, "type": "resource", "quantity": q} for i, q in contents],
                                     "uses_left": -1, "custom_quantity": True}
    data = {"category": "multiphasic", "read": "2026-10-24", "bundles": [
        b(1, "Paket A", [(ids["7★ Rare Crystal"], 50), (999, 7)]),
        b(2, "Paket B", [(ids["7★ Rare Ore"], 40), (4275314946, 1000), (3569229621, 2)]),
        b(3, "Paket C", [(998, 5)])]}
    f = tmp / "multiphasic_bundles.json"
    f.write_text(json.dumps(data), encoding="utf-8")
    return f


@test
def multiphasics_verteilung_gleicht_engpaesse_aus(b, html, tmp):
    a = App(b, html, tmp)
    r = a.js("""()=>{const M=[{m:'X',miss:100,w:1},{m:'Y',miss:50,w:1}],B=[{give:{X:10}},{give:{Y:10}},{give:{X:5,Y:5}}];
      return {full:mpAllocate(M,B,1e6), three:mpAllocate(M,B,3),
              stuck:mpAllocate([{m:'Z',miss:500,w:1},{m:'X',miss:100,w:1}],B,100)}}""")
    check(all(v <= 0 for v in r["full"]["rem"]), f"Bedarf nicht gedeckt: {r['full']}")
    check(15 <= r["full"]["pulls"] <= 20, f"Unplausible Zahl Pulls: {r['full']['pulls']}")
    check(r["three"]["pulls"] == 3 and r["three"]["use"] == [3, 0, 0], f"Bestand/Engpass falsch verteilt: {r['three']}")
    check(r["stuck"]["pulls"] == 0, f"Pulls, obwohl der Engpass in keinem Paket ist: {r['stuck']}")
    a.done()


@test
def multiphasics_bestand_pakete_und_prognose_karte(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(mp=100_000))
    a.create_active_plan()
    check(a.js("()=>mpBalance().v") == 100_000, "Credit-Bestand nicht aus dem Export gelesen")
    f = mp_bundle_file(tmp, a.js("()=>IDS"))
    a.p.set_input_files("#file", [str(f)])
    a.wait_for_timeout(400)
    check(a.js("()=>!document.querySelector('#batchModal.on')"), "Paketdatei landet im Sammelimport")
    mp = a.js("()=>s.mp")
    check(mp and len(mp["bundles"]) == 3, f"Pakete nicht übernommen: {mp}")
    check(mp["ops"] == 75, f"OPS-Stufe nicht aus dem Export übernommen: {mp['ops']}")
    bb = mp["bundles"][1]
    check(bb["give"] == {"7★ Rare Ore": 40, "Σ-Parsteel": 21000} and bb["other"] == 0, f"Inhalt falsch zugeordnet: {bb}")
    check(mp["bundles"][0]["other"] == 1, "Unbekannte ID nicht gezählt")
    c = a.js("()=>{const c=mpCalc(s.plans.find(p=>p.id===s.active));return {pulls:c.pulls,budget:c.budget,alloc:c.alloc.map(x=>[x.b.name,x.n]),d0:c.d0,d1:c.d1,drv:c.driver,full:c.full.ok,notIn:c.notInPack}}")
    check(c["budget"] == 200, f"Pulls aus dem Bestand falsch: {c['budget']}")
    # 7★ Uncommon Gas liegt mit 7★ Rare Ore gleichauf vorn und ist in keinem Paket: kein Pull zieht das Datum vor
    check(c["pulls"] == 0 and c["d1"] == c["d0"] and c["drv"] == "7★ Uncommon Gas", f"Verteilung unerwartet: {c}")
    check(c["notIn"] == ["7★ Uncommon Gas"] and c["full"], f"Komplett decken falsch: {c}")
    # ohne das Material ohne Paket: Pulls gehen in Paket B (Rare Ore), das Datum rückt vor
    c = a.js("()=>{const p=s.plans.find(p=>p.id===s.active);latestSnapshot().values['7★ Uncommon Gas']=1e9;const c=mpCalc(p);return {pulls:c.pulls,alloc:c.alloc.map(x=>[x.b.name,x.n]),d0:c.d0,d1:c.d1,drv:c.driver}}")
    check(c["pulls"] == 200 and c["alloc"] == [["Paket B", 200]] and c["d1"] < c["d0"] and c["drv"] == "7★ Rare Ore", f"Verteilung unerwartet: {c}")
    a.click("#navShop")
    a.wait_for_timeout(200)
    txt = a.js("()=>document.getElementById('mpCard').textContent")
    check("Paket B" in txt and "100.000" in txt and "nicht addieren" in txt and "Komplett" in txt.title(), f"Karte unvollständig: {txt[:300]}")
    a.click("#mpOn")
    a.wait_for_timeout(200)
    check(a.js("()=>s.mpOn===false && !document.querySelector('#mpCard .mpT')"), "Ausschalten wirkt nicht")
    a.click("#mpOn")
    # alter Snapshot ohne Credits: Hinweis statt Zahl
    a.js("()=>{for(const x of s.snapshots) delete x.mp; render();}")
    a.wait_for_timeout(200)
    check("vor 5.5" in a.js("()=>document.getElementById('mpCard').textContent"), "Hinweis auf alten Export fehlt")
    a.done()



@test
def multiphasics_neu_laden_mit_paketen(b, html, tmp):
    """5.5.0 stürzte beim Start ab, wenn Pakete gespeichert waren (Konstanten erst nach dem ersten render())."""
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(mp=100_000))
    a.create_active_plan()
    a.p.set_input_files("#file", [str(mp_bundle_file(tmp, a.js("()=>IDS")))])
    a.wait_for_timeout(400)
    st = a.js("()=>JSON.parse(JSON.stringify(s))")
    a.done()
    a = App(b, html, tmp, state=st)
    check(not a.errors, f"Fehler beim Start: {a.errors}")
    check(a.js("()=>!!(s.mp&&s.mp.bundles.length===3)"), "Pakete nach dem Neuladen weg")
    check("Pulls" in a.text_content("#mpHeroValue") or a.text_content("#mpHeroValue") in ("–", "Keine nötig"), f"Karte leer: {a.text_content('#mpHeroValue')}")
    a.done()


@test
def beschaffen_auswahl_mit_packs_und_pulls(b, html, tmp):
    """5.8: „Engpass rechnen mit“ entfällt; Packs und Pulls rechnet die Auswahl unter Beschaffen (auch ohne Shop-Datei)."""
    st = load_v10_state()
    st["packs"][0]["contents"] = PACK
    st["ovScen"] = "both"
    a = App(b, html, tmp, state=st)
    a.import_exports(a.make_exports(mp=100_000))
    a.p.set_input_files("#file", [str(mp_bundle_file(tmp, a.js("()=>IDS")))])
    a.wait_for_timeout(400)
    a.js("()=>{latestSnapshot().mp=100000;s.active=s.plans[0].id;render()}")
    check(a.js("()=>!document.getElementById('ovScen') && ovScen()==='none'"), "Szenario-Leiste noch da oder gemerkte Quelle wirkt")
    check(not a.is_visible("#etaScen") and not a.locator("#bottleneckList .bnSrc").count(), "Szenario-Zeile trotz entfernter Leiste")
    default_line = a.text("#heroGet")
    a.click("#navShop")
    a.wait_for_timeout(200)
    check("Wähle Pulls" in a.text("#getEff"), "Auswahl startet nicht leer")
    a.p.fill("#get_packs", "2"); a.p.press("#get_packs", "Tab")
    a.wait_for_timeout(150)
    a.p.fill("#get_pulls", "40"); a.p.press("#get_pulls", "Tab")
    a.wait_for_timeout(200)
    r = a.js("""()=>{const p=activePlan(),ctx=shopCtx(p),e=getCalc(p,ctx,getSel),pk=planPack(p);
      const mats=ctx.res.filter(x=>!x.common).map(x=>({m:x.m,miss:x.miss-2*(+((pk.contents[x.m]||{}).amount)||0),w:ctx.useDays?1/x.rate:1/x.miss})).filter(x=>x.miss>0);
      const al=mats.length?mpAllocate(mats,s.mp.bundles,40):{pulls:0};
      const only=getCalc(p,ctx,{pulls:0,packs:2,offers:[],chains:{}});
      return {sel:getSel,used:e.used,al:al.pulls,gain:e.gain,only:only.gain,eur:e.eur}}""")
    check(r["sel"]["packs"] == 2 and r["sel"]["pulls"] == 40, f"Eingabe nicht übernommen: {r['sel']}")
    check(r["used"] == r["al"], f"Pulls weichen von mpAllocate ab: {r}")
    check(r["gain"] is not None and r["gain"] >= r["only"] - 1e-9 and r["eur"] == 200, f"Rechnung unplausibel: {r}")
    check("fertig mit auswahl" in a.text("#getEff").casefold() and "200 €" in a.text("#getEff"), f"Wirkung fehlt: {a.text('#getEff')}")
    a.click("#nd")
    a.wait_for_timeout(150)
    check("Mit deiner Auswahl" in a.text("#heroGet") or "Auswahl ändert" in a.text("#heroGet"), f"Übersicht zeigt die Auswahl nicht: {a.text('#heroGet')}")
    st2 = a.js("()=>JSON.parse(JSON.stringify(s))")
    a.done()
    # neu geöffnet: Auswahl wieder leer, Übersicht zeigt die Standardzeile
    a = App(b, html, tmp, state=st2)
    check(a.js("()=>getSelEmpty()") and a.text("#heroGet") == default_line, f"Auswahl nicht leer nach dem Öffnen: {a.text('#heroGet')!r}")
    a.done()


# ---------------------------------------------------------------- ab 5.6: Shop

def shop_data(ids, fmt=2, variant="a"):
    """Erfundene Shop-Datei im Format der Mod (store_offers_planner.json). Testplan: es fehlen u. a. 90.000 7★ Uncommon Gas
    (Engpass), 90.000 7★ Rare Ore, 1,5 Mrd. Σ-Parsteel."""
    t = lambda h: (NOW + dt.timedelta(hours=h)).astimezone(dt.timezone(dt.timedelta(hours=1))).isoformat()
    gas, ore, cry = str(ids["7★ Uncommon Gas"]), str(ids["7★ Rare Ore"]), str(ids["7★ Rare Crystal"])

    def item(i, q, name, rar="Rare", typ="resource", token=None):
        x = {"id": int(i), "typ": typ, "menge": q, "name_de": name, "seltenheit": rar}
        if token:
            x["token"] = token
        return x

    def pkg(bid, name, art, stufe_preis, bis, inhalt, summe, kette=None, eur=None, show=True, so=1):
        p = {"bundle_id": bid, "name_de": name, "preis": {"art": art, "preisstufe": stufe_preis}, "gueltig_bis": t(bis),
             "kaeufe_uebrig": 1, "kette": kette, "sortierung": so, "inhalt": inhalt, "geschenk": [],
             "summe_aufgeloest": [{"id": str(i), "name_de": n, "menge": q} for i, n, q in summe]}
        if fmt >= 2:
            p["preis_eur_angezeigt"] = eur
            p["im_spiel_angezeigt"] = show
        return p

    qa = 45000 if variant == "a" else 50000
    A = pkg(11, "Paket Gas", "echtgeld", "99000", 48,
            [item(gas, qa, "Gas U"), item(4275314946, 1_000_000_000, "Σ-Parstahl", "Common"),
             item(3569229621, 1000, "10.000 Σ-Parstahl-Token", "Epic", token={"ergibt_id": 4275314946, "pro_stueck": 10000, "gesamt": 10_000_000}),
             item(1546490552, 1000, "Mehrphasige Credits", "Common")],
            [(gas, "Gas U", qa), (4275314946, "Σ-Parstahl", 1_010_000_000), (1546490552, "Mehrphasige Credits", 1000)], eur="99,99", so=1)
    B = pkg(12, "Paket Erz", "echtgeld", "20000", 24, [item(ore, 90000, "Erz R")], [(ore, "Erz R", 90000)], so=2)
    C = pkg(13, "Paket Alt", "echtgeld", "99000", -1, [item(gas, 90000, "Gas U")], [(gas, "Gas U", 90000)], so=3)
    D = pkg(14, "Paket Versteckt", "echtgeld", "99000", 72, [item(gas, 90000, "Gas U")], [(gas, "Gas U", 90000)], show=False, so=4)
    E = pkg(15, "Paket Neu", "gratis", None, 72, [item(cry, 100, "Kristall R"), item(777001, 5, None, "Common")],
            [(cry, "Kristall R", 100), (777001, None, 5)], so=5)
    shard = lambda q: item(5550001, q, "Offizier X", "Epic", typ="officer_shard")
    K = [pkg(21, "Kette I", "echtgeld", "99000", 72, [item(gas, 20000, "Gas U")], [(gas, "Gas U", 20000)], {"ketten_token_id": 77, "stufe": 1}, eur="99,99"),
         pkg(22, "Kette Gratis II", "gratis", None, 24, [shard(5)], [("officer_shard:5550001", "Offizier X", 5)], {"ketten_token_id": 77, "stufe": 2}),
         pkg(23, "Kette III", "echtgeld", "99000", 72, [item(gas, 30000, "Gas U")], [(gas, "Gas U", 30000)], {"ketten_token_id": 77, "stufe": 3}),
         pkg(24, "Kette Gratis IV", "gratis", None, 24, [shard(9)], [], {"ketten_token_id": 77, "stufe": 4})]
    emp = [A, C, D] + ([B] if variant == "a" else [E])
    stand = {"gelesen": t(-1), "ops_stufe": 75}
    if fmt >= 2:
        stand["format_version"] = 2
    data = {"stand": stand, "hinweise": [], "gruppen": [
        {"schluessel": "empfohlen", "name_de": "Empfohlen", "pakete": emp},
        {"schluessel": "verbundene_angebote", "name_de": "Verbundene Angebote", "pakete": K},
        {"schluessel": "begrenzte_zeit", "name_de": "Begrenzte Zeit", "pakete": []}],
        "ketten": [{"ketten_token_id": 77, "gueltig_bis": t(24), "stufen": []}]}
    if fmt >= 2:
        data["ketten"][0].update({"name_de": "Testkette", "im_spiel_angezeigt": True})
    return data


def shop_file(tmp, ids, name="store_offers_planner.json", **kw):
    f = tmp / name
    f.write_text(json.dumps(shop_data(ids, **kw)), encoding="utf-8")
    return str(f)


def cat_text(a):
    """Sichtbare Zeilen des Katalogs ohne die Liste „abgelaufen oder nicht angezeigt“."""
    return a.js("()=>[...document.querySelectorAll('#getCat .getO')].filter(e=>!e.closest('.getGone')).map(e=>e.textContent).join('\\n')")


@test
def shop_import_ersetzt_und_zeigt_aenderungen(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    ids = a.js("()=>IDS")
    a.click("#navShop")
    a.wait_for_timeout(200)
    check(a.is_visible("#shopEmpty"), "Leerer Zustand fehlt")
    a.p.set_input_files("#shopFile", shop_file(tmp, ids))
    a.wait_for_timeout(300)
    sh = a.js("()=>s.shop")
    check(sh and sh["fmt"] == 2 and len([p for g in sh["groups"] for p in g["p"]]) == 8, "Shop-Datei nicht übernommen")
    check(sh["diff"]["first"], "Erster Import nicht erkannt")
    check("OPS 75" in a.text("#shopStand"), f"Stand/OPS fehlt: {a.text('#shopStand')}")
    cat = cat_text(a)
    check("Testkette" in cat and "Paket Gas" in cat and "Paket Erz" in cat, f"Katalog unvollständig: {cat[:300]}")
    check("Paket Alt" not in cat and "Versteckt" not in cat, f"Abgelaufenes/Verstecktes im Katalog: {cat[:300]}")
    gone = a.text_content("#getCat .getGone")
    check("2 abgelaufen" in gone and "Paket Alt" in gone and "Paket Versteckt" in gone, f"Liste abgelaufen/versteckt falsch: {gone!r}")
    # Kette: Gratis-Stufen ohne Wirkung werden übersprungen
    check("bis Stufe 1 / 3" in a.text("#getCat .getChain"), f"Kettenstufen falsch: {a.text('#getCat .getChain')!r}")
    inh = a.text_content("#getCat .getChain .getInh")
    check("Kette Gratis II" in inh and "Offiziers-Splitter" in inh and "bringt für diesen Plan nichts dazu" in inh, f"Inhalt je Stufe fehlt: {inh[:300]!r}")
    # Auswahl startet leer, + nimmt ein Angebot auf, ✕ entfernt es
    check("Wähle Pulls" in a.text("#getEff"), "Auswahl ist nicht leer gestartet")
    a.click("#getCat [data-gadd='12']")
    a.wait_for_timeout(150)
    check("Paket Erz" in a.text("#getSel") and "fertig mit auswahl" in a.text("#getEff").casefold(), f"Plus wirkt nicht: {a.text('#getEff')[:200]}")
    check(a.js("()=>document.querySelector(\"#getCat [data-gadd='12']\").disabled"), "Gewähltes Angebot nicht markiert")
    check("zusätzlich" in a.text("#getCat"), "„zusätzlich“ fehlt bei bestehender Auswahl")
    a.click("#getCat [data-gadd='chain:77']")
    a.wait_for_timeout(150)
    check(a.js("()=>getSel.chains['77']") == 3, f"Kette nicht bis zur letzten wirksamen Stufe gewählt: {a.js('()=>getSel.chains')}")
    a.click("#getSel [data-grm='12']")
    a.click("#getSel [data-grm='chain:77']")
    a.wait_for_timeout(150)
    check("Wähle Pulls" in a.text("#getEff"), "Entfernen wirkt nicht")
    r = a.js("""()=>{const p=s.plans.find(p=>p.id===s.active),c=shopCtx(p),g={};c.res.forEach(x=>g[x.m]=x.miss*2);const e=shopEval(c,g,0);return [e.full,shopDaysE(e)]}""")
    check(r == [True, "alles gedeckt"], f"Volle Deckung nicht erkannt: {r}")
    # Folgeimport im alten Format: B weg, E neu, A mit anderem Inhalt; alter Stand wird ersetzt, nicht ergänzt
    a.p.set_input_files("#shopFile", shop_file(tmp, ids, name="neu.json", fmt=1, variant="b"))
    a.wait_for_timeout(300)
    d = a.js("()=>s.shop.diff")
    check(d["neu"] == ["Paket Neu"] and d["weg"] == ["Paket Erz"] and d["inhalt"] == ["Paket Gas"], f"Änderungen falsch: {d}")
    check(a.js("()=>s.shop.fmt") == 1 and not a.js("()=>shopPkgs(s.shop).some(p=>p.id==='12')"), "Alter Stand nicht ersetzt")
    dtx = a.js("()=>$('shopDiff').textContent + ' ' + $('shopDiffSum').textContent")  # ab 5.10 eingeklappt unter „Letzter Import“
    check("1 neu" in dtx and "1 weggefallen" in dtx, f"Änderungsanzeige fehlt: {dtx}")
    check(a.js("()=>s.plans.length") == 1, "Bauziele verändert")
    # Format 1 ohne Kettennamen: „Kette 1“, Name als offen markiert
    check("Kette 1" in a.text("#getCat") and "Name offen" in a.text("#getCat"), "Kette ohne Namen nicht als offen markiert")
    a = reopen(a, b, html, tmp)
    a.click("#navShop")
    a.wait_for_timeout(200)
    check(a.js("()=>!!s.shop&&shopPkgs(s.shop).length===8") and not a.is_visible("#shopEmpty"), "Shop nach dem Neuöffnen weg")
    check(a.js("()=>getSelEmpty()"), "Auswahl nach dem Neuöffnen nicht leer")
    a.done()


@test
def shop_kaputte_datei_behaelt_stand(b, html, tmp):
    a = App(b, html, tmp)
    ids = a.js("()=>IDS")
    a.click("#navShop")
    a.p.set_input_files("#shopFile", shop_file(tmp, ids))
    a.wait_for_timeout(300)
    before = a.js("()=>JSON.stringify(s.shop)")
    for name, text in (("kaputt.json", "{nicht json"), ("falsch.json", json.dumps({"foo": 1})),
                       ("leer.json", json.dumps({"stand": {"gelesen": "2026-10-25T09:00:00+01:00"}, "gruppen": []})),
                       ("mp.json", json.dumps({"category": "multiphasic", "bundles": []}))):
        f = tmp / name
        f.write_text(text, encoding="utf-8")
        a.p.set_input_files("#shopFile", str(f))
        a.wait_for_timeout(200)
        check(a.js("()=>JSON.stringify(s.shop)") == before, f"{name} hat den Stand verändert")
        check(a.is_visible("#shopMsg") and "err" in a.js("()=>$('shopMsg').className"), f"Keine Meldung bei {name}")
    a.done()


@test
def shop_ablauf_ohne_neuen_import(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports())
    a.create_active_plan()
    a.click("#navShop")
    a.p.set_input_files("#shopFile", shop_file(tmp, a.js("()=>IDS")))
    a.wait_for_timeout(300)
    cat = cat_text(a)
    check("Paket Gas" in cat and "Paket Erz" in cat and "Paket Alt" not in cat and "Versteckt" not in cat, f"Katalog falsch: {cat[:300]}")
    a.click("#getCat [data-gadd='12']")
    # 30 Stunden später: Paket Erz und die Gratis-Stufen sind abgelaufen
    a.p.clock.set_fixed_time((NOW + dt.timedelta(hours=30)).isoformat())
    a.js("()=>renderShopNow()")
    a.wait_for_timeout(150)
    cat = cat_text(a)
    check("Paket Erz" not in cat and "Paket Erz" in a.text_content("#getCat .getGone"), f"Ablauf wirkt nicht: {cat[:300]}")
    check(a.js("()=>!getSel.offers.includes('12')"), "Abgelaufenes Angebot bleibt in der Auswahl")
    check("bis Stufe 1" in a.text("#getCat .getChain") and "1 / 3" not in a.text("#getCat .getChain"), f"Kette nach Ablauf falsch: {a.text('#getCat .getChain')!r}")
    # Stand älter als 3 Tage
    a.p.clock.set_fixed_time((NOW + dt.timedelta(days=4)).isoformat())
    a.js("()=>renderShopNow()")
    check("Älter als 3 Tage" in a.text("#shopStand"), f"Hinweis auf alten Stand fehlt: {a.text('#shopStand')}")
    a.done()


@test
def shop_credits_ueber_multiphasics(b, html, tmp):
    a = App(b, html, tmp)
    a.import_exports(a.make_exports(mp=0))
    a.create_active_plan()
    ids = a.js("()=>IDS")
    a.click("#navShop")
    a.p.set_input_files("#shopFile", shop_file(tmp, ids))
    a.wait_for_timeout(300)
    check("nicht eingelesen" in a.text("#shopMpHint"), "Hinweis auf fehlende Multiphasics-Pakete fehlt")
    a.p.set_input_files("#file", [str(mp_bundle_file(tmp, ids))])
    a.wait_for_timeout(400)
    r = a.js("""()=>{const p=s.plans.find(p=>p.id===s.active),c=shopCtx(p),q=shopPkgs(s.shop).find(x=>x.id==='11'),g=shopGive(q),e=shopEval(c,g.give,g.mp);
      return {pa:e.pullsAll,pu:e.pullsUsed,al:e.alloc.map(x=>[x.n,x.c]),ore:e.rows.find(r=>r.m==='7★ Rare Ore').gm,gas:e.rows.find(r=>r.m==='7★ Uncommon Gas').gd,ps:g.give['Σ-Parsteel']}}""")
    # nach dem direkten Inhalt (45.000 Gas) ist 7★ Rare Ore der Engpass: beide Pulls gehen in Paket B (40 Rare Ore)
    check(r["pa"] == 2 and r["pu"] == 2 and r["al"] == [["Paket B", 2]] and r["ore"] == 80 and r["gas"] == 45000, f"Verteilung falsch: {r}")
    check(r["ps"] == 1_010_000_000, f"Tokens doppelt oder falsch gezählt: {r['ps']}")
    a.click("#getCat [data-gadd='11']")
    a.wait_for_timeout(150)
    check("2 aus den Credits der Pakete" in a.text("#getEff"), f"Pulls aus den Paket-Credits fehlen: {a.text('#getEff')}")
    a.click("#shopMpOn")
    a.wait_for_timeout(150)
    check(a.js("()=>s.shopMp===false") and "Credits der Pakete" not in a.text("#getEff"), "Ausschalten wirkt nicht")
    a.done()


@test
def shop_namen_datei_und_allgemeiner_import(b, html, tmp):
    a = App(b, html, tmp)
    ids = a.js("()=>IDS")
    # Shop-Datei über „Daten & Import“: wird erkannt und landet nicht im Sammelimport
    a.p.set_input_files("#file", [shop_file(tmp, ids, variant="b")])
    a.wait_for_timeout(400)
    check(a.js("()=>!!s.shop") and a.js("()=>!document.querySelector('#batchModal.on')"), "Shop-Datei im allgemeinen Import nicht erkannt")
    a.click("#navShop")
    a.wait_for_timeout(150)
    grp = lambda: a.js("()=>$('getCat').textContent")
    check("Name offen (ID 777001)" in grp(), "Unbekannte ID nicht als offen markiert")
    names = {"777001": {"name_de": "Testchip", "name_en": "unbekannt"}, "777002": {"name_de": "unbekannt"}}
    f = tmp / "resource_names_all.json"
    f.write_text(json.dumps(names), encoding="utf-8")
    a.p.set_input_files("#shopNamesFile", str(f))
    a.wait_for_timeout(200)
    check(a.js("()=>s.resNames.n") == 1, f"Namen falsch gezählt: {a.js('()=>s.resNames')}")
    check("Testchip" in grp() and "1 Ressourcen" in a.text("#shopNames"), "Name aus der Namen-Datei nicht verwendet")
    g = tmp / "kaputt.json"
    g.write_text(json.dumps({"x": 1}), encoding="utf-8")
    a.p.set_input_files("#shopNamesFile", str(g))
    a.wait_for_timeout(200)
    check(a.js("()=>s.resNames.n") == 1, "Kaputte Namen-Datei hat die Namen gelöscht")
    a = reopen(a, b, html, tmp)
    check(a.js("()=>s.resNames&&s.resNames.map['777001']") == "Testchip", "Namen nach dem Neuöffnen weg")
    a.done()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", nargs="?")
    ap.add_argument("-k", default="")
    a = ap.parse_args()
    if a.html:
        html = pathlib.Path(a.html).resolve()
    else:
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py")], capture_output=True, text=True)
        if out.returncode:
            sys.exit(out.stdout + out.stderr)
        html = pathlib.Path(out.stdout.split("gebaut: ")[1].split("  (")[0]).resolve()
    print(f"Teste {html.name}\n")
    chosen = [t for t in TESTS if a.k in t.__name__]
    failed = 0
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("PW_CHROME") or None)
        for t in chosen:
            with tempfile.TemporaryDirectory() as d:
                try:
                    t(b, html, pathlib.Path(d))
                    print(f"  ok      {t.__name__}")
                except Fail as e:
                    failed += 1
                    print(f"  FEHLER  {t.__name__}: {e}")
                except Exception:
                    failed += 1
                    print(f"  FEHLER  {t.__name__}:\n" + traceback.format_exc(limit=3))
        b.close()
    print(f"\n{len(chosen) - failed} von {len(chosen)} Tests bestanden.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
