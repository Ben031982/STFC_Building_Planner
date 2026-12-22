// ab 5.9: Protokoll als ein Journal – Snapshots, Plan-Messpunkte, Gebäudeänderungen, Sprünge/Bau, erreichte Ziele,
// Packkäufe und eigene Ereignisse chronologisch in einer Liste (Entscheidungen Ben, 19.12.2026).
// Gleiche Sprünge/Bau-Markierungen mehrerer Pläne werden zu einem Eintrag zusammengefasst. Filter nach Art und Plan,
// Einträge aufklappbar (Details, Löschen), zwei Snapshots anhaken → Vergleich. Zustand nur zur Laufzeit.
// Achtung: renderJournal() kann laufen, bevor diese Datei ausgeführt ist – Zustand daher mit var.
var jF, jPlan, jSel, jLimit, jForm, jCmp;
function jInit() {
  if (jF == null) jF = "all";
  if (jPlan == null) jPlan = "";
  if (!jSel) jSel = [];
  if (!jLimit) jLimit = 60;
  if (jForm == null) jForm = "";
  if (jCmp == null) jCmp = false;
}
function journalFilter(f) {
  jInit();
  jF = f;
  jLimit = 60;
}
function jGroups() {
  return [
    ["all", _t("log.f_all"), null],
    ["snap", _t("log.f_snap"), ["snap"]],
    ["plan", _t("log.f_plan"), ["plan", "goal"]],
    ["bld", _t("log.f_bld"), ["bld"]],
    ["jump", _t("log.f_jump"), ["spike", "bau"]],
    ["pack", _t("log.f_pack"), ["pack"]],
    ["manual", _t("log.f_manual"), ["manual"]],
  ];
}
function jSnapsSorted() {
  return s.snapshots.slice().sort((a, b) => new Date(snapTime(a)) - new Date(snapTime(b)));
}
function journalEntries() {
  const out = [],
    key = new Map(),
    add = (e, p) => {
      const per = p && (e.type === "plan" || e.type === "spike" || e.type === "bau"),
        k = e.type + "|" + e.t + "|" + e.text + (e.type === "plan" && p ? "|" + p.id : "");
      if (key.has(k)) {
        const x = key.get(k);
        if (per && !x.plans.includes(p.name)) x.plans.push(p.name);
        return;
      }
      const x = Object.assign({}, e, { plans: per ? [p.name] : [], pid: e.type === "plan" && p ? p.id : null });
      key.set(k, x);
      out.push(x);
    };
  for (const p of s.plans) {
    p.status = calcPlanStatus(p);
    p.hasPlanData = p.status === "active";
    for (const e of allEvents(p)) add(e, p);
    const hs = ((p.planData && p.planData.history) || []).slice().sort((a, b) => new Date(a.at) - new Date(b.at));
    hs.forEach((h, i) => {
      const x = out.find((o) => o.type === "plan" && o.pid === p.id && Math.abs(o.t - new Date(h.at).getTime()) < 1000);
      if (x) {
        x.hist = h;
        x.prevHist = hs[i - 1] || null;
      }
    });
  }
  if (!s.plans.length)
    for (const e of bldEvents().concat(manualEvents(), packBuyEvents(), goalEvents()).filter((e) => Number.isFinite(e.t))) add(e, null);
  const sn = jSnapsSorted();
  sn.forEach((x, i) => {
    const prev = sn[i - 1],
      vals = x.values || {},
      keys = Object.keys(vals);
    let ch = [];
    if (prev) {
      const pv = prev.values || {};
      ch = keys.filter((k) => (pv[k] || 0) !== (vals[k] || 0)).map((k) => [k, (vals[k] || 0) - (pv[k] || 0)]);
      ch.sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
    }
    out.push({
      t: new Date(snapTime(x)).getTime(),
      type: "snap",
      // ab 5.10: die drei größten Änderungen direkt in der Zeile statt „24 von 24 Werten geändert“
      text: prev
        ? ch.length
          ? ch
              .slice(0, 3)
              .map(([m, v]) => m + " " + (v > 0 ? "+" : "") + fmt(v))
              .join(" · ")
          : _t("log.snap_gleich")
        : _t("log.snap_erster"),
      sub: prev && ch.length > 3 ? _t("log.snap_weitere", { n: ch.length - 3 }) : "",
      plans: [],
      snap: x,
      top: ch.slice(0, 6),
    });
  });
  return out.filter((e) => Number.isFinite(e.t)).sort((a, b) => b.t - a.t);
}
function jLabel(type) {
  return type === "snap" ? _t("log.snap_lab") : EV_LAB[type] || type;
}
function jDetail(e) {
  const tbl = (rows) => `<table class="logT">${rows.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join("")}</table>`;
  if (e.type === "snap")
    return (
      `<div>${_t("log.importiert", { d: fdt(e.snap.createdAt) })}${snapHasExport(e.snap) ? "" : " · " + _t("dash.importzeit")}${e.snap.fileName ? ` · <span class="logFile">${escAttr(e.snap.fileName)}</span>` : ""}</div>` +
      (e.top.length ? `<div>${_t("log.groesste")}</div>` + tbl(e.top.map(([m, v]) => [escAttr(m), (v > 0 ? "+" : "") + fmt(v)])) : "") +
      `<button class="miniBtn logDel" type="button" data-del="${escAttr(e.snap.id)}">${_t("dash.snap_loeschen")}</button>`
    );
  // ab 5.10: Stufen und Änderung seit dem letzten Import – die Σ-Bestände gelten fürs ganze Konto und stehen im Snapshot
  if (e.type === "plan") {
    if (!e.hist) return _t("log.plan_det");
    const pr = (h) => (h && h.progress ? h.progress.done + " / " + h.progress.total : "–"),
      rows = [[_t("log.stufen"), pr(e.hist)]];
    if (e.prevHist) {
      const d = (new Date(e.hist.at) - new Date(e.prevHist.at)) / 864e5,
        dn = e.hist.progress && e.prevHist.progress ? e.hist.progress.done - e.prevHist.progress.done : null;
      rows.push([_t("log.vorher", { d: fdt(e.prevHist.at) }), pr(e.prevHist)]);
      if (dn != null) rows.push([_t("log.seither", { d: fcDur(d) }), dn > 0 ? _t(dn === 1 ? "log.n_stufen_mehr1" : "log.n_stufen_mehr", { n: dn }) : dn < 0 ? _t(dn === -1 ? "log.n_stufen_weniger1" : "log.n_stufen_weniger", { n: -dn }) : _t("vz.unveraendert")]);
    }
    return tbl(rows);
  }
  if (e.type === "spike") return _t("log.spike_det");
  if (e.type === "bau") return _t("log.bau_det");
  if (e.type === "bld") return _t("log.bld_det");
  if (e.type === "goal") return _t("log.goal_det");
  if (e.type === "manual") return `${_t("log.manual_det")} <button class="miniBtn logDel" type="button" data-ev="${escAttr(e.id)}">${_t("ev.ereignis_loeschen")}</button>`;
  if (e.type === "pack") return `${_t("log.pack_det")} <button class="miniBtn logDel" type="button" data-pb="${escAttr(e.pb)}">${_t("ev.ereignis_loeschen")}</button>`;
  return "";
}
function jPackPrice(b) {
  const pk = b.pack === "station" ? (s.packs || [])[0] : (s.shipPacks || {})[b.pack];
  return (pk && +pk.priceEUR) || 100;
}
function renderJournal() {
  const list = $("logList");
  if (!list) return;
  jInit();
  if (jPlan && !s.plans.some((p) => p.name === jPlan)) jPlan = "";
  const E = journalEntries(),
    G = jGroups(),
    allowed = (G.find((g) => g[0] === jF) || G[0])[2],
    vis = E.filter((e) => (!allowed || allowed.includes(e.type)) && (!jPlan || !e.plans.length || e.plans.includes(jPlan)));
  $("logChips").innerHTML = G.map(([k, l, ty]) => `<button class="chip${jF === k ? " on" : ""}" type="button" data-jf="${k}">${escAttr(l)}<b>${ty ? E.filter((e) => ty.includes(e.type)).length : E.length}</b></button>`).join("");
  $("logPlan").innerHTML = `<option value="">${_t("log.plan_alle")}</option>` + s.plans.map((p) => `<option value="${escAttr(p.name)}"${jPlan === p.name ? " selected" : ""}>${escAttr(p.name)}</option>`).join("");
  $("logCount").textContent = _t("log.n_eintraege", { n: vis.length });
  $("logPbForm").hidden = jForm !== "pb";
  $("logEvForm").hidden = jForm !== "ev";
  $("logPbBtn").classList.toggle("on", jForm === "pb");
  $("logEvBtn").classList.toggle("on", jForm === "ev");
  if (jF === "pack") {
    const pb = s.packBuys || [],
      n = pb.reduce((a, b) => a + (+b.n || 0), 0),
      eur = pb.reduce((a, b) => a + (+b.n || 0) * jPackPrice(b), 0);
    $("logSum").innerHTML = pb.length ? _t("log.summe", { n: fx(n), e: fx(eur) }) : `<span class="muted">${_t("log.summe_leer")}</span>`;
  } else $("logSum").innerHTML = "";
  jSel = jSel.filter((id) => s.snapshots.some((x) => x.id === id));
  let h = "",
    lastDay = "";
  for (const e of vis.slice(0, jLimit)) {
    const d = new Date(e.t),
      day = d.toLocaleDateString(LOC(), { weekday: "short", day: "numeric", month: "numeric", year: "numeric" });
    if (day !== lastDay) {
      h += `<div class="logDay">${day}</div>`;
      lastDay = day;
    }
    // ab 5.10: Sprünge/Bau betreffen das ganze Konto – keine Liste aller heutigen Pläne mehr
    const plans =
      e.type === "plan" && e.plans.length
        ? `<small>${escAttr(e.plans.join(", "))}</small>`
        : e.sub
          ? `<small>${escAttr(e.sub)}</small>`
          : "";
    h +=
      `<div class="logE">` +
      (jCmp
        ? e.type === "snap"
          ? `<input type="checkbox" class="logCb" data-jsel="${escAttr(e.snap.id)}"${jSel.includes(e.snap.id) ? " checked" : ""} aria-label="${escAttr(_t("log.cmp_waehlen"))}">`
          : "<span></span>"
        : "") +
      `<details><summary><span class="logTm">${e.type === "manual" ? "" : d.toLocaleTimeString(LOC(), { hour: "2-digit", minute: "2-digit" })}</span>` +
      `<span class="logBadge" style="color:${EV_COL[e.type] || "#4fd6ff"}">${escAttr(jLabel(e.type))}</span>` +
      `<span class="logTx">${escAttr(e.text)}${plans}</span></summary><div class="logDet">${jDetail(e)}</div></details></div>`;
  }
  if (vis.length > jLimit) h += `<button class="btn logMore" type="button" data-jmore="1">${_t("log.mehr", { n: vis.length - jLimit })}</button>`;
  list.innerHTML = h || `<p class="muted">${_t("log.keine")}</p>`;
  list.classList.toggle("cmpOn", jCmp);
  $("logCmpBtn").classList.toggle("on", jCmp);
  $("logCmpBtn").textContent = jCmp ? _t("log.cmp_beenden") : _t("log.cmp_start");
  // Vergleich zweier Snapshots
  const cmp = $("logCmp");
  if (jSel.length === 2) {
    const [a, b] = jSel.map((id) => s.snapshots.find((x) => x.id === id)).sort((x, y) => new Date(snapTime(x)) - new Date(snapTime(y)));
    const days = (new Date(snapTime(b)) - new Date(snapTime(a))) / 864e5;
    cmp.innerHTML =
      `<div class="logCmp"><div class="shRow shBetween"><b>${_t("log.cmp_titel", { a: fdt(snapTime(a)), b: fdt(snapTime(b)) })} <span class="muted">(${_t("w.cmp_tage", { n: Math.abs(days).toLocaleString(LOC(), { minimumFractionDigits: 1, maximumFractionDigits: 1 }) })})</span></b>` +
      `<button class="miniBtn" type="button" data-jcmpx="1">${_t("log.cmp_schliessen")}</button></div>` +
      `<div class="histWrap"><table class="histTable" style="width:100%"><thead><tr><th>${_t("common.material")}</th><th>${_t("w.stand_a")}</th><th>${_t("w.stand_b")}</th><th>${_t("wk.veraenderung")}</th></tr></thead><tbody>` +
      trackedMats()
        .map((n) => {
          const ok = Number.isFinite(b.values[n]) && Number.isFinite(a.values[n]),
            dd = ok ? b.values[n] - a.values[n] : null;
          return `<tr><td>${n}</td><td>${ok ? fmt(a.values[n]) : "–"}</td><td>${ok ? fmt(b.values[n]) : "–"}</td><td class="${dd > 0 ? "green" : dd < 0 ? "red" : ""}">${dd == null ? "–" : (dd > 0 ? "+" : "") + fmt(dd)}</td></tr>`;
        })
        .join("") +
      "</tbody></table></div></div>";
  } else cmp.innerHTML = jSel.length === 1 ? `<div class="logCmp muted">${_t("log.cmp_einer")}</div>` : jCmp ? `<div class="logCmp muted">${_t("log.cmp_hinweis")}</div>` : "";
}

// ---------- Verdrahtung ----------
(() => {
  const panel = $("logPanel");
  if (!panel) return;
  panel.addEventListener("click", (e) => {
    jInit();
    const t = e.target;
    const f = t.closest("[data-jf]");
    if (f) {
      journalFilter(f.dataset.jf);
      return renderJournal();
    }
    if (t.closest("[data-jmore]")) {
      jLimit += 60;
      return renderJournal();
    }
    if (t.closest("[data-jcmpx]")) {
      jSel = [];
      jCmp = false;
      return renderJournal();
    }
    if (t.id === "logCmpBtn") {
      jCmp = !jCmp;
      if (!jCmp) jSel = [];
      else if (jF !== "all" && jF !== "snap") journalFilter("snap");
      return renderJournal();
    }
    if (t.id === "logPbBtn" || t.id === "logEvBtn") {
      const k = t.id === "logPbBtn" ? "pb" : "ev";
      jForm = jForm === k ? "" : k;
      return renderJournal();
    }
    const del = t.closest("[data-del]"),
      ev = t.closest("[data-ev]"),
      pb = t.closest("[data-pb]");
    if (del) {
      if (confirm(_t("dash.snap_loeschen_q"))) {
        s.snapshots = s.snapshots.filter((x) => x.id !== del.dataset.del);
        jSel = jSel.filter((x) => x !== del.dataset.del);
        syncResources();
        save();
      }
    } else if (ev) {
      const x = (s.events || []).find((y) => y.id === ev.dataset.ev);
      s.events = (s.events || []).filter((y) => y.id !== ev.dataset.ev);
      if (x) s.logs.push(_t("ev.ereignis_geloescht", { t: x.text }));
      save();
    } else if (pb) {
      const x = (s.packBuys || []).find((y) => y.id === pb.dataset.pb);
      s.packBuys = (s.packBuys || []).filter((y) => y.id !== pb.dataset.pb);
      if (x) s.logs.push(_t("pb.geloescht", { t: _t("pb.ev_text", { n: x.n, name: packBuyName(x) }) + " · " + fdt(new Date(x.t)) }));
      save();
    }
  });
  panel.addEventListener("change", (e) => {
    jInit();
    const t = e.target;
    if (t.id === "logPlan") {
      jPlan = t.value;
      jLimit = 60;
      renderJournal();
    } else if (t.dataset && t.dataset.jsel) {
      const id = t.dataset.jsel;
      jSel = t.checked ? jSel.filter((x) => x !== id).concat(id).slice(-2) : jSel.filter((x) => x !== id);
      renderJournal();
    }
  });
})();
