(() => {
  "use strict";
  const button = document.getElementById("docs-menu-toggle");
  const navigation = document.getElementById("docs-navigation");
  const backdrop = document.getElementById("docs-backdrop");
  const toc = document.querySelector("#docs-toc > details");
  if (!button || !navigation || !backdrop) return;
  const mobile = window.matchMedia("(max-width: 960px)");
  const wide = window.matchMedia("(min-width: 1200px)");
  document.documentElement.classList.add("docs-js");

  function setOpen(open, returnFocus = false) {
    const expanded = Boolean(open && mobile.matches);
    document.body.classList.toggle("navigation-open", expanded);
    button.setAttribute("aria-expanded", String(expanded));
    if (expanded) navigation.querySelector("a")?.focus();
    else if (returnFocus) button.focus();
  }
  button.addEventListener("click", () => setOpen(button.getAttribute("aria-expanded") !== "true"));
  backdrop.addEventListener("click", () => setOpen(false, true));
  navigation.addEventListener("click", event => {
    if (event.target instanceof Element && event.target.closest("a")) setOpen(false);
  });
  navigation.addEventListener("focusout", () => queueMicrotask(() => {
    if (mobile.matches && !navigation.contains(document.activeElement) && document.activeElement !== button) setOpen(false);
  }));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") setOpen(false, true);
  });
  mobile.addEventListener("change", () => setOpen(false));
  if (toc) {
    toc.open = wide.matches;
    wide.addEventListener("change", () => { toc.open = wide.matches; });
  }

  const links = Array.from(document.querySelectorAll("#docs-toc a[href^='#']"));
  const records = links.map(link => ({ link, id: decodeURIComponent(link.getAttribute("href").slice(1)) }))
    .map(record => ({ ...record, target: document.getElementById(record.id) })).filter(record => record.target);
  function markCurrent(id) {
    records.forEach(record => {
      if (record.id === id) record.link.setAttribute("aria-current", "location");
      else record.link.removeAttribute("aria-current");
    });
    if (navigation.dataset.pageKind === "index") {
      navigation.querySelectorAll(".primary-links > a:not([data-docs-chrome])").forEach(link => {
        const target = new URL(link.href).hash.slice(1) || "start";
        if (target === id) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    }
  }
  if (records.length) markCurrent(location.hash.slice(1) || records[0].id);
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      const visible = entries.filter(entry => entry.isIntersecting);
      if (visible.length) markCurrent(visible[0].target.id);
    }, { rootMargin: "-96px 0px -65% 0px", threshold: 0 });
    records.forEach(record => observer.observe(record.target));
  }
  window.addEventListener("hashchange", () => markCurrent(decodeURIComponent(location.hash.slice(1))));
})();
