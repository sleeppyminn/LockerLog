// "Glyph sand" welcome headline (used on the login success screen).
// The heading starts as a crumbled heap of small blocks and builds itself up into
// "Welcome, <name>". Swipe quickly across the letters to knock pieces loose: they
// fall, tumble, then pour back into place.
// The real <h1> text stays in the page (transparent) for layout and screen readers;
// the canvas only draws it. With reduced motion the plain text is shown instead.
// window.glyphSand(title, { handoff: true }) starts it on demand (login-blocks.js): the
// heading is laid out at rest but kept hidden, "glyphsand:ready" reports where every block
// goes (viewport px), and "glyphsand:reveal" shows it once the incoming blocks have landed.
(() => {
function start(title, opts = {}) {
  if (!title || title.dataset.glyphSandStarted || matchMedia("(prefers-reduced-motion: reduce)").matches) return false;
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext && canvas.getContext("2d");
  if (!ctx) return false;
  title.dataset.glyphSandStarted = "1";

  const BLEED_X = 12, BLEED_TOP = 28;   // room around the text for arcs and tumbling pieces
  const rand = (a, b) => a + Math.random() * (b - a);
  let shattering = false, grains = [], W = 0, H = 0, floor = 0, S = 2, dpr = 1, raf = 0, prev = 0, last = null, built = false;

  title.classList.add("glyph-sand-on");
  canvas.className = "glyph-sand-canvas";
  canvas.setAttribute("aria-hidden", "true");

  // Send a grain from where it is now to its home spot along an upward arc.
  function flyHome(g, t0, d) {
    g.sx = g.x; g.sy = g.y;
    g.cx = (g.x + g.tx) / 2 + rand(-10, 10);
    g.cy = Math.min(g.y, g.ty) - rand(12, 40);
    g.r0 = g.rot; g.t0 = t0; g.d = d; g.m = 1;
  }

  // Draw the heading's characters off-screen and turn the inked pixels into grains.
  function build(animate) {
    const host = title.getBoundingClientRect();
    W = Math.ceil(host.width + BLEED_X * 2);
    H = Math.ceil(host.height + BLEED_TOP);
    floor = H - 1;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = W * dpr; canvas.height = H * dpr;
    canvas.style.width = W + "px"; canvas.style.height = H + "px";

    const off = document.createElement("canvas");
    off.width = W; off.height = H;
    const o = off.getContext("2d", { willReadFrequently: true });
    const ox = host.left - BLEED_X, oy = host.top - BLEED_TOP;
    const range = document.createRange();
    const walker = document.createTreeWalker(title, NodeFilter.SHOW_TEXT);
    let fontPx = 30;
    for (let node; (node = walker.nextNode());) {
      const st = getComputedStyle(node.parentElement);
      fontPx = parseFloat(st.fontSize) || fontPx;
      o.font = `${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
      o.fillStyle = st.color;   // text is hidden with text-fill-color, so color is still the real one
      for (let i = 0; i < node.length; i++) {
        const ch = node.data[i];
        if (!ch.trim()) continue;
        range.setStart(node, i); range.setEnd(node, i + 1);
        const r = range.getBoundingClientRect();
        if (!r.width) continue;
        const asc = o.measureText(ch).fontBoundingBoxAscent || r.height * 0.8;
        o.fillText(ch, r.left - ox, r.top - oy + asc);
      }
    }

    S = fontPx >= 64 ? 4 : fontPx >= 40 ? 3 : 2;   // bigger heading, bigger blocks
    const px = o.getImageData(0, 0, W, H).data;
    grains = [];
    for (let y = 0; y + S <= H; y += S) {
      for (let x = 0; x + S <= W; x += S) {
        const i = ((y + (S >> 1)) * W + x + (S >> 1)) * 4;
        if (px[i + 3] > 120) grains.push({ tx: x, ty: y, x, y, rot: 0, m: 2, color: `rgb(${px[i]},${px[i + 1]},${px[i + 2]})` });
      }
    }
    if (!animate) return;

    // Destroyed state: every grain has crumbled straight down into a sandy heap.
    const heap = new Map();
    const now = performance.now();
    for (const g of grains) {
      const col = Math.round((g.tx + rand(-6, 6)) / S);
      const h = heap.get(col) || 0;
      heap.set(col, h + 1);
      g.x = col * S;
      g.y = floor - S - h * S * 0.9;
      g.rot = rand(-1.2, 1.2);
      // Build left to right, bottom rows first, with a little scatter.
      const delay = 150 + (g.tx / W) * 750 + ((H - g.ty) / H) * 220 + rand(0, 160);
      flyHome(g, now + delay, rand(480, 700));
    }
  }

  function draw() { paint(ctx, W, H); }

  function paint(ctx, W, H) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    let fill = "";
    const s = S + 0.35;   // slight overlap so settled letters read as solid
    for (const g of grains) {
      if (g.color !== fill) ctx.fillStyle = fill = g.color;
      if (Math.abs(g.rot) < 0.02) { ctx.fillRect(g.x, g.y, s, s); continue; }
      ctx.save();
      ctx.translate(g.x + s / 2, g.y + s / 2);
      ctx.rotate(g.rot);
      ctx.fillRect(-s / 2, -s / 2, s, s);
      ctx.restore();
    }
  }

  function frame(now) {
    const k = Math.min((now - prev) / 16.67, 3);   // 1 = one 60fps frame
    prev = now;
    let busy = false;
    for (const g of grains) {
      if (g.m === 2) continue;
      busy = true;
      if (g.m === 1) {                               // flying home
        if (now < g.t0) continue;
        const p = Math.min((now - g.t0) / g.d, 1);
        const e = 1 - (1 - p) ** 3, u = 1 - e;
        g.x = u * u * g.sx + 2 * u * e * g.cx + e * e * g.tx;
        g.y = u * u * g.sy + 2 * u * e * g.cy + e * e * g.ty;
        g.rot = g.r0 * u;
        if (p === 1) { g.x = g.tx; g.y = g.ty; g.rot = 0; g.m = 2; }
      } else {                                       // knocked loose: falling / tumbling
        g.vy += 0.32 * k;
        g.x += g.vx * k; g.y += g.vy * k;
        g.rot += g.spin * k;
        if (g.x < 0 || g.x > W - S) { g.x = Math.max(0, Math.min(W - S, g.x)); g.vx *= -0.5; }
        if (g.y >= floor - S) {
          g.y = floor - S;
          g.vy *= -0.3; g.vx *= 0.6; g.spin *= 0.5;
          if (Math.abs(g.vy) < 0.6 && !g.restAt) g.restAt = now;
        }
        if (g.restAt && now - g.restAt > g.wait) flyHome(g, now, rand(500, 800));
      }
    }
    draw();
    raf = busy ? requestAnimationFrame(frame) : 0;
    if (!busy && !built) {   // first time every grain is home: tell login.js
      built = true;
      title.dispatchEvent(new CustomEvent("glyphsand:built"));
    }
  }

  function run() {
    if (shattering) return;
    if (!raf) { prev = performance.now(); raf = requestAnimationFrame(frame); }
  }

  // A fast swipe through the letters cuts the grains it passes over.
  function slice(x0, y0, x1, y1) {
    const dx = x1 - x0, dy = y1 - y0, len = Math.hypot(dx, dy) || 1;
    let hit = false;
    for (const g of grains) {
      if (g.m === 3) continue;
      const cx = g.x + S / 2, cy = g.y + S / 2;
      const t = Math.max(0, Math.min(1, ((cx - x0) * dx + (cy - y0) * dy) / (len * len)));
      if (Math.hypot(cx - (x0 + t * dx), cy - (y0 + t * dy)) > 8) continue;
      g.m = 3; g.restAt = 0; g.wait = rand(700, 1300);
      g.vx = (dx / len) * rand(0.5, 2.2) + rand(-1, 1);
      g.vy = (dy / len) * rand(0.5, 2) - rand(0.5, 2.5);
      g.spin = rand(-0.3, 0.3);
      hit = true;
    }
    if (hit) run();
  }

  canvas.addEventListener("pointermove", e => {
    const r = canvas.getBoundingClientRect();
    const x = e.clientX - r.left, y = e.clientY - r.top, t = e.timeStamp;
    if (last && t - last.t < 80) {
      const speed = Math.hypot(x - last.x, y - last.y) / Math.max(t - last.t, 1);
      if (speed > 0.35) slice(last.x, last.y, x, y);
    }
    last = { x, y, t };
  });
  canvas.addEventListener("pointerleave", () => { last = null; });

  let resizeTimer;
  addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    if (!shattering) resizeTimer = setTimeout(() => { build(false); draw(); }, 150);
  });

  // Break apart (asked for by login.js): the grains move to a full-screen canvas and
  // burst outward. When they have spread out, "glyphsand:shattered" carries every
  // grain (viewport position, speed, colour) so the next page can keep using them.
  title.addEventListener("glyphsand:shatter", () => {
    if (shattering || !grains.length) return;
    shattering = true;
    cancelAnimationFrame(raf); raf = 0;
    const r = canvas.getBoundingClientRect();
    const vw = innerWidth, vh = innerHeight;
    const burst = document.createElement("canvas");
    burst.className = "glyph-sand-burst";
    burst.setAttribute("aria-hidden", "true");
    burst.width = vw * dpr; burst.height = vh * dpr;
    burst.style.width = vw + "px"; burst.style.height = vh + "px";
    const bx = burst.getContext("2d");
    document.body.appendChild(burst);
    canvas.style.visibility = "hidden";

    const start = performance.now();
    const cx = r.left + W / 2, cy = r.top + H / 2 + BLEED_TOP / 2;
    for (const g of grains) {
      g.x += r.left; g.y += r.top; g.m = 0;
      const dx = g.x - cx, dy = g.y - cy, d = Math.hypot(dx, dy) || 1;
      const sp = rand(1.5, 6.5);
      g.vx = (dx / d) * sp + rand(-1, 1);
      g.vy = (dy / d) * sp * 0.7 - rand(0.5, 2.5);
      g.spin = rand(-0.25, 0.25);
      g.t0 = start + rand(0, 120) + (Math.abs(dx) / W) * 140;   // cracks open from the middle
    }
    let p = start;
    const step = now => {
      const k = Math.min((now - p) / 16.67, 3), drag = 0.955 ** k;
      p = now;
      for (const g of grains) {
        if (now < g.t0) continue;
        g.vx *= drag; g.vy = g.vy * drag + 0.05 * k;
        g.x += g.vx * k; g.y += g.vy * k; g.rot += g.spin * k;
      }
      paint(bx, vw, vh);
      if (now - start < 620) { requestAnimationFrame(step); return; }
      const colors = [], index = new Map(), flat = [];
      const r1 = v => Math.round(v * 10) / 10;
      for (const g of grains) {
        if (!index.has(g.color)) { index.set(g.color, colors.length); colors.push(g.color); }
        flat.push(r1(g.x), r1(g.y), r1(g.vx), r1(g.vy), index.get(g.color));
      }
      title.dispatchEvent(new CustomEvent("glyphsand:shattered", { detail: { S, colors, g: flat } }));
    };
    requestAnimationFrame(step);
  });

  const fontsReady = document.fonts ? document.fonts.ready : Promise.resolve();
  fontsReady.then(() => {
    title.appendChild(canvas);
    if (opts.handoff) {
      build(false); draw();
      canvas.style.visibility = "hidden";
      title.addEventListener("glyphsand:reveal", () => {
        canvas.style.visibility = "";
        built = true;
        title.dispatchEvent(new CustomEvent("glyphsand:built"));
      }, { once: true });
      const r = canvas.getBoundingClientRect();
      title.dispatchEvent(new CustomEvent("glyphsand:ready", {
        detail: { S, targets: grains.map(g => ({ x: g.tx + r.left, y: g.ty + r.top, c: g.color })) },
      }));
      return;
    }
    build(true);
    draw();
    run();
  }).catch(() => title.classList.remove("glyph-sand-on"));
  return true;
}

window.glyphSand = start;
const title = document.querySelector("[data-glyph-sand]");
if (title && !title.closest("[hidden]")) start(title);
})();
