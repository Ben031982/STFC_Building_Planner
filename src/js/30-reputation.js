// ab 5.4: Fraktionsruf auf der Seite „Verlauf“ – Stufe, Fortschritt, Verlauf und Schätzung bis zur nächsten Stufe.
// Achtung: läuft schon beim ersten render() – keine let/const/var-Werte auf oberster Ebene, nur Funktionen.

function repFaction() {
  return REP_FACTIONS[s.repFaction] ? s.repFaction : "rom";
}
// Punkte gerundet: „119,24 Bio.“
function repFmt(v) {
  const big = Math.abs(v) >= 1e6;
  return new Intl.NumberFormat(LOC(), { maximumFractionDigits: big ? 2 : 0, notation: big ? "compact" : "standard" }).format(v);
}
function repSigned(v) {
  return (v > 0 ? "+" : "") + repFmt(v);
}
function repRankIndex(v) {
  let i = 0;
  for (let k = 0; k < REP_RANKS.length; k++) if (v >= REP_RANKS[k]) i = k;
  return i;
}
function repRankName(i) {
  return _t(`rep.r${i + 1}`);
}
// Alle Messpunkte einer Fraktion, zeitlich sortiert
function repPoints(f) {
  return s.snapshots
    .filter((x) => x && x.rep && isNum(x.rep[f]))
    .map((x) => ({ t: new Date(snapTime(x)).getTime(), v: x.rep[f] }))
    .sort((a, b) => a.t - b.t);
}
// Abschnitte mit Mindestabstand, wie bei den Materialien (snapIntervals)
function repSections(pts) {
  const out = [];
  let i = 0;
  for (let j = 1; j < pts.length; j++) {
    const days = (pts[j].t - pts[i].t) / 864e5;
    if (days < FC_GAP_DAYS) continue;
    const delta = pts[j].v - pts[i].v;
    out.push({ from: pts[i].t, to: pts[j].t, days, delta, rate: delta / days });
    i = j;
  }
  return out;
}
// Stufe, Tempo und Schätzung. reason: null = Schätzung möglich, sonst data | lock | fall | far | max.
function repModel(f) {
  const pts = repPoints(f);
  if (!pts.length) return null;
  const last = pts[pts.length - 1],
    i = repRankIndex(last.v),
    next = i + 1 < REP_RANKS.length ? REP_RANKS[i + 1] : null,
    min = REP_RANKS[i],
    lock = REP_LOCKS.includes(min) ? min : null,
    inWin = (t) => (last.t - t) / 864e5 <= FC_WINDOW_DAYS,
    all = repSections(pts).filter((r) => inWin(r.to));
  // An einer Sperre pendelt der Ruf oft nur hin und her. Gezählt wird dann erst ab der letzten Berührung der Sperre,
  // und nur, wenn er seither mindestens eine Woche gestiegen ist – sonst entstünde ein Datum aus einem Ausschlag.
  let cut = -1,
    bounced = false;
  if (lock != null)
    pts.forEach((p, k) => {
      if (!inWin(p.t) || p.v > lock) return;
      if (pts.slice(0, k).some((q) => inWin(q.t) && q.v > lock)) bounced = true;
      cut = k;
    });
  const sec = bounced ? repSections(pts.slice(cut)) : all,
    span = sec.reduce((a, r) => a + r.days, 0),
    real = span > 0 ? sec.reduce((a, r) => a + r.delta, 0) / span : null,
    band = rateBand(sec, real),
    left = next == null ? null : next - last.v,
    days = (r) => (left != null && r > 0 ? left / r : null),
    eta = { real: days(real), cons: days(band.cons), opt: days(band.opt) };
  let reason = null;
  if (next == null) reason = "max";
  else if (bounced && (sec.length < FC_MIN || span < 7)) reason = "lock";
  else if (sec.length < FC_MIN) reason = "data";
  else if (!(real > 0)) reason = bounced ? "lock" : "fall";
  else if (fcTooFar(eta.real)) reason = "far";
  if (fcTooFar(eta.cons)) eta.cons = null;
  return { f, pts, last, i, min, next, lock, left, real, n: sec.length, span, sections: all, eta, reason };
}
// Glatte Achsenwerte zwischen lo und hi
function repTicks(lo, hi, n) {
  const raw = (hi - lo) / n || 1,
    p = Math.pow(10, Math.floor(Math.log10(raw))),
    st = [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= raw * 0.999) || raw,
    out = [];
  for (let v = Math.floor(lo / st) * st; v < hi + st * 0.999; v += st) out.push(+v.toPrecision(12));
  return out;
}
// Datumsbeschriftung: bis 75 Tage einzelne Tage, darüber Monatsanfänge
function repDates(t0, t1) {
  const D = 864e5,
    out = [];
  if (t1 - t0 <= 75 * D) {
    const n = Math.max(1, Math.min(5, Math.floor((t1 - t0) / D)));
    for (let k = 0; k <= n; k++) {
      const t = t0 + ((t1 - t0) * k) / n;
      out.push({ t, l: vzFmtD(t) });
    }
    return out;
  }
  const step = Math.max(1, Math.ceil((t1 - t0) / (30.4 * D) / 6)),
    m = new Date(t0);
  m.setDate(1);
  m.setHours(0, 0, 0, 0);
  m.setMonth(m.getMonth() + 1);
  for (; m.getTime() <= t1; m.setMonth(m.getMonth() + step))
    out.push({ t: m.getTime(), l: m.toLocaleDateString(LOC(), { month: "short", year: "2-digit" }) });
  return out;
}
function repFrame(t0, t1, yt) {
  const W = 540,
    H = 270,
    L = 90,
    R = 18,
    T = 26,
    B = 34,
    lo = yt[0],
    hi = yt[yt.length - 1],
    X = (t) => +(L + 8 + ((t - t0) / (t1 - t0 || 1)) * (W - L - R - 16)).toFixed(1),
    Y = (v) => +(T + ((hi - v) / (hi - lo || 1)) * (H - T - B)).toFixed(1);
  let g = yt
    .map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="vzGrid"/><text x="${L - 8}" y="${Y(v) + 4}" class="vzAx" text-anchor="end">${repFmt(v)}</text>`)
    .join("");
  g += repDates(t0, t1)
    .map((d) => `<text x="${Math.min(Math.max(X(d.t), L + 14), W - R - 16)}" y="${H - 10}" class="vzAx" text-anchor="middle">${d.l}</text>`)
    .join("");
  return { W, H, L, R, T, B, X, Y, lo, hi, g };
}
function repSvg(F, g, aria) {
  return `<svg viewBox="0 0 ${F.W} ${F.H}" width="100%" style="display:block" role="img" aria-label="${escAttr(aria)}">${F.g}${g}</svg>`;
}
// Verlauf: alle Messpunkte, dazu Rufstufen und Sperren, die im Bild liegen
function repHistorySvg(m) {
  const P = m.pts,
    vs = P.map((p) => p.v),
    lo = Math.min(...vs),
    hi = Math.max(...vs),
    yt = repTicks(lo, hi > lo ? hi : lo + Math.max(Math.abs(lo) * 0.01, 1), 4);
  // Sperre direkt auf der untersten Linie: eine Linie Platz darunter, damit die Beschriftung nicht in der Kurve steht
  if (REP_LOCKS.includes(yt[0])) yt.unshift(2 * yt[0] - yt[1]);
  const F = repFrame(P[0].t, P[P.length - 1].t, yt);
  let g = "",
    lastY = -99;
  for (let k = REP_RANKS.length - 1; k >= 0; k--) {
    const v = REP_RANKS[k];
    if (v < F.lo || v > F.hi) continue;
    const y = F.Y(v);
    if (Math.abs(y - lastY) < 18) continue;
    lastY = y;
    const isLock = REP_LOCKS.includes(v);
    g += `<line x1="${F.L}" x2="${F.W - F.R}" y1="${y}" y2="${y}" class="${isLock ? "repLock" : "repRank"}"/><text x="${F.W - F.R}" y="${y > F.H - F.B - 18 ? y - 6 : y + 15}" class="${isLock ? "repLockT" : "repRankT"}" text-anchor="end">${escAttr(isLock ? _t("rep.sperre", { v: repFmt(v) }) : repRankName(k))}</text>`;
  }
  g += `<polyline points="${P.map((p) => F.X(p.t) + "," + F.Y(p.v)).join(" ")}" class="vzLine"/>`;
  const r = P.length > 40 ? 2 : 3.5;
  g += P.map((p) => `<circle cx="${F.X(p.t)}" cy="${F.Y(p.v)}" r="${r}" class="vzDot repDot"><title>${escAttr(fdt(p.t))} · ${p.v.toLocaleString(LOC())}</title></circle>`).join("");
  return repSvg(F, g, _t("rep.aria_a"));
}
// Weg bis zur nächsten Stufe: Messpunkte der letzten 6 Wochen, Schätzung mit Band schwache bis starke Wochen
function repPathSvg(m) {
  const D = 864e5,
    P = m.pts.filter((p) => (m.last.t - p.t) / D <= FC_WINDOW_DAYS),
    tr = m.last.t + m.eta.real * D,
    // schwache Wochen können sehr spät enden – das Bild endet spätestens bei der 1,6-fachen Dauer
    cap = m.last.t + m.eta.real * 1.6 * D,
    tc = m.eta.cons == null ? cap : Math.min(m.last.t + m.eta.cons * D, cap),
    consRate = m.eta.cons == null ? 0 : m.left / m.eta.cons,
    vc = Math.min(m.last.v + (consRate * (tc - m.last.t)) / D, m.next),
    t1 = tc + (tc - P[0].t) * 0.04,
    yt = repTicks(Math.min(...P.map((p) => p.v)), m.next, 4),
    F = repFrame(P[0].t, t1, yt),
    yn = F.Y(m.next),
    xr = F.X(tr),
    x0 = F.X(m.last.t),
    y0 = F.Y(m.last.v),
    today = new Date(m.last.t).toDateString() === new Date().toDateString(),
    left = xr < 300;
  let g = `<polygon points="${x0},${y0} ${F.X(m.last.t + m.eta.opt * D)},${yn} ${F.X(tc)},${yn} ${F.X(tc)},${F.Y(vc)}" class="repBand"/>`;
  g += `<line x1="${F.L}" x2="${F.W - F.R}" y1="${yn}" y2="${yn}" class="repRank on"/><text x="${left ? F.W - F.R : F.L + 6}" y="${yn - 8}" class="repRankT" text-anchor="${left ? "end" : "start"}">${escAttr(_t("rep.ziel", { r: repRankName(m.i + 1), v: repFmt(m.next) }))}</text>`;
  g += `<line x1="${x0}" y1="${y0}" x2="${xr}" y2="${yn}" class="repProj"/><polyline points="${P.map((p) => F.X(p.t) + "," + F.Y(p.v)).join(" ")}" class="vzLine"/>`;
  g += `<circle cx="${x0}" cy="${y0}" r="4" class="vzDot"/><text x="${Math.max(x0, F.L + 20)}" y="${y0 - 11 < yn + 12 ? y0 + 18 : y0 - 11}" class="vzLbl" text-anchor="middle">${today ? _t("common.heute") : vzFmtD(m.last.t)}</text>`;
  g += `<circle cx="${xr}" cy="${yn}" r="5" class="repGoal"/><text x="${Math.min(xr, F.W - F.R - 34)}" y="${yn - 10}" class="vzLbl" text-anchor="middle">${new Date(tr).toLocaleDateString(LOC(), m.eta.real > FC_YEAR ? { month: "short", year: "numeric" } : undefined)}</text>`;
  return repSvg(F, g, _t("rep.aria_b"));
}
function renderReputation() {
  const el = $("repBody"),
    sel = $("repSel");
  if (!el || !sel) return;
  const f = repFaction();
  sel.innerHTML = Object.entries(REP_FACTIONS)
    .map(([k, r]) => `<option value="${k}">${escAttr(factionLabel(r.name))}</option>`)
    .join("");
  sel.value = f;
  const m = repModel(f),
    scanBtn = `<button class="btn repScan">${_t("ui.neue_exporte_einlesen")}</button>`,
    wire = () => el.querySelectorAll(".repScan").forEach((b) => (b.onclick = () => $("careJsonBtn").click()));
  if (!m) {
    el.innerHTML = `<div class="repEmpty"><p class="muted">${_t("rep.leer")}</p>${scanBtn}</div>`;
    return wire();
  }
  const D = (n) => _t(Math.round(n) === 1 ? "fc.dur_tag" : "fc.dur_tage", { n: Math.round(n) }),
    rank = repRankName(m.i),
    nextName = m.next == null ? "" : repRankName(m.i + 1),
    pct = m.next == null ? 100 : Math.max(0, Math.min(100, ((m.last.v - m.min) / (m.next - m.min)) * 100)),
    lastSec = m.sections[m.sections.length - 1],
    ok = !m.reason,
    stats = [];
  // Werte, die vom Plan unabhängig sind: letzte Änderung, dann Tempo – an der Sperre stattdessen Höchststand und Abstand
  // ab 5.10: Zeitraum der letzten Änderung in die Unterzeile (bricht sonst um), dazu „Fortschritt“
  stats.push([_t("rep.letzte_k"), lastSec ? repSigned(lastSec.delta) : "–", lastSec ? _t("rep.in_d", { d: D(lastSec.days) }) : ""]);
  if (m.reason === "lock")
    stats.push(
      [_t("rep.hoch", { d: vzFmtDY(m.pts[0].t) }), repFmt(Math.max(...m.pts.map((p) => p.v)))],
      [_t("rep.abstand"), repFmt(m.last.v - m.lock)],
    );
  else
    stats.push(
      [_t("ui.pro_tag"), m.real == null ? "–" : repSigned(m.real), m.real == null ? "" : _t("chart.real_n", { n: m.n })],
      [_t("ui.pro_woche"), m.real == null ? "–" : repSigned(m.real * 7), ""],
    );
  if (m.next != null) stats.push([_t("rep.fortschritt"), pct.toLocaleString(LOC(), { maximumFractionDigits: 1 }) + " %", _t("rep.von_zu", { a: rank, b: nextName })]);
  let sub;
  if (!ok) sub = _t(`rep.g_${m.reason}`, { n: FC_MIN });
  else if (m.eta.cons == null) sub = _t("rep.spanne_offen", { d: fcDur(m.eta.real), a: fcDate(m.last.t, m.eta.opt) });
  else sub = _t("rep.spanne", { d: fcDur(m.eta.real), a: fcDate(m.last.t, m.eta.opt), b: fcDate(m.last.t, m.eta.cons) });
  const why = (t) => `<div class="repNone"><b>${_t("rep.keine")}</b><span>${t}</span></div>`;
  el.innerHTML =
    `<div class="repTop"><div class="repNow"><div class="repRankRow"><strong id="repRank">${escAttr(rank)}</strong><span id="repPts">${_t("rep.punkte", { v: m.last.v.toLocaleString(LOC()) })}</span></div>` +
    `<div class="repBar"><i style="width:${pct.toFixed(1)}%"></i></div>` +
    `<div class="repScale"><span>${m.lock != null ? _t("rep.sperre_bei", { v: repFmt(m.min) }) : repFmt(m.min)}</span><b id="repLeft">${m.next == null ? _t("rep.hoechste") : escAttr(_t("rep.noch", { v: repFmt(m.left), r: nextName }))}</b><span>${m.next == null ? "" : repFmt(m.next)}</span></div></div>` +
    (m.next == null
      ? ""
      : `<div class="repEta"><span class="heroLbl">${escAttr(_t("rep.voraus", { r: nextName }))}</span><strong id="repEta"${ok ? "" : ' class="off"'}>${ok ? fcDate(m.last.t, m.eta.real) : _t("rep.kein_datum")}</strong><span id="repSub">${sub}</span></div>`) +
    `</div><div class="chartStats chK4 repK">${stats.map((x) => `<div><span class="muted">${x[0]}</span><b>${x[1]}</b><small>${x[2] || "&nbsp;"}</small></div>`).join("")}</div>` +
    (m.pts.length < 2
      ? `<div class="repEmpty"><p class="muted">${_t("rep.wenig")}</p>${scanBtn}</div>`
      : `<div class="repCharts"><div><h4>${_t("rep.verlauf", { d: vzFmtDY(m.pts[0].t) })}</h4>${repHistorySvg(m)}</div>` +
        (m.next == null ? "" : `<div><h4>${escAttr(_t("rep.weg", { r: nextName }))}</h4>${ok ? repPathSvg(m) : why(_t(`rep.e_${m.reason}`, { n: FC_MIN, h: FC_GAP_H }))}</div>`) +
        `</div>`) +
    `<p class="muted repNote">${
      ok
        ? _t("rep.basis", { d: fdt(m.last.t), a: _t(m.n === 1 ? "q.abschnitt1" : "q.abschnitte", { n: m.n }), b: D(m.span) })
        : _t("rep.basis0", { d: fdt(m.last.t) })
    }${REP_FACTIONS[f].unsure ? `<br><span class="repUnsure">⚠ ${_t("rep.unsicher")}</span>` : ""}</p>`;
  wire();
}
