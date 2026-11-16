// Arrival from the login welcome: the blocks that spelled "Welcome, <name>" (handed over
// by login.js in sessionStorage) keep drifting from where they broke apart, then fly into
// place and build a block version of the campus drawing, bottom rows first. The real
// drawing then fades in underneath while the blocks fade away.
// The inline script in campus.html adds html.ll-assemble only when there is a fresh
// hand-off and motion is allowed; otherwise this does nothing.
(() => {
  const root = document.documentElement;
  if (!root.classList.contains("ll-assemble")) return;

  let data = null;
  try {
    data = JSON.parse(sessionStorage.getItem("lockerlog-blocks"));
    sessionStorage.removeItem("lockerlog-blocks");
  } catch (e) { /* ignore */ }

  const svg = document.querySelector(".campus-svg");
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext && canvas.getContext("2d");
  let finished = false;

  function reveal() {
    if (finished) return;
    finished = true;
    root.classList.remove("ll-assemble");
    canvas.style.opacity = "0";
    setTimeout(() => { canvas.remove(); root.classList.remove("ll-assemble-anim"); }, 900);
  }
  if (!data || !data.g || !data.g.length || !svg || !ctx) { reveal(); return; }

  const rand = (a, b) => a + Math.random() * (b - a);
  const S = data.S || 3;
  const vw = innerWidth, vh = innerHeight;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.className = "campus-assemble-canvas";
  canvas.setAttribute("aria-hidden", "true");
  canvas.width = vw * dpr; canvas.height = vh * dpr;
  canvas.style.width = vw + "px"; canvas.style.height = vh + "px";
  document.body.appendChild(canvas);

  // The handed-over blocks, still moving the way they were when the page changed.
  let blocks = [];
  for (let i = 0; i < data.g.length; i += 5) {
    const c = data.colors[data.g[i + 4]] || "rgb(24,30,26)";
    blocks.push({ x: data.g[i], y: data.g[i + 1], vx: data.g[i + 2], vy: data.g[i + 3], c0: c, c1: c, m: 0, t0: Infinity });
  }

  // ---- Target: the drawing, cut into S x S cells exactly where the SVG shows it ----
  function load(src) {
    return new Promise((ok, fail) => {
      const img = new Image();
      img.onload = () => ok(img);
      img.onerror = fail;
      img.src = src;
    });
  }

  function paperColor() {
    const m = getComputedStyle(document.body).backgroundColor.match(/\d+(\.\d+)?/g);
    return m && (m.length < 4 || +m[3] > 0) ? m.slice(0, 3).map(Number) : [244, 236, 220];
  }

  function cells(images) {
    const r = svg.getBoundingClientRect();
    const w = Math.ceil(r.width), h = Math.ceil(r.height);
    const off = document.createElement("canvas");
    off.width = w; off.height = h;
    const o = off.getContext("2d", { willReadFrequently: true });
    // colour first, ink on top; at night both get the same filters as the drawing (dark.css)
    const night = root.dataset.theme === "dark";
    images.forEach((img, i) => {
      o.filter = !night ? "none" : i === images.length - 1 ? "invert(1) sepia(0.3) brightness(0.9)" : "brightness(0.8) saturate(0.95)";
      o.drawImage(img, 0, 0, w, h);
    });
    o.filter = "none";
    const px = o.getImageData(0, 0, w, h).data;
    const paper = paperColor();
    const out = [];
    // Only cells that are on screen; the rest is below the fold or trimmed on phones.
    const x0 = Math.max(0, Math.floor(-r.left / S)), x1 = Math.min(Math.floor(w / S), Math.ceil((vw - r.left) / S));
    const y1 = Math.min(Math.floor(h / S), Math.ceil((vh - r.top) / S));
    for (let cy = 0; cy < y1; cy++) {
      for (let cx = x0; cx < x1; cx++) {
        let a = 0, rr = 0, gg = 0, bb = 0;
        for (let y = cy * S; y < cy * S + S; y++) {
          for (let x = cx * S; x < cx * S + S; x++) {
            const i = (y * w + x) * 4, al = px[i + 3];
            a += al; rr += px[i] * al; gg += px[i + 1] * al; bb += px[i + 2] * al;
          }
        }
        const cover = a / (255 * S * S);
        if (cover < 0.14 || !a) continue;
        // What this cell looks like shrunk down: the ink colour mixed into the paper.
        const k = Math.min(1, cover * 1.7);
        const q = v => Math.round(v / 12) * 12;   // fewer distinct colours = faster drawing
        const col = [rr / a, gg / a, bb / a].map((v, j) => q(paper[j] + (v - paper[j]) * k));
        if (Math.abs(col[0] - paper[0]) + Math.abs(col[1] - paper[1]) + Math.abs(col[2] - paper[2]) < 30) continue;
        out.push({ tx: r.left + cx * S, ty: r.top + cy * S, c: `rgb(${col[0]},${col[1]},${col[2]})` });
      }
    }
    return { out, top: r.top, height: Math.min(h, vh - r.top) };
  }

  // Give every cell a block. There are usually more cells than blocks, so blocks split:
  // both lists run left to right, and each block feeds the cells nearest its own column.
  function assign({ out: targets, top, height }) {
    if (!targets.length) { reveal(); return; }
    const src = blocks.slice().sort((a, b) => a.x - b.x);
    targets.sort((a, b) => a.tx - b.tx);
    const n = src.length, m = targets.length, count = Math.max(n, m);
    const now = performance.now();
    const next = [];
    for (let k = 0; k < count; k++) {
      const s = src[Math.floor((k * n) / count)], t = targets[Math.floor((k * m) / count)];
      next.push({
        x: s.x + rand(-3, 3) * S, y: s.y + rand(-3, 3) * S, vx: s.vx + rand(-1.2, 1.2), vy: s.vy + rand(-1.2, 1.2),
        c0: s.c0, c1: t.c, tx: t.tx, ty: t.ty, m: 0, swap: rand(0.3, 0.7),
        // Built from the ground up, with a little scatter.
        t0: now + 80 + ((top + height - t.ty) / height) * 750 + rand(0, 260),
        d: rand(650, 950),
      });
    }
    blocks = next;
  }

  // ---- Animation ----
  let prev = performance.now();
  function frame(now) {
    if (finished) return;
    const k = Math.min((now - prev) / 16.67, 3), drag = 0.955 ** k;
    prev = now;
    let flying = false;
    for (const b of blocks) {
      if (b.m === 2) continue;
      flying = true;
      if (b.m === 0 && now >= b.t0) {           // take off: curve on along the current drift
        b.m = 1; b.sx = b.x; b.sy = b.y;
        b.cx = b.x + b.vx * 16; b.cy = b.y + b.vy * 16 - rand(10, 50);
      }
      if (b.m === 0) {                           // still drifting from the break-apart
        b.vx *= drag; b.vy = b.vy * drag + 0.03 * k;
        b.x += b.vx * k; b.y += b.vy * k;
        continue;
      }
      const p = Math.min((now - b.t0) / b.d, 1);
      const e = p < 0.5 ? 4 * p * p * p : 1 - (-2 * p + 2) ** 3 / 2, u = 1 - e;
      b.x = u * u * b.sx + 2 * u * e * b.cx + e * e * b.tx;
      b.y = u * u * b.sy + 2 * u * e * b.cy + e * e * b.ty;
      b.p = p;
      if (p === 1) b.m = 2;
    }

    // One fill per colour.
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, vw, vh);
    const buckets = new Map();
    for (const b of blocks) {
      const c = b.m === 2 || (b.m === 1 && b.p > b.swap) ? b.c1 : b.c0;
      let list = buckets.get(c);
      if (!list) buckets.set(c, (list = []));
      list.push(b);
    }
    const s = S + 0.35;
    for (const [c, list] of buckets) {
      ctx.fillStyle = c;
      ctx.beginPath();
      for (const b of list) ctx.rect(b.x, b.y, s, s);
      ctx.fill();
    }

    if (assigned && !flying) { setTimeout(reveal, 250); return; }
    requestAnimationFrame(frame);
  }

  let assigned = false;
  requestAnimationFrame(frame);
  const imgs = [...svg.querySelectorAll("image")];
  const color = imgs.find(i => i.classList.contains("campus-color"));
  const ink = imgs.find(i => i.classList.contains("campus-ink"));
  Promise.all([color, ink].filter(Boolean).map(i => load(i.getAttribute("href"))))
    .then(images => { assign(cells(images)); assigned = true; })
    .catch(reveal);
  setTimeout(reveal, 7000);   // safety net (e.g. the tab was hidden)
})();
