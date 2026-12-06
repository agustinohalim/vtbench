"""Compare the VLM judge with vtcheck and the baselines on the judged subset of a run.

    python scripts/eval_judge.py runs/v2

Reads <run>/vlm_*.jsonl (from vlm_judge.py) and the run's records. Every method is scored on exactly
the records the judge saw. vtcheck and baselines use their dev thresholds from results.json; the judge
has no dev split, so it is reported at 0.5 (its own stated probability) and by AUROC.
Writes <run>/judge_results.md and judge_results.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import KINDS, METHODS, _auc, _boot_auc, _fmt, f1, load, page_scores  # noqa: E402


def main(run: Path):
    recs, _, _ = load(run)
    by_id = {r["id"]: r for r in recs}
    res = json.loads((run / "results.json").read_text(encoding="utf-8"))
    thr = res["thresholds"]
    # vt:cal / vt:learned need the dev fit; re-use evaluate's numbers by recomputing here is not worth it.
    methods = [m for m in METHODS if m not in ("vt:cal", "vt:learned")]
    neg = lambda r: r["label"]["benign"] or r["label"]["op"] == "clean"  # noqa: E731
    out = {}
    lines = ["# VLM judge vs vtcheck on the judged subset\n"]
    for f in sorted(run.glob("vlm_*.jsonl")):
        name = f.stem[4:]
        J = [json.loads(line) for line in f.open(encoding="utf-8")]
        n_err = sum("error" in j for j in J)
        J = [j for j in J if "error" not in j and j["id"] in by_id]
        n_unparsed = sum(not j["parsed"] for j in J)
        judge = {j["id"]: j["scores"] for j in J}
        rows_all = [by_id[i] for i in judge]
        if not rows_all:
            continue
        for r in rows_all:
            s = judge[r["id"]]
            r["_judge"] = {k: float(s.get(k, 0.0)) for k in KINDS}
            r["_judge"]["any"] = float(s.get("any", max(r["_judge"].values())))
            r["_judge"]["max"] = max(r["_judge"][k] for k in KINDS)
        rng = np.random.default_rng(0)
        o = {"n": len(rows_all), "errors": n_err, "unparsed": n_unparsed, "n_bases": len({r["seed"] for r in rows_all}),
             "tokens_out_mean": float(np.mean([j["usage"].get("completion_tokens", 0) for j in J])),
             "seconds_mean": float(np.mean([j["seconds"] for j in J]))}

        def sc(r):
            s = page_scores(r)
            s["judge(any)"] = r["_judge"]["any"]; s["judge(max kind)"] = r["_judge"]["max"]
            for k in KINDS:
                s[f"judge:{k}"] = r["_judge"][k]
            return s
        ms = ["judge(any)", "judge(max kind)"] + methods
        auc = {}
        for k in list(KINDS) + ["any"]:
            rows = [(r["seed"], int(not neg(r)), sc(r)) for r in rows_all if neg(r) or k == "any" or r["label"]["op"] == k]
            own = [f"judge:{k}", f"vt:{k}"] if k != "any" else []
            auc[k] = {m: {"auc": _auc([y for _, y, _ in rows], [s[m] for _, _, s in rows]),
                          "ci": _boot_auc(rows, m, rng)} for m in own + ms}
        o["auroc"] = auc
        th = dict(thr); th["judge(any)"] = 0.5; th["judge(max kind)"] = 0.5
        f1s = {}
        for m in ms:
            p = [(not neg(r), sc(r)[m] >= th[m]) for r in rows_all]
            tp = sum(a and b for a, b in p); fn = sum(a and not b for a, b in p)
            fp = sum(b and not a for a, b in p); tn = sum(not a and not b for a, b in p)
            f1s[m] = {"f1": f1(tp, fp, fn), "tpr": tp / max(1, tp + fn), "fpr": fp / max(1, fp + tn)}
        o["f1_any"] = f1s
        # Kind attribution: on defective pages the judge flagged (any >= 0.5), is its top kind the true kind?
        hit = [r for r in rows_all if not neg(r) and r["_judge"]["any"] >= 0.5]
        o["kind_top1_given_flagged"] = float(np.mean([max(KINDS, key=lambda k: r["_judge"][k]) == r["label"]["op"] for r in hit])) if hit else float("nan")
        vt_hit = [r for r in rows_all if not neg(r) and max(r["vt"].values()) >= thr["vt:any"]]
        o["vt_kind_top1_given_flagged"] = float(np.mean([max(KINDS, key=lambda k: r["vt"][k] / max(1e-9, res["calibration_q99"][k])) == r["label"]["op"] for r in vt_hit])) if vt_hit else float("nan")
        # Per-kind detection rate (judge any>=0.5 vs vt:any at dev threshold) by severity level.
        dose = {}
        for k in KINDS:
            dose[k] = {}
            for m in ("judge(any)", "vt:any", "ssim(ideal ref)", "geometry"):
                v = []
                for lv in range(4):
                    rs = [r for r in rows_all if r["label"]["op"] == k and not r["label"]["benign"] and r["label"]["level"] == lv]
                    v.append(float(np.mean([sc(r)[m] >= th[m] for r in rs])) if rs else None)
                dose[k][m] = v
        o["dose"] = dose
        fpr = {}
        for r in rows_all:
            if neg(r):
                d = fpr.setdefault(r["label"]["op"], {"_n": 0, "judge(any)": 0, "vt:any": 0})
                d["_n"] += 1; d["judge(any)"] += int(r["_judge"]["any"] >= 0.5); d["vt:any"] += int(max(r["vt"].values()) >= thr["vt:any"])
        o["benign_fpr"] = {op: {"_n": d["_n"], "judge(any)": d["judge(any)"] / d["_n"], "vt:any": d["vt:any"] / d["_n"]} for op, d in fpr.items()}
        out[name] = o

        lines.append(f"## {name}\n")
        lines.append(f"Records {o['n']} from {o['n_bases']} test base pages; API errors {n_err}; unparsed replies {n_unparsed}; "
                     f"mean output tokens {o['tokens_out_mean']:.0f}; mean seconds per call {o['seconds_mean']:.1f}.\n")
        lines.append("### AUROC (95 % CI over base pages)\n")
        cols = ["kind", "judge (own kind)", "vt (own kind)"] + ms
        lines.append("| " + " | ".join(cols) + " |"); lines.append("|" + "---|" * len(cols))
        cell = lambda v: f"{_fmt(v['auc'])} ({_fmt(v['ci'][0])}–{_fmt(v['ci'][1])})"  # noqa: E731
        for k, d in auc.items():
            lines.append("| " + " | ".join([k, cell(d[f'judge:{k}']) if k != "any" else "—", cell(d[f'vt:{k}']) if k != "any" else "—"]
                                           + [cell(d[m]) for m in ms]) + " |")
        lines.append("\n### Any-defect detection (judge at 0.5; others at dev threshold)\n")
        lines.append("| method | F1 | TPR | FPR |"); lines.append("|---|---|---|---|")
        for m, d in f1s.items():
            lines.append(f"| {m} | {_fmt(d['f1'])} | {_fmt(d['tpr'])} | {_fmt(d['fpr'])} |")
        lines.append(f"\nKind named correctly when flagged: judge {_fmt(o['kind_top1_given_flagged'])}, vtcheck {_fmt(o['vt_kind_top1_given_flagged'])}.\n")
        lines.append("### Detection rate by severity level 1–4\n")
        lines.append("| kind | judge(any) | vt:any | ssim(ideal ref) | geometry |"); lines.append("|---|---|---|---|---|")
        for k, d in dose.items():
            lines.append(f"| {k} | " + " | ".join("/".join("—" if x is None else f"{x:.2f}" for x in d[m]) for m in ("judge(any)", "vt:any", "ssim(ideal ref)", "geometry")) + " |")
        lines.append("\n### False-positive rate on clean and benign pages\n")
        lines.append("| perturbation | n | judge(any) | vt:any |"); lines.append("|---|---|---|---|")
        for op, d in sorted(o["benign_fpr"].items()):
            lines.append(f"| {op} | {d['_n']} | {_fmt(d['judge(any)'])} | {_fmt(d['vt:any'])} |")
        lines.append("")
    (run / "judge_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (run / "judge_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "runs/v2"))
