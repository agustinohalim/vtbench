"""Compare one human rater's draft labels with vtcheck and the VLM judge (after build_labeler.py + labelling).

    python scripts/analyse_labels.py runs/label runs/drafts_judge.jsonl runs/drafts_0 runs/drafts_1 runs/drafts_2

Writes <label>/analysis.md and analysis.json. Unblinds through key.json.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

KINDS = ("missing", "clipped", "covered", "overlap", "contrast", "fallback", "hoverflow")


def main(lab, judge_f, dirs):
    lab = Path(lab)
    L = json.loads((lab / "labels.json").read_text(encoding="utf-8"))
    K = json.loads((lab / "key.json").read_text(encoding="utf-8"))
    D = {}
    for d in dirs:
        for line in (Path(d) / "drafts_scored.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            D[r["id"]] = r
    J = {}
    for line in Path(judge_f).open(encoding="utf-8"):
        j = json.loads(line)
        J[j["id"]] = j["scores"].get("any", max(j["scores"].values()))
    o, md = {}, ["# Draft labels vs vtcheck vs VLM judge (one rater)\n"]

    rows = []
    for name, k in K.items():
        if name.startswith("_") or not k["labelled"]:
            continue
        a = L.get(name)
        if not a or not a.get("broken"):
            continue
        r = D[k["id"]]
        c = [u["contrast"] for u in r["units"] if not u["absent"] and u["s"]["contrast"] > 0 and u["contrast"]]
        rows.append({"name": name, "id": k["id"], "setting": r["setting"], "human_broken": a["broken"] == "yes",
                     "human_kinds": [x for x in KINDS if a.get(x)], "note": a.get("note", ""),
                     "vt_flag": k["vt_flagged"], "vt_kinds": [x for x in KINDS if r["vt"][x] > 0],
                     "min_contrast": min(c) if c else None, "n_absent": sum(u["absent"] for u in r["units"]),
                     "judge_any": J.get(k["id"])})
    o["n_labelled"] = len(rows)

    def table(pred_name, pred):
        t = Counter((pred(x), x["human_broken"]) for x in rows)
        tp, fp, fn, tn = t[(True, True)], t[(True, False)], t[(False, True)], t[(False, False)]
        return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None,
                "agreement": (tp + tn) / len(rows)}
    o["vtcheck"] = table("vtcheck", lambda x: x["vt_flag"])
    o["judge"] = table("judge", lambda x: (x["judge_any"] or 0) >= 0.5)
    o["human_broken"] = [x for x in rows if x["human_broken"]]
    o["human_kind_ticks"] = dict(Counter(k for x in rows for k in x["human_kinds"]))
    o["by_setting"] = {}
    for s in sorted({x["setting"] for x in rows}):
        xs = [x for x in rows if x["setting"] == s]
        o["by_setting"][s] = {"n": len(xs), "vt_flag": sum(x["vt_flag"] for x in xs), "human_broken": sum(x["human_broken"] for x in xs),
                              "judge_flag": sum((x["judge_any"] or 0) >= 0.5 for x in xs)}
    flagged_c = sorted(x["min_contrast"] for x in rows if x["vt_flag"] and x["min_contrast"])
    o["flagged_min_contrast"] = {"n": len(flagged_c), "min": flagged_c[0] if flagged_c else None,
                                 "lt3": sum(c < 3 for c in flagged_c), "3to4": sum(3 <= c < 4 for c in flagged_c),
                                 "4to4.5": sum(c >= 4 for c in flagged_c)}

    # Pairs: human preference vs the two selectors (A/B position already randomised at build time).
    pk = {(p["a"], p["b"]): p for p in K["_pairs"]}
    pr = []
    for key, a in L.items():
        if "|" not in key or not a.get("better"):
            continue
        x, y = key.split("|")
        p = pk[(x, y)]
        pr.append({"human": a["better"], "vt": p["vt_pick"], "judge": p["judge_pick"]})
    o["pairs"] = {"n": len(pr), "human": dict(Counter(p["human"] for p in pr)),
                  "decisive": sum(p["human"] != "tie" for p in pr),
                  "vt_agrees_decisive": sum(p["human"] != "tie" and p["vt"] == p["human"] for p in pr),
                  "judge_agrees_decisive": sum(p["human"] != "tie" and p["judge"] == p["human"] for p in pr),
                  "judge_tie_on_decisive": sum(p["human"] != "tie" and p["judge"] == "tie" for p in pr),
                  "vt_matches_incl_tie": sum(p["vt"] == p["human"] for p in pr),
                  "judge_matches_incl_tie": sum(p["judge"] == p["human"] for p in pr)}

    md.append(f"Labelled drafts {len(rows)} (all vtcheck-flagged drafts + a seeded random sample of unflagged ones); one rater, blind.\n")
    md.append("| detector | flags | human broken among flags | human broken missed | agreement | precision | recall |")
    md.append("|---|---|---|---|---|---|---|")
    for m in ("vtcheck", "judge"):
        t = o[m]
        f = lambda v: "—" if v is None else f"{v:.3f}"  # noqa: E731
        md.append(f"| {m} | {t['tp'] + t['fp']} | {t['tp']} | {t['fn']} | {f(t['agreement'])} | {f(t['precision'])} | {f(t['recall'])} |")
    md.append(f"\nHuman defect-kind ticks: {o['human_kind_ticks'] or 'none'}.")
    md.append(f"\nDrafts the rater called broken: {len(o['human_broken'])}")
    for x in o["human_broken"]:
        md.append(f"- {x['name']} ({x['setting']}): vtcheck {'flagged ' + ','.join(x['vt_kinds']) if x['vt_flag'] else 'not flagged'}; "
                  f"min contrast {x['min_contrast'] and round(x['min_contrast'], 2)}; texts absent {x['n_absent']}; judge any {x['judge_any']}; "
                  f"kinds ticked {x['human_kinds'] or 'none'}; note '{x['note']}'")
    md.append("\n| setting | labelled | vtcheck flags | judge flags | human broken |\n|---|---|---|---|---|")
    for s, d in o["by_setting"].items():
        md.append(f"| {s} | {d['n']} | {d['vt_flag']} | {d['judge_flag']} | {d['human_broken']} |")
    fc = o["flagged_min_contrast"]
    md.append(f"\nWorst text contrast on vtcheck-flagged drafts: n {fc['n']}, minimum {fc['min'] and round(fc['min'], 2)}; "
              f"below 3:1 {fc['lt3']}, 3–4 {fc['3to4']}, 4–4.5 {fc['4to4.5']}.")
    p = o["pairs"]
    md.append(f"\nPairs (vtcheck and judge pick differently): {p['n']}; human {p['human']}. Decisive human choices {p['decisive']}: "
              f"vtcheck agrees {p['vt_agrees_decisive']}, judge agrees {p['judge_agrees_decisive']} (judge said tie on {p['judge_tie_on_decisive']}). "
              f"Exact match including ties: vtcheck {p['vt_matches_incl_tie']}, judge {p['judge_matches_incl_tie']}.")
    (lab / "analysis.json").write_text(json.dumps(o, indent=1, default=str), encoding="utf-8")
    (lab / "analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
