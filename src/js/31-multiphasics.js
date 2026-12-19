// ab 5.5: Multiphasics – Multiphasic Credits als optionale Quelle in der Prognose.
// Credit-Bestand: Ressource MP_ID im Spock's-Export (am 19.12.2026 mit einem Pull auf −500 bestätigt).
// Pakete: Datei multiphasic_bundles.json aus dem Lesetest der Mod (Shop-Reiter „Mehrphasisch“). Jeder Pull bringt
// den vollen Inhalt, kein Zufall; Inhalte gelten nur für die OPS-Stufe beim Auslesen.
const MP_ID = 1546490552,
  // Abbruchgrenze für „Bedarf komplett decken“ (Pulls); darüber gilt der Bedarf als praktisch nicht deckbar
  MP_MAX_PULLS = 500000;

// Inhalts-ID → [Planner-Material, Faktor]. Σ-Werte über die Σ-Formel (Rohwert + Tokens).
// 1970361654 ist laut Spieldaten ein Artefakt-Auswahl-Token, kein Σ-Dilithium-Token (offener Punkt) – hier ausgelassen.
function mpIdMap() {
  const m = new Map();
  for (const [n, id] of Object.entries(IDS)) m.set(String(id), [n, 1]);
  for (const [n, id] of Object.entries(SHIP_PART_IDS)) m.set(String(id), [n, 1]);
  for (const [n, c] of Object.entries(SIGMA)) {
    m.set(String(c.raw), [n, 1]);
    for (const [ids, val] of c.tokens) for (const id of ids) if (id !== 1970361654) m.set(String(id), [n, val]);
  }
  return m;
}
function mpOpsNow() {
  const ls = latestSnapshot();
  return ls && ls.bld && isNum(ls.bld[0]) ? ls.bld[0] : null;
}
// Paketdatei prüfen und übernehmen; wirft einen Fehler mit lesbarer Meldung
function parseMpBundles(raw, name) {
  let j;
  try {
    j = JSON.parse(raw);
  } catch (_) {
    throw Error(_t("exp.kein_json"));
  }
  if (!j || j.category !== "multiphasic" || !Array.isArray(j.bundles) || !j.bundles.length) throw Error(_t("mp.datei_ungueltig"));
  const map = mpIdMap(),
    bundles = [];
  for (const b of j.bundles) {
    const c1 = (b.cost_per_pull || []).find((c) => +c.pulls === 1),
      cr = c1 && (c1.resources || []).find((r) => String(r.id) === String(MP_ID));
    if (!b || !Array.isArray(b.contents) || !cr || !(+cr.amount > 0)) throw Error(_t("mp.datei_ungueltig"));
    const give = {};
    let other = 0;
    for (const x of b.contents) {
      const hit = x && map.get(String(x.id)),
        q = x && +x.quantity;
      if (!Number.isFinite(q) || q < 0) throw Error(_t("mp.datei_ungueltig"));
      if (hit) give[hit[0]] = (give[hit[0]] || 0) + q * hit[1];
      else other++;
    }
    bundles.push({ pos: +b.position || bundles.length + 1, id: b.bundle_id, name: String(b.name || "?"), cost: +cr.amount, give, other });
  }
  bundles.sort((a, b) => a.pos - b.pos);
  const opsFile = j.ops != null && j.ops !== "" && Number.isFinite(+j.ops) ? +j.ops : null;
  return {
    file: name || "",
    read: typeof j.read === "string" ? j.read : null,
    importedAt: new Date().toISOString(),
    // OPS-Stufe: aus der Datei, sonst aus dem neuesten Export beim Einlesen
    ops: opsFile != null ? opsFile : mpOpsNow(),
    opsFromFile: opsFile != null,
    bundles,
  };
}
async function importMpBundles(raw, name) {
  try {
    s.mp = parseMpBundles(raw, name);
  } catch (e) {
    toast(e.message);
    return false;
  }
  const msg = _t("mp.eingelesen", { n: s.mp.bundles.length, ops: s.mp.ops != null ? s.mp.ops : "?" });
  s.logs.push(msg);
  persist();
  render();
  if (typeof renderImportPage === "function" && $("impView") && $("impView").classList.contains("on")) renderImportPage();
  toast(msg);
  return true;
}
// Ist eine gewählte Datei die Paketdatei? (wird in ingestFiles vor den Spock's-Exporten aussortiert)
async function isMpBundleFile(f) {
  if (!f || f.size > 5e6 || !/\.json$/i.test(f.name || "")) return false;
  try {
    const j = JSON.parse(await f.text());
    return !!(j && j.category === "multiphasic" && Array.isArray(j.bundles));
  } catch (_) {
    return false;
  }
}
// Credit-Bestand aus dem neuesten Snapshot (null: Export ohne Credits oder vor 5.5 eingelesen)
function mpBalance() {
  const ls = latestSnapshot();
  if (!ls) return { v: null, missing: true };
  if (ls.mp === undefined) return { v: null, old: true };
  return { v: isNum(ls.mp) ? ls.mp : null, at: snapTime(ls) };
}

// Verteilung Pull für Pull: Jeder Pull geht in das Paket, das den aktuell größten Engpass am stärksten verkürzt
// (liegen mehrere Materialien gleichauf vorn: das Paket, das einen davon verkürzt; dann kleinere Summe, dann das Paket
// weiter links). Danach neu rechnen.
// mats: [{ m, miss, w }] – w = Gewicht je Einheit (1/Rate in Tagen oder 1/Bedarf als Anteil)
// Abbruch, wenn der Bestand aufgebraucht ist oder kein Paket den größten Engpass mehr verkürzt.
const mpMemo = new Map();
function mpAllocate(mats, bundles, maxPulls) {
  const key = JSON.stringify([mats, bundles.map((b) => b.give), maxPulls]);
  if (mpMemo.has(key)) return mpMemo.get(key);
  if (mpMemo.size > 50) mpMemo.clear();
  const r = mpAllocateRun(mats, bundles, maxPulls);
  mpMemo.set(key, r);
  return r;
}
function mpAllocateRun(mats, bundles, maxPulls) {
  const rem = mats.map((x) => x.miss),
    val = (i, r) => Math.max(0, r) * mats[i].w,
    give = bundles.map((b) => mats.map((x) => b.give[x.m] || 0)),
    has = mats.map((_, i) => give.some((g) => g[i] > 0)),
    use = bundles.map(() => 0),
    EPS = 1e-9;
  // Bewertung: größter Engpass, dann wie viele Materialien gleichauf dort liegen, dann Summe (Gleichstand auflösen)
  const score = (v) => {
    let w = 0,
      sum = 0;
    for (const x of v) {
      if (x > w) w = x;
      sum += x;
    }
    let c = 0;
    for (const x of v) if (x >= w - EPS * Math.max(1, w)) c++;
    return [w, w > 0 ? c : 0, sum];
  };
  const less = (a, b) => {
    for (let k = 0; k < 3; k++) {
      const e = EPS * Math.max(1, Math.abs(b[k]));
      if (a[k] < b[k] - e) return true;
      if (a[k] > b[k] + e) return false;
    }
    return false;
  };
  let pulls = 0;
  while (pulls < maxPulls) {
    const cur = rem.map((r, i) => val(i, r)),
      s0 = score(cur);
    if (s0[0] <= 0) break;
    // liegt ein Material ohne Paket ganz vorn, verkürzt kein Pull das Datum mehr
    if (cur.some((v, i) => v >= s0[0] - EPS * Math.max(1, s0[0]) && !has[i])) break;
    let best = -1,
      bs = s0;
    for (let j = 0; j < bundles.length; j++) {
      const sc = score(rem.map((r, i) => val(i, r - give[j][i])));
      if (less(sc, bs)) {
        best = j;
        bs = sc;
      }
    }
    if (best < 0) break;
    for (let i = 0; i < mats.length; i++) rem[i] -= give[best][i];
    use[best]++;
    pulls++;
  }
  return { use, pulls, rem };
}

// Szenario „mit Multiphasics“ für einen Plan. Jeder Plan rechnet so, als stünde ihm der ganze Bestand zur
// Verfügung (Entscheidung Ben, 19.12.2026) – Ergebnisse mehrerer Pläne nicht addieren.
function mpCalc(p) {
  if (!p || !p.hasPlanData || !s.mp || !s.mp.bundles || !s.mp.bundles.length) return null;
  const fc = planForecast(p);
  if (!fc) return null;
  const bal = mpBalance(),
    cost = Math.max(...s.mp.bundles.map((b) => b.cost)),
    budget = bal.v != null ? Math.floor(bal.v / cost) : 0,
    rel = fc.res.filter((x) => !x.common && x.miss > 0),
    rateOk = (x) => x.st.n >= FC_MIN && x.st.real > 0,
    useDays = rel.length > 0 && rel.every(rateOk),
    mats = rel.map((x) => ({ m: x.m, miss: x.miss, w: useDays ? 1 / x.st.real : 1 / x.miss, rate: useDays ? x.st.real : null })),
    inPack = (m) => s.mp.bundles.some((b) => b.give[m] > 0),
    cover = mats.filter((x) => inPack(x.m)),
    days = (x, r) => Math.max(0, r) / x.rate;
  // mit Bestand: alle fehlenden Materialien zählen, damit nur Pulls gezählt werden, die das Datum vorziehen
  const a = mpAllocate(mats, s.mp.bundles, budget),
    // komplett decken: nur Materialien, die es in den Paketen gibt
    full = cover.length ? mpAllocate(cover, s.mp.bundles, MP_MAX_PULLS) : { use: [], pulls: 0, rem: [] },
    fullOk = !cover.length || full.rem.every((r) => r <= 0);
  const rows = mats.map((x, i) => ({
    m: x.m,
    miss: x.miss,
    got: Math.min(x.miss, x.miss - a.rem[i]),
    left: Math.max(0, a.rem[i]),
    d0: useDays ? days(x, x.miss) : null,
    d1: useDays ? days(x, a.rem[i]) : null,
    inPack: inPack(x.m),
  }));
  let d0 = null,
    d1 = null,
    driver = null;
  if (useDays) {
    d0 = Math.max(...rows.map((r) => r.d0));
    d1 = Math.max(...rows.map((r) => r.d1));
    const dr = rows.reduce((p1, r) => (r.d1 > (p1 ? p1.d1 : -1) ? r : p1), null);
    driver = d1 > 0 ? dr.m : null;
  } else if (rel.length) {
    const dr = rows.reduce((p1, r) => (r.left / r.miss > (p1 ? p1.left / p1.miss : -1) ? r : p1), null);
    driver = dr && dr.left > 0 ? dr.m : null;
  }
  const opsNow = mpOpsNow();
  return {
    fc,
    bal,
    cost,
    budget,
    useDays,
    none: !rel.length,
    noPack: rel.length > 0 && !cover.length,
    alloc: s.mp.bundles.map((b, j) => ({ b, n: a.use[j] || 0 })).filter((x) => x.n > 0),
    pulls: a.pulls,
    rows,
    d0,
    d1,
    driver,
    driverInPack: driver ? inPack(driver) : true,
    spentAll: a.pulls >= budget,
    full: {
      ok: fullOk,
      pulls: full.pulls,
      credits: full.pulls * cost,
      alloc: s.mp.bundles.map((b, j) => ({ b, n: full.use[j] || 0 })).filter((x) => x.n > 0),
    },
    notInPack: mats.filter((x) => !inPack(x.m)).map((x) => x.m),
    opsWarn: s.mp.ops != null && opsNow != null && opsNow !== s.mp.ops ? { file: s.mp.ops, now: opsNow } : null,
  };
}
function mpDays(base, d) {
  return new Date(base + d * 864e5).setHours(0, 0, 0, 0);
}
function renderMp(p) {
  const el = $("mpCard");
  if (!el) return;
  if (!s.mp || !s.mp.bundles || !s.mp.bundles.length) {
    el.innerHTML = `<div class="mpEmpty"><p class="muted">${_t("mp.keine_pakete")}</p><button class="miniBtn" id="mpLoadBtn">${_t("mp.pakete_einlesen")}</button></div>`;
    $("mpLoadBtn").onclick = () => $("mpFile").click();
    return;
  }
  const on = s.mpOn !== false,
    head = `<label class="mpSw"><input type="checkbox" id="mpOn"${on ? " checked" : ""}> ${_t("mp.einrechnen")}</label>`;
  const c = on ? mpCalc(p) : null;
  if (!on || !c) {
    el.innerHTML = `<div class="mpTop">${head}<span class="muted">${on ? _t("pk.erst_aktiv") : _t("mp.aus")}</span></div>`;
    $("mpOn").onchange = (e) => ((s.mpOn = e.target.checked), persist(), renderMp(p));
    return;
  }
  const f = (v) => fx(Math.round(v)),
    cr = (n) => fx(n * c.cost),
    base = c.fc.base,
    yb = typeof shipYardBlock === "function" ? shipYardBlock(p) : null;
  let h = `<div class="mpTop">${head}<span class="muted">${
    c.bal.v != null
      ? _t("mp.bestand", { v: fx(c.bal.v), n: fx(c.budget), c: fx(c.cost) })
      : c.bal.old
        ? _t("mp.bestand_alt")
        : _t("mp.bestand_fehlt")
  }</span></div>`;
  if (c.opsWarn) h += `<div class="mpWarn">${_t("mp.ops_warn", { a: c.opsWarn.file, b: c.opsWarn.now })}</div>`;
  if (c.none) {
    el.innerHTML = h + `<p class="muted">${_t("dash.alle_relevanten")}</p>`;
    $("mpOn").onchange = (e) => ((s.mpOn = e.target.checked), persist(), renderMp(p));
    return;
  }
  if (c.noPack) h += `<p class="muted">${_t("mp.nichts_im_paket", { list: c.notInPack.map(escAttr).join(", ") })}</p>`;
  else {
    // Kennzahlen
    const gain = c.useDays && c.d1 != null ? Math.round((mpDays(base, c.d0) - mpDays(base, c.d1)) / 864e5) : null,
      dt = (d) => (d <= 0 ? _t("common.gedeckt") : fcTooFar(d) ? _t("fc.far") : fcDate(base, d));
    h += `<div class="mpKpi"><div><span class="muted">${_t(yb ? "mp.k_res_ohne" : "mp.k_ohne")}</span><b>${c.useDays ? dt(c.d0) : "–"}</b></div><div class="on"><span class="muted">${_t(yb ? "mp.k_res_mit" : "mp.k_mit")}</span><b>${c.useDays && c.pulls ? dt(c.d1) : "–"}</b></div><div><span class="muted">${_t("mp.k_gewinn")}</span><b>${gain != null && c.pulls ? _t(gain === 1 ? "mp.tag1" : "mp.tage", { n: fx(gain) }) : "–"}</b></div><div><span class="muted">${_t("mp.k_eingesetzt")}</span><b>${c.pulls ? cr(c.pulls) : "–"}</b></div></div>`;
    if (!c.useDays) h += `<p class="muted">${_t("mp.ohne_raten")}</p>`;
    h += `<div class="mpShare">${_t("mp.gemeinsam")}</div>`;
    // Pulls je Paket
    h += `<h4>${_t("mp.so_einsetzen")}</h4>`;
    h += c.pulls
      ? `<table class="histTable mpT"><thead><tr><th>${_t("mp.th_paket")}</th><th>${_t("mp.th_pulls")}</th><th>${_t("mp.th_credits")}</th></tr></thead><tbody>${c.alloc
          .slice()
          .sort((x, y) => y.n - x.n)
          .map((x) => `<tr><td>${escAttr(x.b.name)}</td><td>${fx(x.n)}</td><td>${cr(x.n)}</td></tr>`)
          .join("")}<tr class="sum"><td>${_t("mp.summe")}</td><td>${fx(c.pulls)}</td><td>${cr(c.pulls)}</td></tr></tbody></table>`
      : `<p class="muted">${c.bal.v != null && c.budget === 0 ? _t("mp.zu_wenig_credits", { c: fx(c.cost) }) : c.bal.v == null ? _t("mp.ohne_bestand") : _t("mp.bringt_nichts")}</p>`;
    // Wirkung je Material
    h += `<h4>${_t("mp.wirkung")}</h4><div class="histWrap"><table class="histTable mpT"><thead><tr><th>${_t("common.material")}</th><th>${_t("pk.th_fehlt")}</th><th>${_t("mp.th_aus")}</th><th>${_t("mp.th_danach")}</th>${c.useDays ? `<th>${_t("mp.th_tage_ohne")}</th><th>${_t("mp.th_tage_mit")}</th>` : ""}</tr></thead><tbody>${c.rows
      .map(
        (r) =>
          `<tr${r.m === c.driver ? ' class="drv"' : ""}><td>${escAttr(r.m)}${r.inPack ? "" : ` <span class="muted">(${_t("mp.nicht_im_paket")})</span>`}</td><td>${fmt(r.miss)}</td><td>${r.got > 0 ? fmt(r.got) : "–"}</td><td>${r.left > 0 ? fmt(r.left) : `<span class="ok">${_t("common.gedeckt")}</span>`}</td>${c.useDays ? `<td>${f(r.d0)}</td><td>${f(r.d1)}</td>` : ""}</tr>`,
      )
      .join("")}</tbody></table></div>`;
    if (c.driver && c.pulls)
      h += `<p class="muted">${
        !c.driverInPack
          ? _t("mp.grenze_nicht", { m: escAttr(c.driver) })
          : c.spentAll
            ? _t("mp.grenze_bestand", { m: escAttr(c.driver) })
            : _t("mp.grenze_paket", { m: escAttr(c.driver) })
      }</p>`;
    // komplett decken
    h += `<h4>${_t("mp.komplett")}</h4><p>${
      !c.full.ok
        ? _t("mp.komplett_nicht", { n: fx(MP_MAX_PULLS) })
        : _t("mp.komplett_txt", {
            n: fx(c.full.pulls),
            c: fx(c.full.credits),
            list: c.full.alloc.map((x) => escAttr(x.b.name) + " " + fx(x.n)).join(" · "),
          }) +
          " " +
          (c.bal.v == null
            ? ""
            : c.full.credits > c.bal.v
              ? _t("mp.komplett_fehlen", { v: fx(c.full.credits - c.bal.v) })
              : _t("mp.komplett_reicht", { v: fx(c.bal.v - c.full.credits) }))
    }${c.notInPack.length ? " " + _t("mp.komplett_ohne", { list: c.notInPack.map(escAttr).join(", ") }) : ""}</p>`;
  }
  h += `<p class="muted mpNote">${_t("mp.note", { d: s.mp.read ? new Date(s.mp.read).toLocaleDateString(LOC()) : "–", ops: s.mp.ops != null ? s.mp.ops : "?" })}</p>`;
  el.innerHTML = h;
  $("mpOn").onchange = (e) => ((s.mpOn = e.target.checked), persist(), renderMp(p));
}
// Seite „Daten & Import“: Stand der Paketdaten und des Credit-Bestands
function renderMpImport() {
  const el = $("mpSummary");
  if (!el) return;
  const bal = mpBalance(),
    b = bal.v != null ? _t("mp.imp_bestand", { v: fx(bal.v) }) : bal.old ? _t("mp.bestand_alt") : _t("mp.bestand_fehlt");
  if (!s.mp || !s.mp.bundles) {
    el.innerHTML = _t("mp.imp_leer") + "<br>" + b;
    return;
  }
  const now = mpOpsNow();
  el.innerHTML =
    _t("mp.imp_stand", {
      n: s.mp.bundles.length,
      d: s.mp.read ? new Date(s.mp.read).toLocaleDateString(LOC()) : fdt(s.mp.importedAt),
      ops: s.mp.ops != null ? s.mp.ops : "?",
    }) +
    (s.mp.ops != null && now != null && now !== s.mp.ops ? ` <span class="mpWarnTxt">${_t("mp.ops_warn", { a: s.mp.ops, b: now })}</span>` : "") +
    "<br>" +
    b;
}
$("mpFile").onchange = async (e) => {
  const f = e.target.files && e.target.files[0];
  $("mpFile").value = "";
  if (f) await importMpBundles(await f.text(), f.name);
};
$("mpLoadBtn2").onclick = () => $("mpFile").click();
