#!/usr/bin/env python3
"""Erfundenen Beispielstand für die Userguide-Bilder erzeugen.

    python tools/guide/demo.py            # schreibt docs/userguide/demo_state.json

Spielt sechs Wochen Spielbetrieb im Planner nach: Exporte alle ein bis drei Tage mit schwankendem
Einkommen, zwei Events, ein Stationspack-Kauf, drei Bauten und Plan-Importe. Der Planner läuft dabei mit
gestellter Uhr, so entstehen Prognose-Protokoll, Wochenberichte und ein erreichtes Ziel wie im echten
Betrieb. Alle Werte sind erfunden.
"""
import datetime as dt
import json
import pathlib
import random
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "userguide" / "demo_state.json"
TZ = dt.timezone(dt.timedelta(hours=1))  # Europe/Berlin im November
NOW = dt.datetime(2026, 11, 27, 19, 0, tzinfo=TZ)
START = dt.datetime(2026, 10, 16, 8, 30, tzinfo=TZ)

# --- Einkommen pro Tag (erfunden, grob OPS 75) ---
RATE = {
    "Σ-Parsteel": 1.6e9, "Σ-Tritanium": 0.75e9, "Σ-Dilithium": 0.055e9,
    "7★ Common Ore": 160_000, "7★ Common Gas": 150_000, "7★ Common Crystal": 140_000,
    "7★ Uncommon Ore": 40_000, "7★ Uncommon Gas": 36_000, "7★ Uncommon Crystal": 38_000,
    "7★ Rare Ore": 9_500, "7★ Rare Gas": 8_800, "7★ Rare Crystal": 8_200,
    "7★ Common Interceptor Parts": 21_000, "7★ Uncommon Interceptor Parts": 5_800, "7★ Rare Interceptor Parts": 430,
    "7★ Common Battleship Parts": 12_000, "7★ Uncommon Battleship Parts": 3_100, "7★ Rare Battleship Parts": 210,
    "7★ Common Explorer Parts": 11_000, "7★ Uncommon Explorer Parts": 2_900, "7★ Rare Explorer Parts": 190,
    "7★ Common Survey Parts": 9_000, "7★ Uncommon Survey Parts": 2_400, "7★ Rare Survey Parts": 150,
}
STATION_PACK = {"Σ-Parsteel": 2.5e9, "Σ-Tritanium": 1.2e9, "7★ Uncommon Ore": 25_000, "7★ Uncommon Gas": 25_000,
                "7★ Uncommon Crystal": 25_000, "7★ Rare Ore": 7_500, "7★ Rare Gas": 7_500, "7★ Rare Crystal": 7_500}
INTERCEPTOR_PACK = {"Σ-Tritanium": 1.0e9, "7★ Uncommon Gas": 20_000, "7★ Rare Gas": 5_000,
                    "7★ Common Interceptor Parts": 60_000, "7★ Uncommon Interceptor Parts": 15_000,
                    "7★ Rare Interceptor Parts": 1_200}

T = lambda m, d, h=12, mi=0: dt.datetime(2026, m, d, h, mi, tzinfo=TZ)
EVENTS = [(T(11, 5, 20), 3.5), (T(11, 19, 21), 4.0)]  # Event-Belohnungen: so viele Tage Rare-/Uncommon-Einkommen
PACK_BUY = T(11, 21, 10, 15)
BUILDS = {  # Zeitpunkt → (Gebäude-Nummer, neue Stufe, Kosten in Tagen Einkommen)
    T(11, 2, 14): (31, 75, 6.0),   # Refinery 75 (Operations 76)
    T(11, 9, 20): (24, 75, None),  # Academy 75 (eigenes Ziel, Kosten aus dem Academy-Plan)
    T(11, 14, 12): (5, 75, 3.5),   # Tritanium Generator A 75 (Operations 76)
}
LEVELS0 = {0: 75, 15: 74, 31: 74, 24: 74, 29: 74, 25: 74, 5: 74, 4: 75, 13: 75}
MATS = ["Σ-Parsteel", "Σ-Tritanium", "Σ-Dilithium", "7★ Common Ore", "7★ Common Gas", "7★ Common Crystal",
        "7★ Uncommon Ore", "7★ Uncommon Gas", "7★ Uncommon Crystal", "7★ Rare Ore", "7★ Rare Gas", "7★ Rare Crystal"]


def export_times():
    rnd = random.Random(7)
    t, out = START, []
    while t < NOW - dt.timedelta(hours=8):
        out.append(t)
        t = (t + dt.timedelta(days=rnd.choice([1, 2, 2, 2, 3]))).replace(hour=rnd.choice([8, 9, 18, 20, 21]),
                                                                           minute=rnd.choice([5, 20, 40]))
    if out[-1].date() != NOW.date():
        out.append(T(11, 27, 8, 40))
    return sorted(set(out))


def simulate(times, academy_cost):
    """Bestand und Gebäudestufen zu jedem Exportzeitpunkt."""
    rnd = random.Random(42)
    stock = {m: r * (24 if "Parts" not in m else 30) for m, r in RATE.items()}
    stock["Σ-Dilithium"] = RATE["Σ-Dilithium"] * 60
    levels, snaps, prev = dict(LEVELS0), [], None
    spent = {}
    for t in times:
        if prev:
            days = (t - prev).total_seconds() / 86400
            for m, r in RATE.items():
                stock[m] += r * days * rnd.uniform(0.82, 1.18)
            for et, n in EVENTS:
                if prev < et <= t:
                    for m in stock:
                        if "Rare" in m or "Uncommon" in m:
                            stock[m] += RATE[m] * n * rnd.uniform(0.9, 1.1)
            if prev < PACK_BUY <= t:
                for m, v in STATION_PACK.items():
                    stock[m] += v
            for bt, (bid, lvl, k) in BUILDS.items():
                if prev < bt <= t:
                    cost = academy_cost(stock) if k is None else {m: RATE[m] * k for m in MATS}
                    for m, v in cost.items():
                        stock[m] -= v
                    spent[bid] = cost
                    levels[bid] = lvl
        snaps.append((t, {m: int(v) for m, v in stock.items()}, dict(levels)))
        prev = t
    return snaps, spent


def academy_cost(stock):
    """Academy 75 kostet etwa das, was kurz vor dem Bau da ist (Rare Crystal knapp gedeckt)."""
    f = {"7★ Rare Crystal": 0.97, "7★ Rare Ore": 0.7, "7★ Rare Gas": 0.75, "7★ Uncommon Ore": 0.6,
         "7★ Uncommon Gas": 0.6, "7★ Uncommon Crystal": 0.65, "Σ-Parsteel": 0.5, "Σ-Tritanium": 0.55,
         "Σ-Dilithium": 0.2, "7★ Common Ore": 0.4, "7★ Common Gas": 0.4, "7★ Common Crystal": 0.4}
    return {m: stock[m] * f[m] for m in MATS}


def stock_at(snaps, t):
    return [v for (x, v, _) in snaps if x <= t][-1]


def pct(e):
    s = f"{e:,.0f}".replace(",", ".") if e >= 1000 else f"{e:.0f}"
    return s + " %"


def res_text(rows, ct=None):
    out = ["Resource\tBase Cost\tCost\tOn Hand\tNeeded"]
    for name, cost, onhand, eff in rows:
        base = int(cost * (1 + eff / 100))
        out.append(f"{name}\t{base}\t{int(cost)}\t{int(onhand)}\t{int(max(0, cost - onhand))}")
    if ct:
        out.append(f"Σ-Construction Time\t{int(ct[0] * (1 + ct[2] / 100))}\t{ct[0]}\t{ct[1]}\t{max(0, ct[0] - ct[1])}")
    return "\n".join(out)


def eff_text(rows, ct=None):
    out = ["Item costs & efficiencies", "Resource\tBase Cost\tCost\tEfficiency"]
    for name, cost, _, eff in rows:
        out.append(f"{name}\t{int(cost * (1 + eff / 100))}\t{int(cost)}\t{pct(eff)}")
    if ct:
        out.append(f"Σ-Construction Time\t{int(ct[0] * (1 + ct[2] / 100))}\t{ct[0]}\t{pct(ct[2])}")
    return "\n".join(out)


def spock_name(m):
    if m.startswith("Σ-") or "Parts" in m:
        return m
    a, b = m.split(" ")[1:]
    return f"7★ {a} Refined {b}"


# Operations 76: Restbedarf am Ende in Tagen Einkommen (Engpass Rare Ore)
OPS_DAYS = {"Σ-Parsteel": 24, "Σ-Tritanium": 17, "Σ-Dilithium": -1, "7★ Common Ore": 9, "7★ Common Gas": 6,
            "7★ Common Crystal": 8, "7★ Uncommon Ore": 19, "7★ Uncommon Gas": 22, "7★ Uncommon Crystal": 14,
            "7★ Rare Ore": 37, "7★ Rare Gas": 31, "7★ Rare Crystal": 29}
OPS_EFF = {"Σ-Parsteel": 3370, "Σ-Tritanium": 3210, "Σ-Dilithium": 2950, "7★ Common Ore": 2400, "7★ Common Gas": 2400,
           "7★ Common Crystal": 2400, "7★ Uncommon Ore": 1850, "7★ Uncommon Gas": 1850, "7★ Uncommon Crystal": 1850,
           "7★ Rare Ore": 1460, "7★ Rare Gas": 1460, "7★ Rare Crystal": 1460}
OPS_UP = [("Operations", 75, 76), ("Refinery", 74, 75), ("Science Lab", 74, 75), ("R&D Department", 74, 75),
          ("Tritanium Generator A", 74, 75)]


def included(ups):
    return "Included upgrades\n" + "\n".join(f"Building:{n} · Level {a} → {b}" for n, a, b in ups)


def main():
    build = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py")], capture_output=True, text=True)
    if build.returncode:
        sys.exit(build.stdout + build.stderr)
    html = pathlib.Path(build.stdout.split("gebaut: ")[1].split("  (")[0]).resolve()
    times = export_times()
    snaps, spent = simulate(times, academy_cost)
    final = snaps[-1][1]
    ops_final = {m: (final[m] * 0.8 if OPS_DAYS[m] < 0 else final[m] + RATE[m] * OPS_DAYS[m]) for m in MATS}
    ops_v2 = {m: ops_final[m] + spent[5][m] for m in MATS}
    ops_v1 = {m: ops_v2[m] + spent[31][m] for m in MATS}
    eff2 = dict(OPS_EFF, **{"7★ Rare Ore": 1520, "7★ Rare Gas": 1520, "Σ-Parsteel": 3410})
    acad_import = T(10, 16, 9, 10)
    acad = spent[24]
    shipyard = {m: RATE[m] * d for m, d in {"Σ-Parsteel": 55, "Σ-Tritanium": 45, "Σ-Dilithium": 10,
                                            "7★ Uncommon Ore": 50, "7★ Uncommon Crystal": 48, "7★ Rare Ore": 56,
                                            "7★ Rare Crystal": 52, "7★ Common Ore": 30}.items()}
    snake = {m: RATE[m] * d for m, d in {"Σ-Tritanium": 20, "Σ-Dilithium": 6, "7★ Common Gas": 12,
                                         "7★ Uncommon Gas": 14, "7★ Rare Gas": 15,
                                         "7★ Common Interceptor Parts": 88, "7★ Uncommon Interceptor Parts": 97,
                                         "7★ Rare Interceptor Parts": 124}.items()}

    with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
        tmp = pathlib.Path(d)
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, timezone_id="Europe/Berlin", locale="de-DE")
        p = ctx.new_page()
        p.set_default_timeout(8000)
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("dialog", lambda x: x.accept())
        p.clock.set_fixed_time(START.isoformat())
        p.add_init_script("if(!sessionStorage.getItem('s')){sessionStorage.setItem('s','1');"
                          "localStorage.setItem('bens-stfc-tutorial','1')}")
        p.goto(html.as_uri())
        p.wait_for_timeout(400)
        ids = p.evaluate("()=>Object.assign({},IDS,SHIP_PART_IDS,Object.fromEntries(Object.entries(SIGMA).map(([k,v])=>[k,v.raw])))")

        def at(t):
            p.clock.set_fixed_time(t.isoformat())

        def export(t, vals, lv):
            data = {"buildings": [{"id": k, "level": v} for k, v in lv.items()],
                    "resources": [{"id": ids[m], "amount": v} for m, v in vals.items()]}
            f = tmp / ("spocksclub-data-export_" + t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%S") + "-000Z.json")
            f.write_text(json.dumps(data), encoding="utf-8")
            at(t)
            p.set_input_files("#file", [str(f)])
            p.wait_for_selector("#modal.on, #batchModal.on")
            p.click("#confirm" if p.evaluate("()=>$('modal').classList.contains('on')") else "#batchOk")
            p.wait_for_timeout(150)

        def new_building_plan(name, start, target):
            p.click("#newPlanBtn")
            p.fill("#draftName", name)
            p.fill("#draftStart", str(start))
            p.fill("#draftTarget", str(target))
            p.click("#saveDraft")
            p.wait_for_timeout(150)

        def wizard(up, res, eff, ship=False):
            p.click("#managePlanBtn")
            p.click("#openOcrBtn")
            steps = (("#resPasteText", res), ("#effText", eff)) if ship else (("#upText", up), ("#resPasteText", res), ("#effText", eff))
            for field, text in steps:
                p.fill(field, text)
                p.dispatch_event(field, "input")
                if field != "#effText":
                    p.click("#impNext")
            p.wait_for_timeout(100)
            p.click("#applyOcr")
            p.wait_for_timeout(250)

        def confirm():
            if not p.evaluate("()=>$('planDataModal').classList.contains('on')"):
                p.click("#managePlanBtn")
            p.check("#vConfirmed")
            p.click("#savePlanData")
            p.wait_for_timeout(200)

        def select(name):
            p.evaluate("n=>{const q=s.plans.find(x=>x.name===n);s.active=q.id;render()}", name)

        def rows(costs, eff, t):
            st = stock_at(snaps, t)
            return [(spock_name(m), c, st[m], eff.get(m, 1500)) for m, c in costs.items()]

        todo = sorted([(t, "export", (v, lv)) for t, v, lv in snaps] + [
            (acad_import, "academy", None), (acad_import + dt.timedelta(minutes=3), "ops1", None),
            (T(10, 28, 20, 50), "yard", None), (T(10, 28, 20, 55), "snake", None),
            (T(11, 3, 9, 30), "ops2", None), (T(11, 10, 8, 30), "academy_done", None),
            (T(11, 15, 10, 0), "ops3", None), (T(11, 21, 10, 20), "packbuy", None),
            (T(11, 6, 9, 0), "event1", None), (T(11, 20, 9, 0), "event2", None),
        ], key=lambda x: x[0])
        for t, kind, arg in todo:
            at(t)
            if kind == "export":
                export(t, *arg)
                if t.date() == START.date():
                    # Stationspack und Interceptor-Pack einmal eintragen
                    p.evaluate("([sp,ip])=>{s.packs[0].contents=sp;s.packs[0].validFrom='2026-10-01';"
                               "s.shipPacks.interceptor.contents=ip;s.shipPacks.interceptor.validFrom='2026-10-01';save();render()}",
                               [{k: {"amount": v} for k, v in STATION_PACK.items()},
                                {k: {"amount": v} for k, v in INTERCEPTOR_PACK.items()}])
            elif kind == "academy":
                new_building_plan("Academy 75", 74, 75)
                wizard(included([("Academy", 74, 75)]),
                       res_text(rows(acad, OPS_EFF, t), (1_380_000, 1_500_000, 3700)),
                       eff_text(rows(acad, OPS_EFF, t), (1_380_000, 1_500_000, 3700)))
                confirm()
            elif kind == "ops1":
                new_building_plan("Operations 76", 75, 76)
                wizard(included(OPS_UP), res_text(rows(ops_v1, OPS_EFF, t), (2_160_000, 1_700_000, 3700)),
                       eff_text(rows(ops_v1, OPS_EFF, t), (2_160_000, 1_700_000, 3700)))
                confirm()
                # Operations 76 wird Hauptplan
                p.evaluate("()=>{const i=s.plans.findIndex(x=>x.name==='Operations 76');const [q]=s.plans.splice(i,1);"
                           "s.plans.unshift(q);s.plans.forEach((x,j)=>x.isMain=j===0);s.active=q.id;save();render()}")
            elif kind in ("ops2", "ops3"):
                select("Operations 76")
                ups = [("Operations", 75, 76), ("Science Lab", 74, 75), ("R&D Department", 74, 75)]
                if kind == "ops2":
                    ups.append(("Tritanium Generator A", 74, 75))
                costs = ops_v2 if kind == "ops2" else ops_final
                ct = (1_840_000, 1_700_000, 3700) if kind == "ops2" else (1_620_000, 1_750_000, 3700)
                wizard(included(ups), res_text(rows(costs, OPS_EFF if kind == "ops2" else eff2, t), ct),
                       eff_text(rows(costs, OPS_EFF if kind == "ops2" else eff2, t), ct))
                confirm()
            elif kind == "yard":
                new_building_plan("Shipyard 76", 74, 76)
                wizard(included([("Shipyard", 74, 76)]), res_text(rows(shipyard, OPS_EFF, t), (980_000, 400_000, 3700)),
                       eff_text(rows(shipyard, OPS_EFF, t), (980_000, 400_000, 3700)))
                confirm()
            elif kind == "snake":
                p.click("#newPlanBtn")
                p.click('#draftType [data-dt="ship"]')
                p.select_option("#draftShip", "snakehead")
                p.fill("#draftTierFrom", "1")
                p.fill("#draftTierTo", "3")
                p.wait_for_timeout(100)
                p.evaluate("()=>{const o=[...$('draftAfter').options].find(x=>/Shipyard/.test(x.textContent));"
                           "if(o){$('draftAfter').value=o.value;$('draftAfter').dispatchEvent(new Event('change'))}}")
                p.click("#saveDraft")
                p.wait_for_timeout(150)
                eff = {m: 1650 for m in snake}
                wizard(None, res_text(rows(snake, eff, t)) + "\nΣ-Tier-Up Time\t20300000\t1879630\t1879080\t0",
                       eff_text(rows(snake, eff, t)), ship=True)
                confirm()
            elif kind == "academy_done":
                select("Academy 75")
                p.evaluate("()=>completePlan(s.plans.find(x=>x.name==='Academy 75'))")
                p.wait_for_timeout(150)
            elif kind == "packbuy":
                p.evaluate("()=>{s.packBuys.push({id:'pb-demo',t:new Date().toISOString(),pack:'station',n:1});save();render()}")
            elif kind == "event1":
                p.evaluate("t=>{s.events=s.events||[];s.events.push({id:'ev-1',at:t,text:'Allianz-Event: Belohnungen'});save()}",
                           t.isoformat())
            elif kind == "event2":
                p.evaluate("t=>{s.events.push({id:'ev-2',at:t,text:'Event-Woche Rare-Material'});save()}", t.isoformat())
            p.evaluate("()=>render()")
        at(NOW)
        p.evaluate("()=>{s.setupHide='forever';s.backup=Object.assign(s.backup||{},{lastAt:new Date(Date.now()-5*36e5).toISOString(),lastFile:'STFC_Planner_Backup_2026-11-27.json',lastWhere:'folder'});"
                   "s.share=Object.assign(s.share||{},{playerName:'Ben'});render()}")
        # ein älteres erreichtes Ziel dazu, damit „Treffsicherheit“ Kennzahlen zeigt (Ziel vor dem Beispielzeitraum)
        p.evaluate("()=>{s.goals.unshift({id:'goal-1790000000000',at:'2026-10-09T17:20:00.000Z',name:'Parsteel Warehouse 75',"
                   "since:'2026-09-14T08:00:00.000Z',eta:'2026-10-08T12:00:00.000Z',"
                   "fc:{start:Date.parse('2026-10-03T12:00:00Z'),mid:Date.parse('2026-10-06T12:00:00Z')}});save()}")
        state = json.loads(p.evaluate("()=>serializeState()"))
        b.close()
    if errs:
        print("Seitenfehler:", errs[:5])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(state['snapshots'])} Exporte, {len(state['plans'])} Pläne, "
          f"{len(state.get('goals', []))} erreichte Ziele")


if __name__ == "__main__":
    main()
