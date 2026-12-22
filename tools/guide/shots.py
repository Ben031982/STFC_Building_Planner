#!/usr/bin/env python3
"""Bilder des Planners für Userguide und README aufnehmen.

    python tools/guide/shots.py              # beide Sprachen
    python tools/guide/shots.py de -k prog   # nur Deutsch, nur Bilder mit „prog“ im Namen

Grundlage ist der erfundene Beispielstand docs/userguide/demo_state.json (tools/guide/demo.py).
Die Bilder landen in docs/userguide/img/<sprache>/.
"""
import argparse
import datetime as dt
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
STATE = ROOT / "docs" / "userguide" / "demo_state.json"
IMG = ROOT / "docs" / "userguide" / "img"
NOW = "2026-11-27T19:00:00+01:00"
LOCALE = {"de": "de-DE", "en": "en-US"}
SHOTS = []


def shot(fn):
    SHOTS.append(fn)
    return fn


class Page:
    def __init__(self, browser, html, lang, state=None, tutorial=True, width=1440, height=900, now=NOW):
        self.ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2,
                                       timezone_id="Europe/Berlin", locale=LOCALE[lang])
        self.p = self.ctx.new_page()
        self.p.set_default_timeout(6000)
        self.lang, self.errors = lang, []
        self.p.on("pageerror", lambda e: self.errors.append(str(e)))
        self.p.on("dialog", lambda d: d.accept())
        self.p.clock.set_fixed_time(now)
        st = STATE.read_text(encoding="utf-8") if state is None else (json.dumps(state) if state else None)
        seed = {"bens-stfc": st, "bens-stfc-tutorial": "1" if tutorial else None}
        self.p.add_init_script(
            "(seed=>{if(sessionStorage.getItem('seeded'))return;sessionStorage.setItem('seeded','1');"
            "for(const [k,v] of Object.entries(seed)) if(v!==null) localStorage.setItem(k,v);})(" + json.dumps(seed) + ")")
        self.p.goto(html.as_uri())
        self.p.wait_for_timeout(600)
        self.p.add_style_tag(content="*{animation:none!important;transition:none!important}"
                                     ".gm{position:absolute;z-index:99999;width:26px;height:26px;border-radius:50%;"
                                     "background:#f5b544;color:#111;font:700 14px/26px Inter,system-ui,sans-serif;"
                                     "text-align:center;box-shadow:0 0 0 3px rgba(0,0,0,.55)}")

    def __getattr__(self, n):
        return getattr(self.p, n)

    def js(self, expr, arg=None):
        return self.p.evaluate(expr, arg) if arg is not None else self.p.evaluate(expr)

    def nav(self, nid):
        self.p.click("#" + nid)
        self.p.wait_for_timeout(350)

    def more(self, btn):
        """Aktion aus dem ⋯-Menü der Kopf-Karte (ab 5.7)."""
        self.p.click("#heroMore > summary")
        self.p.click("#" + btn)

    def plan(self, name):
        self.js("n=>{const q=s.plans.find(x=>x.name===n);s.active=q.id;render()}", name)
        self.p.wait_for_timeout(250)

    def marks(self, items):
        """Nummern-Plaketten an Elemente setzen: (selector, nummer, dx, dy) relativ zur linken oberen Ecke."""
        self.js("""items=>{for(const [sel,n,dx,dy] of items){const e=document.querySelector(sel);if(!e)continue;
            const r=e.getBoundingClientRect(),m=document.createElement('div');m.className='gm';m.textContent=n;
            m.style.left=(r.left+scrollX+dx)+'px';m.style.top=(r.top+scrollY+dy)+'px';document.body.appendChild(m)}}""",
                items)

    def save(self, name, sel=None, clip=None, full=False, pad=0):
        if sel:
            self.p.locator(sel).first.scroll_into_view_if_needed()
            self.p.wait_for_timeout(150)
            if pad:
                bb = self.p.locator(sel).first.bounding_box()
                vp = self.p.viewport_size
                clip = {"x": max(0, bb["x"] - pad), "y": max(0, bb["y"] - pad),
                        "width": min(vp["width"], bb["width"] + 2 * pad), "height": bb["height"] + 2 * pad}
                png = self.p.screenshot(clip=clip)
            else:
                png = self.p.locator(sel).first.screenshot()
        else:
            png = self.p.screenshot(clip=clip, full_page=full)
        out = IMG / self.lang / (name + ".jpg")
        out.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(io.BytesIO(png)).convert("RGB")
        im.save(out, "JPEG", quality=86, optimize=True, progressive=True)
        return out

    def close(self):
        errs = list(self.errors)
        self.ctx.close()
        if errs:
            print("   Seitenfehler:", errs[:3])


def demo():
    return json.loads(STATE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- Start und Einrichtung

@shot
def einfuehrung(b, html, lang):
    a = Page(b, html, lang, state=False, tutorial=False)
    a.wait_for_selector("#tutModal.on")
    a.save("einfuehrung", "#tutModal .box")
    a.close()


@shot
def einrichtung_start(b, html, lang):
    a = Page(b, html, lang, state=False)
    a.save("einrichtung_start", clip={"x": 250, "y": 60, "width": 1180, "height": 300})
    a.close()


@shot
def einrichtung_4von5(b, html, lang):
    st = demo()
    st.pop("setupHide", None)
    st["packs"][0]["contents"] = {}
    a = Page(b, html, lang, state=st)
    a.save("einrichtung_4von5", "#setupCard", pad=8)
    a.close()


# ---------------------------------------------------------------- Übersicht

@shot
def uebersicht(b, html, lang):
    a = Page(b, html, lang)
    a.save("uebersicht", full=True)
    a.close()


@shot
def uebersicht_nummern(b, html, lang):
    a = Page(b, html, lang)
    a.marks([("#nd", 1, 160, -12), ("#plans .plan", 2, -8, -8), ("#newPlanBtn", 3, -14, -12),
             ("#pTitle", 4, -40, 0), ("#etaValue", 5, -36, 0), ("#bottleneckLbl", 6, -34, -6),
             ("#careState", 7, -36, -4), ("#nextTitle", 8, -36, 0), ("#chartPanel h3", 9, -34, -2)])
    a.save("uebersicht_nummern", full=True)
    a.close()


@shot
def begriff_engpass(b, html, lang):
    a = Page(b, html, lang)
    a.hover(".statHead .termInfo[data-term='engpass']")
    a.wait_for_timeout(250)
    bb = a.locator("#termTip").bounding_box()
    hb = a.locator(".bnCard").bounding_box()
    x, y = min(bb["x"], hb["x"]) - 10, min(bb["y"], hb["y"]) - 10
    a.save("begriff_engpass", clip={"x": x, "y": y, "width": max(bb["x"] + bb["width"], hb["x"] + hb["width"]) - x + 10,
                                     "height": max(bb["y"] + bb["height"], hb["y"] + hb["height"]) - y + 10})
    a.close()


@shot
def datenstand(b, html, lang):
    a = Page(b, html, lang)
    a.save("datenstand", "#carePanel", pad=6)
    a.close()


@shot
def engpass_karte(b, html, lang):
    a = Page(b, html, lang)
    a.save("engpass_karte", ".bnCard")
    a.close()


# ---------------------------------------------------------------- Daten & Import

@shot
def import_seite(b, html, lang):
    a = Page(b, html, lang)
    a.nav("ni")
    a.save("import_seite", clip={"x": 240, "y": 0, "width": 1200, "height": 900})
    a.close()


@shot
def exporte_uebernehmen(b, html, lang):
    a = Page(b, html, lang)
    st = demo()
    last = max(st["snapshots"], key=lambda x: x.get("at") or x.get("time") or "")
    with tempfile.TemporaryDirectory() as d:
        ids = a.js("()=>Object.assign({},IDS,SHIP_PART_IDS,Object.fromEntries(Object.entries(SIGMA).map(([k,v])=>[k,v.raw])))")
        vals = a.js("()=>latestSnapshot().values")
        blds = a.js("()=>latestSnapshot().bld||{}")
        files = []
        for i, (t, f) in enumerate((("2026-11-28T07-10-00", 1.0), ("2026-11-28T07-25-00", 1.0))):
            v = {k: int(x * (1.0 if i == 0 else 1.01)) for k, x in vals.items() if k in ids}
            extra = []
            p = pathlib.Path(d) / f"spocksclub-data-export_{t}-000Z.json"
            p.write_text(json.dumps({"buildings": [{"id": int(k), "level": l} for k, l in blds.items()],
                                     "resources": [{"id": ids[k], "amount": x} for k, x in v.items()] + extra}))
            files.append(str(p))
        a.clock.set_fixed_time("2026-11-28T09:00:00+01:00")
        a.set_input_files("#file", files)
        a.wait_for_selector("#batchModal.on")
        a.wait_for_timeout(200)
        a.save("exporte_uebernehmen", "#batchModal .box")
    a.close()


@shot
def sicherung(b, html, lang):
    a = Page(b, html, lang)
    a.nav("ni")
    a.save("sicherung", "#backup >> xpath=ancestor::section[1]")
    a.close()


@shot
def sprache(b, html, lang):
    a = Page(b, html, lang)
    a.nav("ni")
    a.save("sprache", "#langPanel")
    a.close()


# ---------------------------------------------------------------- Pläne anlegen und importieren

def ops_wizard(a, step):
    a.more("managePlanBtn")
    a.click("#openOcrBtn")
    a.wait_for_selector("#ocrModal.on")
    from demo import OPS_UP, included  # noqa
    a.fill("#upText", included([u for u in OPS_UP if u[0] != "Refinery" and u[0] != "Tritanium Generator A"]))
    a.dispatch_event("#upText", "input")
    a.wait_for_timeout(200)


@shot
def import_schritt1(b, html, lang):
    a = Page(b, html, lang)
    ops_wizard(a, 1)
    a.save("import_schritt1", "#ocrModal .box")
    a.close()


@shot
def neuer_plan(b, html, lang):
    a = Page(b, html, lang)
    a.click("#newPlanBtn")
    a.fill("#draftName", "Operations 77")
    a.fill("#draftStart", "76")
    a.fill("#draftTarget", "77")
    a.wait_for_timeout(150)
    a.save("neuer_plan", "#newPlanModal .box")
    a.close()


@shot
def schiff_anlegen(b, html, lang):
    a = Page(b, html, lang)
    a.click("#newPlanBtn")
    a.click('#draftType [data-dt="ship"]')
    a.select_option("#draftShip", "akvoh")
    a.fill("#draftTierFrom", "1")
    a.fill("#draftTierTo", "4")
    a.dispatch_event("#draftTierTo", "input")
    a.wait_for_timeout(200)
    a.save("schiff_anlegen", "#newPlanModal .box")
    a.close()


@shot
def schiff_import(b, html, lang):
    a = Page(b, html, lang)
    a.plan("Snakehead T3")
    a.more("managePlanBtn")
    a.click("#openOcrBtn")
    a.wait_for_selector("#ocrModal.on")
    st = demo()
    q = [x for x in st["plans"] if x["name"] == "Snakehead T3"][0]
    lines = ["Resource\tBase Cost\tCost\tOn Hand\tNeeded"]
    for k, r in q["planData"]["resources"].items():
        n = k if (k.startswith("Σ") or "Parts" in k) else "7★ {} Refined {}".format(*k.split(" ")[1:])
        lines.append(f"{n}\t{int(r['cost'] * 17.5)}\t{int(r['cost'])}\t{int(r['onHand'])}\t{int(r['needed'])}")
    a.fill("#resPasteText", "\n".join(lines))
    a.dispatch_event("#resPasteText", "input")
    a.wait_for_timeout(200)
    a.save("schiff_import", "#ocrModal .box")
    a.close()


@shot
def plandaten_ziel_erreicht(b, html, lang):
    a = Page(b, html, lang)
    a.more("managePlanBtn")
    a.wait_for_selector("#planDataModal.on")
    a.locator("#completePlanBtn").scroll_into_view_if_needed()
    a.wait_for_timeout(150)
    bb, mb = a.locator("#completePlanBtn").bounding_box(), a.locator("#planDataModal .box").bounding_box()
    a.save("plandaten_ziel_erreicht", clip={"x": mb["x"], "y": bb["y"] - 84, "width": mb["width"], "height": bb["height"] + 110})
    a.close()


@shot
def ziel_erreicht_export(b, html, lang):
    a = Page(b, html, lang)
    a.js("()=>{const sn=latestSnapshot();sn.bld=Object.assign({},sn.bld,{0:76,29:75,25:75});render()}")
    a.wait_for_timeout(300)
    a.save("ziel_erreicht_export", "#goalBox", pad=6)
    a.close()


@shot
def plan_veraltet(b, html, lang):
    a = Page(b, html, lang)
    a.js("()=>{const q=s.plans.find(x=>x.name==='Shipyard 76');q.planData.outdatedBy={at:new Date().toISOString(),"
         "source:'Operations 76',items:[{name:'Shipyard',level:75}]};render()}")
    a.wait_for_timeout(300)
    a.save("plan_veraltet", "#updBar", pad=6)
    a.close()


# ---------------------------------------------------------------- Schiffe

@shot
def schiff_uebersicht(b, html, lang):
    a = Page(b, html, lang)
    a.plan("Snakehead T3")
    a.save("schiff_uebersicht", clip={"x": 240, "y": 0, "width": 1200, "height": 640})
    a.close()


@shot
def schiff_kette(b, html, lang):
    a = Page(b, html, lang)
    a.plan("Snakehead T3")
    a.save("schiff_kette", "#chainPanel")
    a.close()


@shot
def schiff_prognose(b, html, lang):
    a = Page(b, html, lang)
    a.plan("Snakehead T3")
    a.nav("navFc")
    a.save("schiff_prognose", "#fcRows >> xpath=ancestor::section[1]")
    a.close()


# ---------------------------------------------------------------- Bau-Reihenfolge, Wochenbericht

@shot
def bau_reihenfolge(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navBld")
    a.save("bau_reihenfolge", "#pane-bld")
    a.close()


@shot
def wochenbericht(b, html, lang):
    a = Page(b, html, lang, height=1400)
    a.nav("nwk")
    a.save("wochenbericht", "#wkView")
    a.close()


@shot
def wochenbericht_ziel(b, html, lang):
    a = Page(b, html, lang, height=1400, now="2026-11-12T19:00:00+01:00")
    a.nav("nwk")
    a.save("wochenbericht_ziel", "#wkBody .wkEvents, #wkBody section:has-text('Academy')")
    a.close()


# ---------------------------------------------------------------- Prognose & Packs

@shot
def prognose(b, html, lang):
    a = Page(b, html, lang, height=1300)
    a.nav("navFc")
    sec = a.locator("#fcRows >> xpath=ancestor::section[1]")
    a.save("prognose", "#fcRows >> xpath=ancestor::section[1]")
    a.close()


@shot
def prognose_kopf(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navFc")
    a.save("prognose_kopf", "#fcSummary")
    a.close()


@shot
def abschnitte(b, html, lang):
    a = Page(b, html, lang, height=2600, width=1720)
    a.nav("navFc")
    sec = a.locator("#fcIntervals >> xpath=ancestor::section[1]")
    sec.scroll_into_view_if_needed()
    bb = sec.bounding_box()
    n = a.locator("#fcIntervals tr").count()
    row = a.locator(f"#fcIntervals tr >> nth={min(11, n - 1)}").bounding_box()
    out = a.save("abschnitte", "#fcIntervals >> xpath=ancestor::section[1]")
    im = Image.open(out)
    im.crop((0, 0, im.width, int((row["y"] + row["height"] - bb["y"] + 8) * 2))).save(out, "JPEG", quality=86)
    a.close()


@shot
def prognoseverlauf(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navFc")
    a.save("prognoseverlauf", "#fhPanel")
    a.close()


@shot
def qualitaet_vorlaeufig(b, html, lang):
    st = demo()
    st["snapshots"] = sorted(st["snapshots"], key=lambda x: x.get("at") or x.get("time") or "")[:5]
    st.pop("fcLog", None)
    a = Page(b, html, lang, state=st, now="2026-10-25T19:00:00+02:00")
    a.save("qualitaet_vorlaeufig", "#etaValue >> xpath=ancestor::div[1]/..", pad=6)
    a.close()


# ---------------------------------------------------------------- Zieltermin

@shot
def zieltermin(b, html, lang):
    st = demo()
    for q in st["plans"]:
        q["targetDate"] = {"Operations 76": "2026-12-24", "Shipyard 76": "2027-01-31", "Snakehead T3": "2027-01-15"}[q["name"]]
    a = Page(b, html, lang, state=st, height=1500)
    a.nav("navFc")
    a.save("zieltermin", "#tdPanel")
    a.close()


# ---------------------------------------------------------------- Ressourcen & Effizienzen

@shot
def ressourcen_rechner(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navRes")
    a.click("#esToggle")
    a.wait_for_timeout(150)
    a.fill("#effPanelRows .esIn >> nth=0", "10")
    a.dispatch_event("#effPanelRows .esIn >> nth=0", "input")
    a.wait_for_timeout(250)
    a.save("ressourcen_rechner", "#pane-res")
    a.close()


@shot
def effizienzen_wirkung(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navRes")
    a.save("effizienzen_wirkung", "#effPanel")
    a.close()


# ---------------------------------------------------------------- Verlauf, Protokoll

@shot
def zeitleiste(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navHist")
    a.save("zeitleiste", "#tlPanel")
    a.close()


@shot
def einkommen_woche(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navHist")
    a.save("einkommen_woche", "#iwPanel")
    a.close()


@shot
def ressourcenentwicklung(b, html, lang):
    a = Page(b, html, lang)
    a.save("ressourcenentwicklung", "#chartPanel")
    a.close()


@shot
def erreichte_ziele(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navHist")
    a.js("()=>document.querySelectorAll('#goalPanel details').forEach(d=>d.open=true)")
    a.wait_for_timeout(200)
    a.save("erreichte_ziele", "#goalPanel")
    a.close()


@shot
def protokoll(b, html, lang):
    a = Page(b, html, lang, height=1000)
    a.nav("navLog")
    a.wait_for_timeout(200)
    a.save("protokoll", clip={"x": 240, "y": 0, "width": 1200, "height": 1000})
    a.close()


@shot
def packkaeufe(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navLog")
    a.click("#logPbBtn")
    a.wait_for_timeout(200)
    a.save("packkaeufe", "#logPbForm", pad=8)
    a.close()


# ---------------------------------------------------------------- Shop (ab 5.8), Dateien aus der Mod

@shot
def dateien_mod(b, html, lang):
    a = Page(b, html, lang)
    a.nav("ni")
    a.save("dateien_mod", "#impShopBtn >> xpath=ancestor::section[1]")
    a.close()


@shot
def shop(b, html, lang):
    a = Page(b, html, lang, height=1300)
    a.nav("navShop")
    a.save("shop", "#pane-shop")
    a.close()


@shot
def shop_auswahl(b, html, lang):
    a = Page(b, html, lang, height=1300)
    a.nav("navShop")
    a.click('#getSel [data-gst="pulls:max"]')
    a.click('#getSel [data-gst^="pack"][data-gst$=":1"]')
    a.click('#getSel [data-gst^="pack"][data-gst$=":1"]')
    a.wait_for_timeout(300)
    a.save("shop_auswahl", "#getSelPanel")
    a.close()


@shot
def shop_katalog(b, html, lang):
    a = Page(b, html, lang, height=1300)
    a.nav("navShop")
    a.select_option("#getCatPanel select", index=0)
    a.wait_for_timeout(300)
    a.save("shop_katalog", "#getCatPanel")
    a.close()


@shot
def shop_pflege(b, html, lang):
    a = Page(b, html, lang, height=1300)
    a.nav("navShop")
    a.click("#getCareDetails > summary")
    a.wait_for_timeout(200)
    a.save("shop_pflege", "#getCareDetails", pad=6)
    a.close()


# ---------------------------------------------------------------- Fraktionsruf (ab 5.4), Snapshot-Vergleich

@shot
def fraktionsruf(b, html, lang):
    a = Page(b, html, lang)
    a.nav("navHist")
    a.save("fraktionsruf", "#repPanel")
    a.close()


@shot
def protokoll_vergleich(b, html, lang):
    a = Page(b, html, lang, height=1200)
    a.nav("navLog")
    a.click("#logCmpBtn")
    a.wait_for_timeout(200)
    boxes = a.locator("#pane-log input[type=checkbox]")
    boxes.nth(0).check()
    boxes.nth(2).check()
    a.wait_for_timeout(300)
    a.save("protokoll_vergleich", clip={"x": 240, "y": 0, "width": 1200, "height": 1200})
    a.close()


# ---------------------------------------------------------------- Teilen

def share(a, plan=None, coarse=False):
    a.more("shareBtn")
    a.wait_for_selector("#shareModal.on")
    if plan:
        a.select_option("#shPlan", plan)
        a.dispatch_event("#shPlan", "change")
    if coarse:
        a.click("#shCoarse")
    a.wait_for_timeout(500)


def canvas_png(a, name):
    data = a.js("()=>$('shCanvas').toDataURL('image/png')")
    import base64
    im = Image.open(io.BytesIO(base64.b64decode(data.split(",")[1]))).convert("RGB")
    out = IMG / a.lang / (name + ".jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=88, optimize=True)


@shot
def teilen(b, html, lang):
    a = Page(b, html, lang)
    share(a)
    a.js("()=>{$('shPlan').value=s.active;$('shPlan').dispatchEvent(new Event('change'))}")
    a.wait_for_timeout(500)
    a.save("teilen_dialog", "#shareModal .box")
    canvas_png(a, "teilen_karte")
    a.click("#shCoarse")
    a.wait_for_timeout(400)
    canvas_png(a, "teilen_grob")
    for v, n in (("all", "teilen_alle"), ("week", "teilen_woche")):
        a.click("#shExact")
        a.select_option("#shPlan", v)
        a.dispatch_event("#shPlan", "change")
        a.wait_for_timeout(500)
        canvas_png(a, n)
    g = a.js("()=>'goal:'+s.goals.at(-1).id")
    a.select_option("#shPlan", g)
    a.dispatch_event("#shPlan", "change")
    a.wait_for_timeout(500)
    canvas_png(a, "teilen_ziel")
    a.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lang", nargs="*", default=["de", "en"])
    ap.add_argument("-k", default="")
    o = ap.parse_args()
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py")], capture_output=True, text=True)
    if out.returncode:
        sys.exit(out.stdout + out.stderr)
    html = pathlib.Path(out.stdout.split("gebaut: ")[1].split("  (")[0]).resolve()
    with sync_playwright() as pw:
        for lang in o.lang:
            # Datumsfelder richten sich nach der Sprache des Browsers selbst, nicht nach der Seite
            loc = LOCALE[lang].replace("-", "_")
            b = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=[f"--lang={LOCALE[lang]}", "--no-sandbox"], env={"LANG": loc + ".UTF-8", "LANGUAGE": lang})
            for fn in SHOTS:
                if o.k not in fn.__name__:
                    continue
                try:
                    fn(b, html, lang)
                    print(f"  ok      {lang} {fn.__name__}")
                except Exception as e:
                    print(f"  FEHLER  {lang} {fn.__name__}: {str(e).splitlines()[0][:200]}")
            b.close()


if __name__ == "__main__":
    main()
