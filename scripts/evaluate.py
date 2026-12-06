"""Score a vtbench run. Writes <run>/results.md and <run>/results.json.

    python scripts/evaluate.py runs/v1

Split: base pages whose seed % 5 == 0 are the dev split (thresholds are chosen there, at a 5 % false-
positive rate on clean + benign dev pages); every number reported is on the remaining test pages.
Intervals: 95 % percentile bootstrap over base pages (1,000 resamples).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

KINDS = ("missing", "clipped", "covered", "overlap", "contrast", "fallback", "hoverflow")
FPR_TARGET = 0.05
BOOT = 1000


def load(run: Path):
    recs, errors, dropped = [], 0, 0
    for f in sorted(run.glob("records_*.jsonl")):
        for line in f.open(encoding="utf-8"):
            r = json.loads(line)
            if "error" in r:
                errors += 1
                continue
            r["seed"] = int(r["label"]["page_id"][1:])
            # A perturbation meant to be invisible is only a valid negative if its render is pixel-identical
            # to the clean page (checked without the detector). aa_recolor is visible by design.
            # Page width counts too: a full-page screenshot comparison pads, so it cannot see new horizontal scroll.
            if r["label"]["benign"] and r["label"]["op"] != "aa_recolor" and (
                    r["base"]["pixdiff"] > 0 or r["page"]["overflow_px"] > 0):
                dropped += 1
                continue
            recs.append(r)
    return recs, errors, dropped


def page_scores(r) -> dict:
    """Every method's page-level score for one record; vtcheck has one score per kind plus 'any'."""
    b = r["base"]
    s = {f"vt:{k}": r["vt"][k] for k in KINDS}
    s["vt:any"] = max(r["vt"].values())
    s["vt:cal"] = r.get("_cal", 0.0)
    s["vt:learned"] = r.get("_lr", 0.0)
    s.update({"ssim(ideal ref)": b["ssim"], "pixdiff(ideal ref)": b["pixdiff"],
              "ssim(real ref)": b["ssim_real"], "pixdiff(real ref)": b["pixdiff_real"],
              "presence": b["presence"], "geometry": b["geometry"]["any"]})
    return s


METHODS = ["vt:any", "vt:cal", "vt:learned", "ssim(ideal ref)", "pixdiff(ideal ref)", "ssim(real ref)", "pixdiff(real ref)", "presence", "geometry"]


def _auc(y, s):
    y = np.asarray(y); s = np.asarray(s)
    return float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else float("nan")


def _boot_auc(rows, method, rng):
    """rows: list of (seed, y, scores). Bootstrap over seeds."""
    by_seed = defaultdict(list)
    for seed, y, s in rows:
        by_seed[seed].append((y, s[method]))
    seeds = list(by_seed)
    vals = []
    for _ in range(BOOT):
        pick = rng.choice(len(seeds), len(seeds), replace=True)
        ys, ss = [], []
        for k in pick:
            for y, s in by_seed[seeds[k]]:
                ys.append(y); ss.append(s)
        v = _auc(ys, ss)
        if not np.isnan(v):
            vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (np.nan, np.nan)


def threshold(dev_neg_scores):
    """Smallest threshold with at most FPR_TARGET of dev negatives at or above it."""
    s = np.sort(np.asarray(dev_neg_scores))
    if len(s) == 0:
        return 0.5
    k = int(np.floor((1 - FPR_TARGET) * len(s)))
    t = s[min(k, len(s) - 1)]
    return float(np.nextafter(t, np.inf))


def f1(tp, fp, fn):
    return 2 * tp / max(1, 2 * tp + fp + fn)


def main(run: Path):
    recs, errors, dropped = load(run)
    rng = np.random.default_rng(0)
    dev = [r for r in recs if r["seed"] % 5 == 0]
    test = [r for r in recs if r["seed"] % 5 != 0]
    neg = lambda r: r["label"]["benign"] or r["label"]["op"] == "clean"  # noqa: E731 - clean and benign
    out = {"n_records": len(recs), "errors": errors, "dropped_visible_benign": dropped, "n_dev": len(dev), "n_test": len(test),
           "n_base_test": len({r["seed"] for r in test})}

    # Combinations of vtcheck's per-kind scores, fitted on dev only:
    #  vt:cal     - each kind divided by its own 99th-percentile score on dev negatives, then max
    #  vt:learned - logistic regression on the seven kind scores (defect vs clean/benign)
    from sklearn.linear_model import LogisticRegression
    q = {k: max(1e-3, float(np.percentile([r["vt"][k] for r in dev if neg(r)], 99))) for k in KINDS}
    X = lambda rs: np.array([[r["vt"][k] for k in KINDS] for r in rs])  # noqa: E731
    lr = LogisticRegression(max_iter=2000, C=10).fit(X(dev), [int(not neg(r)) for r in dev])
    for r in recs:
        r["_cal"] = max(r["vt"][k] / q[k] for k in KINDS)
        r["_lr"] = float(lr.predict_proba(X([r]))[0, 1])
    out["calibration_q99"] = q
    out["learned_coef"] = dict(zip(KINDS, lr.coef_[0].round(3).tolist()))

    # Thresholds per method (and per vt kind) at 5 % FPR on dev negatives.
    thr = {}
    for m in METHODS + [f"vt:{k}" for k in KINDS]:
        thr[m] = threshold([page_scores(r)[m] for r in dev if neg(r)])
    out["thresholds"] = thr

    # 1. Page-level AUROC per kind (positives: that kind; negatives: clean + benign) on test.
    auc = {}
    for k in list(KINDS) + ["any"]:
        rows = [(r["seed"], int(not neg(r)), page_scores(r)) for r in test
                if neg(r) or k == "any" or r["label"]["op"] == k]
        auc[k] = {}
        for m in METHODS + ([f"vt:{k}"] if k != "any" else []):
            ys = [y for _, y, _ in rows]; ss = [s[m] for _, _, s in rows]
            auc[k][m] = {"auc": _auc(ys, ss), "ci": _boot_auc(rows, m, rng)}
    out["auroc"] = auc

    # 2. F1 at the dev threshold, any-defect detection.
    f1s = {}
    for m in METHODS:
        tp = sum(1 for r in test if not neg(r) and page_scores(r)[m] >= thr[m])
        fn = sum(1 for r in test if not neg(r) and page_scores(r)[m] < thr[m])
        fp = sum(1 for r in test if neg(r) and page_scores(r)[m] >= thr[m])
        tn = sum(1 for r in test if neg(r) and page_scores(r)[m] < thr[m])
        f1s[m] = {"f1": f1(tp, fp, fn), "tpr": tp / max(1, tp + fn), "fpr": fp / max(1, fp + tn)}
    out["f1_any"] = f1s

    # 3. Dose-response: detection rate per kind x level at the dev threshold.
    dose = defaultdict(dict)
    for k in KINDS:
        for lv in range(4):
            rs = [r for r in test if r["label"]["op"] == k and not r["label"]["benign"] and r["label"]["level"] == lv]
            if not rs:
                continue
            for m in METHODS:
                dose[k].setdefault(m, [None] * 4)[lv] = float(np.mean([page_scores(r)[m] >= thr[m] for r in rs]))
            dose[k].setdefault("n", [0] * 4)[lv] = len(rs)
    out["dose"] = dose

    # 4. False-positive rate per benign perturbation (and on clean pages) at the dev threshold.
    fpr = defaultdict(dict)
    for r in test:
        if not neg(r):
            continue
        fpr[r["label"]["op"]].setdefault("_n", 0)
        fpr[r["label"]["op"]]["_n"] += 1
        for m in METHODS:
            fpr[r["label"]["op"]][m] = fpr[r["label"]["op"]].get(m, 0) + int(page_scores(r)[m] >= thr[m])
    for op, d in fpr.items():
        for m in METHODS:
            d[m] = d[m] / d["_n"]
    out["benign_fpr"] = fpr

    # 5. Unit-level localisation: among units of defective pages, which were affected?
    loc = {}
    for k in KINDS:
        if k == "hoverflow":
            continue
        ys, vt_k, vt_max, geo, pres = [], [], [], [], []
        for r in test:
            if r["label"]["benign"] or r["label"]["op"] != k:
                continue
            hit = set(r["label"]["units"])
            for u in r["units"]:
                ys.append(int(u["text"] in hit))
                vt_k.append(u["s"][k]); vt_max.append(max(u["s"].values()))
                geo.append(u["geom"]); pres.append(u["presence"])
        loc[k] = {"n_units": len(ys), "vt(kind)": _auc(ys, vt_k), "vt(max)": _auc(ys, vt_max),
                  "geometry": _auc(ys, geo), "presence": _auc(ys, pres)}
    out["localisation_auroc"] = loc

    (run / "results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (run / "results.md").write_text(render_md(out), encoding="utf-8")
    print(render_md(out))


def _fmt(x):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.3f}"


def render_md(o) -> str:
    L = [f"# vtbench results\n", f"Records {o['n_records']} (errors {o['errors']}, visible 'invisible' perturbations dropped {o['dropped_visible_benign']}); dev {o['n_dev']}, "
         f"test {o['n_test']} from {o['n_base_test']} base pages. Thresholds at {FPR_TARGET:.0%} FPR on dev negatives.\n"]
    L.append("## Page-level AUROC (95 % CI), test split\n")
    cols = ["kind", "vt (own kind)"] + METHODS
    L.append("| " + " | ".join(cols) + " |"); L.append("|" + "---|" * len(cols))
    for k, d in o["auroc"].items():
        own = d.get(f"vt:{k}")
        cell = lambda v: f"{_fmt(v['auc'])} ({_fmt(v['ci'][0])}–{_fmt(v['ci'][1])})"  # noqa: E731
        L.append("| " + " | ".join([k, cell(own) if own else "—"] + [cell(d[m]) for m in METHODS]) + " |")
    L.append("\n## Any-defect detection at the dev threshold (test)\n")
    L.append("| method | F1 | TPR | FPR |"); L.append("|---|---|---|---|")
    for m, d in o["f1_any"].items():
        L.append(f"| {m} | {_fmt(d['f1'])} | {_fmt(d['tpr'])} | {_fmt(d['fpr'])} |")
    L.append("\n## Detection rate by severity level 1–4 (test)\n")
    L.append("| kind | n | " + " | ".join(METHODS) + " |"); L.append("|" + "---|" * (len(METHODS) + 2))
    for k, d in o["dose"].items():
        L.append(f"| {k} | {'/'.join(str(x) for x in d['n'])} | " +
                 " | ".join("/".join(f"{x:.2f}" if x is not None else "—" for x in d[m]) for m in METHODS) + " |")
    L.append("\n## False-positive rate on clean and benign pages (test)\n")
    L.append("| perturbation | n | " + " | ".join(METHODS) + " |"); L.append("|" + "---|" * (len(METHODS) + 2))
    for op, d in sorted(o["benign_fpr"].items()):
        L.append(f"| {op} | {d['_n']} | " + " | ".join(_fmt(d[m]) for m in METHODS) + " |")
    L.append("\n## Unit-level localisation AUROC (test)\n")
    L.append("| kind | units | vt (kind) | vt (max) | geometry | presence |"); L.append("|---|---|---|---|---|---|")
    for k, d in o["localisation_auroc"].items():
        L.append(f"| {k} | {d['n_units']} | {_fmt(d['vt(kind)'])} | {_fmt(d['vt(max)'])} | {_fmt(d['geometry'])} | {_fmt(d['presence'])} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "runs/v1"))
