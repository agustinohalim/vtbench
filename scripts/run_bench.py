"""Build the vtbench set and score every page with vtcheck and the baselines.

    python scripts/run_bench.py --pages 200 --workers 4 --out runs/v1

One JSON line per page variant in <out>/records_<worker>.jsonl; page HTML in <out>/pages/*.html.gz.
Base pages are seeds start..start+pages-1; every base page gets: clean, 7 defect kinds x 4 levels,
and 5 benign perturbations.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
import traceback
from multiprocessing import Process
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vtbench.baselines import geometry_scores, pixdiff_score, presence_score, presence_unit_scores, ssim_score  # noqa: E402
from vtbench.detect import check  # noqa: E402
from vtbench.generate import make_page  # noqa: E402
from vtbench.inject import BENIGN, DEFECTS, apply  # noqa: E402
from vtbench.render import Browser  # noqa: E402


def _record(var_id, label, rep, normal, ref, ref_real):
    geom_page, geom_unit = geometry_scores(rep.page.pop("geometry"))
    pres_unit = presence_unit_scores(rep.units)
    return {
        "id": var_id, "label": label,
        "vt": rep.kind_scores, "page": rep.page,
        "units": [{"text": u["text"], "s": u["scores"], "ink": [u["ink_seen"], u["ink_unocc"], u["ink_full"]],
                   "contrast": u["contrast"], "geom": geom_unit.get(u["text"], 1.0), "presence": pres_unit[u["text"]]}
                  for u in rep.units],
        "base": {"ssim": ssim_score(normal, ref), "pixdiff": pixdiff_score(normal, ref),
                 "ssim_real": ssim_score(normal, ref_real), "pixdiff_real": pixdiff_score(normal, ref_real),
                 "presence": presence_score(rep.units), "geometry": geom_page},
    }


def worker(wid, seeds, out: Path):
    pages_dir = out / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    rec_path = out / f"records_{wid}.jsonl"
    done = set()
    if rec_path.exists():
        done = {json.loads(line)["id"] for line in rec_path.open(encoding="utf-8")}
    with Browser() as br, rec_path.open("a", encoding="utf-8") as fh:
        for seed in seeds:
            pg = make_page(seed)
            jobs = [("clean", 0)] + [(op, lv) for op in DEFECTS for lv in range(4)] + [(b, 0) for b in BENIGN]
            ref = None
            # Realistic reference: the same page with small defect-free departures (see generate._jitter).
            br.load(make_page(seed, jitter=True).html, pg.viewport, scripts=())
            ref_real = br.shot()
            ops = [j[0] for j in jobs]
            for op, lv in jobs:
                var_id = f"{pg.page_id}_{op}_{lv}"
                if var_id in done and op != "clean":
                    continue
                try:
                    if op == "clean":
                        html, label = pg.html, {"page_id": pg.page_id, "family": pg.family, "viewport": pg.viewport,
                                                "op": "clean", "kind": "clean", "benign": False, "level": 0, "units": []}
                    else:
                        html, label = apply(br, pg, op, lv, seed=seed * 1000 + ops.index(op) * 10 + lv)
                        if html is None:
                            continue
                    rep, shots = check(br, html, pg.units, pg.viewport)
                    if op == "clean":
                        ref = shots["normal"]
                    if var_id in done:
                        continue
                    with gzip.open(pages_dir / f"{var_id}.html.gz", "wt", encoding="utf-8") as g:
                        g.write(html)
                    fh.write(json.dumps(_record(var_id, label, rep, shots["normal"], ref, ref_real)) + "\n")
                    fh.flush()
                except Exception:  # noqa: BLE001 - one broken variant must not stop the run
                    fh.write(json.dumps({"id": var_id, "error": traceback.format_exc(limit=3)}) + "\n")
                    fh.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=200)
    ap.add_argument("--start", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="runs/v1")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = list(range(a.start, a.start + a.pages))
    t = time.time()
    ps = [Process(target=worker, args=(w, seeds[w::a.workers], out)) for w in range(a.workers)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    print(f"done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
