"""RV4 (Hasil_TeksTampak_6): font size and weight of every aligned text, and draft contrast re-measured at text
alignment thresholds 0.7 and 0.9. No LLM calls.

    python scripts/rv4_measure.py runs/drafts_0 runs/drafts_1 ...   # writes <dir>/rv4.jsonl

Sizes come from the DOM (computed font-size in px and font-weight) for the alignment at 0.8, the threshold of every
reported result. A draft is re-checked at 0.7 or 0.9 only when that threshold changes its aligned transcript;
otherwise the entry is null and the 0.8 measurement in colours.jsonl stands.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.detect import align, check  # noqa: E402
from vtbench.generate import make_page  # noqa: E402
from vtbench.render import Browser  # noqa: E402

THRESHOLDS = (0.7, 0.9)


@dataclass(frozen=True)
class DraftPage:
    html: str
    expected: list[str]
    viewport: int

    def aligned(self, br: Browser, cut: float = 0.8) -> list[str]:
        return align(br, self.html, self.expected, self.viewport, min_ratio=cut)[0]

    def contrast(self, br: Browser, aligned: list[str]) -> list[dict]:
        report, _ = check(br, self.html, aligned, self.viewport)
        return [{"text": self.expected[u["i"]], "c": u["contrast"]} for u in report.units if u["contrast"] is not None]

    def font_facts(self, br: Browser, aligned: list[str]) -> dict[str, list]:
        facts = br.page.evaluate("(e) => window.__vt.facts(e)", aligned)
        sizes = {}
        for unit in facts["units"]:
            if unit["found"] and unit["els"]:
                element = unit["els"][0]
                sizes[self.expected[unit["i"]]] = [element["fontSize"], element["fontWeight"]]
        return sizes


def draft_records(folder: Path) -> list[dict]:
    scored = folder / "drafts_scored.jsonl"
    source = scored if scored.exists() else folder / "drafts.jsonl"
    return [r for r in map(json.loads, source.open(encoding="utf-8")) if (folder / "html" / f"{r['id']}.html").exists()]


def measure_draft(br: Browser, folder: Path, record: dict) -> dict:
    page = DraftPage((folder / "html" / f"{record['id']}.html").read_text(encoding="utf-8"),
                     make_page(int(record["ref"][1:])).units, record["viewport"])
    base = page.aligned(br)
    entry = {"id": record["id"], "setting": record["setting"], "sizes": page.font_facts(br, base), "align": {}}
    for cut in THRESHOLDS:
        aligned = page.aligned(br, cut)
        entry["align"][str(cut)] = page.contrast(br, aligned) if aligned != base else None
    return entry


def main(dirs: list[str]):
    with Browser() as br:
        for folder in map(Path, dirs):
            out_path = folder / "rv4.jsonl"
            done = {json.loads(line)["id"] for line in out_path.open(encoding="utf-8")} if out_path.exists() else set()
            with out_path.open("a", encoding="utf-8") as out:
                for record in draft_records(folder):
                    if record["id"] not in done:
                        out.write(json.dumps(measure_draft(br, folder, record)) + "\n")
                        out.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
