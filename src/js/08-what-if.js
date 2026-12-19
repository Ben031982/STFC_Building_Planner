// Rechenkern der früheren Seite Was-wäre-wenn (Seite entfällt ab 5.7). wifCalc rechnet Packs sofort / pro Woche,
// Packinhalt in % und einmaligen Zuwachs durch – genutzt von der Engpass-Karte („Mit 1 Pack“) und vom Szenario der Übersicht.
function wifCalc(p, inp) {
  if (!p || !p.hasPlanData) return null;
  const fc = planForecast(p),
    pack = planPack(p), // ab 3.2: Schiffe mit dem Pack ihrer Klasse
    f = 1 + inp.pct / 100;
  if (!fc) return null;
  const rows = [];
  for (const r of fc.res) {
    if (r.common) continue;
    const c = (pack && pack.contents && pack.contents[r.m]) || {},
      amt = (+c.amount || 0) * f,
      st = r.st,
      miss = r.miss,
      imm = inp.now * amt + (inp.bonus[r.m] || 0),
      rem = Math.max(0, miss - imm),
      wk = (inp.week * amt) / 7;
    const base = {},
      scen = {};
    let packsOnly = false;
    for (const k of ["cons", "real", "opt"]) {
      const rate = st && st.n >= FC_MIN && st[k] != null ? st[k] : null;
      base[k] = miss <= 0 ? 0 : rate > 0 ? miss / rate : null;
      if (rem <= 0) {
        scen[k] = 0;
        continue;
      }
      if (rate == null) {
        if (wk > 0) {
          scen[k] = rem / wk;
          packsOnly = true;
        } else scen[k] = null;
        continue;
      }
      const eff = rate + wk;
      scen[k] = eff > 0 ? rem / eff : null;
    }
    rows.push({ m: r.m, miss, rem, amt, approx: !!c.approx, base, scen, packsOnly });
  }
  const rel = rows.filter((x) => x.miss > 0),
    ov = (src, k) => {
      if (!rel.length) return { d: 0, driver: null };
      if (rel.some((x) => x[src][k] == null))
        return { d: null, driver: null, missing: rel.filter((x) => x[src][k] == null).map((x) => x.m) };
      const mx = rel.reduce((a, b) => (b[src][k] > a[src][k] ? b : a));
      return { d: mx[src][k], driver: mx.m };
    };
  const out = { rows, start: fc.base, price: (pack && +pack.priceEUR) || 100, inp, base: {}, scen: {} };
  for (const k of ["cons", "real", "opt"]) {
    out.base[k] = ov("base", k);
    out.scen[k] = ov("scen", k);
  }
  out.packsOnly = rows.some((x) => x.packsOnly);
  return out;
}
function wifDate(start, d) {
  return d == null ? _t("common.offen") : d === 0 ? _t("common.gedeckt") : fcTooFar(d) ? _t("fc.far") : fcDate(start, d);
}
