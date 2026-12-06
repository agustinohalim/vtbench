"""K1: separate model, input modality and exact palette, on the references every setting covers. No LLM calls.

    python scripts/k1_compare.py runs/k1_compare.md runs/drafts_0 runs/drafts_1 runs/drafts_2 runs/drafts_k1_0 ...

Reads <dir>/colours.jsonl (from colour_drift.py measure). Restricts every setting to the references where both
control settings (flash-spec, flash-shotpal) have at least one draft, so the comparison is paired by page.
Bootstrap over references for the share of drafts with a violation.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ORDER = ("flash-shot", "flash-shotpal", "flash-spec", "pro-spec", "flash-mobile")
CONTROLS = ("flash-spec", "flash-shotpal")


def same(a, b):
    return a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) <= 3


def main(md_path, dirs):
    rows = []
    for d in map(Path, dirs):
        for line in (d / "colours.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            r["ref"] = r["id"].split("_")[0]
            rows.append(r)
    refs_by = defaultdict(set)
    for r in rows:
        refs_by[r["setting"]].add(r["ref"])
    common = sorted(set.intersection(*(refs_by[s] for s in CONTROLS)))
    rng = np.random.default_rng(0)
    B = 2000
    boot_idx = rng.integers(0, len(common), size=(B, len(common)))
    o = {"refs": len(common)}
    L = [f"# K1: model vs input vs palette, paired on {len(common)} references\n",
         "Violation = a text with draft contrast < 4.5:1 (every reference text is >= 4.5:1). "
         "CI = 95 % bootstrap over references.\n",
         "| setting | drafts | texts | texts < 4.5 | drafts with a violation | share (95 % CI) | text colour same | background same |",
         "|---|---|---|---|---|---|---|---|"]
    for s in ORDER:
        rs = [r for r in rows if r["setting"] == s and r["ref"] in common]
        if not rs:
            continue
        U = [u for r in rs for u in r["units"]]
        per_ref = defaultdict(list)
        for r in rs:
            per_ref[r["ref"]].append(any(u["c"] < 4.5 for u in r["units"]))
        num = np.array([sum(per_ref[c]) for c in common], float)
        den = np.array([len(per_ref[c]) for c in common], float)
        share = num.sum() / den.sum()
        bs = num[boot_idx].sum(1) / np.maximum(den[boot_idx].sum(1), 1)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        d = {"drafts": len(rs), "texts": len(U), "texts_below": sum(u["c"] < 4.5 for u in U),
             "drafts_with_violation": int(num.sum()), "share": share, "ci": [float(lo), float(hi)],
             "fg_same": float(np.mean([same(u["fg"], u["ref_fg"]) for u in U])),
             "bg_same": float(np.mean([same(u["bg"], u["ref_bg"]) for u in U]))}
        o[s] = d
        L.append(f"| {s} | {d['drafts']} | {d['texts']} | {d['texts_below']} | {d['drafts_with_violation']} | "
                 f"{share:.3f} ({lo:.3f}–{hi:.3f}) | {d['fg_same']:.3f} | {d['bg_same']:.3f} |")
    Path(md_path).write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(md_path).with_suffix(".json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
