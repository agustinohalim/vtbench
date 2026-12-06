// Defect and benign-perturbation operators, applied to a clean synthetic page in the browser so the
// severity can be set from real layout. Each returns a label; Python then serialises the page.
// Severities are recorded from geometry and token colours, never from the detector's pixel pipeline.
(() => {
  const norm = (s) => (s || "").replace(/\s+/g, " ").trim().toLowerCase();

  function rng(seed) { // mulberry32
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function unitEls(units) {
    const want = new Map(units.map((u) => [norm(u), u]));
    const out = [];
    for (const el of document.body.querySelectorAll("*")) {
      let own = "";
      for (const n of el.childNodes) if (n.nodeType === 3) own += n.textContent;
      const k = norm(own);
      if (want.has(k)) out.push({ el, text: want.get(k) });
    }
    return out;
  }

  function pick(r, arr, n) {
    const a = [...arr];
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a.slice(0, n);
  }

  const bbox = (el) => { const b = el.getBoundingClientRect(); return [b.left + scrollX, b.top + scrollY, b.width, b.height]; };
  function textBox(el) {
    const rg = document.createRange(); rg.selectNodeContents(el);
    const b = rg.getBoundingClientRect(); return [b.left + scrollX, b.top + scrollY, b.width, b.height];
  }
  const area = (b) => Math.max(0, b[2]) * Math.max(0, b[3]);
  function inter(a, b) {
    const x = Math.max(a[0], b[0]), y = Math.max(a[1], b[1]);
    const r = Math.min(a[0] + a[2], b[0] + b[2]), d = Math.min(a[1] + a[3], b[1] + b[3]);
    return Math.max(0, r - x) * Math.max(0, d - y);
  }

  function parseRgb(s) { const p = s.match(/[\d.]+/g).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
  function lum([r, g, b]) {
    const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  }
  const ratio = (a, b) => { const [h, l] = [lum(a), lum(b)].sort((x, y) => y - x); return (h + 0.05) / (l + 0.05); };
  function bgOf(el) {
    for (let e = el; e; e = e.parentElement) {
      const c = parseRgb(getComputedStyle(e).backgroundColor);
      if (c[3] > 0.99) return c.slice(0, 3);
    }
    return [255, 255, 255];
  }
  const hasOwnBg = (el) => parseRgb(getComputedStyle(el).backgroundColor)[3] > 0;

  const LEVELS = {
    missing: [1, 2, 4, 8],              // units removed or hidden
    clipped: [0.8, 0.6, 0.4, 0.2],      // fraction of the text box left visible
    covered: [0.25, 0.5, 0.75, 1.0],    // fraction of the text box painted over
    overlap: [0.15, 0.3, 0.5, 0.8],     // intersection / smaller text box
    contrast: [3.0, 2.0, 1.5, 1.1],     // WCAG contrast ratio
    fallback: [1, 2, 3, 4],             // scope: one unit, one section, half the units, every unit
    hoverflow: [16, 64, 200, 600],      // px of horizontal overflow
  };

  const ops = {
    missing(r, us, level) {
      const n = Math.min(LEVELS.missing[level], us.length);
      const chosen = pick(r, us, n);
      const how = ["display", "visibility", "opacity", "remove", "font-size"];
      const used = [];
      for (const { el } of chosen) {
        const m = how[Math.floor(r() * how.length)]; used.push(m);
        if (m === "display") el.style.display = "none";
        else if (m === "visibility") el.style.visibility = "hidden";
        else if (m === "opacity") el.style.opacity = "0";
        else if (m === "font-size") el.style.fontSize = "0";
        else for (const n of [...el.childNodes]) if (n.nodeType === 3) n.remove();
      }
      return { units: chosen.map((c) => c.text), param: n, how: used };
    },

    clipped(r, us, level) {
      const f = LEVELS.clipped[level];
      const k = 1 + Math.floor(r() * 3);
      const chosen = pick(r, us.filter((u) => textBox(u.el)[2] > 30), k);
      const got = [];
      for (const { el } of chosen) {
        const lines = el.getClientRects().length > 1 || textBox(el)[3] > parseFloat(getComputedStyle(el).lineHeight || 0) * 1.5;
        el.style.overflow = "hidden";
        if (lines) {
          const h = textBox(el)[3];
          el.style.maxHeight = `${Math.max(1, Math.round(h * f))}px`;
          got.push(Math.min(1, el.clientHeight / el.scrollHeight));
        } else {
          el.style.display = "inline-block";
          el.style.whiteSpace = "nowrap";
          el.style.verticalAlign = "top";
          const w = textBox(el)[2];
          el.style.maxWidth = `${Math.max(1, Math.round(w * f))}px`;
          got.push(Math.min(1, el.clientWidth / el.scrollWidth));
        }
      }
      // A cut that did not take (the text already fit) changes nothing visible: leave it unlabelled.
      const keep = chosen.map((c, i) => [c.text, got[i]]).filter(([, g]) => g < 0.97);
      if (!keep.length) return null;
      return { units: keep.map((k) => k[0]), param: f, achieved: keep.map((k) => k[1]) };
    },

    covered(r, us, level) {
      const c = LEVELS.covered[level];
      const k = 1 + Math.floor(r() * 3);
      const chosen = pick(r, us, k);
      const toks = getComputedStyle(document.documentElement);
      const paints = ["--surface", "--accent", "--border", "--bg"].map((v) => toks.getPropertyValue(v).trim());
      for (const { el } of chosen) {
        const b = textBox(el);
        const d = document.createElement("div");
        const paint = paints[Math.floor(r() * paints.length)];
        const fromLeft = r() < 0.5;
        const w = b[2] * c;
        Object.assign(d.style, { position: "absolute", left: `${fromLeft ? b[0] : b[0] + b[2] - w}px`, top: `${b[1] - 1}px`,
          width: `${w}px`, height: `${b[3] + 2}px`, background: paint, zIndex: "50", borderRadius: "2px" });
        document.body.appendChild(d);
      }
      return { units: chosen.map((c2) => c2.text), param: c };
    },

    overlap(r, us, level) {
      const o = LEVELS.overlap[level];
      const cands = us.filter((u) => !hasOwnBg(u.el) && getComputedStyle(u.el).display !== "table-cell");
      if (cands.length < 2) return null;
      const a = pick(r, cands, 1)[0];
      const ba = textBox(a.el);
      // nearest other unit that is not an ancestor or descendant
      let best = null, bd = 1e9;
      for (const u of us) {
        if (u === a || u.el.contains(a.el) || a.el.contains(u.el)) continue;
        const bb = textBox(u.el);
        const d = Math.hypot(bb[0] - ba[0], bb[1] - ba[1]);
        if (d < bd && bb[2] > 0) { bd = d; best = u; }
      }
      if (!best) return null;
      const bb = textBox(best.el);
      const minA = Math.min(area(ba), area(bb));
      // Align a's top to b's top, then slide horizontally until the overlap reaches o.
      const dy = bb[1] - ba[1] + (r() - 0.5) * Math.min(ba[3], bb[3]) * 0.3;
      let lo = 0, hi = ba[2] + bb[2], best_dx = 0;
      for (let it = 0; it < 40; it++) {
        const mid = (lo + hi) / 2;
        const moved = [bb[0] + bb[2] - mid, ba[1] + dy, ba[2], ba[3]];
        if (inter(moved, bb) / minA < o) lo = mid; else hi = mid;
        best_dx = moved[0] - ba[0];
      }
      a.el.style.position = "relative";
      a.el.style.left = `${best_dx}px`;
      a.el.style.top = `${dy}px`;
      a.el.style.zIndex = "5";
      const got = inter(textBox(a.el), textBox(best.el)) / minA;
      return { units: [a.text, best.text], param: o, achieved: [got] };
    },

    contrast(r, us, level) {
      const target = LEVELS.contrast[level];
      const k = 1 + Math.floor(r() * 3);
      const chosen = pick(r, us, k);
      const got = [];
      for (const { el } of chosen) {
        const fg = parseRgb(getComputedStyle(el).color).slice(0, 3), bg = bgOf(el);
        let lo = 0, hi = 1, col = fg;
        for (let it = 0; it < 40; it++) { // t=0 → fg, t=1 → bg; find ratio ≈ target
          const t = (lo + hi) / 2;
          col = fg.map((c, i) => Math.round(c + (bg[i] - c) * t));
          if (ratio(col, bg) > target) lo = t; else hi = t;
        }
        el.style.color = `rgb(${col.join(",")})`;
        got.push(ratio(col, bg));
      }
      return { units: chosen.map((c) => c.text), param: target, achieved: got };
    },

    fallback(r, us, level) {
      const fam = `VtWeb${Math.floor(r() * 1e6)}`;
      const st = document.createElement("style");
      st.textContent = `@font-face{font-family:'${fam}';src:url(data:font/woff2;base64,AAAAAAAA) format('woff2')}`;
      document.head.appendChild(st);
      const pageFont = getComputedStyle(document.body).fontFamily.split(",")[0].replace(/["']/g, "").trim();
      const alt = ["Courier New", "Georgia", "Verdana", "Times New Roman"].filter((f) => f !== pageFont)[Math.floor(r() * 3)];
      let chosen;
      if (level === 0) chosen = pick(r, us, 1);
      else if (level === 1) {
        const sec = pick(r, [...document.querySelectorAll(".card")], 1)[0];
        chosen = sec ? us.filter((u) => sec.contains(u.el)) : pick(r, us, 3);
      } else if (level === 2) chosen = pick(r, us, Math.ceil(us.length / 2));
      else chosen = us;
      for (const { el } of chosen) el.style.fontFamily = `'${fam}', '${alt}'`;
      return { units: chosen.map((c) => c.text), param: level + 1, font: fam };
    },

    hoverflow(r, us, level) {
      const e = LEVELS.hoverflow[level];
      const d = document.createElement("div");  // absolute: widens the page without reflowing its text
      const y = document.documentElement.scrollHeight;  // below the content: covers no text
      Object.assign(d.style, { position: "absolute", left: "0px", top: `${y}px`, width: `${innerWidth + e}px`,
        height: "6px", background: "var(--border)" });
      document.body.appendChild(d);
      return { units: [], param: e, achieved: [document.documentElement.scrollWidth - innerWidth] };
    },
  };

  // Benign perturbations: change the DOM in ways a person cannot see. A good detector stays silent.
  const benign = {
    transparent_overlay(r, us) {
      const { el } = pick(r, us, 1)[0]; const b = textBox(el);
      const d = document.createElement("div");
      Object.assign(d.style, { position: "absolute", left: `${b[0] - 4}px`, top: `${b[1] - 4}px`, width: `${b[2] + 8}px`,
        height: `${b[3] + 8}px`, background: "transparent", zIndex: "60" });
      document.body.appendChild(d);
      return { kind: "transparent_overlay" };
    },
    box_overlap(r, us) { // layout box reaches 40 px past its neighbour; padding and margin cancel, glyphs stay
      const c = pick(r, us.filter((u) => !hasOwnBg(u.el) && !["table-cell", "inline"].includes(getComputedStyle(u.el).display)), 1)[0];
      if (!c) return null;
      c.el.style.paddingRight = "40px"; c.el.style.marginRight = "-40px";
      return { kind: "box_overlap" };
    },
    fitting_overflow(r, us) {
      for (const { el } of pick(r, us, 3)) {  // only where the content already fits its box
        el.style.overflow = "hidden";
        if (el.scrollWidth > el.clientWidth || el.scrollHeight > el.clientHeight) el.style.overflow = "";
      }
      return { kind: "fitting_overflow" };
    },
    aa_recolor(r, us) { // new colour that still clears 4.5:1
      for (const { el } of pick(r, us, 3)) {
        const bg = bgOf(el);
        const c = lum(bg) > 0.4 ? [r() * 40, r() * 40, r() * 60] : [215 + r() * 40, 215 + r() * 40, 215 + r() * 40];
        if (ratio(c, bg) >= 4.6) el.style.color = `rgb(${c.map(Math.round).join(",")})`;
      }
      return { kind: "aa_recolor" };
    },
    stacking(r, us) {
      for (const { el } of pick(r, us, 4)) { el.style.position = "relative"; el.style.zIndex = String(1 + Math.floor(r() * 9)); }
      return { kind: "stacking" };
    },
  };

  window.__inject = async (opName, level, units, seed, isBenign) => {
    await document.fonts.ready;
    const r = rng(seed);
    const us = unitEls(units);
    const lab = isBenign ? benign[opName](r, us) : ops[opName](r, us, level);
    if (lab) await document.fonts.ready;
    return lab;
  };
  window.__inject_levels = LEVELS;
  window.__inject_benign = Object.keys(benign);
})();
