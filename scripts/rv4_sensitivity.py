"""RV4 (Hasil_TeksTampak_6): do the RV1–RV2 conclusions hold under another violation rule? No LLM calls.

    python scripts/rv4_sensitivity.py runs/rv4_sensitivity.md runs/drafts_0 ... runs/drafts_rv2

Rules, each run through the protocol differences of rv_compare.py:
- size-aware WCAG: 3:1 for large text (>= 24 px, or >= 18.66 px and weight >= 700; size from <dir>/rv4.jsonl), else
  4.5:1;
- text alignment threshold 0.7 and 0.9 (<dir>/rv4.jsonl; drafts the threshold does not change keep colours.jsonl);
- axe-core 4.10.2 color-contrast violations (runs/axe_*.jsonl), with per-setting agreement with vtcheck.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rv_compare import report_lines, tally  # noqa: E402

AXE_FILES = (Path("runs/axe_drafts.jsonl"), Path("runs/axe_rv.jsonl"), Path("runs/axe_rv2.jsonl"))
LARGE_PX, LARGE_BOLD_PX, BOLD = 24.0, 18.66, 700


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")] if path.exists() else []


def required_ratio(size_weight: list | None) -> float:
    if size_weight is None:
        return 4.5
    size, weight = size_weight
    return 3.0 if size >= LARGE_PX or (size >= LARGE_BOLD_PX and weight >= BOLD) else 4.5


class DraftSet:
    def __init__(self, dirs: list[Path]):
        self.colours = [row for d in dirs for row in jsonl(d / "colours.jsonl")]
        self.extra = {row["id"]: row for d in dirs for row in jsonl(d / "rv4.jsonl")}
        self.axe = {row["id"]: bool(row["violations"]) for path in AXE_FILES for row in jsonl(path)}

    def vtcheck_flags(self) -> list[tuple[str, str, bool]]:
        return [(r["id"], r["setting"], any(u["c"] < 4.5 for u in r["units"])) for r in self.colours]

    def size_aware_flags(self) -> tuple[list[tuple[str, str, bool]], int]:
        flags, relieved = [], 0
        for row in self.colours:
            sizes = self.extra.get(row["id"], {}).get("sizes", {})
            needs = [required_ratio(sizes.get(u["text"])) for u in row["units"]]
            relieved += sum(3.0 <= u["c"] < 4.5 and need == 3.0 for u, need in zip(row["units"], needs))
            flags.append((row["id"], row["setting"], any(u["c"] < need for u, need in zip(row["units"], needs))))
        return flags, relieved

    def alignment_flags(self, cut: str) -> tuple[list[tuple[str, str, bool]], int]:
        flags, changed = [], 0
        for row in self.colours:
            units = self.extra.get(row["id"], {}).get("align", {}).get(cut)
            changed += units is not None
            measured = units if units is not None else row["units"]
            flags.append((row["id"], row["setting"], any(u["c"] < 4.5 for u in measured)))
        return flags, changed

    def axe_flags(self) -> list[tuple[str, str, bool]]:
        return [(r["id"], r["setting"], self.axe[r["id"]]) for r in self.colours if r["id"] in self.axe]

    def agreement_lines(self) -> list[str]:
        cells = Counter()
        for draft_id, setting, vt in self.vtcheck_flags():
            if draft_id in self.axe:
                cells[(setting, vt, self.axe[draft_id])] += 1
        out = ["## vtcheck vs axe-core per draft\n", "| setting | both | vtcheck only | axe only | neither |",
               "|---|---|---|---|---|"]
        for setting in sorted({s for s, _, _ in cells}):
            out.append(f"| {setting} | {cells[(setting, True, True)]} | {cells[(setting, True, False)]} | "
                       f"{cells[(setting, False, True)]} | {cells[(setting, False, False)]} |")
        return out + [""]


def main(md_path: str, dirs: list[str]):
    drafts = DraftSet([Path(d) for d in dirs])
    sized, relieved = drafts.size_aware_flags()
    lines = ["# RV4: sensitivity of RV1–RV2 to the violation rule\n"]
    lines += report_lines(tally(sized), f"Size-aware WCAG (large-text units moved from violating to passing: "
                                        f"{relieved})")
    for cut in ("0.7", "0.9"):
        flags, changed = drafts.alignment_flags(cut)
        lines += report_lines(tally(flags), f"Alignment threshold {cut} ({changed} drafts re-aligned)")
    lines += report_lines(tally(drafts.axe_flags()), "axe-core color-contrast") + drafts.agreement_lines()
    Path(md_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
