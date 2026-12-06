"""Compare vtcheck's contrast measurement with axe-core (after axe_check.py), on drafts and on the benchmark.

    python scripts/axe_compare.py runs/v2 runs/axe_drafts.jsonl runs/drafts_0 runs/drafts_1 runs/drafts_2

Writes runs/axe_compare.md and runs/axe_compare.json. axe flags a page when it reports at least one
color-contrast violation (its own WCAG AA rule, no tuning); "incomplete" nodes are counted separately.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import KINDS, _auc, _boot_auc, load  # noqa: E402

norm = lambda t: re.sub(r"\s+", " ", (t or "")).strip().lower()  # noqa: E731


def ratio(x):
    try:
        return float(str(x).split(":")[0])
    except (TypeError, ValueError):
        return None


def shortfall(res):
    """Largest gap below axe's own required ratio among violations (0 if none)."""
    v = [ratio(n["expected"]) - n["ratio"] for n in res.get("violations", []) if n["ratio"] is not None and ratio(n["expected"])]
    return max(v) if v else 0.0


def main(run, axe_drafts, dirs):
    run = Path(run)
    o, md = {}, ["# vtcheck contrast vs axe-core (color-contrast, WCAG 2 AA)\n"]

    # ---- drafts ----
    A = {json.loads(line)["id"]: json.loads(line) for line in Path(axe_drafts).open(encoding="utf-8")}
    D = {}
    for d in dirs:
        for line in (Path(d) / "drafts_scored.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            if r.get("vt"):
                D[r["id"]] = r
    version = next(iter(A.values())).get("version")
    tab = Counter()
    unit_pairs, vt_only, axe_only, per_set = [], [], [], {}
    large_rule = Counter()
    for i, r in D.items():
        a = A.get(i)
        if not a or "error" in a:
            continue
        vflag = r["vt"]["contrast"] > 0
        aflag = bool(a["violations"])
        tab[(vflag, aflag)] += 1
        s = per_set.setdefault(r["setting"], Counter())
        s["n"] += 1; s["vt"] += vflag; s["axe"] += aflag; s["both"] += vflag and aflag; s["axe_incomplete"] += bool(a["incomplete"])
        av = {norm(n["text"]): n for n in a["violations"]}
        for u in r["units"]:
            if u["absent"] or u["contrast"] is None:
                continue
            t = norm(u["text"])
            n = av.get(t)
            vf = u["s"]["contrast"] > 0
            if n is not None:
                unit_pairs.append((u["contrast"], n["ratio"]))
                if not vf:
                    axe_only.append((i, u["text"][:40], round(u["contrast"], 2), n["ratio"], n["expected"]))
            elif vf:
                vt_only.append((i, u["text"][:40], round(u["contrast"], 2)))
        for n in a["violations"]:
            large_rule[n["expected"]] += 1
    up = np.array(unit_pairs) if unit_pairs else np.zeros((0, 2))
    o["drafts"] = {"axe_version": version, "n": sum(tab.values()),
                   "vt_and_axe": tab[(True, True)], "vt_only": tab[(True, False)], "axe_only": tab[(False, True)], "neither": tab[(False, False)],
                   "by_setting": {k: dict(v) for k, v in per_set.items()},
                   "units_matched": int(len(up)),
                   "ratio_abs_diff_median": float(np.median(np.abs(up[:, 0] - up[:, 1]))) if len(up) else None,
                   "ratio_abs_diff_p95": float(np.percentile(np.abs(up[:, 0] - up[:, 1]), 95)) if len(up) else None,
                   "units_vt_flag_axe_pass": len(vt_only), "units_axe_violation_vt_pass": len(axe_only),
                   "axe_expected_counts": dict(large_rule),
                   "examples_vt_only": vt_only[:10], "examples_axe_only": axe_only[:10]}
    d = o["drafts"]
    md.append(f"## Drafts (axe {version}, {d['n']} drafts)\n")
    md.append("| | axe violation | axe pass |\n|---|---|---|")
    md.append(f"| vtcheck contrast flag | {d['vt_and_axe']} | {d['vt_only']} |")
    md.append(f"| vtcheck no flag | {d['axe_only']} | {d['neither']} |")
    md.append("\n| setting | drafts | vtcheck | axe | both | axe incomplete |\n|---|---|---|---|---|---|")
    for k, v in sorted(d["by_setting"].items()):
        md.append(f"| {k} | {v['n']} | {v['vt']} | {v['axe']} | {v['both']} | {v['axe_incomplete']} |")
    md.append(f"\nText units matched to an axe violation node by text: {d['units_matched']}; |vtcheck ratio − axe ratio| median "
              f"{d['ratio_abs_diff_median']}, 95th percentile {d['ratio_abs_diff_p95']}. Units vtcheck flags but axe passes: "
              f"{d['units_vt_flag_axe_pass']}; axe violation but vtcheck passes: {d['units_axe_violation_vt_pass']}. "
              f"Required ratio on axe violations: {d['axe_expected_counts']}.")

    # ---- benchmark subset (same 40 test base pages as the VLM judge) ----
    bench = run / "axe_bench.jsonl"
    if bench.exists():
        recs, _, _ = load(run)
        by = {r["id"]: r for r in recs}
        B = [json.loads(line) for line in bench.open(encoding="utf-8")]
        rows = [(by[b["id"]], b) for b in B if "error" not in b and b["id"] in by]
        neg = lambda r: r["label"]["benign"] or r["label"]["op"] == "clean"  # noqa: E731
        rng = np.random.default_rng(0)
        thr = json.loads((run / "results.json").read_text(encoding="utf-8"))["thresholds"]
        ob = {"n": len(rows), "n_bases": len({r["seed"] for r, _ in rows})}
        auc = {}
        for k in list(KINDS) + ["any"]:
            sel = [(r["seed"], int(not neg(r)), {"axe": shortfall(b), "axe_count": len(b["violations"]), "vt:contrast": r["vt"]["contrast"],
                                                  "vt:any": max(r["vt"].values())})
                   for r, b in rows if neg(r) or k == "any" or r["label"]["op"] == k]
            auc[k] = {m: {"auc": _auc([y for _, y, _ in sel], [s[m] for _, _, s in sel]), "ci": _boot_auc(sel, m, rng)}
                      for m in ("axe", "vt:contrast", "vt:any")}
        ob["auroc"] = auc
        dose = {}
        for k in KINDS:
            dose[k] = {m: [] for m in ("axe", "vt:contrast", "vt:any")}
            for lv in range(4):
                rs = [(r, b) for r, b in rows if r["label"]["op"] == k and not r["label"]["benign"] and r["label"]["level"] == lv]
                dose[k]["axe"].append(float(np.mean([bool(b["violations"]) for _, b in rs])) if rs else None)
                dose[k]["vt:contrast"].append(float(np.mean([r["vt"]["contrast"] >= thr["vt:contrast"] for r, _ in rs])) if rs else None)
                dose[k]["vt:any"].append(float(np.mean([max(r["vt"].values()) >= thr["vt:any"] for r, _ in rs])) if rs else None)
        ob["dose"] = dose
        fpr = {}
        for r, b in rows:
            if neg(r):
                f = fpr.setdefault(r["label"]["op"], Counter())
                f["n"] += 1; f["axe"] += bool(b["violations"]); f["axe_incomplete"] += bool(b["incomplete"])
                f["vt:contrast"] += r["vt"]["contrast"] >= thr["vt:contrast"]
        ob["fpr"] = {k: {m: v[m] / v["n"] for m in ("axe", "axe_incomplete", "vt:contrast")} | {"n": v["n"]} for k, v in fpr.items()}
        inc = {}
        for r, b in rows:
            if not neg(r):
                c = inc.setdefault(r["label"]["op"], Counter()); c["n"] += 1; c["incomplete"] += bool(b["incomplete"])
        ob["incomplete_on_defects"] = {k: v["incomplete"] / v["n"] for k, v in inc.items()}
        o["bench"] = ob
        f = lambda x: "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.3f}"  # noqa: E731
        md.append(f"\n## Benchmark subset ({ob['n']} pages from {ob['n_bases']} test base pages; same pages as the VLM judge)\n")
        md.append("| kind | axe (shortfall) | vtcheck contrast | vtcheck any |\n|---|---|---|---|")
        for k, v in auc.items():
            md.append(f"| {k} | " + " | ".join(f"{f(v[m]['auc'])} ({f(v[m]['ci'][0])}–{f(v[m]['ci'][1])})" for m in ("axe", "vt:contrast", "vt:any")) + " |")
        md.append("\nDetection rate by level 1–4 (axe: any violation; vtcheck: dev threshold)\n")
        md.append("| kind | axe | vtcheck contrast | vtcheck any |\n|---|---|---|---|")
        for k, v in dose.items():
            md.append(f"| {k} | " + " | ".join("/".join("—" if x is None else f"{x:.2f}" for x in v[m]) for m in ("axe", "vt:contrast", "vt:any")) + " |")
        md.append("\nFalse-positive rate on clean and benign pages\n")
        md.append("| perturbation | n | axe violation | axe incomplete | vtcheck contrast |\n|---|---|---|---|---|")
        for k, v in sorted(ob["fpr"].items()):
            md.append(f"| {k} | {v['n']} | {f(v['axe'])} | {f(v['axe_incomplete'])} | {f(v['vt:contrast'])} |")
        md.append("\naxe 'incomplete' rate on defective pages: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(ob["incomplete_on_defects"].items())))
    out = Path(axe_drafts).parent
    (out / "axe_compare.json").write_text(json.dumps(o, indent=1, default=str), encoding="utf-8")
    (out / "axe_compare.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
