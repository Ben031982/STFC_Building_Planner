// ab 5.7: neue Aufteilung – Kurzzeile „Bis zum Ziel“ im Hero (Packs und Multiphasics stehen jetzt unter Beschaffen)
// und das ⋯-Menü für „Plandaten verwalten“ und „Als Bild teilen“.
function renderHeroGet() {
  const el = $("heroGet");
  if (!el) return;
  // ab 5.8: solange unter Beschaffen etwas gewählt ist, steht hier dessen Wirkung
  const sel = typeof getHeroLine === "function" ? getHeroLine(activePlan()) : null;
  if (sel) {
    el.hidden = false;
    el.innerHTML = `<span>${escAttr(sel)}</span><button class="linkBtn" type="button" id="heroGetLink">${_t("dash.hero_get_link")}</button>`;
    $("heroGetLink").onclick = () => $("navShop").click();
    return;
  }
  const v = [$("packsValue"), $("mpHeroValue")]
    .map((e) => (e ? e.textContent.trim() : ""))
    .filter((x) => x && x !== "–" && x !== _t("dash.keine_noetig"));
  el.hidden = !v.length;
  if (!v.length) return (el.innerHTML = "");
  el.innerHTML =
    `<span>${escAttr(_t("dash.hero_get", { v: v.join(" · ") }))}</span>` +
    `<button class="linkBtn" type="button" id="heroGetLink">${_t("dash.hero_get_link")}</button>`;
  $("heroGetLink").onclick = () => $("navShop").click();
}
(() => {
  const m = $("heroMore");
  if (!m) return;
  m.querySelectorAll(".heroMenu button").forEach((b) => b.addEventListener("click", () => (m.open = false)));
  document.addEventListener("click", (e) => {
    if (m.open && !m.contains(e.target)) m.open = false;
  });
})();
