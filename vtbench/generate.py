"""Synthetic page generator for vtbench.

Every page is built from a random design-token set and random pseudo-word text, so no real brand,
person or product appears. Each visible text unit sits alone in its own leaf element and is unique
on the page, so the expected transcript is exact ground truth.
"""
from __future__ import annotations

import colorsys
import html
import random
from dataclasses import dataclass, field

FAMILIES = ("dashboard", "table", "form", "cards", "pricing", "landing", "profile", "settings")
VIEWPORTS = (1280, 390)
# Fonts installed on stock Windows 11; the bundle for Linux reproduction is a later step.
FONTS = ("Arial", "Verdana", "Georgia", "Tahoma", "Trebuchet MS", "Segoe UI", "Times New Roman")

_SYL = ("ka", "lo", "mi", "ra", "ten", "sul", "vor", "pen", "dri", "na", "ox", "bel", "qui", "tar",
        "mo", "sen", "fa", "gri", "hul", "ze", "nor", "pla", "cus", "ve", "dan", "ri", "tov", "las")


@dataclass
class Page:
    page_id: str
    family: str
    viewport: int
    tokens: dict
    html: str
    units: list = field(default_factory=list)  # expected visible texts, in document order


class _Text:
    """Unique pseudo-word text for one page."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.seen: set[str] = set()

    def _word(self, lo=2, hi=3):
        return "".join(self.rng.choice(_SYL) for _ in range(self.rng.randint(lo, hi)))

    def _unique(self, make):
        for _ in range(200):
            s = make()
            if s.lower() not in self.seen:
                self.seen.add(s.lower())
                return s
        raise RuntimeError("could not draw a unique text")

    def words(self, lo=1, hi=3, cap=True):
        def make():
            ws = [self._word() for _ in range(self.rng.randint(lo, hi))]
            s = " ".join(ws)
            return s[0].upper() + s[1:] if cap else s
        return self._unique(make)

    def sentence(self, lo=6, hi=12):
        return self._unique(lambda: self.words(lo, hi).rstrip() + ".")

    def number(self):
        def make():
            kind = self.rng.choice(("int", "money", "pct"))
            if kind == "int":
                return f"{self.rng.randint(100, 99999):,}"
            if kind == "money":
                return f"${self.rng.randint(1, 9999):,}.{self.rng.randint(0, 99):02d}"
            return f"{self.rng.choice('+-')}{self.rng.randint(1, 99)}.{self.rng.randint(0, 9)}%"
        return self._unique(make)


def _hex(rgb):
    return "#" + "".join(f"{round(max(0, min(1, c)) * 255):02x}" for c in rgb)


def _lum(rgb):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _tokens(rng: random.Random) -> dict:
    for _ in range(100):
        tok = _draw_tokens(rng)
        if tok is not None:
            return tok
    raise RuntimeError("no valid token draw")


def _draw_tokens(rng: random.Random):
    dark = rng.random() < 0.35
    hue = rng.random()
    sat = rng.uniform(0.05, 0.25)
    if dark:
        bg = colorsys.hls_to_rgb(hue, rng.uniform(0.06, 0.12), sat)
        surface = colorsys.hls_to_rgb(hue, rng.uniform(0.15, 0.22), sat)
        text = colorsys.hls_to_rgb(hue, rng.uniform(0.90, 0.97), sat * 0.5)
        muted = colorsys.hls_to_rgb(hue, rng.uniform(0.70, 0.78), sat * 0.5)
    else:
        bg = colorsys.hls_to_rgb(hue, rng.uniform(0.94, 0.98), sat)
        surface = colorsys.hls_to_rgb(hue, rng.uniform(0.985, 1.0), sat)
        text = colorsys.hls_to_rgb(hue, rng.uniform(0.08, 0.16), sat)
        muted = colorsys.hls_to_rgb(hue, rng.uniform(0.32, 0.40), sat)
    ahue = rng.random()
    accent = colorsys.hls_to_rgb(ahue, rng.uniform(0.35, 0.45), rng.uniform(0.55, 0.85))
    on_accent = (1, 1, 1) if contrast((1, 1, 1), accent) >= contrast((0, 0, 0), accent) else (0, 0, 0)
    # Clean pages must be clean: every text/background pair clears WCAG AA (4.5:1).
    pairs = [(fg, back) for fg in (text, muted) for back in (bg, surface)] + [(on_accent, accent)]
    if min(contrast(a, b) for a, b in pairs) < 4.5:
        return None
    base = rng.choice((13, 14, 15, 16))
    return {
        "dark": dark, "bg": _hex(bg), "surface": _hex(surface), "text": _hex(text), "muted": _hex(muted),
        "accent": _hex(accent), "on_accent": _hex(on_accent), "font": rng.choice(FONTS), "base": base,
        "radius": rng.choice((0, 4, 6, 8, 12, 16)), "gap": rng.choice((8, 12, 16, 20, 24)),
        "border": _hex(colorsys.hls_to_rgb(hue, 0.25 if dark else 0.86, sat)),
    }


_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:var(--bg);color:var(--text);font-family:var(--font),sans-serif;font-size:var(--base);
  line-height:1.45;overflow-wrap:anywhere}
body{padding:var(--gap)}
.row{display:flex;flex-wrap:wrap;gap:var(--gap);align-items:center}
.col{display:flex;flex-direction:column;gap:calc(var(--gap)/2)}
.grid{display:grid;gap:var(--gap);grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr))}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:var(--gap)}
.muted{color:var(--muted)}
.btn{display:inline-block;background:var(--accent);color:var(--on-accent);border-radius:var(--radius);
  padding:6px 14px;font-weight:600}
.btn2{display:inline-block;border:1px solid var(--border);border-radius:var(--radius);padding:6px 14px}
h1{font-size:calc(var(--base)*2)}h2{font-size:calc(var(--base)*1.45)}h3{font-size:calc(var(--base)*1.15)}
table{width:100%;border-collapse:collapse;background:var(--surface)}
td,th{text-align:left;padding:8px;border-bottom:1px solid var(--border)}
.layout{display:grid;grid-template-columns:200px 1fr;gap:var(--gap)}
@media (max-width:600px){.layout{grid-template-columns:1fr}}
.bar{background:var(--accent);border-radius:2px;width:18px}
.chart{display:flex;align-items:flex-end;gap:8px;height:120px}
.box{height:34px;border:1px solid var(--border);border-radius:var(--radius);background:var(--bg)}
.dot{width:64px;height:64px;border-radius:50%;background:var(--accent)}
.toggle{width:40px;height:22px;border-radius:11px;background:var(--accent);flex:none}
.tbl{overflow-x:auto}
"""


class _Builder:
    def __init__(self, rng, text: _Text):
        self.rng, self.t, self.units = rng, text, []

    def u(self, tag, s, cls=""):
        """A text unit: one leaf element holding exactly one expected text."""
        self.units.append(s)
        c = f' class="{cls}"' if cls else ""
        return f"<{tag}{c}>{html.escape(s)}</{tag}>"

    # --- families -------------------------------------------------------------------------------
    def dashboard(self):
        r, t, u = self.rng, self.t, self.u
        nav = "".join(u("div", t.words(1, 2)) for _ in range(6))
        kpis = "".join(f'<div class="card col">{u("div", t.words(1, 3), "muted")}{u("h2", t.number())}'
                       f'{u("div", t.number(), "muted")}</div>' for _ in range(4))
        bars = "".join(f'<div class="bar" style="height:{r.randint(15, 100)}%"></div>' for _ in range(12))
        head = "".join(u("th", t.words(1, 2)) for _ in range(4))
        rows = "".join("<tr>" + u("td", t.words(1, 3)) + "".join(u("td", t.number()) for _ in range(3)) + "</tr>"
                       for _ in range(5))
        return (f'<div class="layout"><div class="card col">{u("h3", t.words(1, 2))}{nav}</div>'
                f'<div class="col">{u("h1", t.words(2, 4))}{u("p", t.sentence(), "muted")}'
                f'<div class="grid">{kpis}</div><div class="card col">{u("h3", t.words(2, 3))}'
                f'<div class="chart">{bars}</div></div>'
                f'<div class="tbl"><table><tr>{head}</tr>{rows}</table></div></div></div>')

    def table(self):
        t, u = self.t, self.u
        chips = "".join(u("span", t.words(1, 2), "btn2") for _ in range(4))
        head = "".join(u("th", t.words(1, 2)) for _ in range(5))
        rows = "".join("<tr>" + u("td", t.words(1, 2)) + u("td", t.words(1, 3)) +
                       "".join(u("td", t.number()) for _ in range(3)) + "</tr>" for _ in range(8))
        return (f'<div class="col">{u("h1", t.words(2, 3))}<div class="row">{chips}</div>'
                f'<div class="tbl"><table><tr>{head}</tr>{rows}</table></div>'
                f'<div class="row">{u("span", t.words(2, 4), "muted")}{u("span", t.words(1, 1), "btn2")}'
                f'{u("span", t.words(1, 1), "btn")}</div></div>')

    def form(self):
        t, u = self.t, self.u
        fields = "".join(f'<div class="col">{u("label", t.words(1, 3))}<div class="box"></div>'
                         f'{u("div", t.sentence(4, 8), "muted")}</div>' for _ in range(6))
        return (f'<div class="card col" style="max-width:640px;margin:auto">{u("h1", t.words(2, 3))}'
                f'{u("p", t.sentence(), "muted")}<div class="grid">{fields}</div>'
                f'<div class="row">{u("span", t.words(1, 2), "btn")}{u("span", t.words(1, 1), "btn2")}</div></div>')

    def cards(self):
        t, u = self.t, self.u
        cards = "".join(f'<div class="card col">{u("h3", t.words(1, 3))}{u("p", t.sentence(), "muted")}'
                        f'<div class="row">{u("span", t.words(1, 1), "btn2")}{u("span", t.words(1, 2), "btn")}</div></div>'
                        for _ in range(6))
        return f'<div class="col">{u("h1", t.words(2, 4))}{u("p", t.sentence(), "muted")}<div class="grid">{cards}</div></div>'

    def pricing(self):
        t, u = self.t, self.u
        plans = "".join(f'<div class="card col">{u("h3", t.words(1, 1))}{u("h1", t.number())}'
                        + "".join(u("div", t.words(2, 4), "muted") for _ in range(4))
                        + f'{u("span", t.words(1, 2), "btn")}</div>' for _ in range(3))
        return (f'<div class="col" style="text-align:center">{u("h1", t.words(2, 4))}{u("p", t.sentence(), "muted")}'
                f'<div class="grid" style="text-align:left">{plans}</div></div>')

    def landing(self):
        t, u = self.t, self.u
        nav = "".join(u("span", t.words(1, 1)) for _ in range(4))
        feats = "".join(f'<div class="col">{u("h3", t.words(1, 3))}{u("p", t.sentence(), "muted")}</div>'
                        for _ in range(3))
        foot = "".join(u("span", t.words(1, 1), "muted") for _ in range(4))
        return (f'<div class="row" style="justify-content:space-between">{u("h3", t.words(1, 1))}'
                f'<div class="row">{nav}</div>{u("span", t.words(1, 2), "btn")}</div>'
                f'<div class="col" style="padding:48px 0;max-width:720px">{u("h1", t.words(3, 6))}'
                f'{u("p", t.sentence(10, 20), "muted")}<div class="row">{u("span", t.words(1, 2), "btn")}'
                f'{u("span", t.words(1, 2), "btn2")}</div></div><div class="grid">{feats}</div>'
                f'<div class="row" style="margin-top:48px">{foot}</div>')

    def profile(self):
        t, u = self.t, self.u
        stats = "".join(f'<div class="card col">{u("h2", t.number())}{u("div", t.words(1, 2), "muted")}</div>'
                        for _ in range(3))
        acts = "".join(f'<div class="row" style="justify-content:space-between">{u("span", t.words(2, 4))}'
                       f'{u("span", t.words(1, 2), "muted")}</div>' for _ in range(5))
        return (f'<div class="col"><div class="row"><div class="dot"></div><div class="col">{u("h1", t.words(2, 2))}'
                f'{u("div", t.words(1, 3), "muted")}</div></div><div class="grid">{stats}</div>'
                f'<div class="card col">{u("h3", t.words(1, 2))}{u("p", t.sentence(12, 24))}</div>'
                f'<div class="card col">{u("h3", t.words(1, 2))}{acts}</div></div>')

    def settings(self):
        t, u = self.t, self.u
        secs = ""
        for _ in range(3):
            rows = "".join(f'<div class="row" style="justify-content:space-between"><div class="col">'
                           f'{u("div", t.words(1, 3))}{u("div", t.sentence(4, 9), "muted")}</div>'
                           f'<div class="toggle"></div></div>' for _ in range(3))
            secs += f'<div class="card col">{u("h3", t.words(1, 2))}{rows}</div>'
        return f'<div class="col" style="max-width:760px">{u("h1", t.words(1, 2))}{secs}</div>'


def _jitter(tok: dict, seed: int) -> dict:
    """Small, defect-free departures a faithful replica still shows against its reference."""
    r = random.Random(seed * 7919 + 1)
    t = dict(tok)
    t["base"] = tok["base"] + r.choice((-1, 1))
    t["gap"] = max(4, tok["gap"] + r.choice((-4, 4)))
    t["radius"] = max(0, tok["radius"] + r.choice((-2, 2)))

    def shift(hx):
        rgb = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        h, l, s = colorsys.rgb_to_hls(*rgb)
        return _hex(colorsys.hls_to_rgb(h, max(0, min(1, l + r.uniform(-0.02, 0.02))), s))
    for k in ("bg", "surface", "border", "accent"):
        t[k] = shift(tok[k])
    return t


def make_page(seed: int, family: str | None = None, viewport: int | None = None, jitter: bool = False) -> Page:
    rng = random.Random(seed)
    # Always draw both, so passing an override does not shift the rest of the random stream.
    fam_draw, vw_draw = rng.choice(FAMILIES), rng.choice(VIEWPORTS)
    family = family or fam_draw
    viewport = viewport or vw_draw
    tok = _tokens(rng)
    b = _Builder(rng, _Text(rng))
    body = getattr(b, family)()
    if jitter:
        tok = _jitter(tok, seed)
    root = (f":root{{--bg:{tok['bg']};--surface:{tok['surface']};--text:{tok['text']};--muted:{tok['muted']};"
            f"--accent:{tok['accent']};--on-accent:{tok['on_accent']};--font:'{tok['font']}';--base:{tok['base']}px;"
            f"--radius:{tok['radius']}px;--gap:{tok['gap']}px;--border:{tok['border']}}}")
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           f"<style>{root}{_CSS}</style></head><body>{body}</body></html>")
    return Page(f"p{seed:05d}", family, viewport, tok, doc, b.units)
