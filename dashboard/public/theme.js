// Light or dark look for the signed-in pages (the landing page always stays black).
// Loaded in <head> before the stylesheet so the page is drawn in the right theme from the start.
// Follows the device's setting until someone picks one with the switch; the choice is kept in this browser.
(() => {
  const KEY = "rxt-theme";
  const root = document.documentElement;
  const sys = window.matchMedia("(prefers-color-scheme: light)");
  const saved = () => { try { const t = localStorage.getItem(KEY); return t === "light" || t === "dark" ? t : null; } catch { return null; } };
  const current = () => saved() || (sys.matches ? "light" : "dark");

  function syncMeta() {
    const app = document.body && document.body.classList.contains("app");
    const light = app && root.dataset.theme === "light";
    const color = !app ? "#000000" : light ? "#f6f4ef" : "#0a110d";
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", color);
    document.querySelector('meta[name="color-scheme"]')?.setAttribute("content", light ? "light" : "dark");
  }

  function label() {
    const next = root.dataset.theme === "light" ? "dark" : "light";
    document.querySelectorAll("[data-theme-toggle]").forEach((b) => {
      b.setAttribute("aria-label", `Switch to ${next} theme`);
      b.setAttribute("title", `Switch to ${next} theme`);
      const t = b.querySelector(".theme-text");
      if (t) t.textContent = next === "light" ? "Light theme" : "Dark theme";
    });
  }

  function apply(t) {
    root.dataset.theme = t;
    label();
    syncMeta();
  }

  apply(current());
  sys.addEventListener?.("change", () => { if (!saved()) apply(current()); });

  document.addEventListener("DOMContentLoaded", () => {
    label();
    syncMeta();
    // the page switches between landing and app by changing the body's class
    new MutationObserver(syncMeta).observe(document.body, { attributes: true, attributeFilter: ["class"] });
    document.addEventListener("click", (e) => {
      const b = e.target.closest("[data-theme-toggle]");
      if (!b) return;
      const t = root.dataset.theme === "light" ? "dark" : "light";
      try { localStorage.setItem(KEY, t); } catch { /* private mode: still switch for this visit */ }
      root.classList.add("theme-switching");
      apply(t);
      setTimeout(() => root.classList.remove("theme-switching"), 350);
    });
  });
})();
