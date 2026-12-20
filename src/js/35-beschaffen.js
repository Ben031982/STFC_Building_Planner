// ab 5.8: Seite „Beschaffen“ – Auswahl aus eigenen Pulls, Packs und Shop-Angeboten mit live gerechneter Wirkung,
// darunter der Katalog: Angebote nach Tagen sortiert, die sie allein bringen, gleiche Wirkung zusammengefasst,
// unter der Schwelle eingeklappt (Entscheidungen Ben, 19.12.2026).
// Die Auswahl startet bei jedem Öffnen leer und wird nicht gespeichert. Gerechnet wird wie im Shop bisher:
// erst die direkten Inhalte, dann die Pulls (eigene + Credits aus den Paketen) Pull für Pull auf den größten Engpass.
// Achtung: renderGet() kann laufen, bevor diese Datei ausgeführt ist (33-shop zeichnet beim Laden) – Zustand daher mit var.
var getSel = { pulls: 0, packs: 0, offers: [], chains: {} },
  getThr = 1,
  getOpen = {};

function getCost() {
  return s.mp && s.mp.bundles && s.mp.bundles.length ? Math.max(...s.mp.bundles.map((b) => b.cost)) : 500;
}
function getBudget() {
  return typeof ovMaxPulls === "function" ? ovMaxPulls() : 0;
}
function getSelEmpty(sel) {
  sel = sel || getSel;
  return !sel.pulls && !sel.packs && !sel.offers.length && !Object.values(sel.chains).some((k) => k > 0);
}
function getPkg(id) {
  return s.shop ? shopPkgs(s.shop).find((q) => q.id === id) || null : null;
}
// Abgelaufenes fliegt aus der Auswahl, Ketten nur bis zur letzten erreichbaren Stufe
function getClean() {
  getSel.offers = getSel.offers.filter((id) => shopBuyable(getPkg(id)));
  const ch = shopChains();
  for (const id of Object.keys(getSel.chains)) {
    const c = ch.find((x) => x.id === id),
      mx = c ? shopChainMax(c) : 0;
    if (!mx || !(getSel.chains[id] > 0)) delete getSel.chains[id];
    else getSel.chains[id] = Math.min(getSel.chains[id], mx);
  }
  getSel.pulls = Math.max(0, Math.min(getSel.pulls, getBudget()));
  getSel.packs = Math.max(0, Math.min(getSel.packs, 99));
}

// Wirkung einer Auswahl für Plan p (ctx aus shopCtx)
function getCalc(p, ctx, sel) {
  const give = {},
    add = (g, k) => {
      for (const [m, q] of Object.entries(g)) give[m] = (give[m] || 0) + q * k;
    };
  let credits = 0,
    eur = 0,
    eurOpen = 0,
    paid = 0;
  const pack = planPack(p);
  if (sel.packs && pack && !packEmptyFor(p)) {
    for (const [m, c] of Object.entries(pack.contents || {})) give[m] = (give[m] || 0) + (+(c && c.amount) || 0) * sel.packs;
    eur += sel.packs * ((pack && +pack.priceEUR) || 100);
    paid += sel.packs;
  }
  for (const id of sel.offers) {
    const q = getPkg(id);
    if (!shopBuyable(q)) continue;
    const g = shopGive(q);
    add(g.give, 1);
    credits += g.mp;
    if (q.pa === "echtgeld") {
      paid++;
      const e = shopEurNum(q.eur);
      e != null ? (eur += e) : eurOpen++;
    }
  }
  const ch = shopChains();
  for (const [id, k] of Object.entries(sel.chains)) {
    const c = ch.find((x) => x.id === id);
    if (!c || !(k > 0)) continue;
    const cc = shopChainCum(c, k);
    add(cc.give, 1);
    credits += cc.mp;
    paid += cc.paid;
    eur += cc.eur;
    eurOpen += cc.eurOpen;
  }
  const cost = getCost(),
    offerPulls = ctx.mpOk && s.shopMp !== false ? Math.floor(credits / cost) : 0,
    own = ctx.mpOk ? sel.pulls : 0,
    core = ctx.res.filter((x) => !x.common),
    mats = core
      .map((x) => ({ m: x.m, miss: x.miss - (give[x.m] || 0), rate: x.rate }))
      .filter((x) => x.miss > 0)
      .map((x) => ({ m: x.m, miss: x.miss, w: ctx.useDays ? 1 / x.rate : 1 / x.miss }));
  const extra = {},
    alloc = [];
  let used = 0;
  if (ctx.mpOk && mats.length && own + offerPulls > 0) {
    const a = mpAllocate(mats, s.mp.bundles, own + offerPulls);
    used = a.pulls;
    a.use.forEach((c, j) => {
      if (!c) return;
      alloc.push({ name: s.mp.bundles[j].name, n: c });
      for (const [m, q] of Object.entries(s.mp.bundles[j].give)) extra[m] = (extra[m] || 0) + q * c;
    });
    alloc.sort((x, y) => y.n - x.n);
  }
  const rows = core.map((x) => {
    const g = (give[x.m] || 0) + (extra[x.m] || 0);
    return { m: x.m, miss: x.miss, g, rest: Math.max(0, x.miss - g), cov: Math.min(g, x.miss) / x.miss, rate: x.rate };
  });
  const out = { rows, alloc, eur, eurOpen, paid, used, offerPulls, ownUsed: Math.max(0, used - offerPulls), own, credits };
  const bt = rows.find((r) => r.m === ctx.bott);
  out.pct = bt ? bt.cov : 0;
  if (ctx.useDays && rows.length) {
    out.d0 = Math.max(...rows.map((r) => r.miss / r.rate));
    out.d1 = Math.max(0, ...rows.map((r) => r.rest / r.rate));
    out.gain = out.d0 - out.d1;
  } else out.gain = null;
  out.full = rows.length > 0 && rows.every((r) => r.rest <= 0);
  return out;
}
function getEmptySel() {
  return { pulls: 0, packs: 0, offers: [], chains: {} };
}
// Wert eines Angebots allein: Tage früher (mit Prognose) oder Anteil am Engpass
function getVal(e, ctx) {
  return ctx.useDays ? e.gain || 0 : e.pct;
}
// gleiche Wirkung = gleiche Tage (0,1) und gleicher Anteil am Engpass (0,1 %)
function getKey(e, ctx) {
  return (ctx.useDays ? Math.round((e.gain || 0) * 10) : "") + "|" + Math.round(e.pct * 1000);
}
function getValTxt(v, ctx) {
  return ctx.useDays ? _t("get.n_tage", { n: getF1(v) }) : shopPct(v);
}
function getF1(v) {
  return (Math.round(v * 10) / 10).toLocaleString(LOC(), { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}
// Kettenstufen, an denen sich für den Plan etwas ändert (wie bisher in der Rangliste zusammengelegt)
function getChainStages(c, p, ctx) {
  const mx = shopChainMax(c),
    out = [];
  let last = null;
  for (let k = 1; k <= mx; k++) {
    const cc = shopChainCum(c, k),
      key = ctx && ctx.res.length ? getKey(getCalc(p, ctx, { ...getEmptySel(), chains: { [c.id]: k } }), ctx) : String(cc.paid);
    // Stufen, die für den Plan nichts dazubringen (gleicher Wert, nur teurer oder Gratis-Splitter), werden übersprungen
    if (key === last) continue;
    last = key;
    out.push(k);
  }
  return out;
}

// ---------- Darstellung ----------
function getPlanSelect(p) {
  const sel = $("getPlan");
  sel.innerHTML = s.plans
    .map((x) => {
      const st = calcPlanStatus(x);
      return `<option value="${shopEsc(x.id)}">${shopEsc(x.name)}${st !== "active" ? " – " + shopEsc(statusLabel(st)) : ""}</option>`;
    })
    .join("");
  sel.value = p ? p.id : "";
  sel.disabled = !s.plans.length;
}
// ab 5.10: Restzeit nur unter 24 Stunden hervorheben
function getSoon(bis) {
  return bis && new Date(bis) - shopNow() < 864e5 ? " soon" : "";
}
function getTopHtml(p, ctx) {
  if (!p) return [`<span class="muted">${_t("dash.keine_plaene")}</span>`, ""];
  if (!ctx) return [`<span class="muted">${_t("shop.kein_plan", { name: shopEsc(p.name) })}</span>`, ""];
  if (!ctx.res.length) return [`<span>${_t("shop.nichts_offen", { name: shopEsc(p.name) })}</span>`, ""];
  // ab 5.10: Latinum-Materialien als ein gedämpfter Hinweis am Ende statt einzeln mit „(per Latinum, zählt nicht)“
  const lat = ctx.res.filter((x) => x.common);
  const miss =
    `<span class="muted">${_t("get.fehlt_noch")}</span>` +
    ctx.res
      .filter((x) => !x.common)
      .map(
        (x) =>
          `<span class="${x.m === ctx.bott ? "getBn" : ""}">${shopEsc(shopMatName(x.m))} ${fmt(x.miss)}${x.m === ctx.bott ? " · " + _t("get.engpass") : ""}</span>`,
      )
      .join("") +
    (lat.length
      ? `<span class="muted shSmall getLat">${_t("get.latinum_note", { l: lat.map((x) => shopEsc(shopMatName(x.m)) + " " + fmt(x.miss)).join(", ") })}</span>`
      : "");
  const fc = planForecast(p),
    e0 = getCalc(p, ctx, getEmptySel());
  const eta =
    ctx.useDays && fc
      ? `<span class="getEtaLab">${_t("get.fertig_einkommen")}</span><b>${fcDate(fc.base, e0.d0)}</b><span class="muted shSmall">${_t("get.in_tagen", { n: Math.ceil(e0.d0) })}</span>`
      : `<span class="muted shSmall">${_t("common.zu_wenig_daten")}</span>`;
  return [miss, eta];
}
function getSelHtml(p, ctx) {
  const budget = getBudget(),
    pack = p ? planPack(p) : null,
    noPack = !p || packEmptyFor(p),
    price = (pack && +pack.priceEUR) || 100;
  const pc = p && p.hasPlanData ? packCalc(p) : null,
    mc = p && p.hasPlanData && typeof mpCalc === "function" ? mpCalc(p) : null;
  const step = (k, v, max, lbl) =>
    `<span class="getStep"><button class="btn" type="button" data-gst="${k}:-${k === "pulls" ? 50 : 1}" aria-label="${_t("get.weniger_btn")}">−</button>` +
    `<input id="get_${k}" type="number" min="0" max="${max}" step="1" value="${v}" inputmode="numeric" aria-label="${shopEsc(lbl)}">` +
    `<button class="btn" type="button" data-gst="${k}:${k === "pulls" ? 50 : 1}" aria-label="${_t("get.mehr_btn")}">+</button></span>`;
  let h = "";
  // Multiphasics
  h +=
    `<div class="getRow"><span class="getLab">${_t("get.mp")}</span>` +
    (budget > 0
      ? `<span class="getCtl">${step("pulls", getSel.pulls, budget, _t("get.mp"))}<button class="btn" type="button" data-gst="pulls:max">${_t("get.alle", { n: fx(budget) })}</button></span>`
      : `<span class="getCtl muted shSmall">${_t("get.mp_aus")}</span>`) +
    `<span class="getInfo muted shSmall">${budget > 0 ? _t("get.bestand", { c: fx(mpBalance().v || 0), n: fx(budget) }) : ""}` +
    (mc && mc.full && mc.full.ok
      ? `<br>${_t("get.allein_pulls", { n: fx(mc.full.pulls) })}${mc.full.pulls > budget ? ` <span class="shAm">${_t("get.reicht_nicht")}</span>` : ""}` +
        `<br>${escAttr(mc.full.alloc.slice().sort((x, y) => y.n - x.n).map((x) => fx(x.n) + "× " + x.b.name).join(", "))}`
      : "") +
    `</span></div>`;
  // Pack
  h +=
    `<div class="getRow"><span class="getLab">${shopEsc(pack && pack.name ? pack.name : _t("common.stationspack"))}</span>` +
    (noPack
      ? `<span class="getCtl muted shSmall">${_t("get.pack_leer")}</span>`
      : `<span class="getCtl">${step("packs", getSel.packs, 99, _t("get.packs"))}</span>`) +
    `<span class="getInfo muted shSmall">${noPack ? "" : _t("get.je_pack", { e: fx(price) })}` +
    (pc && pc.total ? `<br>${_t("get.allein_packs", { n: fx(pc.total), e: fx(pc.total * price) })}` : "") +
    `</span></div>`;
  // gewählte Angebote und Ketten
  for (const id of getSel.offers) {
    const q = getPkg(id);
    if (!q) continue;
    h +=
      `<div class="getRow"><span class="getLab">${shopEsc(q.n || _t("shop.name_offen"))} <span class="shLeft${getSoon(q.bis)}" data-bis="${shopEsc(q.bis)}">${shopLeft(q.bis)}</span></span>` +
      `<span class="getCtl"><button class="getX" type="button" data-grm="${shopEsc(id)}" aria-label="${_t("get.entfernen")}">✕</button></span>` +
      `<span class="getInfo muted shSmall">${_t("get.angebot")} · ${q.pa === "echtgeld" ? (q.eur ? shopEsc(q.eur) + " €" : _t("shop.eur_offen")) : _t("shop.gratis")}${shopGive(q).mp ? " · " + _t("shop.n_credits", { n: fmt(shopGive(q).mp) }) : ""}</span></div>`;
  }
  const ch = shopChains();
  for (const [id, k] of Object.entries(getSel.chains)) {
    const c = ch.find((x) => x.id === id);
    if (!c) continue;
    const st = getChainStages(c, p, ctx);
    if (!st.includes(k)) st.push(k), st.sort((a, b) => a - b);
    const cc = shopChainCum(c, k);
    h +=
      `<div class="getRow"><span class="getLab">${shopEsc(c.name)}${c.bis ? ` <span class="shLeft${getSoon(c.bis)}" data-bis="${shopEsc(c.bis)}">${shopLeft(c.bis)}</span>` : ""}</span>` +
      `<span class="getCtl">${_t("get.bis_stufe")} <select data-gch="${shopEsc(id)}">${st.map((x) => `<option value="${x}"${x === k ? " selected" : ""}>${x}</option>`).join("")}</select>` +
      `<button class="getX" type="button" data-grm="chain:${shopEsc(id)}" aria-label="${_t("get.entfernen")}">✕</button></span>` +
      `<span class="getInfo muted shSmall">${_t("get.kette")} · ${_t("shop.n_echtgeld", { n: cc.paid })}</span></div>`;
  }
  if (!getSel.offers.length && !Object.keys(getSel.chains).length && s.shop && shopPkgs(s.shop).length) h += `<div class="getNone muted">${_t("get.leer")}</div>`;
  return h;
}
function getEffHtml(p, ctx) {
  if (getSelEmpty()) return `<span class="muted">${_t("get.eff_leer")}</span>`;
  if (!ctx || !ctx.res.length) return `<span class="muted">${ctx ? _t("shop.nichts_offen", { name: shopEsc(p.name) }) : _t("shop.kein_plan", { name: shopEsc(p ? p.name : "") })}</span>`;
  const e = getCalc(p, ctx, getSel),
    fc = planForecast(p);
  // ab 5.10: drei Kennzahlen mit Unterzeile; ohne bekannten Preis „Preis unbekannt“ statt „0 €“
  const cost = e.eur ? fx(Math.round(e.eur)) + " €" : e.eurOpen ? _t("get.preis_unbekannt") : "0 €",
    costCls = !e.eur && e.eurOpen ? "unk" : "",
    costSub = e.eurOpen ? (e.eur ? "+ " : "") + _t("get.ohne_preis", { n: e.eurOpen }) : "";
  const k1 = ctx.useDays
    ? `<div><span>${_t("get.fertig_mit")}</span><b class="${e.gain > 0.05 ? "green" : ""}">≈ ${e.d1 <= 0 ? _t("get.sofort") : fcDate(fc.base, e.d1)}</b><small>${_t("get.statt", { d: fcDate(fc.base, e.d0) })}</small></div>` +
      `<div><span>${_t("get.gewinn")}</span><b class="${e.gain > 0.05 ? "green" : ""}">${e.gain > 0.05 ? _t("get.tage_frueher", { n: getF1(e.gain) }) : _t("get.unveraendert")}</b><small>${_t("get.ggu_einkommen")}</small></div>`
    : `<div><span>${_t("get.engpass")}</span><b>${_t("get.engpass_gedeckt", { m: shopEsc(shopMatName(ctx.bott || "")), p: shopPct(e.pct) })}</b><small>&nbsp;</small></div><div><span>${_t("get.gewinn")}</span><b class="unk">${_t("common.zu_wenig_daten")}</b><small>&nbsp;</small></div>`;
  return (
    `<div class="getKpi">${k1}<div><span>${_t("get.kosten")}</span><b class="${costCls}">${cost}</b><small>${costSub || "&nbsp;"}</small></div></div>` +
    (e.rows.every((r) => !(r.rest > 0))
      ? `<div class="getMats"><span class="green">✓ ${_t("get.alles_gedeckt")}</span></div>`
      : `<div class="getMats"><span class="muted">${_t("get.fehlt_danach")}</span>` +
        e.rows.map((r) => (r.rest > 0 ? `<span>${shopEsc(shopMatName(r.m))} ${fmt(r.rest)}</span>` : `<span class="green">${_t("get.gedeckt", { m: shopEsc(shopMatName(r.m)) })}</span>`)).join("") +
        `</div>`) +
    (e.used || e.own
      ? `<div class="muted shSmall">${_t("get.pulls_info", { u: fx(e.used), o: fx(e.ownUsed), x: e.offerPulls ? _t("get.pulls_pakete", { n: fx(Math.min(e.offerPulls, e.used)) }) : "" })}${e.own > e.ownUsed ? _t("get.pulls_rest", { n: fx(e.own - e.ownUsed) }) : ""}.` +
        (e.alloc.length ? `<br>${_t("get.pulls_pakete_liste", { l: e.alloc.map((x) => fx(x.n) + "× " + escAttr(x.name)).join(", ") })}` : "") +
        `</div>`
      : "")
  );
}
function getCatHtml(p, ctx) {
  if (!s.shop || !shopPkgs(s.shop).length) return "";
  const all = shopPkgs(s.shop),
    buy = all.filter((q) => !q.k && shopBuyable(q)),
    gone = all.filter((q) => !q.k && !shopBuyable(q)),
    chosen = new Set(getSel.offers),
    any = !getSelEmpty(),
    base = ctx && ctx.res.length && any ? getVal(getCalc(p, ctx, getSel), ctx) : 0;
  const can = !!(ctx && ctx.res.length);
  const info = (q) =>
    `${q.pa === "echtgeld" ? (q.eur ? _t("shop.eur_gesehen", { e: shopEsc(q.eur) + " €" }) : _t("shop.eur_offen")) : _t("shop.gratis")}${shopGive(q).mp ? " · " + _t("shop.n_credits", { n: fmt(shopGive(q).mp) }) : ""}`;
  const row = (q, v) => {
    const isIn = chosen.has(q.id),
      more = can && any && !isIn ? getVal(getCalc(p, ctx, { ...getSel, offers: [...getSel.offers, q.id] }), ctx) - base : null;
    return (
      `<div class="getO${isIn ? " sel" : ""}"><div class="getOn"><b>${q.n ? shopEsc(q.n) : `<span class="shOpen">${_t("shop.name_offen")}</span>`}${isIn ? `<span class="getTagIn">${_t("get.in_auswahl")}</span>` : ""}</b><small>${info(q)}</small>` +
      `<details class="getInh"><summary>${_t("get.inhalt")}</summary>${shopItemsHtml(q, new Set(ctx ? ctx.res.map((x) => x.m) : []))}</details></div>` +
      `<div class="getOd">${v != null ? `<b>${getValTxt(v, ctx)}</b>` : ""}${more != null ? `<small>${_t("get.zusaetzlich", { v: ctx.useDays ? getF1(Math.max(0, more)) + " T" : shopPct(Math.max(0, more)) })}</small>` : isIn ? `<small>${_t("get.in_auswahl_kurz")}</small>` : ""}</div>` +
      `<span class="shLeft${getSoon(q.bis)}" data-bis="${shopEsc(q.bis)}">${shopLeft(q.bis)}</span>` +
      `<button class="getAdd" type="button" data-gadd="${shopEsc(q.id)}"${isIn ? " disabled" : ""} aria-label="${shopEsc(_t("get.zur_auswahl", { n: q.n || "" }))}">${isIn ? "✓" : "+"}</button></div>`
    );
  };
  let h = "";
  // Ketten zuerst (kumuliert)
  for (const c of shopChains()) {
    const mx = shopChainMax(c);
    if (!mx) continue;
    const st = getChainStages(c, p, ctx),
      cg = shopChainCum(c, st[st.length - 1]),
      vals = can ? st.map((k) => getVal(getCalc(p, ctx, { ...getEmptySel(), chains: { [c.id]: k } }), ctx)) : null,
      isIn = getSel.chains[c.id] > 0;
    // Inhalt je Stufe (ab 5.9): auch Stufen ohne Wirkung für den Plan, ausgegraut mit Grund
    const need = new Set(ctx ? ctx.res.map((x) => x.m) : []),
      stagesHtml = c.st
        .map((x, i) => {
          const q = x.p,
            reach = i < mx,
            useful = st.includes(x.st);
          const why = !q ? _t("shop.fehlt_in_datei") : !reach ? (shopExp(q.bis) ? _t("shop.abgelaufen") : _t("shop.nicht_erreichbar")) : !useful && can ? _t("get.stufe_ohne") : "";
          return (
            `<div class="getStage${why ? " off" : ""}"><div><b>${_t("shop.stufe_n", { n: x.st })}</b> · ` +
            (q ? (q.pa === "echtgeld" ? (q.eur ? shopEsc(q.eur) + " €" : _t("shop.eur_offen")) : _t("shop.gratis")) + (q.n ? " · " + shopEsc(q.n) : "") : "") +
            (why ? ` <span class="muted">– ${why}</span>` : "") +
            `</div>${q ? shopItemsHtml(q, need) : ""}</div>`
          );
        })
        .join("");
    h +=
      `<div class="getO getChain${isIn ? " sel" : ""}"><div class="getOn"><b>${shopEsc(c.name)} <span class="muted">(${_t("get.kette")})</span>${isIn ? `<span class="getTagIn">${_t("get.in_auswahl")}</span>` : ""}</b><small>${_t("get.kette_info", { p: cg.paid })}${c.nameOpen ? ` · <span class="shOpen">${_t("shop.name_offen")}</span>` : ""}</small>` +
      `<details class="getInh"><summary>${_t("get.inhalt_stufen")}</summary>${stagesHtml}</details></div>` +
      `<div class="getOd">${vals ? `<b>${vals.map((v) => (ctx.useDays ? getF1(v) : shopPct(v))).join(" / ")}${ctx.useDays ? " T" : ""}</b>` : ""}<small>${_t("get.kette_stufen", { l: st.join(" / ") })}</small></div>` +
      `<span class="shLeft${getSoon(c.bis)}" ${c.bis ? `data-bis="${shopEsc(c.bis)}"` : ""}>${c.bis ? shopLeft(c.bis) : ""}</span>` +
      `<button class="getAdd" type="button" data-gadd="chain:${shopEsc(c.id)}"${isIn ? " disabled" : ""} aria-label="${shopEsc(_t("get.zur_auswahl", { n: c.name }))}">${isIn ? "✓" : "+"}</button></div>`;
  }
  // Einzelangebote: nach Wert allein gruppiert
  const items = buy.map((q) => {
    const e = can ? getCalc(p, ctx, { ...getEmptySel(), offers: [q.id] }) : null;
    return { q, e, v: e ? getVal(e, ctx) : null };
  });
  const groups = [];
  if (can) {
    const m = new Map();
    for (const it of items) {
      const key = getKey(it.e, ctx);
      if (!m.has(key)) m.set(key, { k: ctx.useDays ? Math.round(it.v * 10) / 10 : it.v, pct: it.e.pct, items: [] });
      m.get(key).items.push(it);
    }
    groups.push(...[...m.values()].sort((a, b) => b.k - a.k || b.pct - a.pct));
  } else groups.push(...items.sort((a, b) => a.q.so - b.q.so).map((it) => ({ k: null, items: [it] })));
  const thr = can && ctx.useDays ? getThr : 0,
    lowKey = (g) => g.k != null && (ctx.useDays ? g.k < thr || g.k <= 0 : g.k <= 0);
  const grp = (g) => {
    if (g.items.length === 1) return row(g.items[0].q, g.items[0].v);
    const key = "g" + g.k + "_" + Math.round(g.pct * 1000),
      nIn = g.items.filter((x) => chosen.has(x.q.id)).length,
      bis = g.items.map((x) => x.q.bis).sort()[0];
    return (
      `<div class="getO getGrp"><div class="getOn"><b>${_t("get.n_aehnliche", { n: g.items.length })}</b><small>${shopEsc(g.items.slice(0, 2).map((x) => x.q.n).join(", "))}${g.items.length > 2 ? " …" : ""}${nIn ? " · " + _t("get.n_gewaehlt", { n: nIn }) : ""}</small></div>` +
      `<div class="getOd"><b>${_t("get.je", { v: getValTxt(g.k, ctx) })}</b><small>${_t("get.einzeln")}</small></div>` +
      `<span class="shLeft${getSoon(bis)}" data-bis="${shopEsc(bis)}">${shopLeft(bis)}</span><span></span></div>` +
      `<details class="getSub" data-gopen="${key}"${getOpen[key] ? " open" : ""}><summary>${_t("get.n_anzeigen", { n: g.items.length })}</summary>${g.items.map((x) => row(x.q, x.v)).join("")}</details>`
    );
  };
  const vis = groups.filter((g) => !lowKey(g)),
    low = groups.filter(lowKey);
  h += vis.map(grp).join("");
  if (low.length) {
    const n = low.reduce((a, g) => a + g.items.length, 0);
    h += `<details class="getSub getLow" data-gopen="low"${getOpen.low ? " open" : ""}><summary>${thr > 0 ? _t("get.weniger", { n, t: _t(thr === 1 ? "get.thr1" : "get.thr3") }) : _t("get.ohne_wirkung", { n })}</summary>${low.map(grp).join("")}</details>`;
  }
  const goneCh = shopChains().filter((c) => !shopChainMax(c));
  if (gone.length || goneCh.length)
    h += `<details class="getSub getGone"><summary>${_t("get.weg", { n: gone.length + goneCh.length })}</summary><ul class="getGoneL">${gone
      .map((q) => `<li>${q.n ? shopEsc(q.n) : _t("shop.name_offen")} – ${q.show === false ? _t("shop.nicht_angezeigt") : _t("shop.abgelaufen")}</li>`)
      .concat(goneCh.map((c) => `<li>${shopEsc(c.name)} – ${_t("shop.nicht_erreichbar")}</li>`))
      .join("")}</ul></details>`;
  if (!can && ctx === null && p) h = `<p class="muted shSmall">${_t("get.ohne_plan")}</p>` + h;
  return h;
}
function getInit() {
  if (!getSel) getSel = getEmptySel();
  if (getThr == null) getThr = 1;
  if (!getOpen) getOpen = {};
}
function renderGet(p, ctx) {
  if (!$("getSel")) return;
  getInit();
  if (s.shop) getClean();
  getPlanSelect(p);
  const [miss, eta] = getTopHtml(p, ctx);
  $("getMiss").innerHTML = miss;
  $("getEta").innerHTML = eta;
  $("getSel").innerHTML = getSelHtml(p, ctx);
  $("getEff").innerHTML = getEffHtml(p, ctx);
  $("getThr").value = String(getThr);
  $("getThr").disabled = !(ctx && ctx.useDays);
  $("getCat").innerHTML = getCatHtml(p, ctx);
  if (typeof renderHeroGet === "function") renderHeroGet();
}
// Zeile in der Übersicht: Wirkung der Auswahl (nur solange etwas gewählt ist)
function getHeroLine(p) {
  getInit();
  if (getSelEmpty() || !p) return null;
  p.status = calcPlanStatus(p);
  p.hasPlanData = p.status === "active";
  const ctx = shopCtx(p);
  if (!ctx || !ctx.res.length) return null;
  const e = getCalc(p, ctx, getSel),
    fc = planForecast(p);
  if (ctx.useDays && fc)
    return e.gain <= 0.05
      ? _t("dash.hero_sel_null")
      : e.d1 <= 0
        ? _t("dash.hero_sel_sofort", { g: _t("get.tage_frueher", { n: getF1(e.gain) }) })
        : _t("dash.hero_sel", { g: _t("get.tage_frueher", { n: getF1(e.gain) }), d: fcDate(fc.base, e.d1) });
  return _t("dash.hero_sel_pct", { t: _t("get.engpass_gedeckt", { m: shopMatName(ctx.bott || ""), p: shopPct(e.pct) }) });
}

// ---------- Verdrahtung ----------
(() => {
  const pane = $("pane-shop");
  if (!pane) return;
  const redraw = () => renderShopNow();
  pane.addEventListener("click", (e) => {
    const st = e.target.closest("[data-gst]"),
      ad = e.target.closest("[data-gadd]"),
      rm = e.target.closest("[data-grm]");
    if (st) {
      const [k, v] = st.dataset.gst.split(":"),
        max = k === "pulls" ? getBudget() : 99;
      getSel[k] = v === "max" ? max : Math.max(0, Math.min(max, getSel[k] + +v));
    } else if (ad) {
      const v = ad.dataset.gadd;
      if (v.startsWith("chain:")) {
        const c = shopChains().find((x) => x.id === v.slice(6));
        if (c) {
          const p = activePlan(),
            ctx = p ? shopCtx(p) : null,
            st2 = getChainStages(c, p, ctx);
          getSel.chains[c.id] = st2[st2.length - 1];
        }
      } else if (!getSel.offers.includes(v)) getSel.offers.push(v);
    } else if (rm) {
      const v = rm.dataset.grm;
      if (v.startsWith("chain:")) delete getSel.chains[v.slice(6)];
      else getSel.offers = getSel.offers.filter((x) => x !== v);
    } else return;
    redraw();
  });
  pane.addEventListener("change", (e) => {
    const t = e.target;
    if (t.id === "get_pulls") getSel.pulls = Math.max(0, Math.min(getBudget(), Math.round(+t.value || 0)));
    else if (t.id === "get_packs") getSel.packs = Math.max(0, Math.min(99, Math.round(+t.value || 0)));
    else if (t.id === "getThr") getThr = +t.value;
    else if (t.dataset && t.dataset.gch) getSel.chains[t.dataset.gch] = +t.value;
    else if (t.id === "getPlan") {
      if (s.plans.some((x) => x.id === t.value)) {
        s.active = t.value;
        persist();
        render();
      }
      return;
    } else return;
    redraw();
  });
  pane.addEventListener(
    "toggle",
    (e) => {
      const d = e.target;
      if (d.dataset && d.dataset.gopen) getOpen[d.dataset.gopen] = d.open;
    },
    true,
  );
})();
