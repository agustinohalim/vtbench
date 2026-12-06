"""RV3 (Hasil_TeksTampak_6): reasoning VLM judges calibrated on the vtbench dev split, then scored on the vtbench
test split and on the real LLM drafts. No LLM calls.

    python scripts/rv3_judges.py runs/rv3_judges.md \
        qwen3-vl-8b-thinking=runs/drafts_judge_qwen3-vl-8b-thinking.jsonl \
        deepseek-v4-flash-openai=runs/drafts_judge_think-on.jsonl,runs/drafts_judge_think-on_clean.jsonl

For each judge tag: runs/v2/vlm_<tag>_think-on_dev.jsonl gives the contrast threshold at 5 % false positives on dev
negatives (evaluate.threshold), runs/v2/vlm_<tag>_think-on.jsonl the test-split AUROC, and the draft files the
verdicts on drafts (labels in rv3_drafts.py). Unparsed replies are scored two ways, as 0 and dropped; the protocol
reads the dropped version.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import load, threshold  # noqa: E402
from rv3_drafts import Draft, load_drafts  # noqa: E402
from rv3_stats import auroc_ci, rate  # noqa: E402

RUN = Path("runs/v2")
SCREENSHOT_SETTINGS = ("flash-shot", "flash-mobile")
UNDECIDED_SHARE = 0.10


@dataclass(frozen=True)
class Verdict:
    contrast: float | None
    any: float | None


def read_verdicts(paths: list[Path]) -> tuple[dict[str, Verdict], int]:
    verdicts, errors = {}, 0
    for path in paths:
        for record in map(json.loads, path.open(encoding="utf-8")):
            if "error" in record:
                errors += 1
                continue
            scores = record["scores"] if record["parsed"] else {}
            verdicts[record["id"]] = Verdict(scores.get("contrast"), scores.get("any"))
    return verdicts, errors


def score(verdict: Verdict, field: str, unparsed: str) -> float | None:
    value = getattr(verdict, field)
    if value is None and unparsed == "zero":
        return 0.0
    return value


def bench_negative(record: dict) -> bool:
    return record["label"]["benign"] or record["label"]["op"] == "clean"


def bench_rows(verdicts: dict[str, Verdict], records: dict[str, dict], unparsed: str) -> list[tuple[int, int, float]]:
    rows = []
    for record_id, verdict in verdicts.items():
        record = records.get(record_id)
        value = score(verdict, "contrast", unparsed)
        if record is None or value is None:
            continue
        if bench_negative(record) or record["label"]["op"] == "contrast":
            rows.append((record["seed"], int(not bench_negative(record)), value))
    return rows


class JudgeReport:
    def __init__(self, tag: str, draft_files: list[Path], bench: dict[str, dict]):
        self.tag = tag
        self.dev, self.dev_errors = read_verdicts([RUN / f"vlm_{tag}_think-on_dev.jsonl"])
        self.test, self.test_errors = read_verdicts([RUN / f"vlm_{tag}_think-on.jsonl"])
        self.drafts, self.draft_errors = read_verdicts(draft_files)
        self.bench = bench

    def dev_threshold(self, unparsed: str) -> float:
        negatives = [score(v, "contrast", unparsed) for i, v in self.dev.items()
                     if i in self.bench and bench_negative(self.bench[i])]
        return threshold([s for s in negatives if s is not None])

    def lines(self, drafts: list[Draft]) -> list[str]:
        out = [f"## {self.tag}\n", self.coverage(drafts)]
        for unparsed in ("dropped", "zero"):
            out += self.variant(drafts, unparsed)
        return out

    def coverage(self, drafts: list[Draft]) -> str:
        judged = [d for d in drafts if d.draft_id in self.drafts]
        unparsed_violating = sum(self.drafts[d.draft_id].contrast is None for d in judged if d.violating)
        unparsed_clean = sum(self.drafts[d.draft_id].contrast is None for d in judged if not d.violating)
        n_violating = sum(d.violating for d in judged)
        n_clean = len(judged) - n_violating
        undecided = (unparsed_violating > UNDECIDED_SHARE * max(1, n_violating)
                     or unparsed_clean > UNDECIDED_SHARE * max(1, n_clean))
        return (f"Dev verdicts {len(self.dev)} (errors {self.dev_errors}, unparsed "
                f"{sum(v.contrast is None for v in self.dev.values())}); test {len(self.test)} (errors "
                f"{self.test_errors}, unparsed {sum(v.contrast is None for v in self.test.values())}); drafts "
                f"{len(judged)}: violating {n_violating} (unparsed {unparsed_violating}), clean {n_clean} (unparsed "
                f"{unparsed_clean}), errors {self.draft_errors}. Undecided by the 10 % rule: "
                f"{'yes' if undecided else 'no'}.\n")

    def variant(self, drafts: list[Draft], unparsed: str) -> list[str]:
        cut = self.dev_threshold(unparsed)
        out = [f"### Unparsed replies {unparsed}\n",
               f"Dev contrast threshold (5 % FPR on dev negatives): {cut:.6g}.\n",
               f"- vtbench test, contrast AUROC (95 % CI over base pages): "
               f"{auroc_ci(bench_rows(self.test, self.bench, unparsed))}"]
        out += self.bench_rates(cut, unparsed)
        for label, at in (("dev threshold", cut), ("0.5", 0.5)):
            out += self.draft_rates(drafts, at, unparsed, label)
        out.append(f"- Drafts, contrast AUROC violating vs clean (95 % CI over references): "
                   f"{auroc_ci(self.draft_rows(drafts, unparsed))}\n")
        return out

    def bench_rates(self, cut: float, unparsed: str) -> list[str]:
        rows = bench_rows(self.test, self.bench, unparsed)
        positives = [s >= cut for _, y, s in rows if y]
        negatives = [s >= cut for _, y, s in rows if not y]
        return [f"- vtbench test at dev threshold: contrast TPR {rate(sum(positives), len(positives))}; "
                f"FPR {rate(sum(negatives), len(negatives))}"]

    def judged_scores(self, drafts: list[Draft], field: str, unparsed: str) -> list[tuple[Draft, float]]:
        pairs = []
        for draft in drafts:
            verdict = self.drafts.get(draft.draft_id)
            value = score(verdict, field, unparsed) if verdict else None
            if value is not None:
                pairs.append((draft, value))
        return pairs

    def draft_rates(self, drafts: list[Draft], cut: float, unparsed: str, label: str) -> list[str]:
        contrast = self.judged_scores(drafts, "contrast", unparsed)
        caught = [s >= cut for d, s in contrast if d.violating]
        out = [f"- Drafts at {label}: catch on violating {rate(sum(caught), len(caught))}"]
        for setting in sorted({d.setting for d, _ in contrast if not d.violating}):
            flags = [s >= cut for d, s in contrast if not d.violating and d.setting == setting]
            out.append(f"  - FPR clean {setting}: {rate(sum(flags), len(flags))}")
        shots = [s >= cut for d, s in contrast if not d.violating and d.setting in SCREENSHOT_SETTINGS]
        out.append(f"  - FPR clean screenshot-origin (flash-shot + flash-mobile): {rate(sum(shots), len(shots))}")
        out += self.any_rates(drafts, cut, unparsed)
        return out

    def any_rates(self, drafts: list[Draft], cut: float, unparsed: str) -> list[str]:
        pairs = self.judged_scores(drafts, "any", unparsed)
        caught = [s >= cut for d, s in pairs if d.violating]
        false = [s >= cut for d, s in pairs if d.clean_any]
        return [f"  - descriptive `any`: flags on violating {rate(sum(caught), len(caught))}; FPR on drafts with no "
                f"vtcheck or axe-core flag of any kind {rate(sum(false), len(false))}"]

    def draft_rows(self, drafts: list[Draft], unparsed: str) -> list[tuple[str, int, float]]:
        return [(d.ref, int(d.violating), s) for d, s in self.judged_scores(drafts, "contrast", unparsed)]


def parse_judge(argument: str) -> tuple[str, list[Path]]:
    tag, files = argument.split("=", 1)
    return tag, [Path(f) for f in files.split(",")]


def main(md_path: str, judge_arguments: list[str]):
    bench = {r["id"]: r for r in load(RUN)[0]}
    drafts = load_drafts()
    lines = ["# RV3: reasoning VLM judges at dev-calibrated thresholds\n",
             "Decisive score: `contrast` at the dev threshold, unparsed replies dropped. Proportions with Wilson "
             "95 % CI; zero counts also with the exact Clopper–Pearson upper bound. AUROC CI: 2,000 bootstrap "
             "draws, seed 0.\n"]
    for argument in judge_arguments:
        tag, files = parse_judge(argument)
        lines += JudgeReport(tag, files, bench).lines(drafts)
    Path(md_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
