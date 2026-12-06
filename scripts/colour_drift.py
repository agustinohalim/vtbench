"""Where do contrast violations in drafts come from? Per expected text, compare the colours vtcheck measures
in the reference (the page the model saw) with those in the draft. No LLM calls.

    python scripts/colour_drift.py measure runs/drafts_0 runs/drafts_1 ...   # writes <dir>/colours.jsonl
    python scripts/colour_drift.py summary runs/colour_drift.md runs/drafts_0 runs/drafts_1 ...

The reference is the clean synthetic page (desktop render for flash-mobile, since that is what the model saw).
Every reference text clears 4.5:1 by construction, so a draft text below 4.5:1 was made so by the model.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.detect import align, check  # noqa: E402
from vtbench.generate import make_page  # noqa: E402
from vtbench.render import Browser  # noqa: E402


def lum(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def measure(dirs):
    refcache = {}
    with Browser() as br:
        for d in map(Path, dirs):
            out = (d / "colours.jsonl").open("w", encoding="utf-8")
            for line in (d / "drafts.jsonl").open(encoding="utf-8"):
                r = json.loads(line)
                f = d / "html" / f"{r['id']}.html"
                if not f.exists():
                    continue
                seed = int(r["ref"][1:])
                vw_ref = 1280 if r["setting"] == "flash-mobile" else None
                key = (seed, vw_ref)
                if key not in refcache:
                    pg = make_page(seed, viewport=vw_ref) if vw_ref else make_page(seed)
                    rep, _ = check(br, pg.html, pg.units, pg.viewport)
                    refcache[key] = {u["text"]: (u.get("fg"), u.get("bg"), u["contrast"]) for u in rep.units}
                ref = refcache[key]
                pg = make_page(seed)
                html = f.read_text(encoding="utf-8")
                aligned, notes = align(br, html, pg.units, r["viewport"])
                rep, _ = check(br, html, aligned, r["viewport"])
                rows = []
                for u, n in zip(rep.units, notes):
                    if n["dom"] is None or u["contrast"] is None:
                        continue
                    rf = ref.get(n["expected"])
                    if not rf or rf[2] is None:
                        continue
                    rows.append({"text": n["expected"], "ref_fg": rf[0], "ref_bg": rf[1], "ref_c": rf[2],
                                 "fg": u.get("fg"), "bg": u.get("bg"), "c": u["contrast"]})
                out.write(json.dumps({"id": r["id"], "setting": r["setting"], "units": rows}) + "\n")
                out.flush()
            out.close()


def summary(md_path, dirs):
    by = defaultdict(list)
    for d in map(Path, dirs):
        for line in (d / "colours.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            by[r["setting"]].append(r)
    o, L = {}, ["# Colour drift: reference vs draft, per expected text\n",
                "Same colour = every RGB channel within 3 of the reference. Violation = draft contrast < 4.5:1.\n",
                "| setting | drafts | texts | ref < 4.5 | draft < 4.5 | drafts with a violation | text colour same | background same | "
                "contrast ratio draft/ref, median (p10–p90) |", "|---|---|---|---|---|---|---|---|---|"]
    for s, rs in sorted(by.items()):
        U = [u for r in rs for u in r["units"]]
        same = lambda a, b: a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) <= 3  # noqa: E731
        ratio = np.array([u["c"] / u["ref_c"] for u in U])
        viol = [u for u in U if u["c"] < 4.5]
        cause = Counter()
        for u in viol:
            # Which side moved toward the other? Compare luminance change of text and background.
            dfg = lum(u["fg"]) - lum(u["ref_fg"]); dbg = lum(u["bg"]) - lum(u["ref_bg"])
            dark_text = lum(u["ref_fg"]) < lum(u["ref_bg"])
            toward_fg = dfg > 0 if dark_text else dfg < 0      # text moved toward its background
            toward_bg = dbg < 0 if dark_text else dbg > 0      # background moved toward its text
            fg_same, bg_same = same(u["fg"], u["ref_fg"]), same(u["bg"], u["ref_bg"])
            if fg_same and bg_same:
                cause["colours unchanged"] += 1
            elif toward_fg and not toward_bg:
                cause["text colour moved"] += 1
            elif toward_bg and not toward_fg:
                cause["background moved"] += 1
            else:
                cause["both moved"] += 1
        o[s] = {"drafts": len(rs), "texts": len(U), "ref_below": sum(u["ref_c"] < 4.5 for u in U), "draft_below": len(viol),
                "drafts_with_violation": sum(any(u["c"] < 4.5 for u in r["units"]) for r in rs),
                "fg_same": float(np.mean([same(u["fg"], u["ref_fg"]) for u in U])) if U else None,
                "bg_same": float(np.mean([same(u["bg"], u["ref_bg"]) for u in U])) if U else None,
                "ratio_p10_50_90": np.percentile(ratio, [10, 50, 90]).round(3).tolist() if len(ratio) else None,
                "violation_cause": dict(cause)}
        d = o[s]
        L.append(f"| {s} | {d['drafts']} | {d['texts']} | {d['ref_below']} | {d['draft_below']} | {d['drafts_with_violation']} | "
                 f"{d['fg_same']:.3f} | {d['bg_same']:.3f} | {d['ratio_p10_50_90'][1]} ({d['ratio_p10_50_90'][0]}–{d['ratio_p10_50_90'][2]}) |")
    L.append("\nCause of each violating text (luminance change relative to the reference):\n")
    for s, d in sorted(o.items()):
        L.append(f"- {s}: {d['violation_cause'] or 'no violations'}")
    Path(md_path).write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(md_path).with_suffix(".json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "measure":
        measure(sys.argv[2:])
    else:
        summary(sys.argv[2], sys.argv[3:])
