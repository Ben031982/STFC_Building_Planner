// ab 5.6: Seite „Shop“ – aktuelle Shop-Angebote (Datei store_offers_planner.json aus dem Lesetest der Mod) gegen den
// Restbedarf des aktiven Plans. Der Import ersetzt den alten Stand vollständig (Schlüssel bundle_id), Format 1 und 2.
// Ketten: Stufen nur der Reihe nach, je Stufe einmal kaufbar; bewertet wird nur kumuliert ab Stufe 1.
// Mehrphasige Credits aus Paketen: nach dem direkten Inhalt über die Multiphasics-Pakete verteilt (mpAllocate).
// Namen: resource_names.json getrennt einlesbar (s.resNames), nur als Ersatz, wenn der Shop keinen Namen liefert.

const SHOP_MP_ID = "1546490552",
  SHOP_OLD_DAYS = 3,
  SHOP_PIECE = "planetary_base_building_piece",
  SHOP_SHARD = "officer_shard";
// Laufzeitzustand (nicht gespeichert). Ab 5.8 steht die Darstellung (Auswahl, Katalog) in 35-beschaffen.js;
// shopMat bleibt "auto" (Anteil am Engpass in shopEval).
let shopMat = "auto",
  shopTimer = null;

// ---------- Zuordnung zu Planner-Materialien ----------
// summe_aufgeloest hat die Tokens schon umgerechnet: hier nur die Rohwert-IDs zuordnen, sonst zählte doppelt
function shopIdMap() {
  const m = new Map();
  for (const [n, id] of Object.entries(IDS)) m.set(String(id), n);
  for (const [n, id] of Object.entries(SHIP_PART_IDS)) m.set(String(id), n);
  for (const [n, c] of Object.entries(SIGMA)) m.set(String(c.raw), n);
  return m;
}

// ---------- Datei prüfen und übernehmen ----------
const shopTime = (v) => (typeof v === "string" && Number.isFinite(new Date(v).getTime()) ? v : null);
function parseShop(raw, name) {
  let j;
  try {
    j = JSON.parse(raw);
  } catch (_) {
    throw Error(_t("exp.kein_json"));
  }
  const bad = () => Error(_t("shop.datei_ungueltig"));
  if (!j || typeof j !== "object" || !j.stand || typeof j.stand !== "object" || !shopTime(j.stand.gelesen)) throw bad();
  if (!Array.isArray(j.gruppen) || !j.gruppen.length) throw bad();
  const fmtV = Number.isFinite(+j.stand.format_version) && +j.stand.format_version > 0 ? +j.stand.format_version : 1;
  const map = shopIdMap(),
    groups = [],
    seen = new Set();
  for (const g of j.gruppen) {
    if (!g || !Array.isArray(g.pakete)) throw bad();
    const G = { k: String(g.schluessel || g.name_de || "gruppe"), n: String(g.name_de || g.schluessel || "?"), p: [] };
    for (const p of g.pakete) {
      if (!p || p.bundle_id == null || !p.preis || typeof p.preis.art !== "string" || !shopTime(p.gueltig_bis)) throw bad();
      if (!Array.isArray(p.inhalt) || !Array.isArray(p.summe_aufgeloest)) throw bad();
      const id = String(p.bundle_id);
      if (seen.has(id)) continue; // doppelt in zwei Gruppen: nur einmal führen
      seen.add(id);
      const rar = {},
        items = [];
      for (const x of p.inhalt) if (x && x.id != null) rar[String(x.id)] = x.seltenheit || null;
      const inSum = new Set();
      for (const x of p.summe_aufgeloest) {
        const q = x ? +x.menge : NaN;
        if (!x || x.id == null || !Number.isFinite(q) || q < 0) throw bad();
        // Format 2 führt Offiziers-Splitter und Gebäudeteile als „typ:id“ – die kommen mit allen Angaben aus inhalt
        if (String(x.id).includes(":")) continue;
        inSum.add(String(x.id));
        items.push({ id: String(x.id), n: x.name_de || null, q, r: rar[String(x.id)] || null, m: map.get(String(x.id)) || null });
      }
      // Einträge, die summe_aufgeloest nicht führt (Offiziers-Splitter, Gebäudeteile …); Tokens stecken schon in der Summe
      for (const x of p.inhalt) {
        if (!x || x.id == null || x.token || inSum.has(String(x.id))) continue;
        const q = +x.menge;
        if (!Number.isFinite(q) || q < 0) throw bad();
        items.push({ id: String(x.id), n: x.typ === SHOP_PIECE ? null : x.name_de || null, ni: x.name_intern || null, q, r: x.seltenheit || null, t: x.typ || null, m: null });
      }
      const k = p.kette && p.kette.ketten_token_id != null && Number.isFinite(+p.kette.stufe) ? { id: String(p.kette.ketten_token_id), st: +p.kette.stufe } : null;
      G.p.push({
        id,
        n: p.name_de || null,
        pa: p.preis.art,
        ps: p.preis.preisstufe != null ? String(p.preis.preisstufe) : null,
        eur: p.preis_eur_angezeigt != null && p.preis_eur_angezeigt !== "" ? String(p.preis_eur_angezeigt) : null,
        bis: p.gueltig_bis,
        ku: Number.isFinite(+p.kaeufe_uebrig) ? +p.kaeufe_uebrig : null,
        k,
        so: Number.isFinite(+p.sortierung) ? +p.sortierung : 0,
        show: p.im_spiel_angezeigt !== false,
        i: items,
        gs: (Array.isArray(p.geschenk) ? p.geschenk : []).filter((x) => x && +x.menge > 0).map((x) => [x.name_de || null, +x.menge]),
      });
    }
    groups.push(G);
  }
  if (!seen.size) throw bad();
  // Ketten: aus den Paketen zusammensetzen, Angaben aus ketten[] (Format 2) ergänzen
  const meta = new Map((Array.isArray(j.ketten) ? j.ketten : []).filter((c) => c && c.ketten_token_id != null).map((c) => [String(c.ketten_token_id), c]));
  const chains = new Map();
  for (const g of groups)
    for (const p of g.p) {
      if (!p.k) continue;
      if (!chains.has(p.k.id)) chains.set(p.k.id, { id: p.k.id, st: [] });
      chains.get(p.k.id).st.push({ st: p.k.st, id: p.id });
    }
  const chainList = [...chains.values()].map((c) => {
    const m = meta.get(c.id) || {};
    c.st.sort((a, b) => a.st - b.st);
    return { id: c.id, n: m.name_de || null, ni: m.name_intern || null, show: m.im_spiel_angezeigt !== false, bis: shopTime(m.gueltig_bis), st: c.st };
  });
  return {
    fmt: fmtV,
    read: j.stand.gelesen,
    ops: Number.isFinite(+j.stand.ops_stufe) && j.stand.ops_stufe !== null ? +j.stand.ops_stufe : null,
    file: name || "",
    importedAt: new Date().toISOString(),
    groups,
    chains: chainList,
  };
}
// Inhalt eines Pakets als Vergleichswert (für „geänderter Inhalt“)
function shopSig(p) {
  return p.i.map((x) => x.id + ":" + x.q).sort().join("|") + "#" + p.pa + ":" + (p.ps || "");
}
function shopPkgs(sh) {
  return sh ? sh.groups.flatMap((g) => g.p) : [];
}
function shopDiff(oldS, neu) {
  const o = new Map(shopPkgs(oldS).map((p) => [p.id, p])),
    nm = (p) => p.n || "#" + p.id,
    d = { neu: [], weg: [], inhalt: [], namen: 0, prevRead: oldS ? oldS.read : null, first: !oldS };
  for (const p of shopPkgs(neu)) {
    const q = o.get(p.id);
    if (!q) d.neu.push(nm(p));
    else {
      if (shopSig(q) !== shopSig(p)) d.inhalt.push(nm(p));
      if (!q.n && p.n) d.namen++;
      o.delete(p.id);
    }
  }
  for (const q of o.values()) d.weg.push(nm(q));
  return d;
}
async function importShop(raw, name) {
  let neu;
  try {
    neu = parseShop(raw, name);
  } catch (e) {
    // kaputte oder falsche Datei: bisherigen Stand behalten
    toast(e.message);
    shopMsg(e.message, true);
    return false;
  }
  neu.diff = shopDiff(s.shop, neu);
  s.shop = neu;
  const n = shopPkgs(neu).length,
    msg = _t("shop.eingelesen", { n, ops: neu.ops != null ? neu.ops : "?" });
  s.logs.push(msg);
  if (!persist()) {
    toast(_t("shop.speicher_voll"));
  }
  renderShopNow();
  toast(msg);
  return true;
}
// Ist eine gewählte Datei die Shop-Datei? (wird in ingestFiles vor den Spock's-Exporten aussortiert)
async function isShopFile(f) {
  if (!f || f.size > 20e6 || !/\.json$/i.test(f.name || "")) return false;
  try {
    const j = JSON.parse(await f.text());
    return !!(j && j.stand && Array.isArray(j.gruppen) && j.gruppen.some((g) => g && Array.isArray(g.pakete)));
  } catch (_) {
    return false;
  }
}

// ---------- Namen (resource_names.json), getrennt vom Shop ----------
function parseResNames(raw, name) {
  let j;
  try {
    j = JSON.parse(raw);
  } catch (_) {
    throw Error(_t("exp.kein_json"));
  }
  const map = {},
    ok = (v) => typeof v === "string" && v.trim() && v !== "unbekannt";
  const take = (id, v) => {
    if (id == null) return;
    const n = typeof v === "string" ? v : v && (v.name_de || v.name);
    if (ok(n)) map[String(id)] = n.trim();
  };
  let list = Array.isArray(j) ? j : null;
  if (!list && j && typeof j === "object")
    for (const k of ["ressourcen", "resources", "eintraege", "namen", "names", "items"]) if (Array.isArray(j[k])) list = j[k];
  if (list) for (const x of list) take(x && (x.id ?? x.resource_id_num ?? x.loca_id), x);
  else if (j && typeof j === "object") {
    const src = j.namen && typeof j.namen === "object" ? j.namen : j;
    for (const [k, v] of Object.entries(src)) if (/^\d+$/.test(k)) take(k, v);
  }
  const n = Object.keys(map).length;
  if (!n) throw Error(_t("shop.namen_ungueltig"));
  return { file: name || "", importedAt: new Date().toISOString(), n, map };
}
function importResNames(raw, name) {
  try {
    s.resNames = parseResNames(raw, name);
  } catch (e) {
    toast(e.message);
    shopMsg(e.message, true);
    return false;
  }
  const msg = _t("shop.namen_eingelesen", { n: s.resNames.n });
  s.logs.push(msg);
  persist();
  renderShopNow();
  toast(msg);
  return true;
}
const shopResName = (id) => (s.resNames && s.resNames.map && s.resNames.map[id]) || null;

// ---------- Hilfen ----------
const shopNow = () => Date.now();
const shopExp = (bis) => new Date(bis).getTime() <= shopNow();
const shopBuyable = (p) => !!p && p.show !== false && !shopExp(p.bis);
const shopEsc = (v) => escAttr(v).replace(/'/g, "&#39;");
const shopPct = (x) => (x >= 0.995 && x < 1 ? 99 : Math.round(x * 100)) + " %";
const shopDays = (d) => (d == null ? _t("shop.offen") : _t("shop.n_tage", { n: (Math.round(d * 10) / 10).toLocaleString(LOC()) }));
const shopEurNum = (v) => (v ? parseFloat(String(v).replace(/\./g, "").replace(",", ".")) : null);
const shopEurTxt = (n) => n.toLocaleString(LOC(), { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €";
function shopLeft(bis) {
  const ms = new Date(bis).getTime() - shopNow();
  if (ms <= 0) return _t("shop.abgelaufen");
  const m = Math.floor(ms / 6e4),
    d = Math.floor(m / 1440),
    h = Math.floor((m % 1440) / 60),
    mi = m % 60;
  return d ? _t("shop.noch_tage", { d, h }) : h ? _t("shop.noch_std", { h, m: mi }) : _t("shop.noch_min", { m: mi });
}
function shopTimeHtml(bis) {
  const dt = new Date(bis),
    soon = dt.getTime() - shopNow() < 6 * 36e5;
  return `<span class="muted">${_t("shop.bis", { d: dt.toLocaleString(LOC(), { weekday: "short", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) })}</span> <span class="shLeft${soon ? " soon" : ""}" data-bis="${shopEsc(bis)}">${shopLeft(bis)}</span>`;
}
// Material-Anzeigename: auf Deutsch der Name aus der Shop-Datei, sonst der Planner-Name
let shopDeNames = {};
function shopMatName(m) {
  return curLang() === "de" && shopDeNames[m] ? shopDeNames[m] : m;
}
// Paketinhalt aufgeteilt: Planner-Material, Credits, Rest
function shopGive(p) {
  if (p._g) return p._g;
  const give = {},
    rar = {},
    other = [];
  let mp = 0;
  for (const x of p.i) {
    if (x.m) {
      give[x.m] = (give[x.m] || 0) + x.q;
      rar[x.m] = x.r;
      if (x.n && !shopDeNames[x.m]) shopDeNames[x.m] = x.n;
    } else if (x.id === SHOP_MP_ID) mp += x.q;
    // das versteckte Fortschritts-Token einer Kette (ID = ketten_token_id) nicht als Inhalt zeigen
    else if (!(s.shop && s.shop.chains.some((c) => c.id === x.id))) other.push(x);
  }
  Object.defineProperty(p, "_g", { value: { give, rar, other, mp }, enumerable: false, configurable: true });
  return p._g;
}
function shopChains() {
  if (!s.shop) return [];
  const by = new Map(shopPkgs(s.shop).map((p) => [p.id, p]));
  return s.shop.chains.map((c, ci) => {
    const st = c.st.map((x) => ({ st: x.st, p: by.get(x.id) || null }));
    const bis = c.bis || st.map((x) => x.p && x.p.bis).filter(Boolean).sort((a, b) => new Date(a) - new Date(b))[0] || null;
    return { ci, id: c.id, name: c.n || _t("shop.kette_n", { n: ci + 1 }), nameOpen: !c.n, ni: c.ni, show: c.show !== false, bis, st };
  });
}
// kumuliert bis Stufe k; erreichbar nur, wenn keine Stufe 1..k abgelaufen oder ausgeblendet ist
function shopChainCum(c, k) {
  const give = {};
  let mp = 0,
    paid = 0,
    eur = 0,
    eurOpen = 0,
    ok = c.show;
  for (let i = 0; i < k; i++) {
    const x = c.st[i],
      p = x && x.p;
    if (!shopBuyable(p)) ok = false;
    if (!p) continue;
    const g = shopGive(p);
    for (const [m, q] of Object.entries(g.give)) give[m] = (give[m] || 0) + q;
    mp += g.mp;
    if (p.pa === "echtgeld") {
      paid++;
      const e = shopEurNum(p.eur);
      if (e != null) eur += e;
      else eurOpen++;
    }
  }
  return { give, mp, paid, eur, eurOpen, ok };
}
function shopChainMax(c) {
  if (!c.show) return 0;
  let k = 0;
  while (k < c.st.length && shopBuyable(c.st[k].p)) k++;
  return k;
}

// ---------- Bewertung gegen den Plan ----------
// ctx: Restbedarf des Plans aus der Prognose (gleiche Werte wie „Prognose & Packs“)
function shopCtx(p) {
  if (!p || !p.hasPlanData) return null;
  const fc = planForecast(p);
  if (!fc) return null;
  const res = fc.res.filter((x) => x.miss > 0).map((x) => ({ m: x.m, miss: x.miss, common: !!x.common, rate: x.st.n >= FC_MIN && x.st.real > 0 ? x.st.real : null }));
  const core = res.filter((x) => !x.common),
    useDays = core.length > 0 && core.every((x) => x.rate);
  let bott = null;
  if (core.length) {
    if (useDays) bott = core.reduce((a, x) => (x.miss / x.rate > a.miss / a.rate ? x : a)).m;
    else {
      const rows = getPlanResources(p),
        share = (m) => {
          const r = rows.find((x) => x[0] === m);
          return r && (r[5] || r[2]) > 0 ? r[3] / (r[5] || r[2]) : 0;
        };
      bott = core.reduce((a, x) => (share(x.m) > share(a.m) ? x : a)).m;
    }
  }
  return { res, useDays, bott, mpOk: !!(s.mp && Array.isArray(s.mp.bundles) && s.mp.bundles.length) };
}
function shopEval(ctx, give, mp) {
  const extra = {};
  let alloc = [],
    pullsAll = 0,
    pullsUsed = 0;
  const useMp = s.shopMp !== false && ctx.mpOk && mp > 0;
  if (useMp) {
    const cost = Math.max(...s.mp.bundles.map((b) => b.cost));
    pullsAll = Math.floor(mp / cost);
    const mats = ctx.res
      .filter((x) => !x.common)
      .map((x) => ({ m: x.m, miss: x.miss - (give[x.m] || 0), rate: x.rate }))
      .filter((x) => x.miss > 0)
      .map((x) => ({ m: x.m, miss: x.miss, w: ctx.useDays ? 1 / x.rate : 1 / x.miss }));
    if (mats.length && pullsAll > 0) {
      const a = mpAllocate(mats, s.mp.bundles, pullsAll);
      pullsUsed = a.pulls;
      alloc = s.mp.bundles.map((b, j) => ({ n: b.name, c: a.use[j] || 0 })).filter((x) => x.c > 0);
      a.use.forEach((c, j) => {
        if (c) for (const [m, q] of Object.entries(s.mp.bundles[j].give)) extra[m] = (extra[m] || 0) + q * c;
      });
    }
  }
  const rows = ctx.res.map((x) => {
    const gd = give[x.m] || 0,
      gm = extra[x.m] || 0,
      g = gd + gm;
    return { m: x.m, miss: x.miss, gd, gm, g, cov: Math.min(g, x.miss) / x.miss, sur: Math.max(0, g - x.miss), common: x.common, rate: x.rate };
  });
  const core = rows.filter((r) => !r.common),
    out = { rows, alloc, pullsAll, pullsUsed, mp, useMp };
  const target = rows.find((r) => r.m === (shopMat === "auto" ? ctx.bott : shopMat));
  out.pct = target ? target.cov : 0;
  if (ctx.useDays && core.length) {
    const d0 = Math.max(...core.map((r) => r.miss / r.rate)),
      d1 = Math.max(...core.map((r) => Math.max(0, r.miss - r.g) / r.rate));
    out.days = d0 - d1;
  } else out.days = null;
  out.none = !core.length;
  out.full = core.length > 0 && core.every((r) => r.g >= r.miss);
  return out;
}
const shopDaysE = (e) => (e.full ? _t("shop.alles_gedeckt") : shopDays(e.days));
const shopMatLabel = (ctx) => (shopMat === "auto" ? _t("shop.engpass_x", { m: shopMatName(ctx.bott || "") }) : shopMatName(shopMat));

// ---------- Auswahl (Gesamtsicht) ----------
// Gesamtsicht: am Anfang nichts ausgewählt – Ben hakt an, was er in Betracht zieht
function shopEurSum(eur, open) {
  const a = eur ? _t("shop.eur_gesehen", { e: shopEurTxt(eur) }) : "",
    b = open ? `<span class="shOpen">${!eur && open === 1 ? _t("shop.eur_offen") : _t("shop.eur_offen_n", { n: open })}</span>` : "";
  return a && b ? a + " + " + b : a || b || "–";
}

// ---------- Darstellung ----------
function shopMsg(text, err) {
  const el = $("shopMsg");
  if (!el) return;
  el.textContent = text || "";
  el.className = "shMsg" + (err ? " err" : "");
  el.hidden = !text;
}
function renderShopHead() {
  const sh = s.shop,
    el = $("shopStand");
  if (!el) return;
  if (!sh) {
    el.innerHTML = `<span class="muted">${_t("shop.leer")}</span>`;
    $("shopDiff").innerHTML = "";
    $("shopDiffPanel").hidden = true;
  } else {
    const read = new Date(sh.read),
      old = shopNow() - read.getTime() > SHOP_OLD_DAYS * 864e5,
      opsNow = mpOpsNow();
    el.innerHTML =
      `<b>${_t("shop.stand", { d: read.toLocaleString(LOC(), { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }), ops: sh.ops != null ? sh.ops : "?" })}</b>` +
      (old ? ` <span class="shWarn">${_t("shop.alt", { n: SHOP_OLD_DAYS })}</span>` : "") +
      (sh.ops != null && opsNow != null && opsNow !== sh.ops ? ` <span class="shWarn">${_t("shop.ops_warn", { a: sh.ops, b: opsNow })}</span>` : "");
    if ($("shopFmt")) $("shopFmt").textContent = _t("shop.nur_ops", { ops: sh.ops != null ? sh.ops : "?", f: sh.fmt });
    const d = sh.diff || { first: true, neu: [], weg: [], inhalt: [], namen: 0 },
      list = (a) => a.map(shopEsc).join(", ");
    $("shopDiffPanel").hidden = false;
    if ($("shopDiffSum"))
      $("shopDiffSum").textContent = d.first
        ? fdt(sh.importedAt)
        : fdt(sh.importedAt) + " · " + [_t("shop.diff_neu", { n: d.neu.length }), _t("shop.diff_weg", { n: d.weg.length }), _t("shop.diff_inhalt", { n: d.inhalt.length })].join(" · ");
    $("shopDiff").innerHTML = d.first
      ? _t("shop.diff_erst", { n: shopPkgs(sh).length, d: fdt(sh.importedAt) })
      : `<b>${_t("shop.diff_titel", { d: fdt(sh.importedAt), v: d.prevRead ? new Date(d.prevRead).toLocaleString(LOC(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "?" })}</b> ` +
        `<span class="shN">${_t("shop.diff_neu", { n: d.neu.length })}</span> · <span class="shW">${_t("shop.diff_weg", { n: d.weg.length })}</span> · <span class="shC">${_t("shop.diff_inhalt", { n: d.inhalt.length })}</span>` +
        (d.namen ? ` <span class="muted">${_t("shop.diff_namen", { n: d.namen })}</span>` : "") +
        (d.neu.length + d.weg.length + d.inhalt.length
          ? `<details class="shDiffList"><summary>${_t("shop.liste")}</summary>` +
            (d.neu.length ? `<div><b class="shN">${_t("shop.neu")}:</b> ${list(d.neu)}</div>` : "") +
            (d.weg.length ? `<div><b class="shW">${_t("shop.weg")}:</b> ${list(d.weg)}</div>` : "") +
            (d.inhalt.length ? `<div><b class="shC">${_t("shop.inhalt_geaendert")}:</b> ${list(d.inhalt)}</div>` : "") +
            "</details>"
          : "");
  }
  if ($("impShopStand")) $("impShopStand").innerHTML = el.innerHTML;
  const rn = s.resNames;
  $("shopNames").textContent = rn ? _t("shop.namen_stand", { n: rn.n, d: fdt(rn.importedAt) }) : _t("shop.namen_leer");
}
function shopItemsHtml(p, need) {
  const g = shopGive(p);
  const RL = { common: _t("shop.r_common"), uncommon: _t("shop.r_uncommon"), rare: _t("shop.r_rare"), epic: _t("shop.r_epic"), legendary: _t("shop.r_legendary") };
  const rar = (r) => {
    const k = String(r || "").toLowerCase();
    return r ? ` <span class="shRar r-${shopEsc(k)}">${shopEsc(RL[k] || r)}</span>` : "";
  };
  const rel = Object.entries(g.give)
    .map(([m, q]) => `<li class="${need.has(m) ? "rel" : ""}"><span>${need.has(m) ? "✓ " : ""}${shopEsc(shopMatName(m))}${rar(g.rar[m])}</span><span class="num">${fmt(q)}</span></li>`)
    .join("");
  const open = (id) => `<span class="shOpen">${_t("shop.name_offen_id", { id: shopEsc(id) })}</span>`;
  const oth = g.other
    .map((x) => {
      let nm;
      if (x.t === SHOP_SHARD) nm = _t("shop.splitter", { n: x.n ? shopEsc(x.n) : open(x.id) });
      else if (x.t === SHOP_PIECE) nm = _t("shop.gebaeudeteil", { n: x.ni ? shopEsc(x.ni) + ` <span class="muted">${_t("shop.intern")}</span>` : open(x.id) });
      else nm = x.n || shopResName(x.id) ? shopEsc(x.n || shopResName(x.id)) : open(x.id);
      return `<li><span>${nm}${rar(x.r)}</span><span class="num">${fmt(x.q)}</span></li>`;
    })
    .join("");
  return (
    (rel ? `<ul class="shItems">${rel}</ul>` : `<div class="muted shSmall">${_t("shop.kein_material")}</div>`) +
    (g.mp ? `<div class="shMp shSmall">${_t("shop.credits_im_paket", { n: fmt(g.mp), p: s.mp && s.mp.bundles && s.mp.bundles.length ? Math.floor(g.mp / Math.max(...s.mp.bundles.map((b) => b.cost))) : "?" })}</div>` : "") +
    (g.other.length ? `<details><summary>${_t("shop.weitere", { n: g.other.length })}</summary><ul class="shItems">${oth}</ul></details>` : "") +
    (p.gs.length ? `<div class="muted shTiny">${_t("shop.geschenk", { l: p.gs.map((x) => x[1] + "× " + shopEsc(x[0] || "?")).join(", ") })}</div>` : "")
  );
}
function shopPriceHtml(p) {
  if (p.pa === "echtgeld")
    return `<span class="shTag paid">${_t("shop.echtgeld_stufe", { s: shopEsc(p.ps || "?") })}</span>` +
      (p.eur ? `<span class="shTag" title="${shopEsc(_t("shop.eur_tip"))}">${_t("shop.eur_gesehen", { e: shopEsc(p.eur) + " €" })}</span>` : `<span class="shTag open" title="${shopEsc(_t("shop.eur_offen_tip"))}">${_t("shop.eur_offen")}</span>`);
  if (p.pa === "gratis") return `<span class="shTag free">${_t("shop.gratis")}</span>`;
  return `<span class="shTag res">${_t("shop.ressource")}</span>`;
}
function renderShopNow() {
  if (!shopReady || !$("pane-shop")) return;
  const p = s.plans.find((x) => x.id === s.active) || s.plans[0] || null;
  renderShop(p);
}
function renderShop(p) {
  if (!$("pane-shop")) return;
  renderShopHead();
  $("shopMpOn").checked = s.shopMp !== false;
  const has = !!(s.shop && shopPkgs(s.shop).length);
  $("shopEmpty").hidden = has;
  shopDeNames = {};
  if (has)
    shopPkgs(s.shop).forEach((q) => {
    delete q._g;
    shopGive(q);
  });
  if (p) {
    p.status = calcPlanStatus(p);
    p.hasPlanData = p.status === "active";
  }
  // ab 5.8: Pulls und Packs lassen sich auch ohne Shop-Datei durchrechnen
  const ctx = p ? shopCtx(p) : null;
  $("shopMpHint").textContent = ctx && !ctx.mpOk ? _t("shop.mp_fehlt") : "";
  renderGet(p, ctx);
}
function shopTick() {
  if (!$("pane-shop") || !$("pane-shop").classList.contains("on")) return;
  let crossed = false;
  document.querySelectorAll("#pane-shop .shLeft[data-bis]").forEach((e) => {
    const t = shopLeft(e.dataset.bis);
    if (t !== e.textContent && t === _t("shop.abgelaufen")) crossed = true;
    e.textContent = t;
    e.classList.toggle("soon", new Date(e.dataset.bis) - shopNow() < 864e5);
  });
  renderShopHead();
  if (crossed) renderShopNow();
}

// ---------- Verdrahtung ----------
$("shopFileBtn").onclick = () => $("shopFile").click();
$("shopNamesBtn").onclick = () => $("shopNamesFile").click();
$("impShopBtn").onclick = () => $("shopFile").click();
$("shopFile").onchange = async (e) => {
  const f = e.target.files && e.target.files[0];
  $("shopFile").value = "";
  if (f) await importShop(await f.text(), f.name);
};
$("shopNamesFile").onchange = async (e) => {
  const f = e.target.files && e.target.files[0];
  $("shopNamesFile").value = "";
  if (f) importResNames(await f.text(), f.name);
};
$("shopMpOn").onchange = (e) => {
  s.shopMp = e.target.checked;
  persist();
  renderShopNow();
};
shopTimer = setInterval(shopTick, 60000);
shopReady = true;
renderShopNow();
