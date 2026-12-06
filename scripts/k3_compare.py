"""K3: does a second model family show the same contrast drift from a screenshot, and does the palette remove it?

    python scripts/k3_compare.py runs/k3_compare.md runs/drafts_0 runs/drafts_1 runs/drafts_2 runs/drafts_k1_0 ... runs/drafts_k3

Reads <dir>/colours.jsonl (from colour_drift.py measure). No LLM calls. Two tables:

1. Every setting on all the references it covers (for the local model that is all 60).
2. The screenshot settings of both models restricted to the references that all four cover, paired by page.

Share = drafts with at least one text below 4.5:1. CI = 95 % bootstrap over references. The paired difference
shot minus shotpal is bootstrapped over the same references for each model.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ORDER = ("qwen-shot", "qwen-shotpal", "flash-shot", "flash-shotpal")
PAIRS = (("qwen-shot", "qwen-shotpal"), ("flash-shot", "flash-shotpal"))
B = 2000


def same(a, b):
    return a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) <= 3


def stats(rows, setting, refs, idx):
    rs = [r for r in rows if r["setting"] == setting and r["ref"] in set(refs)]
    U = [u for r in rs for u in r["units"]]
    per = defaultdict(list)
    for r in rs:
        per[r["ref"]].append(any(u["c"] < 4.5 for u in r["units"]))
    num = np.array([sum(per[c]) for c in refs], float)
    den = np.array([len(per[c]) for c in refs], float)
    bs = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    ratio = np.array([u["c"] / u["ref_c"] for u in U])
    d = {"refs": len(refs), "drafts": len(rs), "texts": len(U), "texts_below": sum(u["c"] < 4.5 for u in U),
         "drafts_with_violation": int(num.sum()), "share": float(num.sum() / den.sum()), "ci": [float(lo), float(hi)],
         "fg_same": float(np.mean([same(u["fg"], u["ref_fg"]) for u in U])),
         "bg_same": float(np.mean([same(u["bg"], u["ref_bg"]) for u in U])),
         "ratio_p10_50_90": np.percentile(ratio, [10, 50, 90]).round(3).tolist()}
    return d, bs


def line(s, d):
    return (f"| {s} | {d['refs']} | {d['drafts']} | {d['texts']} | {d['texts_below']} | {d['drafts_with_violation']} | "
            f"{d['share']:.3f} ({d['ci'][0]:.3f}–{d['ci'][1]:.3f}) | {d['fg_same']:.3f} | {d['bg_same']:.3f} | "
            f"{d['ratio_p10_50_90'][1]} ({d['ratio_p10_50_90'][0]}–{d['ratio_p10_50_90'][2]}) |")


def main(md_path, dirs):
    rows = []
    for d in map(Path, dirs):
        for ln in (d / "colours.jsonl").open(encoding="utf-8"):
            r = json.loads(ln)
            r["ref"] = r["id"].split("_")[0]
            rows.append(r)
    refs_by = defaultdict(set)
    for r in rows:
        refs_by[r["setting"]].add(r["ref"])
    head = ["| setting | references | drafts | texts | texts < 4.5 | drafts with a violation | share (95 % CI) | "
            "text colour same | background same | contrast ratio draft/ref, median (p10–p90) |", "|" + "---|" * 10]
    o = {"all": {}, "paired": {}, "diff": {}}
    L = ["# K3: second model family (local Qwen2.5-VL 7B), screenshot with and without the palette\n",
         "Violation = a text with draft contrast < 4.5:1 (every reference text is >= 4.5:1). "
         "CI = 95 % bootstrap over references.\n", "## Each setting on the references it covers\n"] + head
    for s in ORDER:
        if not refs_by[s]:
            continue
        refs = sorted(refs_by[s])
        idx = np.random.default_rng(0).integers(0, len(refs), size=(B, len(refs)))
        o["all"][s], _ = stats(rows, s, refs, idx)
        L.append(line(s, o["all"][s]))
    present = [s for s in ORDER if refs_by[s]]
    common = sorted(set.intersection(*(refs_by[s] for s in present)))
    idx = np.random.default_rng(0).integers(0, len(common), size=(B, len(common)))
    L += [f"\n## Paired on the {len(common)} references every setting covers\n"] + head
    boots = {}
    for s in present:
        o["paired"][s], boots[s] = stats(rows, s, common, idx)
        L.append(line(s, o["paired"][s]))
    L.append("\nDifference in share, screenshot minus screenshot with palette (same bootstrap draws):\n")
    for a, b in PAIRS:
        if a in boots and b in boots:
            diff = boots[a] - boots[b]
            lo, hi = np.percentile(diff, [2.5, 97.5])
            pt = o["paired"][a]["share"] - o["paired"][b]["share"]
            o["diff"][f"{a} - {b}"] = {"point": pt, "ci": [float(lo), float(hi)]}
            L.append(f"- {a} − {b}: {pt:.3f} ({lo:.3f}–{hi:.3f})")
    if "qwen-shot" in boots and "flash-shot" in boots:
        diff = boots["qwen-shot"] - boots["flash-shot"]
        lo, hi = np.percentile(diff, [2.5, 97.5])
        pt = o["paired"]["qwen-shot"]["share"] - o["paired"]["flash-shot"]["share"]
        o["diff"]["qwen-shot - flash-shot"] = {"point": pt, "ci": [float(lo), float(hi)]}
        L.append(f"- qwen-shot − flash-shot: {pt:.3f} ({lo:.3f}–{hi:.3f})")
    # Added 14 Nov 2026 after the first results were seen: each pair on every reference both of its settings
    # cover (60 for the local model), which the four-way pairing above cuts to the 25 of the partial K1 run.
    L.append("\nThe same difference on the references both settings of the pair cover:\n")
    for a, b in PAIRS:
        if not (refs_by[a] and refs_by[b]):
            continue
        both = sorted(refs_by[a] & refs_by[b])
        idx2 = np.random.default_rng(0).integers(0, len(both), size=(B, len(both)))
        da, ba = stats(rows, a, both, idx2)
        db, bb = stats(rows, b, both, idx2)
        lo, hi = np.percentile(ba - bb, [2.5, 97.5])
        o["diff"][f"{a} - {b}, own references"] = {"references": len(both), "point": da["share"] - db["share"],
                                                    "ci": [float(lo), float(hi)]}
        L.append(f"- {a} − {b}, {len(both)} references: {da['share'] - db['share']:.3f} ({lo:.3f}–{hi:.3f})")
    Path(md_path).write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(md_path).with_suffix(".json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
