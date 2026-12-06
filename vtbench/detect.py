"""vtcheck: reference-aware visible-text verification.

For every expected text unit the detector asks two questions: is it in the DOM, and does a person
actually see it? "Seeing" is measured from pixels, not inferred from layout boxes. The page is
rendered with the expected texts painted in identification colours, three times:

  ink          - as the page is            -> glyph pixels a person sees (n)
  ink_unocc    - every non-unit element hidden, clipping kept -> pixels before occlusion (r)
  ink_unclip   - also clipping ancestors opened              -> pixels of the whole text (f)

cover share = 1 - n/r, visible share after clipping = r/f. A transparent overlay paints nothing,
so it changes none of these counts: the non-observable overlaps that defeat box-based checks do not
raise a flag. Contrast is computed from the unit's computed colour against the background measured
at its own glyph positions with all text removed.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np

from vtbench.render import Browser

KINDS = ("missing", "clipped", "covered", "overlap", "contrast", "fallback", "hoverflow")
# Identification colours: saturated, far from typical UI greys; the six farthest from the page win.
_CANDIDATES = np.array([
    (255, 0, 255), (0, 255, 0), (255, 128, 0), (0, 200, 255), (255, 0, 0), (128, 0, 255),
    (0, 0, 255), (255, 255, 0), (0, 160, 80), (255, 0, 128), (160, 255, 0), (0, 255, 200),
], dtype=float)
N_IDS = 6
MIN_INK = 4  # pixels; below this a unit has no ink at all


@dataclass
class UnitResult:
    i: int
    text: str
    found: bool
    hidden: str = ""
    ink_seen: int = 0
    ink_unocc: int = 0
    ink_full: int = 0
    visible_share: float = 1.0
    cover_share: float = 0.0
    contrast: float | None = None
    fg: list | None = None  # composited text colour (RGB) used for contrast
    bg: list | None = None  # median text-free background at glyph pixels (RGB)
    fallback: bool = False
    overlap: float = 0.0
    overlap_with: int | None = None
    scores: dict = field(default_factory=dict)


@dataclass
class Report:
    units: list
    page: dict
    kind_scores: dict  # page-level score per kind, in [0, 1]


def _page_colours(img: np.ndarray, cap=64) -> np.ndarray:
    q = (img // 16).reshape(-1, 3)
    keys, inv, counts = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    keep = np.argsort(-counts)[:cap]
    keep = keep[counts[keep] >= max(20, q.shape[0] * 0.0005)]
    flat = img.reshape(-1, 3).astype(float)
    inv = inv.ravel()
    cols = [flat[inv == k].mean(axis=0) for k in keep]
    cols += [(255, 255, 255), (0, 0, 0)]
    return np.array(cols, dtype=float)


def _palette(page_cols: np.ndarray) -> np.ndarray:
    d = np.linalg.norm(_CANDIDATES[:, None, :] - page_cols[None, :, :], axis=2).min(axis=1)
    return _CANDIDATES[np.argsort(-d)[:N_IDS]]


def _rect_union(rects):
    if not rects:
        return None
    x0 = min(r[0] for r in rects); y0 = min(r[1] for r in rects)
    x1 = max(r[0] + r[2] for r in rects); y1 = max(r[1] + r[3] for r in rects)
    return (x0, y0, x1, y1)


def _intersects(a, b, pad=2):
    return a and b and a[0] - pad < b[2] and b[0] - pad < a[2] and a[1] - pad < b[3] and b[1] - pad < a[3]


def _colour_units(unions):
    """Greedy graph colouring: units whose boxes touch get different identification colours."""
    assign = {}
    for i, u in enumerate(unions):
        if u is None:
            continue
        used = {assign[j] for j in assign if _intersects(u, unions[j])}
        free = [c for c in range(N_IDS) if c not in used]
        assign[i] = free[0] if free else i % N_IDS
    return assign


COVERAGE = 0.65  # a pixel is ink when the glyph covers at least this share of it


class _InkMap:
    """Ink pixels of one render mode. A pixel p with text-free background b counts as ink of colour c
    when |p - c| < (1 - COVERAGE) * |b - c|, i.e. the glyph covers at least COVERAGE of the pixel.
    The test is relative to the pixel's own background, so the count does not depend on what is behind
    the text - which is what lets counts from different render modes be compared."""

    def __init__(self, img, blank, palette):
        h = min(img.shape[0], blank.shape[0]); w = min(img.shape[1], blank.shape[1])
        self.img = img[:h, :w].astype(float)
        self.bg = blank[:h, :w].astype(float)
        self.pal = palette

    def mask(self, rect, colour_idx, xmax=None):
        h, w, _ = self.img.shape
        x0, y0 = max(0, int(np.floor(rect[0]))), max(0, int(np.floor(rect[1])))
        x1 = min(w if xmax is None else min(w, xmax), int(np.ceil(rect[0] + rect[2])))
        y1 = min(h, int(np.ceil(rect[1] + rect[3])))
        if x1 <= x0 or y1 <= y0:
            return None, (x0, y0)
        c = self.pal[colour_idx]
        dp = np.linalg.norm(self.img[y0:y1, x0:x1] - c, axis=2)
        db = np.linalg.norm(self.bg[y0:y1, x0:x1] - c, axis=2)
        return (dp < (1 - COVERAGE) * db) & (db > 60), (x0, y0)

    def changed(self, pts, tol=12.0) -> int:
        """How many of the given pixel positions differ from the text-free render (the glyph shows there)."""
        if len(pts) == 0:
            return 0
        h, w, _ = self.img.shape
        pts = pts[(pts[:, 0] < w) & (pts[:, 1] < h)]
        d = np.abs(self.img[pts[:, 1], pts[:, 0]] - self.bg[pts[:, 1], pts[:, 0]]).max(axis=1)
        return int((d > tol).sum())

    def count(self, rects, colour_idx, xmax=None):
        n, pts = 0, []
        for r in rects:
            m, (x0, y0) = self.mask(r, colour_idx, xmax)
            if m is None:
                continue
            ys, xs = np.nonzero(m)
            n += len(xs)
            pts.append(np.stack([xs + x0, ys + y0], axis=1))
        return n, (np.vstack(pts) if pts else np.zeros((0, 2), int))


def _lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def wcag(a, b):
    la = float(np.dot(_lin(a), (0.2126, 0.7152, 0.0722)))
    lb = float(np.dot(_lin(b), (0.2126, 0.7152, 0.0722)))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _bbox(pts):
    if len(pts) == 0:
        return None
    return (pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max() + 1, pts[:, 1].max() + 1)


def _area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def _inter(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def align(br: Browser, html: str, transcript: list, vw: int, min_ratio=0.8):
    """Map each expected text to the DOM text that renders it, tolerating misreadings by the generator.

    Exact matches are kept. An expected text with no exact match is mapped to the most similar unused
    DOM leaf text if the similarity is at least `min_ratio`; otherwise it stays as is and will be
    reported absent. Returns (aligned transcript, list of {expected, dom, ratio})."""
    from difflib import SequenceMatcher
    br.load(html, vw)
    dom = [it["text"] for it in br.page.evaluate("() => window.__vt.geometry()")["items"] if it["text"]]
    norm = lambda s: " ".join(s.split()).lower()  # noqa: E731
    pool = {norm(d): d for d in dom}
    used, out, notes = set(), [], []
    for t in transcript:
        if norm(t) in pool:
            used.add(norm(t)); out.append(t); notes.append({"expected": t, "dom": t, "ratio": 1.0}); continue
        best, br_ = None, 0.0
        for k, d in pool.items():
            if k in used:
                continue
            r = SequenceMatcher(None, norm(t), k).ratio()
            if r > br_:
                best, br_ = d, r
        if best is not None and br_ >= min_ratio:
            used.add(norm(best)); out.append(best); notes.append({"expected": t, "dom": best, "ratio": br_})
        else:
            out.append(t); notes.append({"expected": t, "dom": None, "ratio": br_})
    return out, notes


def check(br: Browser, html: str, transcript: list, vw: int, keep_shots=False):
    p = br.load(html, vw)
    facts = p.evaluate("(e) => window.__vt.facts(e)", transcript)
    geom = p.evaluate("() => window.__vt.geometry()")  # DOM-only facts for the geometry baseline
    n = len(transcript)
    shots = {"normal": br.shot()}
    p.evaluate("() => window.__vt.mode('notext')")
    notext = br.shot()
    page_cols = _page_colours(notext)
    palette = _palette(page_cols)
    pal_css = [f"rgb({int(c[0])},{int(c[1])},{int(c[2])})" for c in palette]

    rects0 = p.evaluate("(n) => window.__vt.rects(n)", n)
    assign = _colour_units([_rect_union(r) for r in rects0])
    inks, rects = {}, {}
    for m in ("ink", "ink_unoccluded", "ink_unclipped"):
        a = {str(k): v for k, v in assign.items()}
        p.evaluate("([m, pal, a]) => window.__vt.mode(m, pal, a, true)", [m, pal_css, a])
        blank = br.shot()
        p.evaluate("([m, pal, a]) => window.__vt.mode(m, pal, a, false)", [m, pal_css, a])
        rects[m] = p.evaluate("(n) => window.__vt.rects(n)", n)
        inks[m] = _InkMap(br.shot(), blank, palette)
    p.evaluate("() => window.__vt.mode('normal')")

    units, tight = [], {}
    for f in facts["units"]:
        i = f["i"]
        u = UnitResult(i=i, text=f["text"], found=f["found"])
        if not u.found:
            units.append(u); continue
        u.hidden = next((e["hidden"] for e in f["els"] if e["hidden"]), "") if all(e["hidden"] for e in f["els"]) else ""
        u.fallback = any(e["fallback"] for e in f["els"])
        c = assign.get(i)
        if c is None or u.hidden:
            units.append(u); continue
        # Seen = glyph pixels of the occluder-free render that still change the normal render. Testing the
        # same positions (instead of counting each render on its own) removes the dependence of glyph
        # antialiasing on background brightness: an occluded pixel shows the occluder in both the ink render
        # and its text-free twin, so it does not change; a visible one does, on any background.
        u.ink_unocc, upts = inks["ink_unoccluded"].count(rects["ink_unoccluded"][i], c, xmax=vw)
        u.ink_seen = inks["ink"].changed(upts)
        _, pts = inks["ink"].count(rects["ink"][i], c, xmax=vw)
        u.ink_full, _ = inks["ink_unclipped"].count(rects["ink_unclipped"][i], c)
        if u.ink_full >= MIN_INK:
            u.visible_share = min(1.0, u.ink_unocc / u.ink_full)
        if u.ink_unocc >= MIN_INK:
            u.cover_share = max(0.0, 1 - u.ink_seen / u.ink_unocc)
        if len(pts):
            bg = np.median(notext[pts[:, 1], pts[:, 0]].astype(float), axis=0)
            e = f["els"][0]
            a = e["color"][3] * e["opacity"]
            fg = np.array(e["color"][:3], float) * a + bg * (1 - a)
            u.contrast = wcag(fg, bg)
            u.fg, u.bg = fg.round(1).tolist(), bg.round(1).tolist()
            tight[i] = [b for b in (_bbox(inks["ink"].count([r], c, xmax=vw)[1]) for r in rects["ink"][i]) if b]
        units.append(u)

    nested = {tuple(x) for x in facts["nested"]}
    for i, bi in tight.items():
        for j, bj in tight.items():
            if j <= i or (i, j) in nested or (j, i) in nested:
                continue
            for a in bi:
                for b in bj:
                    s = _inter(a, b) / max(1, min(_area(a), _area(b)))
                    for k in (i, j):
                        if s > units[k].overlap:
                            units[k].overlap, units[k].overlap_with = float(s), (j if k == i else i)

    for u in units:
        missing = (not u.found) or bool(u.hidden) or u.ink_full < MIN_INK
        u.scores = {
            "missing": 1.0 if missing else 0.0,
            "clipped": 0.0 if missing else 1 - u.visible_share,
            "covered": 0.0 if missing else u.cover_share,
            "overlap": 0.0 if missing else min(1.0, u.overlap),
            "contrast": 0.0 if (missing or u.contrast is None) else float(np.clip((4.5 - u.contrast) / 3.5, 0, 1)),
            "fallback": 1.0 if (u.fallback and not missing) else 0.0,
        }
    pg = facts["page"]
    over = max(0, pg["scrollW"] - pg["vw"])
    kind_scores = {k: max([u.scores[k] for u in units] or [0.0]) for k in KINDS if k != "hoverflow"}
    kind_scores["hoverflow"] = min(1.0, over / pg["vw"])
    rep = Report(units=[asdict(u) for u in units], page={**pg, "overflow_px": over, "failedFonts": facts["failedFonts"]},
                 kind_scores=kind_scores)
    rep.page["geometry"] = geom
    if keep_shots:
        return rep, {"normal": shots["normal"], "notext": notext, **{k: v.img.astype(np.uint8) for k, v in inks.items()}}
    return rep, {"normal": shots["normal"]}
