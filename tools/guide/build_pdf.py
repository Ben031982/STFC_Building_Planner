#!/usr/bin/env python3
"""Userguide als PDF bauen.

    python tools/guide/build_pdf.py          # beide Sprachen
    python tools/guide/build_pdf.py de       # nur Deutsch

Quelle: docs/userguide/<sprache>.html (nur der Inhalt, Kapitel als <section class="chapter"> mit <h2>),
Vorlage docs/userguide/guide.css, Bilder docs/userguide/img/<sprache>/ (tools/guide/shots.py).
Titelseite, Kapitelnummern und Inhaltsverzeichnis entstehen hier. Ergebnis im Hauptordner:
STFC_Planner_Userguide.pdf (Deutsch) und STFC_Planner_Userguide_EN.pdf (Englisch).
"""
import html as H
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "userguide"
VERSION = (ROOT / "src" / "VERSION").read_text().strip()
MAJOR_MINOR = ".".join(VERSION.split(".")[:2])
LANG = {
    "de": dict(out="STFC_Planner_Userguide.pdf", toc="Inhalt", guide="Userguide",
               sub="Was du brauchst, wie du es einmalig einrichtest und wie du den Planner danach Woche für Woche "
                   "mit Daten versorgst – für Gebäude und G7-Schiffe.",
               left="Für Star Trek Fleet Command · Daten aus next.spocks.club",
               right=f"Version {MAJOR_MINOR} · Dezember 2026", foot="Ben's G7 STFC Progress Planner · Userguide",
               note="Alle Bilder zeigen erfundene Beispieldaten."),
    "en": dict(out="STFC_Planner_Userguide_EN.pdf", toc="Contents", guide="User Guide",
               sub="What you need, how to set it up once, and how to feed the planner with data week by week – "
                   "for buildings and G7 ships.",
               left="For Star Trek Fleet Command · Data from next.spocks.club",
               right=f"Version {MAJOR_MINOR} · December 2026", foot="Ben's G7 STFC Progress Planner · User Guide",
               note="All pictures show made-up sample data."),
}
LOGO = ('<svg width="24mm" height="24mm" viewBox="0 0 42 42" aria-hidden="true"><path d="M21 2 L38 11.5 V30.5 L21 40 '
        'L4 30.5 V11.5 Z" fill="none" stroke="#4FD6FF" stroke-width="1.8"/><rect x="12" y="24" width="4.5" height="7" '
        'rx="1" fill="#4FD6FF"/><rect x="18.75" y="19" width="4.5" height="12" rx="1" fill="#4FD6FF"/><rect x="25.5" '
        'y="13" width="4.5" height="18" rx="1" fill="#FFB347"/></svg>')


def compose(lang):
    L = LANG[lang]
    body = re.sub(r"<!--.*?-->", "", (DOC / f"{lang}.html").read_text(encoding="utf-8"), flags=re.S)
    titles, n = [], 0

    def number(m):
        nonlocal n
        n += 1
        titles.append(H.unescape(re.sub(r"<[^>]+>", "", m.group(2))))
        return f'<h2{m.group(1)}><span class="no">{n}</span>{m.group(2)}</h2>'

    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", number, body, flags=re.S)
    toc = "".join(f"<li><span>{i}</span>{H.escape(t, quote=False)}</li>" for i, t in enumerate(titles, 1))
    cover = f"""<section class="cover">
  <svg class="hexbg" width="320mm" height="320mm" viewBox="0 0 42 42" aria-hidden="true"><path d="M21 2 L38 11.5 V30.5 L21 40 L4 30.5 V11.5 Z" fill="none" stroke="#4FD6FF" stroke-width=".5"/></svg>
  <div class="mark">{LOGO}<div class="wm"><span class="a">BEN'S G7</span><span class="b">STFC PROGRESS</span><span class="c">PLANNER</span></div></div>
  <h1>{L['guide']}</h1>
  <p class="sub">{L['sub']}</p>
  <div class="shot"><img src="img/{lang}/uebersicht.jpg" alt=""></div>
  <div class="meta"><span>{L['left']}</span><span>{L['right']}</span></div>
</section>"""
    toc_html = f'<section class="chapter"><h2 style="margin-bottom:4mm">{L["toc"]}</h2><ul class="toc">{toc}</ul>' \
               f'<p class="lead" style="margin-top:6mm;font-size:9.5pt">{L["note"]}</p></section>'
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{L['foot']} {MAJOR_MINOR}</title>
<link rel="stylesheet" href="guide.css"></head><body>{cover}{toc_html}{body}</body></html>"""


def main():
    langs = sys.argv[1:] or list(LANG)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for lang in langs:
            L = LANG[lang]
            src = DOC / f"_{lang}.html"
            src.write_text(compose(lang), encoding="utf-8")
            p = b.new_page()
            p.goto(src.as_uri())
            p.wait_for_load_state("networkidle")
            p.evaluate("document.fonts.ready")
            foot = ('<div style="width:100%;font:8px Helvetica,Arial,sans-serif;color:#6b7c8c;padding:0 17mm;'
                    f'display:flex;justify-content:space-between"><span>{L["foot"]}</span>'
                    '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
            out = ROOT / L["out"]
            p.pdf(path=str(out), format="A4", print_background=True, prefer_css_page_size=True,
                  display_header_footer=True, header_template="<span></span>", footer_template=foot)
            p.close()
            src.unlink()
            print(f"{out.name} gebaut")
        b.close()


if __name__ == "__main__":
    main()
