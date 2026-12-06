"""Apply a defect or benign operator to a clean page and return (defective_html, label)."""
from __future__ import annotations

from vtbench.generate import Page
from vtbench.render import Browser

DEFECTS = ("missing", "clipped", "covered", "overlap", "contrast", "fallback", "hoverflow")
BENIGN = ("transparent_overlay", "box_overlap", "fitting_overflow", "aa_recolor", "stacking")


def apply(br: Browser, page: Page, op: str, level: int, seed: int):
    br.load(page.html, page.viewport, scripts=("inject.js",))
    benign = op in BENIGN
    lab = br.page.evaluate("([o, l, u, s, b]) => window.__inject(o, l, u, s, b)",
                           [op, level, page.units, seed, benign])
    if lab is None:
        return None, None
    html = br.html()
    # Drop the injector script tag added by the loader; keep everything it changed.
    html = html.replace(html[html.find("<script>(() => {\n  const norm"):html.find("</script>", html.find("<script>(() => {\n  const norm")) + 9], "") \
        if "<script>(() => {\n  const norm" in html else html
    label = {**lab, "page_id": page.page_id, "family": page.family, "viewport": page.viewport, "op": op,
             "kind": "clean" if benign else op, "benign": benign, "level": level, "seed": seed}
    return html, label
