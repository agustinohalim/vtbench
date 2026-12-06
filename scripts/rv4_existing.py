"""RV4 (Hasil_TeksTampak_6): analyses of data that already exist. No LLM calls, no new renders.

    python scripts/rv4_existing.py runs/rv4_existing.md runs/drafts_0 runs/drafts_1 runs/drafts_2 runs/drafts_k1_0 \
        runs/drafts_k1_1 runs/drafts_k1_2 runs/drafts_rv1 runs/drafts_rv2

1. The 105 benign vtbench variants dropped as invalid negatives, by perturbation, split and reason.
2. Reasoning-off judge (runs/drafts_judge.jsonl) on the 359 drafts: contrast AUROC and score spread; reasoning-on
   score spread on the 58 violating drafts.
3. Drafts taller than the judges' 2,400 px crop among the 359 judged drafts.
4. Reference contrast margin (lowest text-to-background ratio of the reference page) and violation share per margin
   stratum and theme, from <dir>/colours.jsonl.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rv3_drafts import DRAFT_DIRS, load_drafts  # noqa: E402
from rv3_stats import auroc_ci, rate  # noqa: E402
from vtbench.generate import make_page  # noqa: E402

CROP_PX = 2400
MARGIN_EDGES = (4.5, 5.0, 6.0, 7.0)


def benign_breakdown() -> list[str]:
    counts = Counter()
    for path in sorted(Path("runs/v2").glob("records_*.jsonl")):
        for record in map(json.loads, path.open(encoding="utf-8")):
            label = record.get("label", {})
            if "error" in record or not label["benign"] or label["op"] == "aa_recolor":
                continue
            reason = "pixel difference" if record["base"]["pixdiff"] > 0 else "horizontal overflow"
            if record["base"]["pixdiff"] > 0 or record["page"]["overflow_px"] > 0:
                split = "dev" if int(label["page_id"][1:]) % 5 == 0 else "test"
                counts[(label["op"], split, reason)] += 1
    out = [f"## 1. Dropped benign variants: {sum(counts.values())}\n", "| perturbation | split | reason | n |",
           "|---|---|---|---|"]
    return out + [f"| {op} | {split} | {reason} | {n} |" for (op, split, reason), n in sorted(counts.items())]


def spread(values: list[float]) -> str:
    histogram = Counter(round(v, 2) for v in values)
    return ", ".join(f"{score:g}: {n}" for score, n in sorted(histogram.items()))


def judge_scores(path: Path) -> dict[str, float]:
    return {r["id"]: float(r["scores"].get("contrast", 0.0)) for r in map(json.loads, path.open(encoding="utf-8"))
            if "error" not in r and r["parsed"]}


def judge_off() -> list[str]:
    drafts = load_drafts()
    off = judge_scores(Path("runs/drafts_judge.jsonl"))
    on = judge_scores(Path("runs/drafts_judge_think-on.jsonl"))
    rows = [(d.ref, int(d.violating), off[d.draft_id]) for d in drafts if d.draft_id in off]
    return ["\n## 2. Reasoning-off judge on the 359 drafts\n",
            f"- contrast AUROC violating vs clean (95 % CI over references): {auroc_ci(rows)}; parsed {len(rows)}",
            f"- reasoning-off contrast scores, violating: {spread([s for _, y, s in rows if y])}",
            f"- reasoning-off contrast scores, clean: {spread([s for _, y, s in rows if not y])}",
            f"- reasoning-on contrast scores on the 58 violating: {spread([on[d.draft_id] for d in drafts if d.violating and d.draft_id in on])}"]


def tall_drafts() -> list[str]:
    drafts = {d.draft_id: d for d in load_drafts()}
    tall = []
    for folder in DRAFT_DIRS:
        for png in (folder / "png").glob("*.png"):
            if png.stem in drafts and Image.open(png).height > CROP_PX:
                tall.append(drafts[png.stem])
    return ["\n## 3. Drafts taller than the 2,400 px judge crop\n",
            f"- judged drafts taller than {CROP_PX} px: {len(tall)} of {len(drafts)}; of them violating "
            f"{sum(d.violating for d in tall)}: {', '.join(sorted(d.draft_id for d in tall if d.violating)) or '—'}"]


def margin_stratum(margin: float) -> str:
    lower = max(e for e in MARGIN_EDGES if e <= margin)
    upper = next((e for e in MARGIN_EDGES if e > margin), None)
    return f"{lower:g}–{upper:g}" if upper else f"≥ {lower:g}"


def margins(dirs: list[Path]) -> list[str]:
    reference_min, cells = {}, defaultdict(lambda: [0, 0])
    rows = [json.loads(line) for d in dirs for line in (d / "colours.jsonl").open(encoding="utf-8")]
    for row in rows:
        ref = row["id"].split("_")[0]
        lows = [u["ref_c"] for u in row["units"]]
        if lows and row["setting"] != "flash-mobile":
            reference_min[ref] = min(reference_min.get(ref, 99.0), min(lows))
    for row in rows:
        ref = row["id"].split("_")[0]
        if ref not in reference_min:
            continue
        theme = "dark" if make_page(int(ref[1:])).tokens["dark"] else "light"
        for key in ((row["setting"], "margin " + margin_stratum(reference_min[ref])), (row["setting"], theme)):
            cells[key][0] += any(u["c"] < 4.5 for u in row["units"])
            cells[key][1] += 1
    strata = Counter(margin_stratum(m) for m in reference_min.values())
    out = ["\n## 4. Reference contrast margin\n",
           f"- lowest reference contrast per reference (60): {', '.join(f'{k}: {v}' for k, v in sorted(strata.items()))}",
           "\n| setting | stratum | drafts with a violation |", "|---|---|---|"]
    return out + [f"| {s} | {g} | {rate(k, n)} |" for (s, g), (k, n) in sorted(cells.items())]


def main(md_path: str, dirs: list[str]):
    lines = ["# RV4: analyses of existing data\n"]
    lines += benign_breakdown() + judge_off() + tall_drafts() + margins([Path(d) for d in dirs])
    Path(md_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
