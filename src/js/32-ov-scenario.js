// ab 5.5.1: Szenario-Einstellung in der Übersicht – „Engpass rechnen mit“ Nur Einkommen / + Packs / + Multiphasics /
// + Packs & Multiphasics (Entscheidungen Ben, 19.12.2026). Wirkt nur auf die Übersicht (Engpass-Karte und Zeile unter
// dem Fertigdatum), gilt für alle Pläne. Das große Fertigdatum bleibt immer „nur Einkommen“.
// Die gewählte Quelle wird gespeichert (s.ovScen), Packs und Pulls starten bei jedem Öffnen bei 1 (nicht gespeichert).
// ovPacks, ovPulls und OV_SCEN stehen in 00-assets.js (render() läuft beim Start, bevor diese Datei geladen ist).
// ab 5.8: Die Leiste „Engpass rechnen mit“ entfällt (ersetzt durch die Auswahl unter Beschaffen) – immer „nur Einkommen“.
// ovCalc bleibt für die Fußzeile der Engpass-Karte („Mit 1 Pack“ / „Mit 1 Pull“).
function ovScen() {
  return "none";
}
// Höchstzahl Pulls aus dem Credit-Bestand (0: Multiphasics nicht nutzbar)
function ovMaxPulls() {
  if (!s.mp || !s.mp.bundles || !s.mp.bundles.length) return 0;
  const bal = mpBalance();
  if (bal.v == null) return 0;
  return Math.floor(bal.v / Math.max(...s.mp.bundles.map((b) => b.cost)));
}
function ovClampPacks(v) {
  return Math.min(99, Math.max(1, Math.floor(+v || 1)));
}
function ovClampPulls(v) {
  return Math.min(Math.max(1, ovMaxPulls()), Math.max(1, Math.floor(+v || 1)));
}
function ovNPack(n) {
  return _t(n === 1 ? "ov.n_pack1" : "ov.n_pack", { n: fx(n) });
}
function ovNPull(n) {
  return _t(n === 1 ? "ov.n_pull1" : "ov.n_pull", { n: fx(n) });
}
function ovGain(g) {
  return g <= 0 ? _t("ov.g_same") : _t(g === 1 ? "ov.g1" : "ov.g", { n: fx(g) });
}
// Szenario rechnen: erst Packs (sofort), dann verteilen sich die Pulls Pull für Pull auf das, was danach noch fehlt.
// Die Multiphasics gehen als einmaliger Zuwachs in die bestehende Was-wäre-wenn-Rechnung (gleiche Logik wie „Mit 1 Pack“).
function ovCalc(p, scen, nPacks, nPulls) {
  if (!p || !p.hasPlanData || scen === "none") return null;
  const usePk = (scen === "pack" || scen === "both") && !packEmptyFor(p),
    maxP = ovMaxPulls(),
    useMp = (scen === "mp" || scen === "both") && maxP > 0;
  if (!usePk && !useMp) return null;
  const fc = planForecast(p);
  if (!fc) return null;
  const pack = planPack(p),
    amt = (m) => (usePk ? nPacks * (+((pack && pack.contents && pack.contents[m]) || {}).amount || 0) : 0),
    bonus = {};
  let pulls = 0,
    want = 0;
  if (useMp) {
    want = Math.min(nPulls, maxP);
    const rel = fc.res.filter((x) => !x.common && x.miss > 0),
      useDays = rel.length > 0 && rel.every((x) => x.st.n >= FC_MIN && x.st.real > 0),
      mats = rel.map((x) => ({ m: x.m, miss: Math.max(0, x.miss - amt(x.m)), w: useDays ? 1 / x.st.real : 1 / x.miss }));
    const a = mpAllocate(mats, s.mp.bundles, want);
    pulls = a.pulls;
    mats.forEach((x, i) => {
      const got = x.miss - a.rem[i];
      if (got > 0) bonus[x.m] = got;
    });
  }
  const w = wifCalc(p, { now: usePk ? nPacks : 0, week: 0, pct: 0, bonus });
  if (!w || w.base.real.d == null || w.scen.real.d == null) return null;
  const day = (d) => new Date(w.start + d * 864e5).setHours(0, 0, 0, 0);
  const pk = ovNPack(nPacks),
    pu = ovNPull(pulls),
    lab = usePk && useMp ? _t("ov.l_both", { p: pk, u: pu }) : usePk ? _t("ov.l_pack", { p: pk }) : _t("ov.l_mp", { u: pu });
  return {
    w,
    usePk,
    useMp,
    pulls,
    unused: useMp && pulls < want,
    gain: Math.round((day(w.base.real.d) - day(w.scen.real.d)) / 864e5),
    d: w.scen.real.d,
    when: w.scen.real.d === 0 ? _t("common.gedeckt") : fcDate(w.start, w.scen.real.d),
    driver: w.scen.real.driver,
    lab,
    days: (m) => {
      const r = w.rows.find((x) => x.m === m);
      return r ? r.scen.real : null;
    },
  };
}
// Leiste über den Karten
function renderOvScen(p) {
  const el = $("ovScen");
  if (!el) return;
  const sc = ovScen(),
    maxP = ovMaxPulls(),
    noPk = !p || packEmptyFor(p),
    noMp = maxP === 0,
    pack = p ? planPack(p) : null,
    price = (pack && +pack.priceEUR) || 100;
  ovPulls = ovClampPulls(ovPulls);
  const btn = (k) => {
    const off = (k === "pack" && noPk) || (k === "mp" && noMp) || (k === "both" && (noPk || noMp)),
      tip = off ? (k === "pack" ? _t("ov.pack_off") : k === "mp" ? _t("ov.mp_off") : noPk ? _t("ov.pack_off") : _t("ov.mp_off")) : "";
    return `<button data-s="${k}" class="${sc === k ? "on" : ""}"${off ? ` disabled title="${escAttr(tip)}"` : ""}>${{ none: _t("ov.none"), pack: _t("ov.pack"), mp: _t("ov.mp"), both: _t("ov.both") }[k]}</button>`;
  };
  const step = (id, lbl, v, tip, show) =>
    show
      ? `<span class="ovStep" title="${escAttr(tip)}"><span>${lbl}</span><button data-st="${id}" data-d="-1" aria-label="−">−</button><input id="${id}" type="number" min="1" step="1" value="${v}" inputmode="numeric" aria-label="${escAttr(lbl)}"><button data-st="${id}" data-d="1" aria-label="+">+</button></span>`
      : "";
  el.innerHTML =
    `<span class="ovLbl">${_t("ov.lbl")}</span><span class="ovSeg">${OV_SCEN.map(btn).join("")}</span>` +
    step("ovPk", _t("ov.packs"), ovPacks, _t("ov.packs_tip", { e: fx(ovPacks * price) }), (sc === "pack" || sc === "both") && !noPk) +
    step("ovPu", _t("ov.pulls"), ovPulls, _t("ov.pulls_tip", { c: fx(ovPulls * 500), m: fx(maxP) }), (sc === "mp" || sc === "both") && !noMp) +
    `<span class="termInfo ovInfo" tabindex="0" title="${escAttr(_t("ov.info"))}">i</span>`;
  el.querySelectorAll(".ovSeg button").forEach(
    (b) =>
      (b.onclick = () => {
        s.ovScen = b.dataset.s;
        persist();
        ovRefresh(true);
      }),
  );
  el.querySelectorAll("[data-st]").forEach(
    (b) =>
      (b.onclick = () => {
        if (b.dataset.st === "ovPk") ovPacks = ovClampPacks(ovPacks + +b.dataset.d);
        else ovPulls = ovClampPulls(ovPulls + +b.dataset.d);
        ovRefresh();
      }),
  );
  for (const id of ["ovPk", "ovPu"]) {
    const inp = $(id);
    if (!inp) continue;
    const set = (v) => (id === "ovPk" ? (ovPacks = ovClampPacks(v)) : (ovPulls = ovClampPulls(v)));
    inp.oninput = () => {
      if (inp.value === "") return;
      set(inp.value);
      ovRefresh();
    };
    inp.onchange = () => {
      set(inp.value);
      ovRefresh();
    };
  }
}
// nur die betroffenen Teile neu zeichnen. Die Leiste selbst wird nur beim Wechsel der Quelle neu gebaut, sonst gingen
// Fokus und Eingabe verloren (z. B. wenn man vom Pack-Feld ins Pull-Feld klickt).
function ovRefresh(full) {
  const p = activePlan();
  if (full) renderOvScen(p);
  else {
    const pack = p ? planPack(p) : null;
    for (const [id, v] of [
      ["ovPk", ovPacks],
      ["ovPu", ovPulls],
    ]) {
      const inp = $(id);
      if (inp && document.activeElement !== inp) inp.value = v;
    }
    const tp = $("ovPk") && $("ovPk").closest(".ovStep"),
      tu = $("ovPu") && $("ovPu").closest(".ovStep");
    if (tp) tp.title = _t("ov.packs_tip", { e: fx(ovPacks * ((pack && +pack.priceEUR) || 100)) });
    if (tu) tu.title = _t("ov.pulls_tip", { c: fx(ovPulls * 500), m: fx(ovMaxPulls()) });
  }
  renderBottleneckCard(p);
  renderOvEta(p);
  renderMpHero(p);
}
// Zeile unter dem großen Fertigdatum
function renderOvEta(p) {
  const el = $("etaScen");
  if (!el) return;
  const c = ovCalc(p, ovScen(), ovPacks, ovPulls);
  el.hidden = !c;
  el.innerHTML = c ? _t("ov.eta", { l: escAttr(c.lab), d: c.when, g: ovGain(c.gain) }) : "";
}
// Karte „Multiphasics bis zum Ziel“
function renderMpHero(p) {
  // ab 5.10: die Kurzzeile „Bis zum Ziel“ immer danach neu bauen – vorher fehlte das bei „keine nötig“ & Co.,
  // dann blieb nach einem Planwechsel der Pull-Wert des vorigen Plans stehen
  renderMpHero0(p);
  if (typeof renderHeroGet === "function") renderHeroGet();
}
function renderMpHero0(p) {
  const v = $("mpHeroValue"),
    d = $("mpHeroDetail");
  if (!v) return;
  $("mpHeroCard").classList.toggle("sel", ovScen() === "mp" || ovScen() === "both");
  const pkCard = $("packsValue") && $("packsValue").closest(".stat");
  if (pkCard) pkCard.classList.toggle("sel", ovScen() === "pack" || ovScen() === "both");
  if (!s.mp || !s.mp.bundles || !s.mp.bundles.length) {
    v.textContent = "–";
    d.textContent = _t("mpc.keine_pakete");
    return;
  }
  const c = p && p.hasPlanData ? mpCalc(p) : null;
  if (!c) {
    v.textContent = "–";
    d.textContent = _t("mpc.erst_aktiv");
    return;
  }
  if (c.none) {
    v.textContent = _t("dash.keine_noetig");
    d.textContent = _t("dash.alle_relevanten");
    return;
  }
  if (c.noPack) {
    v.textContent = "–";
    d.textContent = _t("mpc.nichts", { list: c.notInPack.join(", ") });
    return;
  }
  v.textContent = c.full.ok ? ovNPull(c.full.pulls) : _t("mpc.nicht_deckbar");
  const names = c.full.alloc
      .slice()
      .sort((a, b) => b.n - a.n)
      .map((x) => x.b.name)
      .join(", "),
    gain = c.useDays && c.d1 != null ? Math.round((mpDays(c.fc.base, c.d0) - mpDays(c.fc.base, c.d1)) / 864e5) : null;
  d.textContent =
    (c.full.ok ? _t("mpc.credits", { c: fx(c.full.credits), list: names }) : "") +
    (c.bal.v == null
      ? (c.full.ok ? " · " : "") + (c.bal.old ? _t("mpc.bestand_alt") : _t("mp.bestand_fehlt"))
      : (c.full.ok ? " · " : "") +
        _t(gain != null ? "mpc.reicht" : "mpc.reicht_kurz", { b: fx(c.budget), g: gain != null ? ovGain(gain) : "" })) +
    (c.notInPack.length ? " · " + _t("mpc.ohne", { list: c.notInPack.join(", ") }) : "");
}
