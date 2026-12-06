"""K3, exploratory checks made after the results were seen (not in the specification of 13 Nov 2026). No LLM calls.

    python scripts/k3_extra.py runs/k3_extra.json runs/drafts_k3 97

1. Token use: is a draft colour one of the seven colour tokens of its reference page (every RGB channel within 3)?
   Counted over all measured texts and over the texts below 4.5:1.
2. Harness segments: the local run changed its harness after draft N (third argument; file order is generation
   order). Share of drafts with a violation before and after, bootstrap over references within each segment, and
   flash-shot on the same two sets of references for comparison.
3. Share by viewport, and the drafts cut off at the token limit.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.generate import make_page  # noqa: E402

TOKENS = ("bg", "surface", "text", "muted", "accent", "on_accent", "border")
SETTINGS = ("qwen-shot", "qwen-shotpal")


def near(a, b):
    return a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) <= 3


def viol(r):
    return any(u["c"] < 4.5 for u in r["units"])


def main(out, d, cut):
    d = Path(d)
    drafts = [json.loads(ln) for ln in (d / "drafts.jsonl").open(encoding="utf-8")]
    rows = [json.loads(ln) for ln in (d / "colours.jsonl").open(encoding="utf-8")]
    pos = {r["id"]: k for k, r in enumerate(drafts)}
    vp = {r["id"]: r["viewport"] for r in drafts}
    pal = {}
    for r in rows:
        ref = r["id"].split("_")[0]
        if ref not in pal:
            t = make_page(int(ref[1:])).tokens
            pal[ref] = [[int(t[k][i:i + 2], 16) for i in (1, 3, 5)] for k in TOKENS]
    o = {"cut": cut, "truncated_without_html": [r["id"] for r in drafts if not r.get("has_html")],
         "seconds_median": float(np.median([r["seconds"] for r in drafts])), "tokens": {}, "segments": {}, "viewport": {}}
    for s in SETTINGS:
        rs = [r for r in rows if r["setting"] == s]
        n = fg = bg = 0
        c = Counter()
        for r in rs:
            p = pal[r["id"].split("_")[0]]
            for u in r["units"]:
                f, b = any(near(u["fg"], q) for q in p), any(near(u["bg"], q) for q in p)
                n += 1; fg += f; bg += b
                if u["c"] < 4.5:
                    c[("text token" if f else "text not token") + ", " + ("background token" if b else "background not token")] += 1
        o["tokens"][s] = {"texts": n, "text_is_token": fg / n, "background_is_token": bg / n, "violating_texts": dict(c)}
        rng = np.random.default_rng(0)
        seg = {}
        for name, lo, hi in (("before", 0, cut), ("after", cut, len(drafts))):
            per = defaultdict(list)
            for r in rs:
                if lo <= pos[r["id"]] < hi:
                    per[r["id"].split("_")[0]].append(viol(r))
            refs = sorted(per)
            num = np.array([sum(per[k]) for k in refs], float)
            den = np.array([len(per[k]) for k in refs], float)
            idx = rng.integers(0, len(refs), size=(2000, len(refs)))
            seg[name] = (num.sum() / den.sum(), num[idx].sum(1) / den[idx].sum(1))
            o["segments"].setdefault(s, {})[name] = {"references": len(refs), "drafts": int(den.sum()),
                                                     "drafts_with_violation": int(num.sum()), "share": float(seg[name][0])}
        diff = seg["before"][1] - seg["after"][1]
        o["segments"][s]["difference"] = {"point": float(seg["before"][0] - seg["after"][0]),
                                          "ci": np.percentile(diff, [2.5, 97.5]).round(3).tolist()}
        for w in sorted(set(vp.values())):
            ws = [r for r in rs if vp[r["id"]] == w]
            o["viewport"].setdefault(s, {})[str(w)] = {"drafts": len(ws), "drafts_with_violation": sum(map(viol, ws)),
                                                       "share": sum(map(viol, ws)) / len(ws)}
    before_refs = {r["ref"] for r in drafts[:cut]}
    fl = [json.loads(ln) for k in range(3) for ln in (d.parent / f"drafts_{k}" / "colours.jsonl").open(encoding="utf-8")]
    fl = [r for r in fl if r["setting"] == "flash-shot"]
    for name, keep in (("before", True), ("after", False)):
        rs = [r for r in fl if (r["id"].split("_")[0] in before_refs) == keep]
        o["segments"].setdefault("flash-shot on the same references", {})[name] = {
            "drafts": len(rs), "drafts_with_violation": sum(map(viol, rs)), "share": sum(map(viol, rs)) / len(rs)}
    Path(out).write_text(json.dumps(o, indent=1), encoding="utf-8")
    print(json.dumps(o, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
