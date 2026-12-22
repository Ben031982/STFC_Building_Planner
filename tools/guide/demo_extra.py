#!/usr/bin/env python3
"""Ergänzt den Beispielstand um Shop-Datei, Multiphasic-Pakete und Fraktionsruf (ab 5.10).

    python tools/guide/demo_extra.py

Läuft nach tools/guide/demo.py. Die Shop- und Paketdaten in demo_shop.json sind Spieldaten
(Angebote im Shop, auf den Zeitraum des Beispiels verschoben); Credits und Fraktionsruf sind erfunden.
"""
import datetime as dt
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
STATE = ROOT / "docs" / "userguide" / "demo_state.json"
FIX = pathlib.Path(__file__).with_name("demo_shop.json")


def main():
    st = json.loads(STATE.read_text(encoding="utf-8"))
    fx = json.loads(FIX.read_text(encoding="utf-8"))
    st["shop"] = fx["shop"]
    st["mp"] = fx["mp"]
    st["mpOn"] = True
    st["repFaction"] = "rom"
    snaps = sorted(st["snapshots"], key=lambda x: x.get("exportedAt") or x.get("createdAt"))
    t0 = dt.datetime.fromisoformat(snaps[0]["createdAt"].replace("Z", "+00:00"))
    for sn in snaps:
        d = (dt.datetime.fromisoformat(sn["createdAt"].replace("Z", "+00:00")) - t0).total_seconds() / 86400
        # Romulaner: ca. 2,1 Mrd. pro Tag mit leichtem Anstieg; Föderation/Klingonen fast still
        sn["rep"] = {"fed": int(4.1e9 + d * 2e6), "kli": int(3.8e9 + d * 1.5e6),
                     "rom": int(61.5e9 + d * 2.1e9 + d * d * 8e6)}
        sn["mp"] = int(180000 + d * 9500)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{STATE.relative_to(ROOT)}: Shop ({len(st['shop']['groups'])} Gruppen), "
          f"{len(st['mp']['bundles'])} Multiphasic-Pakete, Fraktionsruf in {len(snaps)} Exporten")


if __name__ == "__main__":
    main()
