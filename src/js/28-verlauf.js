// 4.0 Teil 1: Zeitleiste aller Ziele, Verlauf der Prognose, Einkommen je Woche.
// Achtung: läuft schon beim ersten render() – keine let/const/var-Werte auf oberster Ebene, nur Funktionen.

function vzDay() {
  return 864e5;
}
function vzFmtD(t) {
  return new Date(t).toLocaleDateString(LOC(), { day: "numeric", month: "numeric" });
}
// Datum mit Jahr, wenn es nicht im laufenden Jahr liegt
function vzFmtDY(t) {
  const d = new Date(t);
  return d.getFullYear() === new Date().getFullYear()
    ? vzFmtD(t)
    : d.toLocaleDateString(LOC(), { day: "numeric", month: "numeric", year: "2-digit" });
}
function vzSvgOpen(W, H) {
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block" role="img">`;
}
// Fortschritt eines Plans in % (Fehlmenge gegen Bedarf, relevante Materialien ohne 7★ Common)
function vzProgress(p) {
  if (!p || !p.hasPlanData) return null;
  let need = 0,
    miss = 0;
  for (const r of getPlanResources(p)) {
    if (isLatinumMat(r[0])) continue;
    const n = r[5] || r[2];
    if (!(n > 0)) continue;
    need += n;
    miss += Math.min(Math.max(r[3], 0), n);
  }
  return need > 0 ? Math.max(0, Math.min(100, (1 - miss / need) * 100)) : null;
}

// ---------------------------------------------------------------- Zeitleiste aller Ziele
function timelineRows(now) {
  const rows = [],
    D = vzDay();
  for (const g of Array.isArray(s.goals) ? s.goals : []) {
    const b = new Date(g.at).getTime(),
      a = g.since ? new Date(g.since).getTime() : b - 7 * D;
    rows.push({ name: g.name, a: Math.min(a, b), b, kind: "done" });
  }
  const etaOf = {};
  for (const p of s.plans) {
    const st = calcPlanStatus(p);
    p.status = st;
    p.hasPlanData = st === "active"; // render() setzt das sonst nur für den gewählten Plan
    const fc = p.hasPlanData ? planForecast(p) : null,
      o = fc && fc.overall,
      blocked = isShip(p) && typeof shipYardBlock === "function" ? shipYardBlock(p) : null,
      real = o && o.real != null && !blocked ? fc.base + o.real * D : null;
    if (real) etaOf[p.id] = real;
    const since = planSince(p),
      pred = typeof validAfter === "function" ? validAfter(p) : null,
      predEnd = pred ? etaOf[pred.id] || null : null;
    if (st === "active" && real) {
      rows.push({
        name: p.name,
        a: since ? new Date(since).getTime() : now,
        b: real,
        lo: o.cons != null && o.opt != null ? fc.base + Math.min(o.cons, o.opt) * D : null,
        hi: o.cons != null && o.opt != null ? fc.base + Math.max(o.cons, o.opt) * D : null,
        pct: vzProgress(p),
        kind: "active",
      });
    } else {
      rows.push({
        name: p.name,
        a: predEnd || now,
        b: null,
        kind: "wait",
        note: pred ? _t("vz.wartet", { name: pred.name }) : blocked ? _t("vz.wartet_werft", { n: blocked.yard }) : _t("vz.nicht_aktiv"),
      });
    }
  }
  return rows;
}
function renderTimeline() {
  const el = $("tlBody");
  if (!el) return;
  const now = Date.now(),
    D = vzDay(),
    all = timelineRows(now);
  // ab 5.9: erreichte Ziele nicht mehr je eine Zeile, sondern als ✓ in einer gemeinsamen Zeile „Erreicht“;
  // am selben Tag erreichte werden zu einem Haken zusammengefasst (Namen im Tooltip und in der Beschriftung)
  const done = all.filter((r) => r.kind === "done").sort((x, y) => x.b - y.b),
    rows = all.filter((r) => r.kind !== "done");
  const clusters = [];
  for (const r of done) {
    const k = new Date(r.b).toDateString(),
      c = clusters.find((x) => x.k === k);
    c ? c.items.push(r) : clusters.push({ k, t: r.b, items: [r] });
  }
  if (done.length) rows.unshift({ kind: "doneRow", name: _t("vz.erreicht_zeile", { n: done.length }), a: Math.min(...done.map((r) => r.a)), b: null, clusters });
  if (!rows.length) {
    el.innerHTML = `<p class="muted">${_t("vz.keine")}</p>`;
    return;
  }
  // Zeitraum: bis zum spätesten Fertigdatum (ohne Band), höchstens 3 Jahre – spätere Termine werden abgeschnitten
  let t0 = Math.min(...rows.map((r) => r.a), now),
    t1 = Math.min(Math.max(...rows.map((r) => r.b || now), now + 30 * D) + 45 * D, now + 3 * 365 * D);
  t0 -= 5 * D;
  const W = 1100,
    L = 190,
    R = 150,
    T = 34,
    RH = 50,
    H = T + rows.length * RH + 34 + (done.length ? 16 : 0),
    X = (t) => L + ((t - t0) / (t1 - t0)) * (W - L - R);
  let g = "";
  const m0 = new Date(t0);
  m0.setDate(1);
  m0.setHours(0, 0, 0, 0);
  // Beschriftung nach Länge des Zeitraums: Monate, Quartale oder Halbjahre
  const months = (t1 - t0) / (30.4 * D),
    stepM = months > 30 ? 6 : months > 14 ? 3 : 1;
  for (let m = new Date(m0); m.getTime() <= t1; m.setMonth(m.getMonth() + stepM)) {
    const x = X(m.getTime());
    if (x < L - 1) continue;
    g += `<line x1="${x}" x2="${x}" y1="${T - 8}" y2="${H - 26}" class="vzGrid"/><text x="${x + 4}" y="${T - 14}" class="vzAx">${m.toLocaleDateString(LOC(), { month: "short", year: "2-digit" })}</text>`;
  }
  rows.forEach((r, i) => {
    const y = T + i * RH + (done.length && i ? 16 : 0),
      xa = X(r.a),
      cut = r.b != null && r.b > t1,
      xb = r.b != null ? X(Math.min(r.b, t1)) : xa + 90;
    g += `<text x="${L - 12}" y="${y + 22}" class="vzName${r.kind === "done" ? " dim" : ""}" text-anchor="end">${escAttr(r.name)}</text>`;
    if (r.kind === "doneRow") {
      // ab 5.10: kurze Beschriftung („14.11. · 3“), nur bei nahen Nachbarn versetzt; Namen im Tooltip
      let lastX = -999,
        lastW = 0,
        lane = 0;
      g += r.clusters
        .map((c) => {
          const x = X(c.t),
            n = c.items.length,
            lab = vzFmtD(c.t) + " · " + (n > 1 ? n : c.items[0].name);
          // Breite grob schätzen (Mono ~6,3 px je Zeichen); überlappt das Label den Nachbarn, eine Zeile tiefer
          const w = lab.length * 6.3;
          lane = x - lastX < (w + lastW) / 2 + 10 ? 1 - lane : 0;
          lastX = x;
          lastW = w;
          return (
            `<g class="vzDoneMark"><title>${escAttr(_t("vz.erreicht", { d: vzFmtDY(c.t) }) + ": " + c.items.map((x2) => x2.name).join(", "))}</title><circle cx="${x}" cy="${y + 16}" r="10" class="vzDoneDot"/>` +
            `<text x="${x}" y="${y + 20}" class="vzOk" text-anchor="middle">${n > 1 ? n : "✓"}</text>` +
            `<text x="${x}" y="${y + 40 + lane * 13}" class="vzAx" text-anchor="middle">${escAttr(lab)}</text></g>`
          );
        })
        .join("");
    }
    else if (r.kind === "done")
      g += `<rect x="${xa}" y="${y + 8}" width="${Math.max(xb - xa, 8)}" height="20" rx="6" class="vzDone"/><text x="${xb + 8}" y="${y + 23}" class="vzOk">✓</text><text x="${xb + 26}" y="${y + 23}" class="vzAx">${_t("vz.erreicht", { d: vzFmtDY(r.b) })}</text>`;
    else if (r.kind === "active") {
      if (r.lo != null && r.hi != null)
        g += `<rect x="${X(Math.min(r.lo, t1))}" y="${y + 31}" width="${Math.max(X(Math.min(r.hi, t1)) - X(Math.min(r.lo, t1)), 4)}" height="6" rx="3" class="vzBand"/>${r.hi > t1 ? `<text x="${X(t1) + 4}" y="${y + 38}" class="vzAx">…</text>` : ""}`;
      const w = Math.max(xb - xa, 8),
        pc = r.pct == null ? 0 : r.pct / 100;
      const cov = !cut && r.b <= now;
      g += `<rect x="${xa}" y="${y + 8}" width="${w}" height="20" rx="3" class="vzAct${cov ? " ok" : ""}"/><rect x="${xa}" y="${y + 8}" width="${w * pc}" height="20" rx="3" class="vzActFill${cov ? " ok" : ""}"/><text x="${Math.max(xb, cov ? X(now) : xb) + 10}" y="${y + 23}" class="vzLbl${cov ? " ok" : ""}">${_t(cut ? "vz.erst" : cov ? "vz.gedeckt_seit" : "vz.vorauss", { d: vzFmtDY(r.b) })}</text>`;
    } else
      g += `<rect x="${xa}" y="${y + 8}" width="90" height="20" rx="6" class="vzWait"/><text x="${xa + 98}" y="${y + 23}" class="vzAx">${escAttr(r.note)}</text>`;
  });
  g += `<line x1="${X(now)}" x2="${X(now)}" y1="${T - 8}" y2="${H - 26}" class="vzNow"/><text x="${X(now)}" y="${H - 8}" class="vzNowT" text-anchor="middle">${_t("common.heute")}</text>`;
  el.innerHTML =
    vzSvgOpen(W, H) +
    g +
    `</svg><p class="muted" style="margin:6px 0 0;font-size:12px">${_t("vz.einzeln")}</p>`;
}

// ---------------------------------------------------------------- Verlauf der Prognose
function renderFcHistory() {
  const el = $("fhBody");
  if (!el) return;
  const p = activePlan(),
    L = ((s.fcLog || {})[p && p.id] || []).filter((x) => x.eta != null && Number.isFinite(x.eta) && x.eta > 0);
  if (!p || L.length < 2) {
    el.innerHTML =
      `<p class="muted">${_t("vz.fh_leer")}</p>`;
    return;
  }
  // ab 5.10: Stil wie das Ressourcen-Diagramm – Linie + Band, Ereignisse als Leiste unter der Achse,
  // „heute“, Tages-Achse, Werte beim Darüberfahren
  const D = vzDay(),
    W = 1100,
    H = 300,
    Lm = 86,
    Rm = 20,
    T = 18,
    EV = 26,
    B = 28,
    plotB = H - B - EV,
    evY = plotB + EV / 2 + 2,
    tOf = (x) => new Date(x.d + "T12:00:00").getTime(),
    now = Date.now(),
    tmin = tOf(L[0]) - D / 2,
    tmax = Math.max(tOf(L[L.length - 1]), now) + D * 0.8,
    lo = Math.min(...L.map((x) => x.opt || x.eta)) - 3 * D,
    hi = Math.max(...L.map((x) => x.cons || x.eta)) + 3 * D,
    X = (t) => Lm + ((t - tmin) / (tmax - tmin)) * (W - Lm - Rm),
    Y = (e) => T + ((hi - e) / (hi - lo)) * (plotB - T),
    dd = (t) => new Date(t).toLocaleDateString(LOC(), { day: "2-digit", month: "2-digit" }),
    mono = 'font-family="IBM Plex Mono,monospace" font-size="11.5"';
  let g = `<defs><filter id="fhGl" x="-5%" y="-20%" width="110%" height="140%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`;
  // y-Achse: Datum, Raster alle 1/2/4 Wochen je nach Spanne
  const spanW = (hi - lo) / (7 * D),
    yStep = (spanW > 16 ? 28 : spanW > 8 ? 14 : 7) * D,
    d0 = new Date(lo);
  d0.setHours(0, 0, 0, 0);
  while (d0.getDay() !== 1) d0.setDate(d0.getDate() + 1);
  for (let t = d0.getTime(); t < hi; t += yStep)
    g += `<line x1="${Lm}" x2="${W - Rm}" y1="${Y(t)}" y2="${Y(t)}" class="gridLine"/><text x="${Lm - 8}" y="${Y(t) + 4}" class="chartText" text-anchor="end" ${mono}>${dd(t)}</text>`;
  // x-Achse: Tage (bei langen Zeiträumen ausgedünnt)
  const days = Math.round((tmax - tmin) / D),
    xStep = days > 60 ? 14 : days > 21 ? 7 : days > 10 ? 2 : 1,
    x0 = new Date(tOf(L[0]));
  for (let t = x0.getTime(), i = 0; t <= tmax; t += D, i++)
    if (i % xStep === 0)
      g += `<line class="axis" x1="${X(t)}" x2="${X(t)}" y1="${plotB}" y2="${plotB + 4}"/><text x="${X(t)}" y="${H - 8}" class="chartText" text-anchor="middle" ${mono}>${dd(t)}</text>`;
  g += `<line class="axis" x1="${Lm}" x2="${W - Rm}" y1="${plotB}" y2="${plotB}"/>`;
  if (now >= tmin && now <= tmax)
    g += `<line class="chToday" x1="${X(now)}" x2="${X(now)}" y1="${T}" y2="${plotB}"/><text class="chTodayT" x="${X(now)}" y="${T - 4}" text-anchor="middle" font-size="10.5">${_t("chart.heute")}</text>`;
  const bandPts = L.filter((x) => x.cons && x.opt);
  if (bandPts.length > 1)
    g += `<polygon points="${bandPts.map((x) => X(tOf(x)) + "," + Y(x.cons)).join(" ")} ${bandPts
      .slice()
      .reverse()
      .map((x) => X(tOf(x)) + "," + Y(x.opt))
      .join(" ")}" class="chBand"/>`;
  g += `<polyline points="${L.map((x) => X(tOf(x)) + "," + Y(x.eta)).join(" ")}" class="series" filter="url(#fhGl)"/>`;
  g += L.map((x) => `<circle cx="${X(tOf(x))}" cy="${Y(x.eta)}" r="3" class="point"/>`).join("");
  const last = L[L.length - 1];
  g += `<circle cx="${X(tOf(last))}" cy="${Y(last.eta)}" r="5" class="chLast" filter="url(#fhGl)"/><text x="${X(tOf(last)) - 8}" y="${Y(last.eta) - 10}" text-anchor="end" class="chEndT" ${mono}>${new Date(last.eta).toLocaleDateString(LOC())}</text>`;
  // Ereignis-Leiste: Plan-Importe und geänderte Packs
  const marks = [];
  for (const e of planImportEvents(p)) if (e.t >= tmin && e.t <= tmax) marks.push({ t: e.t, c: EV_COL.plan, l: _t("ev.lab_plan") });
  for (let i = 1; i < L.length; i++)
    if (L[i].packs != null && L[i - 1].packs != null && L[i].packs !== L[i - 1].packs)
      marks.push({ t: tOf(L[i]), c: EV_COL.pack, l: _t("vz.packs_geaendert", { a: L[i - 1].packs, b: L[i].packs }) });
  marks.sort((a, b) => a.t - b.t);
  if (marks.length) g += `<text x="${Lm - 8}" y="${evY + 4}" text-anchor="end" class="chartText" font-size="10" letter-spacing="1">${_t("chart.ev_lane")}</text>`;
  for (const m of marks) g += `<path d="M${X(m.t)} ${evY - 5} l5 5 l-5 5 l-5 -5z" fill="${m.c}"/>`;
  const wk = L.filter((x) => tOf(last) - tOf(x) >= 6.5 * D).pop(),
    diff = wk ? Math.round((wk.eta - last.eta) / D) : null,
    sub =
      diff == null
        ? _t("vz.kein_wert")
        : diff > 0
          ? _t(diff === 1 ? "vz.frueher1" : "vz.frueher", { n: diff })
          : diff < 0
            ? _t(diff === -1 ? "vz.spaeter1" : "vz.spaeter", { n: -diff })
            : _t("vz.unveraendert");
  const leg =
    `<div class="chLegend"><span><i class="lgLine"></i>${_t("vz.leg_real")}</span>` +
    (bandPts.length > 1 ? `<span><i class="lgBand"></i>${_t("chart.leg_band")}</span>` : "") +
    (marks.some((m) => m.c === EV_COL.plan) ? `<span><i class="lgEv" style="background:${EV_COL.plan}"></i>${_t("ev.lab_plan")}</span>` : "") +
    (marks.some((m) => m.c === EV_COL.pack) ? `<span><i class="lgEv" style="background:${EV_COL.pack}"></i>${_t("vz.leg_packs")}</span>` : "") +
    `</div>`;
  el.innerHTML =
    `<div class="chartBox fhBox">` +
    leg +
    vzSvgOpen(W, H) +
    g +
    `<line class="fhHl" y1="${T}" y2="${plotB}" style="display:none"/></svg><div class="chartTip"></div></div>` +
    `<div class="chartStats chK4 fhK"><div><span class="muted">${_t("vz.aktuell")}</span><b>${new Date(last.eta).toLocaleDateString(LOC())}</b><small>${sub}</small></div><div><span class="muted">${_t("vz.frueh_spaet")}</span><b>${dd(Math.min(...L.map((x) => x.eta)))} – ${dd(Math.max(...L.map((x) => x.eta)))}</b><small>${_t("vz.zeitraum")}</small></div><div><span class="muted">${_t("vz.eintraege")}</span><b>${L.length}</b><small>${_t("vz.seit", { d: new Date(tOf(L[0])).toLocaleDateString(LOC()) })}</small></div></div>`;
  // Werte beim Darüberfahren
  const box = el.querySelector(".fhBox"),
    svg = box.querySelector("svg"),
    tip = box.querySelector(".chartTip"),
    hl = svg.querySelector(".fhHl");
  const hide = () => {
    tip.classList.remove("on");
    hl.style.display = "none";
  };
  svg.addEventListener("mousemove", (e) => {
    const m = svg.getScreenCTM();
    if (!m) return;
    const px = (e.clientX - m.e) / m.a,
      py = (e.clientY - m.f) / m.d;
    let x, html;
    if (py > plotB + 2) {
      const n = marks.map((v) => ({ v, d: Math.abs(X(v.t) - px) })).sort((a, b) => a.d - b.d)[0];
      if (!n || n.d * m.a > 16) return hide();
      x = X(n.v.t);
      html = `<span class="muted">${dd(n.v.t)}</span><br>${escAttr(n.v.l)}`;
    } else {
      const n = L.map((v) => ({ v, d: Math.abs(X(tOf(v)) - px) })).sort((a, b) => a.d - b.d)[0].v;
      x = X(tOf(n));
      html =
        `<span class="muted">${_t("vz.prognose_vom", { d: dd(tOf(n)) })}${n.packs != null ? " · " + _t("dash.n_packs", { n: n.packs }) : ""}</span><br><b>${new Date(n.eta).toLocaleDateString(LOC())}</b>` +
        (n.cons && n.opt ? `<br><span class="muted">${new Date(n.opt).toLocaleDateString(LOC())} – ${new Date(n.cons).toLocaleDateString(LOC())}</span>` : "");
    }
    hl.setAttribute("x1", x);
    hl.setAttribute("x2", x);
    hl.style.display = "";
    tip.innerHTML = html;
    tip.classList.add("on");
    const br = box.getBoundingClientRect(),
      sx = m.a * x + m.e - br.left;
    let left = sx + 14;
    if (left + tip.offsetWidth > box.clientWidth - 4) left = sx - tip.offsetWidth - 14;
    tip.style.left = Math.max(4, left) + "px";
    tip.style.top = "40px";
  });
  svg.addEventListener("mouseleave", hide);
}

// ---------------------------------------------------------------- Einkommen je Woche
function incomeMats() {
  return ["Σ-Tritanium", "Σ-Parsteel", "Σ-Dilithium"]
    .concat(MATERIALS.filter((m) => /^7★ (Rare|Uncommon) /.test(m)));
}
// Gebäude, die für Plan p oder Material m eine Rolle spielen
function bldRelevant(p, m, name) {
  if (!name) return false;
  const short = String(m).replace(/^Σ-/, "").replace(/^7★ /, ""),
    mine = name.toLowerCase().includes(short.toLowerCase()) && /Generator|Warehouse|Vault|Lager|Tresor/i.test(name);
  const req = ((p && p.planData && p.planData.requiredBuildings) || []).some((b) => b.name === name);
  return mine || req;
}
function weeklyIncome(p, m) {
  const D = vzDay(),
    st = rateStats(p, m),
    ov = s.rateOverrides || {},
    wk = {};
  const wkKey = (t) => {
    const d = new Date(t);
    d.setHours(0, 0, 0, 0);
    d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
    return d.getTime();
  };
  for (const r of st.rows) {
    // Abschnitt anteilig auf die Wochen verteilen (Wochenstart per Datum, nicht per +7·24h – Sommerzeit)
    for (let t = wkKey(+r.from); t < +r.to; ) {
      const nx = new Date(t);
      nx.setDate(nx.getDate() + 7);
      const a = Math.max(t, +r.from),
        b = Math.min(nx.getTime(), +r.to),
        days = (b - a) / D;
      if (days <= 0) {
        t = nx.getTime();
        continue;
      }
      const w = (wk[t] = wk[t] || { t, days: 0, sum: 0, incDays: 0, incSum: 0, rows: [] });
      w.days += days;
      w.sum += r.rate * days;
      if (r.included) {
        w.incDays += days;
        w.incSum += r.rate * days;
      }
      w.rows.push(r.key);
      t = nx.getTime();
    }
  }
  // unabhängige Gebäude je Woche
  const bs = bldSnaps();
  for (let i = 1; i < bs.length; i++)
    for (const c of bldChanges(bs[i - 1].snap.bld, bs[i].snap.bld)) {
      const w = wk[wkKey(bs[i].t)];
      if (w) (c.name && bldRelevant(p, m, c.name) ? (w.rel = w.rel || []) : (w.side = w.side || [])).push(c);
    }
  const pin = s.weekIncomeOk || {};
  return Object.values(wk)
    .sort((a, b) => a.t - b.t)
    .map((w) => {
      const unsure = !!w.side && !pin[m + "|" + w.t];
      return Object.assign(w, { rate: w.incDays > 0 ? w.incSum / w.incDays : null, unsure });
    })
    .filter((w) => w.rate != null);
}
var incomeSel = null;
function renderIncomeWeeks() {
  const el = $("iwBody");
  if (!el) return;
  const p = activePlan(),
    mats = incomeMats();
  incomeSel = mats.includes(incomeSel) ? incomeSel : mats[0];
  const sel = $("iwSel");
  if (sel && sel.options.length !== mats.length) sel.innerHTML = mats.map((m) => `<option>${escAttr(m)}</option>`).join("");
  if (sel) sel.value = incomeSel;
  const m = incomeSel,
    W6 = p && p.hasPlanData ? weeklyIncome(p, m).slice(-8) : [];
  if (W6.length < 2) {
    el.innerHTML = `<p class="muted">${_t("vz.zu_wenig")}</p>`;
    return;
  }
  const W = 1100,
    H = 300,
    Lm = 80,
    Rm = 20,
    T = 22,
    EV = 26,
    B = 28,
    plotB = H - B - EV,
    evY = plotB + EV / 2 + 2,
    mxRaw = Math.max(...W6.map((w) => w.rate), 1) * 1.12,
    rawSt = mxRaw / 4,
    p10 = Math.pow(10, Math.floor(Math.log10(rawSt))),
    stp = [1, 2, 2.5, 5, 10].map((k) => k * p10).find((k) => k >= rawSt),
    mx = Math.ceil(mxRaw / stp) * stp,
    slot = (W - Lm - Rm) / W6.length,
    X = (i) => Lm + slot * (i + 0.5),
    Y = (v) => T + ((mx - v) / mx) * (plotB - T),
    bw = Math.min(90, slot * 0.6),
    fv = (v) => (Math.abs(v) >= 1e6 ? _t("vz.mio", { n: (v / 1e6).toLocaleString(LOC(), { maximumFractionDigits: 2 }) }) : Math.round(v).toLocaleString(LOC()));
  let g = `<defs><pattern id="iwHatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2" height="5" fill="rgba(79,214,255,.35)"/></pattern></defs>`;
  for (let v = 0; v <= mx + stp / 2; v += stp)
    g += `<line x1="${Lm}" x2="${W - Rm}" y1="${Y(v)}" y2="${Y(v)}" class="gridLine"/><text x="${Lm - 8}" y="${Y(v) + 4}" class="vzAx" text-anchor="end">${fv(v)}</text>`;
  W6.forEach((w, i) => {
    const last = i === W6.length - 1,
      cls = w.unsure ? "vzBarX" : last ? "vzBarNow" : "vzBar",
      yv = Y(Math.max(w.rate, 0));
    g += `<rect x="${X(i) - bw / 2}" y="${yv}" width="${bw}" height="${Math.max(plotB - yv, 1)}" class="${cls}" data-wk="${w.t}"/><text x="${X(i)}" y="${yv - 6}" class="vzAx iwVal${w.unsure ? "" : " on"}" text-anchor="middle">${fv(w.rate)}</text>`;
    if (w.rel)
      g += `<path d="M${X(i)} ${evY - 5} l5 5 l-5 5 l-5 -5z" fill="${EV_COL.bld}"/>${w.rel.length > 1 ? `<text x="${X(i) + 8}" y="${evY - 2}" class="vzAx" font-size="9">${w.rel.length}</text>` : ""}`;
    g += `<text x="${X(i)}" y="${H - 8}" class="vzAx" text-anchor="middle">${_t("vz.kw", { n: isoWeek(w.t) })}${last ? " " + _t("vz.laufend") : ""}</text>`;
  });
  g += `<line class="axis" x1="${Lm}" x2="${W - Rm}" y1="${plotB}" y2="${plotB}"/>`;
  if (W6.some((w) => w.rel)) g += `<text x="${Lm - 8}" y="${evY + 4}" class="vzAx" text-anchor="end" font-size="10" letter-spacing="1">${_t("vz.ausbau_lane")}</text>`;
  const ok = W6.filter((w) => !w.unsure),
    avg = ok.length ? ok.reduce((a, w) => a + w.rate * w.incDays, 0) / ok.reduce((a, w) => a + w.incDays, 0) : null,
    cur = W6[W6.length - 1],
    tr = ok.length >= 3 && ok[0].rate > 0 ? (ok[ok.length - 1].rate / ok[0].rate - 1) * 100 : null;
  if (avg != null)
    g += `<line x1="${Lm}" x2="${W - Rm}" y1="${Y(avg)}" y2="${Y(avg)}" class="iwAvg"/><text x="${W - Rm - 4}" y="${Y(avg) - 6}" text-anchor="end" class="iwAvgT">Ø ${fv(avg)}</text>`;
  const leg =
    `<div class="chLegend"><span><i class="lgBar"></i>${_t("vz.leg_zaehlt")}</span>` +
    (W6.some((w) => w.unsure) ? `<span><i class="lgHatch"></i>${_t("vz.leg_unsicher")}</span>` : "") +
    (W6.some((w) => w.rel) ? `<span><i class="lgEv" style="background:${EV_COL.bld}"></i>${_t("vz.leg_ausbau")}</span>` : "") +
    (avg != null ? `<span><i class="lgNeed"></i>${_t("vz.avg_wochen", { n: W6.length })}</span>` : "") +
    `</div>`;
  el.innerHTML =
    `<div class="chartBox iwBox">` +
    leg +
    vzSvgOpen(W, H) +
    g +
    `</svg><div class="chartTip"></div></div><div class="chartStats chK4 iwK"><div><span class="muted">${_t("vz.diese_woche")}</span><b>${fv(cur.rate)}/${_t("common.tag")}</b><small>${_t(Math.round(cur.incDays) === 1 ? "vz.bisher1" : "vz.bisher", { n: Math.round(cur.incDays) })}${cur.unsure ? " · " + _t("vz.nebengeb") : ""}</small></div><div><span class="muted">${_t("vz.avg_wochen", { n: W6.length })}</span><b>${avg == null ? "–" : fv(avg) + "/" + _t("common.tag")}</b><small>${_t("vz.von_wochen", { a: ok.length, b: W6.length })}${W6.length - ok.length ? _t("vz.ausgelassen", { n: W6.length - ok.length }) : ""}</small></div><div><span class="muted">${_t("common.trend")}</span><b class="${tr == null ? "unk" : ""}">${tr == null ? _t("common.zu_wenig_daten") : (tr > 0 ? "+" : "") + Math.round(tr) + " %"}</b><small>${_t("vz.erste_letzte")}</small></div></div>`;
  el.querySelectorAll("rect.vzBarX").forEach((r) => {
    r.style.cursor = "pointer";
    r.onclick = () => {
      s.weekIncomeOk = s.weekIncomeOk || {};
      s.weekIncomeOk[m + "|" + r.dataset.wk] = true;
      save();
    };
  });
  // Werte und Ausbauten beim Darüberfahren
  const box = el.querySelector(".iwBox"),
    svg = box.querySelector("svg"),
    tip = box.querySelector(".chartTip");
  svg.addEventListener("mousemove", (e) => {
    const mt = svg.getScreenCTM();
    if (!mt) return;
    const px = (e.clientX - mt.e) / mt.a,
      i = Math.max(0, Math.min(W6.length - 1, Math.floor((px - Lm) / slot))),
      w = W6[i];
    if (px < Lm || px > W - Rm) return tip.classList.remove("on");
    tip.innerHTML =
      `<span class="muted">${_t("vz.woche_ab", { d: vzFmtD(w.t), n: w.days.toLocaleString(LOC(), { maximumFractionDigits: 1 }) })}</span><br><b>${fv(w.rate)}/${_t("common.tag")}</b>` +
      (w.unsure ? `<br><span class="muted">${_t("vz.tip_unsicher", { n: (w.side || []).length })}</span>` : "") +
      (w.rel ? `<br>${escAttr(bldChangeText(w.rel))}` : "");
    tip.classList.add("on");
    const br = box.getBoundingClientRect(),
      sx = mt.a * X(i) + mt.e - br.left;
    let left = sx + bw * mt.a * 0.5 + 10;
    if (left + tip.offsetWidth > box.clientWidth - 4) left = sx - bw * mt.a * 0.5 - tip.offsetWidth - 10;
    tip.style.left = Math.max(4, left) + "px";
    tip.style.top = "40px";
  });
  svg.addEventListener("mouseleave", () => tip.classList.remove("on"));
}
function renderVerlauf() {
  renderTimeline();
  renderReputation();
  renderFcHistory();
  renderIncomeWeeks();
}
