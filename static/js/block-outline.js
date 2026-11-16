// Outlines made of blocks, built and handled like the "Welcome, <name>" heading
// (glyph-sand.js): every [data-block-outline] element gets a ring of small squares that
// follows its rounded corners. On load the blocks pour up from a heap and build the ring
// around the element; moving the pointer over the ring knocks blocks loose — they fall,
// tumble, then fly back into place along an arc.
//   data-block-outline="ring"  the login card: burgundy / forest / gold colours turn
//                              around the card like the old spinning border (faster on
//                              hover or focus), inside the frame's padding.
//   data-block-outline="soft"  a quiet ink outline on the element's edge.
// login-blocks.js copies these canvases when the card breaks into the welcome heading.
(() => {
  const els = document.querySelectorAll("[data-block-outline]");
  if (!els.length) return;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const SIZE = 7, GAP = 2;                 // block size and space between blocks (px)
  const SLOW = 7000, FAST = 4000;          // ms per colour turn, like the old ring
  const BLEED = 24, FLOOR = 46;            // room around the element for loose blocks
  const REACH = 18;                        // how close the pointer must pass to knock a block
  const rand = (a, b) => a + Math.random() * (b - a);

  function rgb(c) {
    c = c.trim();
    if (c[0] === "#") {
      const h = c.length === 4 ? [...c.slice(1)].map(x => x + x).join("") : c.slice(1);
      return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
    }
    return (c.match(/[\d.]+/g) || [0, 0, 0]).slice(0, 3).map(Number);
  }

  // Points every (SIZE + GAP) px along a rounded rectangle, inset to the middle of the ring.
  function trace(w, h, radius, inset) {
    const R = Math.max(0, radius - inset);
    const x0 = inset, y0 = inset, x1 = w - inset, y1 = h - inset;
    const segs = [
      { line: [x0 + R, y0, x1 - R, y0] },
      { arc: [x1 - R, y0 + R, -Math.PI / 2] },
      { line: [x1, y0 + R, x1, y1 - R] },
      { arc: [x1 - R, y1 - R, 0] },
      { line: [x1 - R, y1, x0 + R, y1] },
      { arc: [x0 + R, y1 - R, Math.PI / 2] },
      { line: [x0, y1 - R, x0, y0 + R] },
      { arc: [x0 + R, y0 + R, Math.PI] },
    ].map(s => ({ ...s, len: s.line ? Math.hypot(s.line[2] - s.line[0], s.line[3] - s.line[1]) : (R * Math.PI) / 2 }));
    const total = segs.reduce((a, s) => a + s.len, 0);
    const n = Math.max(4, Math.round(total / (SIZE + GAP))), step = total / n;
    const pts = [];
    for (let k = 0; k < n; k++) {
      let d = k * step, s = segs[0];
      for (s of segs) { if (d <= s.len) break; d -= s.len; }
      const t = s.len ? d / s.len : 0;
      let x, y;
      if (s.line) { x = s.line[0] + (s.line[2] - s.line[0]) * t; y = s.line[1] + (s.line[3] - s.line[1]) * t; }
      else { const a = s.arc[2] + (Math.PI / 2) * t; x = s.arc[0] + R * Math.cos(a); y = s.arc[1] + R * Math.sin(a); }
      // position around the centre, in turns clockwise from 12 o'clock (as a conic gradient)
      const turn = (Math.atan2(x - w / 2, -(y - h / 2)) / (2 * Math.PI) + 1) % 1;
      pts.push({ x: Math.round(x - SIZE / 2), y: Math.round(y - SIZE / 2), turn });
    }
    return pts;
  }

  const outlines = [...els].map(el => {
    const canvas = document.createElement("canvas");
    canvas.className = "block-outline-canvas";
    canvas.setAttribute("aria-hidden", "true");
    el.classList.add("has-block-outline");
    el.appendChild(canvas);
    return {
      el, canvas, ctx: canvas.getContext("2d"), kind: el.dataset.blockOutline,
      stops: ringStops(el), grains: [], W: 0, H: 0, last: null,
    };
  });

  // Same colour order as the old conic-gradient ring, twice around (read again on a theme switch)
  function ringStops(el) {
    const cs = getComputedStyle(el);
    const ring = ["--red-600", "--red-500", "--ring-accent", "--gold-300", "--gold-500"]
      .map(v => rgb(cs.getPropertyValue(v) || "#761828"));
    return [...ring, ...ring, ring[0]];
  }

  // Lay the ring out for the element's current size. Fresh blocks start in a heap under
  // the element and build the ring clockwise from the top (the intro), unless `settled`.
  function measure(o, settled) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = o.el.offsetWidth, h = o.el.offsetHeight;
    o.w = w; o.h = h;
    o.W = w + BLEED * 2; o.H = h + BLEED + FLOOR;
    Object.assign(o.canvas.style, { left: -BLEED + "px", top: -BLEED + "px", width: o.W + "px", height: o.H + "px" });
    o.canvas.width = o.W * dpr; o.canvas.height = o.H * dpr;
    o.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const cs = getComputedStyle(o.el);
    const radius = parseFloat(cs.borderTopLeftRadius) || 0;
    const pad = o.kind === "ring" ? parseFloat(cs.paddingTop) || SIZE : SIZE;
    const now = performance.now();
    o.grains = trace(w, h, radius, pad / 2).map(p => {
      const g = { tx: p.x + BLEED, ty: p.y + BLEED, turn: p.turn, x: p.x + BLEED, y: p.y + BLEED, rot: 0, m: 2 };
      if (!settled) {
        g.x = g.tx + rand(-20, 20);
        g.y = o.H - SIZE - rand(0, 14);
        g.rot = rand(-1.2, 1.2);
        flyHome(g, now + 120 + p.turn * 900 + rand(0, 160), rand(480, 700));
      }
      return g;
    });
  }

  // Send a block from where it is now to its home spot along an upward arc.
  function flyHome(g, t0, d) {
    g.sx = g.x; g.sy = g.y;
    g.cx = (g.x + g.tx) / 2 + rand(-12, 12);
    g.cy = Math.min(g.y, g.ty) - rand(14, 46);
    g.r0 = g.rot; g.t0 = t0; g.d = d; g.m = 1; g.restAt = 0;
  }

  function colorAt(stops, t) {
    const f = t * (stops.length - 1), i = Math.floor(f), k = f - i;
    const a = stops[i], b = stops[Math.min(i + 1, stops.length - 1)];
    return `rgb(${Math.round(a[0] + (b[0] - a[0]) * k)},${Math.round(a[1] + (b[1] - a[1]) * k)},${Math.round(a[2] + (b[2] - a[2]) * k)})`;
  }

  let phase = 0;
  // The quiet outline colour follows the theme (--outline-soft, set in dark.css for night mode)
  let soft = "rgba(24, 30, 26, 0.2)";
  function readSoft() {
    soft = getComputedStyle(document.body).getPropertyValue("--outline-soft").trim() || "rgba(24, 30, 26, 0.2)";
  }
  readSoft();
  document.addEventListener("lockerlog:theme", () => {
    readSoft();
    outlines.forEach(o => { o.stops = ringStops(o.el); draw(o); });
  });
  function draw(o) {
    const c = o.ctx;
    c.clearRect(0, 0, o.W, o.H);
    if (o.kind !== "ring") c.fillStyle = soft;
    for (const g of o.grains) {
      if (o.kind === "ring") c.fillStyle = colorAt(o.stops, (((g.turn - phase) % 1) + 1) % 1);
      if (Math.abs(g.rot) < 0.02) { c.fillRect(g.x, g.y, SIZE, SIZE); continue; }
      c.save();
      c.translate(g.x + SIZE / 2, g.y + SIZE / 2);
      c.rotate(g.rot);
      c.fillRect(-SIZE / 2, -SIZE / 2, SIZE, SIZE);
      c.restore();
    }
  }

  // Move every block that is not at home; true while anything is still moving.
  function step(o, now, k) {
    let busy = false;
    const floor = o.H - SIZE;
    for (const g of o.grains) {
      if (g.m === 2) continue;
      busy = true;
      if (g.m === 1) {                                 // flying home
        if (now < g.t0) continue;
        const p = Math.min((now - g.t0) / g.d, 1);
        const e = 1 - (1 - p) ** 3, u = 1 - e;
        g.x = u * u * g.sx + 2 * u * e * g.cx + e * e * g.tx;
        g.y = u * u * g.sy + 2 * u * e * g.cy + e * e * g.ty;
        g.rot = g.r0 * u;
        if (p === 1) { g.x = g.tx; g.y = g.ty; g.rot = 0; g.m = 2; }
      } else {                                         // knocked loose: falling / tumbling
        g.vy += 0.32 * k;
        g.x += g.vx * k; g.y += g.vy * k;
        g.rot += g.spin * k;
        if (g.x < 0 || g.x > o.W - SIZE) { g.x = Math.max(0, Math.min(o.W - SIZE, g.x)); g.vx *= -0.5; }
        if (g.y >= floor) {
          g.y = floor;
          g.vy *= -0.3; g.vx *= 0.6; g.spin *= 0.5;
          if (Math.abs(g.vy) < 0.6 && !g.restAt) g.restAt = now;
        }
        if (g.restAt && now - g.restAt > g.wait) flyHome(g, now, rand(500, 800));
      }
    }
    return busy;
  }

  // The pointer passing over the ring knocks the blocks it touches loose.
  function knock(o, x0, y0, x1, y1) {
    const dx = x1 - x0, dy = y1 - y0, len = Math.hypot(dx, dy) || 1;
    let hit = false;
    for (const g of o.grains) {
      if (g.m === 3) continue;
      const cx = g.x + SIZE / 2, cy = g.y + SIZE / 2;
      const t = Math.max(0, Math.min(1, ((cx - x0) * dx + (cy - y0) * dy) / (len * len)));
      if (Math.hypot(cx - (x0 + t * dx), cy - (y0 + t * dy)) > REACH) continue;
      const push = Math.min(len, 30) / 10;   // a faster pass throws harder
      g.m = 3; g.restAt = 0; g.wait = rand(700, 1300);
      g.vx = (dx / len) * rand(0.5, 1.5) * push + rand(-1, 1);
      g.vy = (dy / len) * rand(0.5, 1.2) * push - rand(1, 3);
      g.spin = rand(-0.3, 0.3);
      hit = true;
    }
    if (hit) run();
  }

  outlines.forEach(o => { measure(o, reduce); draw(o); });

  const ro = new ResizeObserver(() => outlines.forEach(o => {
    if (o.el.offsetWidth === o.w && o.el.offsetHeight === o.h) return;   // only real size changes
    measure(o, true); draw(o);
  }));
  outlines.forEach(o => ro.observe(o.el));
  if (reduce) return;

  addEventListener("pointermove", e => {
    for (const o of outlines) {
      if (!o.el.isConnected) continue;
      const r = o.canvas.getBoundingClientRect();
      const x = e.clientX - r.left, y = e.clientY - r.top;
      if (x < -REACH || y < -REACH || x > o.W + REACH || y > o.H + REACH) { o.last = null; continue; }
      if (o.last && e.timeStamp - o.last.t < 100) knock(o, o.last.x, o.last.y, x, y);
      o.last = { x, y, t: e.timeStamp };
    }
  }, { passive: true });

  // One loop for every outline: the ring's colours always turn; the others only draw
  // while blocks are moving.
  let raf = 0, prev = 0;
  function frame(now) {
    const k = Math.min((now - prev) / 16.67, 3);
    let more = false;
    const live = outlines.filter(o => o.el.isConnected);
    const fast = live.some(o => o.kind === "ring" && o.el.matches(":hover, :focus-within"));
    phase = (phase + (now - prev) / (fast ? FAST : SLOW)) % 1;
    prev = now;
    for (const o of live) {
      const busy = step(o, now, k);
      if (busy || o.kind === "ring") draw(o);
      more = more || busy || o.kind === "ring";
    }
    raf = more ? requestAnimationFrame(frame) : 0;
  }
  function run() {
    if (!raf) { prev = performance.now(); raf = requestAnimationFrame(frame); }
  }
  run();
})();
