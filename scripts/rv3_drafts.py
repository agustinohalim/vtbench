"""Labels of the 359 judged drafts for RV3 (Hasil_TeksTampak_6).

Violating = runs/judge_think_ids.txt (flagged for contrast by axe-core or vtcheck, Hasil_TeksTampak_5). Clean for the
descriptive `any` score = no vtcheck flag of any kind at the runs/v2 dev threshold and no axe-core violation.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

VIOLATING_IDS = Path("runs/judge_think_ids.txt")
ALL_JUDGED = Path("runs/drafts_judge.jsonl")
AXE = Path("runs/axe_drafts.jsonl")
RESULTS = Path("runs/v2/results.json")
DRAFT_DIRS = (Path("runs/drafts_0"), Path("runs/drafts_1"), Path("runs/drafts_2"))


@dataclass(frozen=True)
class Draft:
    draft_id: str
    violating: bool
    clean_any: bool

    @property
    def setting(self) -> str:
        return self.draft_id.split("_")[1]

    @property
    def ref(self) -> str:
        return self.draft_id.split("_")[0]


def vt_flagged_ids(vt_threshold: float) -> set[str]:
    flagged = set()
    for folder in DRAFT_DIRS:
        for record in map(json.loads, (folder / "drafts_scored.jsonl").open(encoding="utf-8")):
            if record.get("vt") and max(record["vt"].values()) >= vt_threshold:
                flagged.add(record["id"])
    return flagged


def load_drafts() -> list[Draft]:
    violating = set(VIOLATING_IDS.read_text(encoding="utf-8").split())
    judged = [json.loads(line)["id"] for line in ALL_JUDGED.open(encoding="utf-8")]
    vt_threshold = json.loads(RESULTS.read_text(encoding="utf-8"))["thresholds"]["vt:any"]
    axe_flagged = {r["id"] for r in map(json.loads, AXE.open(encoding="utf-8")) if r["violations"]}
    any_flagged = vt_flagged_ids(vt_threshold) | axe_flagged
    return [Draft(i, i in violating, i not in any_flagged) for i in judged]
