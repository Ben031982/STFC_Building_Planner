// ab 5.10: neues Diagramm – Kennzahlen Bestand/Bedarf/Ø pro Tag/Gedeckt am, Legende über dem Diagramm,
// Ereignisse als Leiste unter der Achse (ein Punkt pro Tag), Prognose als Linie (realistisch) + Band (konservativ–optimistisch),
// „heute“-Linie, Wochen-Achse. Standard-Material = Engpass des Plans (chartDefaultMat in 14-dashboard.js).
var CHART_EV_PRIO = ["bau", "spike", "pack", "plan", "goal", "manual", "bld"];
function chartNum(v) {
  const a = Math.abs(v);
  if (a >= 1e9) return _t("chart.mrd", { n: (v / 1e9).toLocaleString(LOC(), { maximumFractionDigits: 1 }) });
  if (a >= 1e6) return _t("vz.mio", { n: (v / 1e6).toLocaleString(LOC(), { maximumFractionDigits: 1 }) });
  return fmt(Math.round(v));
}
function chartKpis(big, k) {
  const cell = (id, lab, v, cls, sub) =>
    `<div><span class="muted">${lab}</span><b id="${big ? "" : id}" class="${cls || ""}">${v}</b><small>${sub || "&nbsp;"}</small></div>`;
  const html =
    cell("chBest", _t("chart.k_bestand"), k.best, "", k.bestS) +
    cell("chNeed", _t("chart.k_bedarf"), k.need, k.needCls, k.needS) +
    cell("daily", _t("chart.k_tag"), k.day, "", k.dayS) +
    cell("chDone", _t("chart.k_gedeckt"), k.done, k.doneCls, k.doneS);
  $(big ? "chartBigStats" : "chartStats").innerHTML = html;
}
function drawChart(boxId, W, H, big) {
  let p = s.plans.find((x) => x.id === s.active) || s.plans[0];
  if (!p) return;
  let name = $("resourceSelect").value || "7★ Rare Ore";
  if (big) {
    $("chartBigTitle").textContent = _t("chart.big_title", { name: p.name });
  }
  const bnTag = $("chartBnTag");
  const empty = (msg, note) => {
    $(boxId).innerHTML = '<div style="padding:80px 20px;text-align:center;color:#94b6cb">' + msg + "</div>";
    chartKpis(big, { best: "–", need: "–", day: "–", done: "–" });
    $(big ? "chartBigNote" : "chartNote").textContent = note;
    if (bnTag && !big) bnTag.hidden = true;
  };
  if (!p.hasPlanData) {
    empty(_t("chart.keine_kosten", { name: escAttr(p.name) }), _t("chart.bedarfslinie"));
    return;
  }
  const pts = s.snapshots
      .filter((x) => x.values && Number.isFinite(x.values[name]))
      .map((x) => ({ t: new Date(snapTime(x)).getTime(), v: x.values[name] }))
      .sort((a, b) => a.t - b.t),
    rows = getPlanResources(p),
    row = rows.find((r) => r[0] === name),
    need = row ? row[2] : 0;
  if (bnTag && !big) {
    const bn = planBottleneck(p, rows);
    bnTag.hidden = !(bn && !bn.none && bn.name === name);
  }
  if (!pts.length) {
    empty(_t("chart.keine_daten"), name.startsWith("Σ") ? _t("chart.sigma_ab") : _t("chart.mind_einen"));
    return;
  }
  const st = rateStats(p, name),
    last = pts.at(-1),
    first = pts[0],
    spanDays = (last.t - first.t) / 864e5,
    miss = need > 0 ? Math.max(0, need - last.v) : 0,
    fc = st.n >= FC_MIN && st.real > 0,
    dTo = (r) => (miss <= 0 ? 0 : r > 0 ? miss / r : null),
    dReal = dTo(st.real),
    dCons = dTo(st.cons > 0 ? st.cons : st.real),
    dOpt = dTo(st.opt > 0 ? st.opt : st.real),
    dd = (t) => new Date(t).toLocaleDateString(LOC(), { day: "2-digit", month: "2-digit" }),
    dateAt = (d) => (d > FC_YEAR ? "~" + fcYears(d) : dd(last.t + d * 864e5));
  // Kennzahlen
  chartKpis(big, {
    best: chartNum(last.v),
    bestS: _t("chart.stand", { d: dd(last.t) }),
    need: need > 0 ? chartNum(need) : "–",
    needCls: need > 0 ? (miss > 0 ? "amber" : "green") : "",
    needS: need > 0 ? (miss > 0 ? _t("chart.fehlt", { n: chartNum(miss) }) : _t("common.gedeckt")) : _t("chart.nicht_noetig"),
    day:
      st.n >= FC_MIN
        ? (st.real > 0 ? "+" : "") + chartNum(st.real)
        : spanDays < FC_GAP_DAYS
          ? _t("chart.zeitraum", { h: FC_GAP_H })
          : _t("chart.zu_wenig", { n: st.n, min: FC_MIN }),
    dayS: st.n >= FC_MIN ? _t("chart.real_n", { n: st.n }) : _t("chart.nicht_belastbar"),
    done: need <= 0 ? "–" : miss <= 0 ? _t("chart.jetzt") : fc && dReal != null ? dateAt(dReal) : "–",
    doneCls: need > 0 && miss <= 0 ? "green" : "",
    doneS:
      miss > 0 && fc && dCons != null && dOpt != null
        ? _t("chart.kons_opt", { a: dateAt(dCons), b: dateAt(dOpt) })
        : "",
  });
  // Zeitachse
  const now = Date.now(),
    showFc = fc && miss > 0,
    HOR = 120;
  let tMin = pts.length === 1 ? first.t - 864e5 : first.t,
    tEnd = Math.max(last.t + 7 * 864e5, now + 2 * 864e5);
  if (showFc) tEnd = Math.max(tEnd, last.t + (Math.min(dCons != null ? dCons : HOR, HOR) + 3) * 864e5);
  const ev = chartEvents(p, name).filter((e) => e.t >= tMin - 864e5 && e.t <= tEnd);
  // Werte-Achse
  let vals = pts.map((q) => q.v);
  if (need > 0 && (showFc || need <= Math.max(...vals) * 1.6)) vals.push(need);
  let ymin = Math.min(...vals),
    ymax = Math.max(...vals);
  const pad = (ymax - ymin || Math.max(Math.abs(ymax) * 0.1, 1)) * 0.08;
  ymin = Math.max(0, ymin - pad);
  ymax = ymax + pad;
  if (ymax === ymin) ymax = ymin + 1;
  const rawStep = (ymax - ymin) / 4,
    p10 = Math.pow(10, Math.floor(Math.log10(rawStep))),
    step = [1, 2, 2.5, 5, 10].map((m) => m * p10).find((q) => q >= rawStep);
  ymin = Math.max(0, Math.floor(ymin / step) * step);
  ymax = Math.ceil(ymax / step) * step;
  const FS = big ? 13 : 11.5,
    L = big ? 86 : 72,
    R = 16,
    T = 18,
    EV = big ? 30 : 26,
    B = big ? 30 : 26,
    plotB = H - B - EV,
    evY = plotB + EV / 2 + 2,
    x = (t) => L + ((t - tMin) / (tEnd - tMin || 1)) * (W - L - R),
    y = (v) => T + ((ymax - v) / (ymax - ymin)) * (plotB - T);
  const mono = `font-family="IBM Plex Mono,monospace" font-size="${FS}"`;
  let g = `<defs><linearGradient id="chAr${boxId}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4fd6ff" stop-opacity=".22"/><stop offset="1" stop-color="#4fd6ff" stop-opacity="0"/></linearGradient><filter id="chGl${boxId}" x="-5%" y="-20%" width="110%" height="140%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`;
  for (let v = ymin; v <= ymax + step / 2; v += step)
    g += `<line class="gridLine" x1="${L}" y1="${y(v)}" x2="${W - R}" y2="${y(v)}"/><text class="chartText" x="${L - 8}" y="${y(v) + 4}" text-anchor="end" ${mono}>${chartNum(v)}</text>`;
  // Wochen (Montag) auf der x-Achse
  const d0 = new Date(tMin);
  d0.setHours(0, 0, 0, 0);
  while (d0.getDay() !== 1) d0.setDate(d0.getDate() + 1);
  const wk = (tEnd - tMin) / 864e5 > 120 ? 14 : 7;
  for (let t = d0.getTime(); t < tEnd; t += wk * 864e5)
    if (x(t) > L + 16 && x(t) < W - R - 16)
      g += `<line class="axis" x1="${x(t)}" y1="${plotB}" x2="${x(t)}" y2="${plotB + 4}"/><text class="chartText" x="${x(t)}" y="${H - 9}" text-anchor="middle" ${mono}>${dd(t)}</text>`;
  g += `<line class="axis" x1="${L}" y1="${plotB}" x2="${W - R}" y2="${plotB}"/>`;
  // heute
  if (now >= tMin && now <= tEnd)
    g += `<line class="chToday" x1="${x(now)}" y1="${T}" x2="${x(now)}" y2="${plotB}"/><text class="chTodayT" x="${x(now)}" y="${T - 5}" text-anchor="middle" font-size="${FS - 1.5}">${_t("chart.heute")}</text>`;
  // Bedarf
  if (need > 0) {
    const nc = miss > 0 ? "#ffb347" : "#46e8ac",
      txt = miss > 0 ? _t("chart.bedarf_n", { n: chartNum(need) }) : _t("chart.bedarf_gedeckt", { n: chartNum(need) });
    if (need <= ymax) {
      const w = Math.round(txt.length * FS * 0.62 + 14);
      g += `<line class="need" x1="${L}" y1="${y(need)}" x2="${W - R}" y2="${y(need)}" stroke="${nc}"/><rect x="${L + 6}" y="${y(need) - FS - 10}" width="${w}" height="${FS + 7}" fill="${miss > 0 ? "rgba(40,26,8,.9)" : "rgba(8,40,30,.9)"}" stroke="${nc}" stroke-opacity=".5"/><text x="${L + 13}" y="${y(need) - 7}" fill="${nc}" ${mono}>${txt}</text>`;
    } else
      g += `<text x="${W - R}" y="${T + 10}" text-anchor="end" fill="${nc}" ${mono}>${_t("chart.bedarf_oben", { n: chartNum(need), m: chartNum(miss) })}</text>`;
  }
  // Prognose: Band konservativ–optimistisch + Linie realistisch
  if (showFc) {
    const at = (r, t) => Math.min(need, last.v + (r * (t - last.t)) / 864e5),
      tO = last.t + Math.min(dOpt, HOR) * 864e5,
      tC = last.t + Math.min(dCons, HOR) * 864e5,
      tR = last.t + Math.min(dReal, HOR) * 864e5,
      rc = st.cons > 0 ? st.cons : st.real,
      ro = st.opt > 0 ? st.opt : st.real;
    const band =
      tC <= tEnd
        ? `M${x(last.t)} ${y(last.v)} L${x(tO)} ${y(at(ro, tO))} L${x(tC)} ${y(at(rc, tC))} Z`
        : `M${x(last.t)} ${y(last.v)} L${x(tO)} ${y(at(ro, tO))} L${x(tEnd)} ${y(at(ro, tEnd))} L${x(tEnd)} ${y(at(rc, tEnd))} Z`;
    g += `<path class="chBand" d="${band}"/><path class="fcLine fcReal" d="M${x(last.t)} ${y(last.v)} L${x(tR)} ${y(at(st.real, tR))}"/>`;
    if (dReal <= HOR)
      g += `<circle class="chEnd" cx="${x(tR)}" cy="${y(need)}" r="5" filter="url(#chGl${boxId})"/><text class="chEndT" x="${Math.min(x(tR), W - R - 40)}" y="${y(need) + FS + 9}" text-anchor="middle" ${mono}>${fcDate(last.t, dReal)}</text>`;
  }
  // Bestand: Fläche, Linie, Punkte
  const path = pts.map((q, i) => (i ? "L" : "M") + x(q.t) + " " + y(q.v)).join(" ");
  g += `<path d="${path} L${x(last.t)} ${plotB} L${x(first.t)} ${plotB} Z" fill="url(#chAr${boxId})"/><path class="series" d="${path}" filter="url(#chGl${boxId})"/>`;
  g += pts.map((q) => `<circle class="point" cx="${x(q.t)}" cy="${y(q.v)}" r="2.2"></circle>`).join("");
  g += `<circle class="chLast" cx="${x(last.t)}" cy="${y(last.v)}" r="5" filter="url(#chGl${boxId})"/>`;
  // Ereignis-Leiste: ein Punkt pro Tag
  const days = [];
  ev.forEach((e) => {
    const k = new Date(e.t).toDateString();
    let d = days.find((z) => z.k === k);
    if (!d) days.push((d = { k, t: e.t, list: [] }));
    d.list.push(e);
  });
  if (days.length) g += `<text class="chartText" x="${L - 8}" y="${evY + 4}" text-anchor="end" font-size="${FS - 2}" letter-spacing="1">${_t("chart.ev_lane")}</text>`;
  days.forEach((d) => {
    const types = d.list.map((e) => e.type),
      c = EV_COL[CHART_EV_PRIO.find((t) => types.includes(t)) || types[0]] || "#cfe6f7",
      cx = x(d.t);
    d.px = cx;
    g += `<path class="evDot" d="M${cx} ${evY - 5} l5 5 l-5 5 l-5 -5z" fill="${c}"/>${d.list.length > 1 ? `<text class="chartText" x="${cx + 7}" y="${evY - 3}" font-size="${FS - 3}" font-family="IBM Plex Mono,monospace">${d.list.length}</text>` : ""}`;
  });
  // Legende über dem Diagramm
  const evTypes = CHART_EV_PRIO.filter((t) => ev.some((e) => e.type === t));
  const leg =
    `<div class="chLegend"><span><i class="lgLine"></i>${_t("chart.bestand")}</span>` +
    (showFc ? `<span><i class="lgDash"></i>${_t("chart.leg_real")}</span><span><i class="lgBand"></i>${_t("chart.leg_band")}</span>` : "") +
    (need > 0 ? `<span><i class="lgNeed ${miss > 0 ? "" : "ok"}"></i>${_t("chart.leg_bedarf")}</span>` : "") +
    evTypes.map((t) => `<span><i class="lgEv" style="background:${EV_COL[t]}"></i>${escAttr(EV_LAB[t])}</span>`).join("") +
    `</div>`;
  $(boxId).innerHTML = leg + `<svg viewBox="0 0 ${W} ${H}" style="--fs:${FS}px">${g}</svg>`;
  attachChartHover(
    $(boxId),
    pts.map((q, i) => ({ t: q.t, v: q.v, px: x(q.t), py: y(q.v), prev: i ? pts[i - 1] : null })),
    T,
    plotB,
    { days, y0: plotB + 2, y1: H - B + 4 },
  );
  $(big ? "chartBigNote" : "chartNote").textContent =
    pts.length === 1
      ? _t("chart.note_start", { h: FC_GAP_H })
      : st.n < FC_MIN
        ? spanDays < FC_GAP_DAYS
          ? _t("chart.note_nah", { h: FC_GAP_H })
          : _t("chart.note_wenig", { n: st.n, min: FC_MIN })
        : _t("chart.note_avg");
}

// Werte beim Darüberfahren (ab 1.6): Hilfslinie am nächsten Messpunkt, Datum, Bestand, Veränderung pro Tag
function attachChartHover(box, P, y0, y1, EVL) {
  const svg = box && box.querySelector("svg");
  if (!svg || !P.length) return;
  box.style.position = "relative";
  svg.insertAdjacentHTML(
    "beforeend",
    `<g class="hov" style="display:none"><line class="hovLine" y1="${y0}" y2="${y1}"/><circle class="hovDot" r="6"/></g>`,
  );
  const g = svg.querySelector(".hov"),
    line = g.querySelector("line"),
    dot = g.querySelector("circle");
  let tip = box.querySelector(".chartTip");
  if (!tip) {
    tip = document.createElement("div");
    tip.className = "chartTip";
    box.appendChild(tip);
  }
  const hide = () => {
    g.style.display = "none";
    tip.classList.remove("on");
  };
  // am Kasten statt am SVG lauschen: die Vergrößern-Fläche (::after) liegt über dem Diagramm
  box.onmousemove = (e) => {
    const m = svg.getScreenCTM();
    if (!m) return;
    const mx = (e.clientX - m.e) / m.a,
      my = (e.clientY - m.f) / m.d;
    // ab 5.10: unter der Achse liegt die Ereignis-Leiste – dort die Ereignisse des nächsten Tages zeigen
    if (EVL && EVL.days.length && my >= EVL.y0 && my <= EVL.y1) {
      let d = EVL.days[0];
      for (const c of EVL.days) if (Math.abs(c.px - mx) < Math.abs(d.px - mx)) d = c;
      if (Math.abs(d.px - mx) * m.a > 16) return hide();
      line.setAttribute("x1", d.px);
      line.setAttribute("x2", d.px);
      dot.style.display = "none";
      g.style.display = "";
      tip.innerHTML =
        `<span class="muted">${new Date(d.t).toLocaleDateString(LOC(), { weekday: "short", day: "numeric", month: "numeric" })} · ${d.list.length === 1 ? _t("chart.ev_1") : _t("chart.ev_n", { n: d.list.length })}</span>` +
        d.list
          .slice(0, 6)
          .map((x) => `<br><i class="lgEv" style="background:${EV_COL[x.type] || "#cfe6f7"}"></i> <b>${escAttr(EV_LAB[x.type] || x.type)}</b> ${escAttr(String(x.text || "").slice(0, 70))}`)
          .join("") +
        (d.list.length > 6 ? `<br><span class="muted">${_t("chart.mehr", { n: d.list.length - 6 })}</span>` : "");
      tip.classList.add("on");
      const br = box.getBoundingClientRect(),
        sx = m.a * d.px + m.e - br.left,
        sy = m.d * EVL.y0 + m.f - br.top;
      let left = sx + 14;
      if (left + tip.offsetWidth > box.clientWidth - 4) left = sx - tip.offsetWidth - 14;
      tip.style.left = Math.max(4, left) + "px";
      tip.style.top = Math.max(4, sy - tip.offsetHeight - 10) + "px";
      return;
    }
    dot.style.display = "";
    let q = P[0];
    for (const c of P) if (Math.abs(c.px - mx) < Math.abs(q.px - mx)) q = c;
    line.setAttribute("x1", q.px);
    line.setAttribute("x2", q.px);
    dot.setAttribute("cx", q.px);
    dot.setAttribute("cy", q.py);
    g.style.display = "";
    const days = q.prev ? (q.t - q.prev.t) / 864e5 : 0,
      rate = q.prev && days >= FC_GAP_DAYS ? (q.v - q.prev.v) / days : null;
    tip.innerHTML =
      new Date(q.t).toLocaleString(LOC(), { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }) +
      `<br>${_t("chart.bestand")} <b>${fmt(q.v)}</b>` +
      (rate != null
        ? `<br>${_t("chart.veraenderung")} <b class="${rate >= 0 ? "green" : "red"}">${rate > 0 ? "+" : ""}${fmt(rate)}/${_t("common.tag")}</b>`
        : q.prev
          ? `<br><span class="muted">${_t("chart.weniger_als", { h: FC_GAP_H })}</span>`
          : `<br><span class="muted">${_t("chart.erster")}</span>`);
    tip.classList.add("on");
    const br = box.getBoundingClientRect(),
      sx = m.a * q.px + m.e - br.left,
      sy = m.d * q.py + m.f - br.top;
    let left = sx + 14;
    if (left + tip.offsetWidth > box.clientWidth - 4) left = sx - tip.offsetWidth - 14;
    tip.style.left = Math.max(4, left) + "px";
    tip.style.top = Math.max(4, sy - tip.offsetHeight - 10) + "px";
  };
  box.onmouseleave = hide;
}
