
(() => {
  const root = document.documentElement;
  const KEY = "lockerlog-theme";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const NIGHT_SNOW = { color: "#d6e6f2", lightMode: false, glow: 0.7, brightness: 0.95 };

  const current = () => (root.dataset.theme === "dark" ? "dark" : "light");

  function syncButtons() {
    const dark = current() === "dark";
    document.querySelectorAll("[data-theme-toggle]").forEach(btn => {
      btn.setAttribute("aria-pressed", String(dark));
      btn.setAttribute("aria-label", dark ? "Switch to day mode" : "Switch to night mode");
      btn.title = dark ? "Day mode" : "Night mode";
    });
    document.querySelectorAll("[data-theme-switch]").forEach(sw => sw.setAttribute("aria-checked", String(dark)));
  }

  // Each snow layer keeps its own day settings (from its data-pixel-snow attribute).
  function tuneSnow() {
    const dark = current() === "dark";
    document.querySelectorAll("[data-pixel-snow]").forEach(el => {
      if (!el.pixelSnow) return;
      let day = {};
      try { day = JSON.parse(el.dataset.pixelSnow || "{}"); } catch (e) { /* defaults */ }
      el.pixelSnow.update(dark ? { ...day, ...NIGHT_SNOW } : day);
    });
  }

  function apply(theme, animate) {
    if (animate && !reduce) {
      root.classList.add("theme-switching");
      clearTimeout(apply.t);
      apply.t = setTimeout(() => root.classList.remove("theme-switching"), 450);
    }
    root.dataset.theme = theme;
    syncButtons();
    tuneSnow();
    document.dispatchEvent(new CustomEvent("lockerlog:theme", { detail: { theme } }));
  }

  document.querySelectorAll("[data-theme-toggle], [data-theme-switch]").forEach(btn => btn.addEventListener("click", () => {
    const next = current() === "dark" ? "light" : "dark";
    try { localStorage.setItem(KEY, next); } catch (e) { /* not saved, still switches */ }
    apply(next, true);
  }));

  // Follow the system setting until the person picks one themselves.
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", e => {
    let saved = null;
    try { saved = localStorage.getItem(KEY); } catch (err) { /* ignore */ }
    if (!saved) apply(e.matches ? "dark" : "light", true);
  });

  syncButtons();
  // pixel-snow.js (deferred, earlier on the page) has set up its layers by now.
  if (current() === "dark") tuneSnow();
})();
