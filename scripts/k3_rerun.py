"""K3r: the first N drafts of the local run were made under an older harness; they were regenerated under the
current one (rule fixed before the rerun, 14 Nov 2026). No LLM calls.

    python scripts/k3_rerun.py runs/k3_rerun.json runs/drafts_k3 runs/drafts_k3r runs/drafts_k3c 97

Needs <dir>/colours.jsonl in both folders (colour_drift.py measure).

(a) Writes <clean>/colours.jsonl: the rerun drafts for the first N ids, the original drafts for the rest. Run
    k3_compare.py on that folder for the headline numbers.
(b) Harness test: share of drafts with a text below 4.5:1 among the first N ids, old against rerun, with a
    bootstrap over references that draws the same references for both.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

SETTINGS = ("qwen-shot", "qwen-shotpal")
B = 2000


def load(p):
    return [json.loads(ln) for ln in Path(p).open(encoding="utf-8")]


def viol(r):
    return any(u["c"] < 4.5 for u in r["units"])


def main(out, old_dir, new_dir, clean_dir, cut):
    old_dir, new_dir, clean_dir = Path(old_dir), Path(new_dir), Path(clean_dir)
    order = [r["id"] for r in load(old_dir / "drafts.jsonl")]
    first = set(order[:cut])
    old = {r["id"]: r for r in load(old_dir / "colours.jsonl")}
    new = {r["id"]: r for r in load(new_dir / "colours.jsonl")}
    new_ids = [r["id"] for r in load(new_dir / "drafts.jsonl")]
    clean_dir.mkdir(exist_ok=True)
    with (clean_dir / "colours.jsonl").open("w", encoding="utf-8") as f:
        for i in order:
            r = new.get(i) if i in first else old.get(i)
            if r:
                f.write(json.dumps(r) + "\n")
    # The same merge for the draft records and the vtcheck scores, so summarise_drafts.py and k3_extra.py
    # can read the clean folder.
    for name in ("drafts.jsonl", "drafts_scored.jsonl"):
        if (old_dir / name).exists() and (new_dir / name).exists():
            a = {r["id"]: r for r in load(old_dir / name)}
            b = {r["id"]: r for r in load(new_dir / name)}
            with (clean_dir / name).open("w", encoding="utf-8") as f:
                for i in order:
                    f.write(json.dumps(b[i] if i in first else a[i]) + "\n")
    o = {"cut": cut, "rerun_drafts": len(new_ids), "rerun_measured": len(new),
         "rerun_without_html": [i for i in new_ids if i not in new],
         "rerun_unused": sorted(i for i in new_ids if i not in first), "harness": {}, "unused": {}}
    for s in SETTINGS:
        per = {"old": defaultdict(list), "new": defaultdict(list)}
        for i in first:
            if f"_{s}_" not in i:
                continue
            ref = i.split("_")[0]
            if i in old:
                per["old"][ref].append(viol(old[i]))
            if i in new:
                per["new"][ref].append(viol(new[i]))
        refs = sorted(set(per["old"]) | set(per["new"]))
        idx = np.random.default_rng(0).integers(0, len(refs), size=(B, len(refs)))
        res, boots = {}, {}
        for k in ("old", "new"):
            num = np.array([sum(per[k][c]) for c in refs], float)
            den = np.array([len(per[k][c]) for c in refs], float)
            boots[k] = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1)
            lo, hi = np.percentile(boots[k], [2.5, 97.5])
            res[k] = {"drafts": int(den.sum()), "drafts_with_violation": int(num.sum()),
                      "share": float(num.sum() / den.sum()), "ci": [float(lo), float(hi)]}
        d = boots["old"] - boots["new"]
        res["references"] = len(refs)
        res["old_minus_new"] = {"point": res["old"]["share"] - res["new"]["share"],
                                "ci": np.percentile(d, [2.5, 97.5]).round(3).tolist()}
        o["harness"][s] = res
        rest = [new[i] for i in o["rerun_unused"] if f"_{s}_" in i and i in new]
        o["unused"][s] = {"drafts": len(rest), "drafts_with_violation": sum(map(viol, rest))}
    Path(out).write_text(json.dumps(o, indent=1), encoding="utf-8")
    print(json.dumps(o, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
