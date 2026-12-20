// 5.10 – mobile Leiste unten: leitet auf die Menüknöpfe weiter, „Mehr“ klappt das volle Menü als Schublade auf.
(function () {
  const bar = document.getElementById("mobNav");
  const nav = document.querySelector("aside.side .nav");
  if (!bar || !nav) return;
  const closeMenu = () => document.body.classList.remove("navOpen");
  const sync = () => {
    const on = nav.querySelector("button.on");
    const id = on ? on.id : "";
    let hit = false;
    bar.querySelectorAll("button[data-go]").forEach((b) => {
      const m = b.dataset.go === id;
      if (m) hit = true;
      b.classList.toggle("on", m);
    });
    // Seite, die keinen eigenen Knopf unten hat: „Mehr“ markieren
    bar.querySelector('[data-go="more"]').classList.toggle("on", !hit && !!id);
  };
  bar.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-go]");
    if (!b) return;
    if (b.dataset.go === "more") {
      document.body.classList.toggle("navOpen");
      return;
    }
    closeMenu();
    const t = document.getElementById(b.dataset.go);
    if (t) t.click();
    window.scrollTo(0, 0);
  });
  nav.addEventListener("click", (e) => {
    if (e.target.closest("button")) closeMenu();
  });
  document.addEventListener("click", (e) => {
    if (!document.body.classList.contains("navOpen")) return;
    if (e.target.closest("aside.side") || e.target.closest("#mobNav")) return;
    closeMenu();
  });
  new MutationObserver(sync).observe(nav, { subtree: true, attributes: true, attributeFilter: ["class"] });
  sync();
})();
