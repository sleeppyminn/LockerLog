// After a successful login the page shows only "Welcome, <name>", built up by
// glyph-sand.js. About a second after it finishes (after 1.8s with reduced motion)
// the heading fades out and the user's page opens.
// window.lockerWelcome(panel) runs this on demand (login-blocks.js, after the card broke
// into the heading); a page the server already rendered as the welcome runs it at load.
(() => {
function welcome(panel, opts = {}) {
  const next = panel.dataset.next;
  const title = panel.querySelector("[data-glyph-sand]");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let leaving = false;

  function leave() {
    if (leaving) return;
    leaving = true;
    panel.classList.add("is-leaving");
    setTimeout(() => location.replace(next), reduce ? 0 : 300);
  }

  document.getElementById("welcome-continue")?.addEventListener("click", e => { e.preventDefault(); leave(); });
  if (reduce || !title) {
    setTimeout(leave, 1800);
  } else {
    // Built -> hold a moment -> break apart. The scattered blocks are handed to the next
    // page (campus-assemble.js), which flies them into the campus drawing.
    title.addEventListener("glyphsand:built", () => setTimeout(() => {
      title.dispatchEvent(new CustomEvent("glyphsand:shatter"));
    }, 900), { once: true });
    title.addEventListener("glyphsand:shattered", e => {
      try {
        sessionStorage.setItem("lockerlog-blocks", JSON.stringify({ ...e.detail, t: Date.now(), to: next }));
      } catch (err) { /* storage full or blocked: the next page just appears normally */ }
      leaving = true;
      location.replace(next);
    }, { once: true });
    setTimeout(leave, opts.safety || 6000);   // safety net if the animation never finishes (e.g. background tab)
  }
}

window.lockerWelcome = welcome;
const panel = document.getElementById("welcome");
if (panel && !panel.hidden) welcome(panel);
})();

// Show / hide the password on the login form.
(() => {
  const toggle = document.getElementById("password-toggle");
  const input = toggle && document.getElementById(toggle.getAttribute("aria-controls"));
  if (!input) return;
  toggle.addEventListener("click", () => {
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    toggle.textContent = show ? "Hide" : "Show";
    toggle.setAttribute("aria-pressed", String(show));
    toggle.setAttribute("aria-label", show ? "Hide password" : "Show password");
  });
})();
