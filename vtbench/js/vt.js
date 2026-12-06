// vtcheck page-side helpers. Installed once per page as window.__vt; Python drives it.
// Nothing here reads generator ids: units are found by their expected text only.
(() => {
  const norm = (s) => (s || "").replace(/\s+/g, " ").trim().toLowerCase();
  const FREEZE = ["border-top-color", "border-right-color", "border-bottom-color", "border-left-color",
    "outline-color", "text-decoration-color", "column-rule-color", "caret-color", "fill", "stroke"];

  function ownText(el) {
    let s = "";
    for (const n of el.childNodes) if (n.nodeType === 3) s += n.textContent;
    return s;
  }

  function textRects(el) {
    const out = [];
    for (const n of el.childNodes) {
      if (n.nodeType !== 3 || !n.textContent.trim()) continue;
      const r = document.createRange();
      r.selectNodeContents(n);
      for (const q of r.getClientRects()) {
        if (q.width > 0 && q.height > 0)
          out.push([q.left + scrollX, q.top + scrollY, q.width, q.height]);
      }
    }
    return out;
  }

  function opacityChain(el) {
    let o = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity);
    return o;
  }

  function hiddenBy(el) {
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      if (getComputedStyle(e).display === "none") return "display";
    }
    const cs = getComputedStyle(el);
    if (cs.visibility !== "visible") return "visibility";
    if (parseFloat(cs.fontSize) < 1) return "font-size";
    if (opacityChain(el) < 0.05) return "opacity";
    return "";
  }

  function rgba(s) {
    const m = s.match(/rgba?\(([^)]+)\)/);
    if (!m) return [0, 0, 0, 1];
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(parseFloat);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  }

  function firstFamily(el) {
    return getComputedStyle(el).fontFamily.split(",")[0].replace(/["']/g, "").trim();
  }

  function sel(el) {
    const parts = [];
    for (let e = el; e && e.nodeType === 1 && parts.length < 4; e = e.parentElement) {
      let p = e.tagName.toLowerCase();
      if (e.classList.length) p += "." + [...e.classList].join(".");
      parts.unshift(p);
    }
    return parts.join(">");
  }

  // Bind expected texts to leaf elements. A unit matches the element(s) whose own text equals it.
  function bind(expected) {
    const index = new Map();
    for (const el of document.body.querySelectorAll("*")) {
      const t = norm(ownText(el));
      if (!t) continue;
      if (!index.has(t)) index.set(t, []);
      index.get(t).push(el);
    }
    document.querySelectorAll("[data-vt-u]").forEach((e) => e.removeAttribute("data-vt-u"));
    return expected.map((txt, i) => {
      const els = index.get(norm(txt)) || [];
      els.forEach((e) => e.setAttribute("data-vt-u", String(i)));
      return els.length;
    });
  }

  async function facts(expected) {
    await document.fonts.ready;
    const counts = bind(expected);
    const failed = new Set();
    document.fonts.forEach((f) => { if (f.status === "error") failed.add(f.family.replace(/["']/g, "")); });
    const units = expected.map((txt, i) => {
      const els = [...document.querySelectorAll(`[data-vt-u="${i}"]`)];
      return {
        i, text: txt, found: counts[i] > 0,
        els: els.map((el) => {
          const cs = getComputedStyle(el);
          const b = el.getBoundingClientRect();
          return {
            sel: sel(el), hidden: hiddenBy(el), rects: textRects(el),
            box: [b.left + scrollX, b.top + scrollY, b.width, b.height],
            color: rgba(cs.color), opacity: opacityChain(el), fontSize: parseFloat(cs.fontSize),
            fontWeight: parseInt(cs.fontWeight, 10), family: firstFamily(el),
            fallback: failed.has(firstFamily(el)),
          };
        }),
      };
    });
    // Ancestor relation between unit elements, so a unit is never "overlapping" its own container.
    const all = [...document.querySelectorAll("[data-vt-u]")];
    const nested = [];
    for (const a of all) for (const b of all) if (a !== b && a.contains(b))
      nested.push([+a.dataset.vtU, +b.dataset.vtU]);
    const de = document.documentElement;
    return {
      units, nested, failedFonts: [...failed],
      page: { vw: innerWidth, scrollW: Math.max(de.scrollWidth, document.body.scrollWidth),
              scrollH: Math.max(de.scrollHeight, document.body.scrollHeight) },
    };
  }

  // Render modes. Colours that follow currentColor (borders, outlines, svg) are frozen first, so
  // recolouring text changes glyph pixels only.
  let frozen = false;
  function freeze() {
    if (frozen) return;
    for (const el of document.querySelectorAll("*")) {
      const cs = getComputedStyle(el);
      for (const p of FREEZE) el.style.setProperty(p, cs.getPropertyValue(p), "important");
      el.style.setProperty("box-shadow", cs.boxShadow, "important");
      const clips = (v) => v === "hidden" || v === "clip";
      if (clips(cs.overflowX) || clips(cs.overflowY) || cs.textOverflow !== "clip") el.setAttribute("data-vt-clip", "");
    }
    frozen = true;
  }

  function mode(name, palette, assign, blank) {
    freeze();
    let st = document.getElementById("__vt_mode");
    if (!st) { st = document.createElement("style"); st.id = "__vt_mode"; document.head.appendChild(st); }
    const hide = "*{color:transparent !important;-webkit-text-fill-color:transparent !important;" +
      "text-shadow:none !important}";
    let css = "";
    if (name === "normal") css = "";
    else if (name === "notext") css = hide;
    else {
      css = hide;
      if (!blank) for (const [u, c] of Object.entries(assign || {}))
        css += `[data-vt-u="${u}"]{color:${palette[c]} !important;-webkit-text-fill-color:${palette[c]} !important}`;
      if (name === "ink_unoccluded" || name === "ink_unclipped")
        css += "*:not([data-vt-u]){visibility:hidden !important}[data-vt-u]{visibility:visible !important}";
      if (name === "ink_unclipped")
        css += "[data-vt-clip]{overflow:visible !important;text-overflow:clip !important;max-width:none !important;" +
               "max-height:none !important}";
    }
    st.textContent = css;
    return document.documentElement.scrollWidth;
  }

  // DOM-only facts for the geometry baseline (ReDeCheck/XCompat style: no transcript, no pixels).
  function geometry() {
    const out = [];
    for (const el of document.body.querySelectorAll("*")) {
      if (!ownText(el).trim()) continue;
      const b = el.getBoundingClientRect();
      let clip = null;
      for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
        const cs = getComputedStyle(a);
        if (cs.overflowX !== "visible" || cs.overflowY !== "visible") {
          const r = a.getBoundingClientRect();
          clip = clip ? [Math.max(clip[0], r.left), Math.max(clip[1], r.top), Math.min(clip[2], r.right),
                         Math.min(clip[3], r.bottom)] : [r.left, r.top, r.right, r.bottom];
        }
      }
      const own = getComputedStyle(el);
      const ownClip = own.overflowX !== "visible" && (el.scrollWidth > el.clientWidth + 1 ||
                                                      el.scrollHeight > el.clientHeight + 1);
      out.push({ text: ownText(el).replace(/\s+/g, " ").trim(),
                 box: [b.left + scrollX, b.top + scrollY, b.width, b.height],
                 clip: clip && [clip[0] + scrollX, clip[1] + scrollY, clip[2] + scrollX, clip[3] + scrollY],
                 ownClip, hidden: hiddenBy(el), path: sel(el), id: out.length });
      el.setAttribute("data-vt-g", String(out.length - 1));
    }
    const pairs = [];
    const els = [...document.querySelectorAll("[data-vt-g]")];
    for (const a of els) for (const b of els) if (a !== b && a.contains(b)) pairs.push([+a.dataset.vtG, +b.dataset.vtG]);
    return { items: out, nested: pairs, scrollW: document.documentElement.scrollWidth, vw: innerWidth };
  }

  function rects(n) {
    const out = [];
    for (let i = 0; i < n; i++) {
      const rs = [];
      document.querySelectorAll(`[data-vt-u="${i}"]`).forEach((el) => rs.push(...textRects(el)));
      out.push(rs);
    }
    return out;
  }

  window.__vt = { facts, mode, geometry, rects };
})();
