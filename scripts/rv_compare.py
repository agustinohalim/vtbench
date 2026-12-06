"""RV1 and RV2 (Hasil_TeksTampak_6): share of drafts with a contrast violation per setting, and the protocol's paired
differences. No LLM calls.

    python scripts/rv_compare.py runs/rv_compare.md runs/drafts_0 runs/drafts_1 runs/drafts_2 \
        runs/drafts_k1_0 runs/drafts_k1_1 runs/drafts_k1_2 runs/drafts_rv1 runs/drafts_rv2

Reads <dir>/colours.jsonl (colour_drift.py measure). Violation = a draft with at least one text below 4.5:1, the K1
rule. Each setting has two drafts per reference over 60 references; a draft without a measured page is lost. Shares
are bootstrapped over references (2,000 draws, seed 0); a difference uses the references both settings cover and the
same draws. When either setting of a difference lost more than 12 drafts, the worst bound (lost = violating) and best
bound (lost = clean) are printed as well.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rv3_stats import clopper_upper  # noqa: E402

DRAFTS_PER_REF = 2
REFS = [f"p{seed:05d}" for seed in range(5000, 5060)]
LOST_LIMIT = 12
BOOT = 2000
DIFFERENCES = (
    ("RV1", "flash-shot", "flash-specnohex"),
    ("RV1 descriptive", "flash-shotpal", "flash-spec"),
    ("RV1 descriptive", "flash-shot", "flash-spec"),
    ("RV1 descriptive", "flash-mobile", "flash-shot"),
    ("RV2 (i)", "qwenbf-shotpal", "flash-shotpal"),
    ("RV2 (ii)", "qwenbf-shotpal", "qwenbf-spec"),
    ("RV2 (iii)", "qwenbf-shot", "qwenbf-shotpal"),
    ("RV2 (iv)", "qwenbf-shot", "qwenbf-specnohex"),
)


def tally(flags: list[tuple[str, str, bool]]) -> dict[str, dict[str, list[int]]]:
    """(draft id, setting, violating) -> setting -> reference -> [drafts with a violation, measured drafts]."""
    counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for draft_id, setting, violating in flags:
        cell = counts[setting][draft_id.split("_")[0]]
        cell[0] += violating
        cell[1] += 1
    return counts


def read_counts(dirs: list[Path]) -> dict[str, dict[str, list[int]]]:
    rows = [json.loads(line) for folder in dirs for line in (folder / "colours.jsonl").open(encoding="utf-8")]
    return tally([(r["id"], r["setting"], any(u["c"] < 4.5 for u in r["units"])) for r in rows])


def arrays(per_ref: dict[str, list[int]], refs: list[str], lost_as: str) -> tuple[np.ndarray, np.ndarray]:
    num = np.array([per_ref[r][0] for r in refs], float)
    den = np.array([per_ref[r][1] for r in refs], float)
    lost = DRAFTS_PER_REF - den
    if lost_as == "violating":
        return num + lost, den + lost
    if lost_as == "clean":
        return num, den + lost
    return num, den


def boot_shares(num: np.ndarray, den: np.ndarray, draws: np.ndarray) -> np.ndarray:
    return num[draws].sum(1) / np.maximum(den[draws].sum(1), 1)


def draws_for(n: int) -> np.ndarray:
    return np.random.default_rng(0).integers(0, n, size=(BOOT, n))


def setting_line(setting: str, per_ref: dict[str, list[int]]) -> str:
    num, den = arrays(per_ref, REFS, "measured")
    k, n = int(num.sum()), int(den.sum())
    if k == 0:
        return (f"| {setting} | {n} | {DRAFTS_PER_REF * len(REFS) - n} | 0 | 0 (Clopper–Pearson upper over 60 "
                f"references {clopper_upper(len(REFS)):.3f}) |")
    lo, hi = np.percentile(boot_shares(num, den, draws_for(len(REFS))), [2.5, 97.5])
    return f"| {setting} | {n} | {DRAFTS_PER_REF * len(REFS) - n} | {k} | {k / n:.3f} ({lo:.3f}–{hi:.3f}) |"


def difference(counts: dict, pair: tuple[str, str], lost_as: str) -> str:
    a, b = pair
    refs = [r for r in REFS if counts[a][r][1] or counts[b][r][1]]
    draws = draws_for(len(refs))
    shares = []
    for setting in pair:
        num, den = arrays(counts[setting], refs, lost_as)
        shares.append((num.sum() / max(den.sum(), 1), boot_shares(num, den, draws)))
    lo, hi = np.percentile(shares[0][1] - shares[1][1], [2.5, 97.5])
    side = "above 0" if lo > 0 else "below 0" if hi < 0 else "contains 0"
    return f"{shares[0][0] - shares[1][0]:+.3f} ({lo:+.3f} to {hi:+.3f}; {side}; {len(refs)} references)"


def difference_lines(counts: dict) -> list[str]:
    out = []
    for label, a, b in DIFFERENCES:
        if not (counts.get(a) and counts.get(b)):
            out.append(f"- {label}: {a} − {b}: not available")
            continue
        out.append(f"- {label}: {a} − {b}: {difference(counts, (a, b), 'measured')}")
        lost = max(DRAFTS_PER_REF * len(REFS) - sum(c[1] for c in counts[s].values()) for s in (a, b))
        if lost > LOST_LIMIT:
            out.append(f"  - lost {lost} > {LOST_LIMIT}: worst {difference(counts, (a, b), 'violating')}; "
                       f"best {difference(counts, (a, b), 'clean')}")
    return out


def report_lines(counts: dict, title: str) -> list[str]:
    lines = [f"## {title}\n", "| setting | measured drafts | lost | with a violation | share (95 % CI) |",
             "|---|---|---|---|---|"]
    lines += [setting_line(s, counts[s]) for s in sorted(counts)]
    return lines + ["\nProtocol differences:\n"] + difference_lines(counts) + [""]


def main(md_path: str, dirs: list[str]):
    lines = ["# RV1–RV2: drafts with a text below 4.5:1\n",
             "Share = drafts with a violation / measured drafts, 95 % CI bootstrap over references. Differences "
             "paired by reference.\n"]
    lines += report_lines(read_counts([Path(d) for d in dirs]), "vtcheck, 4.5:1, alignment 0.8")
    Path(md_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
