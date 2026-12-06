"""Baselines, each re-implemented from its published description (no code copied from any system).

- ssim / pixdiff: reference-image comparison against the clean render (WebSee-style image diff; the
  reference here is pixel-perfect, which favours these baselines).
- presence: text-block recall in the style of Design2Code's Block-Match - a unit counts as present
  when any of its glyphs is visible; visibility beyond that is not asked.
- geometry: DOM-box rules in the style of ReDeCheck / XCompat - text-element box collision,
  protrusion out of a clipping ancestor, CSS-hidden text and viewport overflow; no transcript, no pixels.
"""
from __future__ import annotations

import numpy as np
from skimage.metrics import structural_similarity

from vtbench.detect import MIN_INK


def _same_size(a: np.ndarray, b: np.ndarray):
    h, w = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1])

    def pad(x):
        out = np.empty((h, w, 3), x.dtype)
        out[:] = x[-1:, -1:]  # page background from the bottom-right corner
        out[: x.shape[0], : x.shape[1]] = x
        return out
    return pad(a), pad(b)


def ssim_score(img, ref) -> float:
    a, b = _same_size(img, ref)
    ga = a.astype(float) @ (0.299, 0.587, 0.114)
    gb = b.astype(float) @ (0.299, 0.587, 0.114)
    return float(1 - structural_similarity(ga, gb, data_range=255))


def pixdiff_score(img, ref, tol=32) -> float:
    a, b = _same_size(img, ref)
    return float((np.abs(a.astype(int) - b.astype(int)).max(axis=2) > tol).mean())


def presence_unit_scores(rep_units) -> dict:
    return {u["text"]: (0.0 if (u["found"] and not u["hidden"] and u["ink_seen"] >= MIN_INK) else 1.0)
            for u in rep_units}


def presence_score(rep_units) -> float:
    s = presence_unit_scores(rep_units)
    return float(np.mean(list(s.values()))) if s else 0.0


def _inter(a, b):
    return max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))


def geometry_scores(geom: dict) -> tuple[dict, dict]:
    """Page-level scores per rule and unit-level max score keyed by text."""
    items = geom["items"]
    nested = {tuple(x) for x in geom["nested"]}
    unit = {it["text"]: 0.0 for it in items}
    collide = protrude = hidden = 0.0
    for it in items:
        b = it["box"]
        if it["hidden"]:
            hidden = 1.0
            unit[it["text"]] = 1.0
            continue
        area = max(1e-6, b[2] * b[3])
        s = 0.0
        if it["clip"]:
            c = it["clip"]
            inside = _inter(b, (c[0], c[1], c[2] - c[0], c[3] - c[1]))
            s = 1 - inside / area
        if it["ownClip"]:
            s = max(s, 0.5)
        protrude = max(protrude, s)
        unit[it["text"]] = max(unit[it["text"]], s)
    for i, a in enumerate(items):
        for j in range(i + 1, len(items)):
            b = items[j]
            if (a["id"], b["id"]) in nested or (b["id"], a["id"]) in nested or a["hidden"] or b["hidden"]:
                continue
            s = _inter(a["box"], b["box"]) / max(1e-6, min(a["box"][2] * a["box"][3], b["box"][2] * b["box"][3]))
            if s > 0:
                collide = max(collide, s)
                unit[a["text"]] = max(unit[a["text"]], min(1.0, s))
                unit[b["text"]] = max(unit[b["text"]], min(1.0, s))
    overflow = min(1.0, max(0, geom["scrollW"] - geom["vw"]) / geom["vw"])
    page = {"collide": min(1.0, collide), "protrude": protrude, "hidden": hidden, "overflow": overflow}
    page["any"] = max(page.values())
    return page, unit
