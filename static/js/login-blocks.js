// Sign in without reloading, so that on success the login card itself breaks into blocks
// that fly together into "Welcome, <name>" (glyph-sand.js then holds the heading, and
// login.js breaks it up again and hands the blocks to the campus page).
// A wrong password just shows the error in the card. If the request fails, or motion is
// reduced, the form falls back to the normal post / plain welcome.
(() => {
  const form = document.querySelector("[data-login-form]");
  const card = document.querySelector("[data-login-card]");
  const panel = document.getElementById("welcome");
  if (!form || !card || !panel || !window.fetch) return;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const button = form.querySelector("[data-login-submit]");
  const errorBox = document.getElementById("login-error");
  const rand = (a, b) => a + Math.random() * (b - a);
  let busy = false;

  form.addEventListener("submit", async e => {
    e.preventDefault();
    if (busy) return;
    busy = true;
    button.disabled = true;
    let data;
    try {
      const res = await fetch(location.pathname, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "fetch", Accept: "application/json" },
        credentials: "same-origin",
      });
      data = await res.json();
    } catch (err) {
      form.submit();   // normal post: the server shows the error or the welcome page
      return;
    }
    if (!data.ok) {
      errorBox.querySelector("[data-error-text]").textContent = data.error || "Sign-in failed";
      errorBox.hidden = false;
      busy = false;
      button.disabled = false;
      form.elements.password.select();
      return;
    }
    succeed(data);
  });

  function succeed(data) {
    panel.dataset.next = data.next_url;
    panel.querySelector("#welcome-continue").href = data.next_url;
    panel.querySelector("[data-welcome-name]").textContent = data.name;
    const title = panel.querySelector("[data-glyph-sand]");

    if (reduce || !window.glyphSand || !window.lockerWelcome) {
      card.remove();
      panel.hidden = false;
      window.lockerWelcome?.(panel);
      return;
    }

    // Freeze the card as a picture on a full-screen canvas, then swap the layout under it.
    const shot = rasterize(card);
    const fx = overlay();
    fx.ctx.drawImage(shot.canvas, shot.left, shot.top);
    card.remove();
    panel.hidden = false;
    window.lockerWelcome(panel, { safety: 12000 });
    title.addEventListener("glyphsand:ready", e => fly(shot, e.detail, title, fx), { once: true });
    if (!window.glyphSand(title, { handoff: true })) fx.canvas.remove();
  }

  // ---- The card as pixels: rounded backgrounds, borders, block outlines, text, field values ----
  function rgbaAlpha(c) {
    const m = c.match(/[\d.]+/g);
    return !m ? 0 : m.length > 3 ? +m[3] : 1;
  }

  function rasterize(root) {
    const R = root.getBoundingClientRect();
    const w = Math.ceil(R.width) + 4, h = Math.ceil(R.height) + 4;
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    const o = c.getContext("2d", { willReadFrequently: true });
    o.translate(-R.left, -R.top);   // paint in viewport coordinates

    const round = (r, rad, inset = 0) => {
      o.beginPath();
      o.roundRect(r.left + inset, r.top + inset, r.width - inset * 2, r.height - inset * 2, Math.max(0, rad - inset));
    };
    for (const el of root.querySelectorAll("*")) {
      if (el.closest("svg, .frame-glow, canvas") || !el.getClientRects().length) continue;
      const st = getComputedStyle(el);
      if (st.visibility !== "visible" || +st.opacity === 0) continue;
      const r = el.getBoundingClientRect();
      const rad = parseFloat(st.borderTopLeftRadius) || 0;
      if (el.classList.contains("login-glass")) {        // frosted glass: soft cream
        o.fillStyle = getComputedStyle(document.body).getPropertyValue("--cream-2").trim() || "rgba(251, 246, 235, 0.92)";
        round(r, rad); o.fill();
      }
      const grad = st.backgroundImage.match(/rgba?\([^)]*\)/g);
      if (grad && grad.length > 1) {                     // e.g. the button's top-to-bottom gradient
        const g = o.createLinearGradient(0, r.top, 0, r.bottom);
        grad.forEach((c, i) => g.addColorStop(i / (grad.length - 1), c));
        o.fillStyle = g;
        round(r, rad); o.fill();
      } else if (rgbaAlpha(st.backgroundColor) > 0) {
        o.fillStyle = st.backgroundColor;
        round(r, rad); o.fill();
      }
      const bw = parseFloat(st.borderTopWidth);
      if (bw > 0 && st.borderTopStyle !== "none" && bw === parseFloat(st.borderLeftWidth)) {   // full border
        o.strokeStyle = st.borderTopColor; o.lineWidth = bw;
        round(r, rad, bw / 2); o.stroke();
      } else if (parseFloat(st.borderLeftWidth) > 0 && st.borderLeftStyle !== "none") {        // divider
        o.fillStyle = st.borderLeftColor;
        o.fillRect(r.left, r.top, parseFloat(st.borderLeftWidth), r.height);
      }
      if (el.tagName === "INPUT") {   // typed value (dots for the password) or placeholder
        const text = el.value ? (el.type === "password" ? "•".repeat(el.value.length) : el.value) : el.placeholder;
        if (text) {
          const ph = el.value ? null : getComputedStyle(el, "::placeholder");
          o.font = `${(ph || st).fontWeight} ${(ph || st).fontSize} ${(ph || st).fontFamily}`;
          o.fillStyle = (ph || st).color;
          o.textBaseline = "middle";
          o.fillText(text, r.left + parseFloat(st.paddingLeft), r.top + r.height / 2);
          o.textBaseline = "alphabetic";
        }
      }
    }

    // The tiny-block outlines, exactly as they are on screen
    for (const c of root.querySelectorAll(".block-outline-canvas")) {
      const r = c.getBoundingClientRect();
      o.drawImage(c, r.left, r.top, r.width, r.height);
    }

    // Text, one character at a time where the page actually put it (same idea as glyph-sand.js)
    const range = document.createRange();
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node; (node = walker.nextNode());) {
      const parent = node.parentElement;
      if (!parent || !parent.getClientRects().length) continue;
      const st = getComputedStyle(parent);
      if (st.visibility !== "visible") continue;
      o.font = `${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
      o.fillStyle = st.color;
      for (let i = 0; i < node.length; i++) {
        if (!node.data[i].trim()) continue;
        range.setStart(node, i); range.setEnd(node, i + 1);
        const r = range.getBoundingClientRect();
        if (!r.width) continue;
        const asc = o.measureText(node.data[i]).fontBoundingBoxAscent || r.height * 0.8;
        o.fillText(node.data[i], r.left, r.top + asc);
      }
    }
    return { canvas: c, left: R.left, top: R.top, w, h };
  }

  function sample(shot, S) {
    const px = shot.canvas.getContext("2d").getImageData(0, 0, shot.w, shot.h).data;
    const out = [];
    for (let y = 0; y + S <= shot.h; y += S) {
      for (let x = 0; x + S <= shot.w; x += S) {
        const i = ((y + (S >> 1)) * shot.w + x + (S >> 1)) * 4;
        if (px[i + 3] < 60) continue;
        out.push({ x: shot.left + x, y: shot.top + y, c: `rgb(${px[i]},${px[i + 1]},${px[i + 2]})` });
      }
    }
    return out;
  }

  function overlay() {
    const canvas = document.createElement("canvas");
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const vw = innerWidth, vh = innerHeight;
    canvas.className = "glyph-sand-burst";
    canvas.setAttribute("aria-hidden", "true");
    canvas.width = vw * dpr; canvas.height = vh * dpr;
    canvas.style.width = vw + "px"; canvas.style.height = vh + "px";
    document.body.appendChild(canvas);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { canvas, ctx, vw, vh };
  }

  // ---- Card blocks -> heading blocks ----
  // The card has many more blocks than the heading, so several land on each letter block.
  // Both lists are ordered left to right, so the card's left side builds "Welcome".
  function fly(shot, { S, targets }, title, fx) {
    const src = sample(shot, S);
    if (!src.length || !targets.length) { fx.canvas.remove(); title.dispatchEvent(new CustomEvent("glyphsand:reveal")); return; }
    const byX = (a, b) => a.x - b.x || a.y - b.y;
    src.sort(byX); targets.sort(byX);
    const n = src.length, m = targets.length, count = Math.max(n, m);
    const minX = targets[0].x, spanX = Math.max(1, targets[m - 1].x - minX);
    const cx = shot.left + shot.w / 2, cy = shot.top + shot.h / 2;
    const now = performance.now();
    const blocks = [];
    for (let k = 0; k < count; k++) {
      const s = src[Math.floor((k * n) / count)], t = targets[Math.floor((k * m) / count)];
      const dx = s.x - cx, dy = s.y - cy, d = Math.hypot(dx, dy) || 1, sp = rand(0.4, 2.6);
      blocks.push({
        x: s.x, y: s.y, vx: (dx / d) * sp, vy: (dy / d) * sp - rand(0, 0.8),
        tx: t.x, ty: t.y, c0: s.c, c1: t.c, m: 0, swap: rand(0.3, 0.7),
        crack: now + rand(0, 140),                                       // the card cracks...
        t0: now + 320 + ((t.x - minX) / spanX) * 520 + rand(0, 200),     // ...then letters fill left to right
        d: rand(620, 900),
      });
    }

    let prev = now;
    const step = time => {
      const k = Math.min((time - prev) / 16.67, 3), drag = 0.94 ** k;
      prev = time;
      let flying = false;
      for (const b of blocks) {
        if (b.m === 2) continue;
        flying = true;
        if (time < b.crack) continue;
        if (b.m === 0 && time >= b.t0) {
          b.m = 1; b.sx = b.x; b.sy = b.y;
          b.cx = b.x + b.vx * 14; b.cy = Math.min(b.y, b.ty) - rand(20, 70);
        }
        if (b.m === 0) {
          b.vx *= drag; b.vy = b.vy * drag + 0.04 * k;
          b.x += b.vx * k; b.y += b.vy * k;
          continue;
        }
        const p = Math.min((time - b.t0) / b.d, 1);
        const e = p < 0.5 ? 4 * p * p * p : 1 - (-2 * p + 2) ** 3 / 2, u = 1 - e;
        b.x = u * u * b.sx + 2 * u * e * b.cx + e * e * b.tx;
        b.y = u * u * b.sy + 2 * u * e * b.cy + e * e * b.ty;
        b.p = p;
        if (p === 1) b.m = 2;
      }

      fx.ctx.clearRect(0, 0, fx.vw, fx.vh);
      const buckets = new Map();
      for (const b of blocks) {
        const c = b.m === 2 || (b.m === 1 && b.p > b.swap) ? b.c1 : b.c0;
        let list = buckets.get(c);
        if (!list) buckets.set(c, (list = []));
        list.push(b);
      }
      const s = S + 0.35;
      for (const [c, list] of buckets) {
        fx.ctx.fillStyle = c;
        fx.ctx.beginPath();
        for (const b of list) fx.ctx.rect(b.x, b.y, s, s);
        fx.ctx.fill();
      }

      if (flying) { requestAnimationFrame(step); return; }
      title.dispatchEvent(new CustomEvent("glyphsand:reveal"));   // the real heading takes over
      requestAnimationFrame(() => fx.canvas.remove());
    };
    requestAnimationFrame(step);
  }
})();
