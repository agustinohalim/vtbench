"""Summarise vtcheck on the LLM drafts (after rescore_drafts.py). No LLM calls.

    python scripts/summarise_drafts.py runs/v2 runs/drafts_0 runs/drafts_1 runs/drafts_2

A draft is flagged when vt:any is at or above the dev threshold from <run>/results.json. Writes
runs/drafts_summary.md and runs/drafts_summary.json next to the draft folders.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

KINDS = ("missing", "clipped", "covered", "overlap", "contrast", "fallback", "hoverflow")


def main(run, dirs):
    thr = json.loads((Path(run) / "results.json").read_text(encoding="utf-8"))["thresholds"]
    by = defaultdict(list)
    for d in map(Path, dirs):
        for line in (d / "drafts_scored.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            by[r["setting"]].append(r)
    o, L = {}, ["# vtcheck on LLM drafts\n", f"Flag rule: vt:any ≥ dev threshold {thr['vt:any']:.3g} (from the benchmark).\n",
                "| setting | drafts | with HTML | truncated | flagged | " + " | ".join(KINDS) + " | texts misread/absent | texts present but not visible |",
                "|" + "---|" * (len(KINDS) + 7)]
    contrasts = []
    for s, rs in sorted(by.items()):
        withh = [r for r in rs if r.get("vt")]
        trunc = sum(r.get("finish") == "length" for r in rs)
        flagged = [r for r in withh if max(r["vt"].values()) >= thr["vt:any"]]
        kinds = Counter(k for r in withh for k in KINDS if r["vt"][k] >= thr[f"vt:{k}"])
        absent = sum(u["absent"] for r in withh for u in r["units"])
        hidden = sum((not u["absent"]) and u["s"]["missing"] > 0 for r in withh for u in r["units"])
        for r in withh:
            contrasts += [u["contrast"] for u in r["units"] if not u["absent"] and u["s"]["contrast"] > 0 and u["contrast"]]
        o[s] = {"n": len(rs), "with_html": len(withh), "truncated": trunc, "flagged": len(flagged), "kinds": dict(kinds),
                "units_absent": absent, "units_hidden": hidden, "units": sum(len(r["units"]) for r in withh)}
        L.append(f"| {s} | {len(rs)} | {len(withh)} | {trunc} | {len(flagged)} | " + " | ".join(str(kinds.get(k, 0)) for k in KINDS)
                 + f" | {absent} / {o[s]['units']} | {hidden} |")
    c = np.array(contrasts)
    if len(c):
        o["low_contrast_units"] = {"n": int(len(c)), "p10_p50_p90": np.percentile(c, [10, 50, 90]).round(2).tolist(),
                                   "lt3": int((c < 3).sum()), "3to4": int(((c >= 3) & (c < 4)).sum()), "4to4.5": int((c >= 4).sum())}
        L.append(f"\nLow-contrast texts (vt contrast score > 0): {len(c)}; contrast ratio 10/50/90th percentile "
                 f"{'/'.join(map(str, o['low_contrast_units']['p10_p50_p90']))}; below 3:1 {o['low_contrast_units']['lt3']}, "
                 f"3–4 {o['low_contrast_units']['3to4']}, 4–4.5 {o['low_contrast_units']['4to4.5']}.")
    out = Path(dirs[0]).parent
    # VT_SUMMARY_NAME keeps a later run (K3: drafts_k3_summary) from overwriting the main summary.
    name = os.environ.get("VT_SUMMARY_NAME", "drafts_summary")
    (out / f"{name}.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    (out / f"{name}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
