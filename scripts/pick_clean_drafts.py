"""Clean drafts for the false-positive check of the reasoning judge (Hasil_TeksTampak_6, RV3 a).

    python scripts/pick_clean_drafts.py --judged runs/drafts_judge.jsonl --violating runs/judge_think_ids.txt \
        --per-setting 20 --out runs/judge_think_clean_ids.txt

Clean = judged drafts not flagged for contrast by axe-core or vtcheck (the complement of --violating).
Drawn per setting with random.Random(0) from the sorted ids, so the pick is reproducible.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path


def setting_of(draft_id: str) -> str:
    return draft_id.split("_")[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judged", required=True)
    ap.add_argument("--violating", required=True)
    ap.add_argument("--per-setting", type=int, default=20)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    violating = set(Path(a.violating).read_text(encoding="utf-8").split())
    judged = {json.loads(line)["id"] for line in Path(a.judged).open(encoding="utf-8")}
    by_setting = defaultdict(list)
    for draft_id in sorted(judged - violating):
        by_setting[setting_of(draft_id)].append(draft_id)
    rng = random.Random(0)
    picked = [i for s in sorted(by_setting) for i in rng.sample(by_setting[s], a.per_setting)]
    Path(a.out).write_text("\n".join(picked) + "\n", encoding="utf-8")
    print({s: len(v) for s, v in sorted(by_setting.items())}, "picked", len(picked))


if __name__ == "__main__":
    main()
