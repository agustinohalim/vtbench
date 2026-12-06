"""Cost of DeepSeek runs from the token usage recorded in their JSONL files.

    python scripts/deepseek_cost.py runs/drafts_rv1/drafts.jsonl runs/drafts_judge_think-on_clean.jsonl \
        runs/v2/vlm_deepseek-v4-flash-openai_think-on_dev.jsonl

Rates: api-docs.deepseek.com/quick_start/pricing, read 6 Dec 2026, deepseek-flash (DeepSeek-V4.1-Flash-1017),
USD per 1M tokens. Off-peak is half of peak; peak is 01:00-04:00 and 06:00-10:00 UTC on Chinese working days.
Records carry no timestamp, so both bounds are printed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PEAK_PER_MILLION = {"cache_hit": 0.006, "cache_miss": 0.3, "output": 1.2}


def usage_totals(path: Path) -> dict:
    totals = {"calls": 0, "cache_hit": 0, "cache_miss": 0, "output": 0}
    for record in map(json.loads, path.open(encoding="utf-8")):
        usage = record.get("usage") or {}
        totals["calls"] += 1
        totals["cache_hit"] += usage.get("prompt_cache_hit_tokens", 0)
        totals["cache_miss"] += usage.get("prompt_cache_miss_tokens", usage.get("prompt_tokens", 0))
        totals["output"] += usage.get("completion_tokens", 0)
    return totals


def peak_cost(totals: dict) -> float:
    return sum(totals[k] * rate for k, rate in PEAK_PER_MILLION.items()) / 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    grand = 0.0
    for name in a.files:
        path = Path(name)
        if not path.exists():
            continue
        totals = usage_totals(path)
        cost = peak_cost(totals)
        grand += cost
        print(f"{path.name}: {totals} off-peak USD {cost / 2:.3f}, peak USD {cost:.3f}")
    print(f"total off-peak USD {grand / 2:.3f}, peak USD {grand:.3f}")


if __name__ == "__main__":
    main()
