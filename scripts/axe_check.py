"""Independent contrast check with axe-core (rule color-contrast) on drafts or benchmark pages.

    python scripts/axe_check.py drafts runs/drafts_0 runs/drafts_1 runs/drafts_2 --out runs/axe_drafts.jsonl
    python scripts/axe_check.py bench runs/v2 --bases 40 --out runs/v2/axe_bench.jsonl

axe-core is loaded from vendor/axe/node_modules/axe-core/axe.min.js (pinned 4.10.2, `npm install
axe-core@4.10.2` in vendor/axe). axe applies the WCAG 2 AA thresholds: 4.5:1, or 3:1 for large text
(>= 24 px, or >= 18.66 px bold). Nodes axe cannot decide (background image, gradient, overlap) come back
as "incomplete" and are kept separately.
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vtbench.generate import make_page  # noqa: E402
from vtbench.render import Browser  # noqa: E402

AXE = ROOT / "vendor" / "axe" / "node_modules" / "axe-core" / "axe.min.js"
RUN = """async () => {
  const r = await axe.run(document, {runOnly: ['color-contrast'], resultTypes: ['violations', 'incomplete']});
  const pick = (res) => res.flatMap(rule => rule.nodes.map(n => {
    const el = document.querySelector(n.target[0]);
    const d = ((n.any || [])[0] || {}).data || {};
    return {text: el ? (el.innerText || el.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 200) : null,
            ratio: d.contrastRatio ?? null, expected: d.expectedContrastRatio ?? null,
            size: d.fontSize ?? null, weight: d.fontWeight ?? null, msg: d.messageKey ?? null};
  }));
  return {violations: pick(r.violations), incomplete: pick(r.incomplete), version: axe.version};
}"""


def check(br, html, vw):
    br.load(html, vw, scripts=())
    br.page.add_script_tag(content=AXE.read_text(encoding="utf-8"))
    return br.page.evaluate(RUN)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("drafts", "bench"))
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--bases", type=int, default=40)
    a = ap.parse_args()
    out = Path(a.out)
    done = {json.loads(line)["id"] for line in out.open(encoding="utf-8")} if out.exists() else set()
    todo = []
    if a.mode == "drafts":
        for d in map(Path, a.dirs):
            scored = d / "drafts_scored.jsonl"
            for line in (scored if scored.exists() else d / "drafts.jsonl").open(encoding="utf-8"):
                r = json.loads(line)
                f = d / "html" / f"{r['id']}.html"
                if f.exists():
                    todo.append((r["id"], lambda f=f: f.read_text(encoding="utf-8"), r["viewport"]))
    else:
        run = Path(a.dirs[0])
        recs = [json.loads(line) for f in sorted(run.glob("records_*.jsonl")) for line in f.open(encoding="utf-8")]
        recs = [r for r in recs if "error" not in r and int(r["label"]["page_id"][1:]) % 5 != 0]
        seeds = sorted({int(r["label"]["page_id"][1:]) for r in recs})
        random.Random(0).shuffle(seeds)  # same subsample as vlm_judge.py
        pick = set(seeds[: a.bases])
        for r in recs:
            s = int(r["label"]["page_id"][1:])
            if s in pick:
                g = run / "pages" / f"{r['id']}.html.gz"
                todo.append((r["id"], lambda g=g: gzip.open(g, "rt", encoding="utf-8").read(), make_page(s).viewport))
    with Browser() as br, out.open("a", encoding="utf-8") as fh:
        for i, get, vw in todo:
            if i in done:
                continue
            try:
                res = check(br, get(), vw)
                rec = {"id": i, **res}
            except Exception as e:  # noqa: BLE001
                rec = {"id": i, "error": str(e)[:300]}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()


if __name__ == "__main__":
    main()
