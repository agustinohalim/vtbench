"""Offline VLM-judge replies (Colab) into the record files vlm_judge.py and judge_drafts.py write.

    python scripts/ingest_judge_replies.py colab/judge_replies.jsonl --tag qwen3-vl-8b-thinking

Writes <bench>/vlm_<tag>_think-on_dev.jsonl, <bench>/vlm_<tag>_think-on.jsonl and
runs/drafts_judge_<tag>.jsonl. A reasoning model's answer is read after its last </think>; a reply cut off
inside its reasoning has no answer and is recorded as unparsed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.llm import json_block  # noqa: E402

THINK_END = "</think>"


def answer_text(reply: dict) -> str:
    text = reply["text"]
    if THINK_END in text:
        return text.rsplit(THINK_END, 1)[1]
    return "" if reply["finish"] == "length" else text


def parsed_scores(answer: str) -> dict:
    try:
        found = json_block(answer) or {}
        return {k: float(v) / 100 for k, v in found.items()}
    except (ValueError, TypeError):
        return {}


def judge_record(reply: dict) -> dict:
    scores = parsed_scores(answer_text(reply))
    return {"id": reply["id"], "scores": scores, "parsed": bool(scores), "usage": reply["usage"],
            "seconds": reply.get("seconds"), "finish": reply["finish"], "thinking": "on"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("replies")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--bench", default="runs/v2")
    ap.add_argument("--runs", default="runs")
    a = ap.parse_args()
    paths = {"bench-dev": Path(a.bench) / f"vlm_{a.tag}_think-on_dev.jsonl",
             "bench-test": Path(a.bench) / f"vlm_{a.tag}_think-on.jsonl",
             "drafts": Path(a.runs) / f"drafts_judge_{a.tag}.jsonl"}
    files = {group: path.open("w", encoding="utf-8") for group, path in paths.items()}
    try:
        for reply in map(json.loads, Path(a.replies).open(encoding="utf-8")):
            files[reply["group"]].write(json.dumps(judge_record(reply)) + "\n")
    finally:
        for fh in files.values():
            fh.close()


if __name__ == "__main__":
    main()
