"""VLM judge on the LLM drafts (same prompt as vlm_judge.py), for the draft-selection experiment.

    python scripts/judge_drafts.py runs/drafts_0 runs/drafts_1 runs/drafts_2 --out runs/drafts_judge.jsonl
    python scripts/judge_drafts.py runs/drafts_0 runs/drafts_1 runs/drafts_2 --thinking on \
        --ids runs/judge_think_ids.txt --out runs/drafts_judge_think-on.jsonl

Shows the judge each draft screenshot and the texts it should show. Reasoning off by default; with
--thinking on the completion budget is 24,000 tokens, as in vlm_judge.py. --ids limits the run to the
draft ids listed one per line. Drafts are pages the
LLM made from our synthetic references, so nothing but synthetic content is sent.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.generate import make_page  # noqa: E402
from vtbench.llm import chat, image_url, json_block  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vlm_judge import PROMPT  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", default="runs/drafts_judge.jsonl")
    ap.add_argument("--model", default="deepseek-v4-flash-openai")
    ap.add_argument("--thinking", choices=("off", "on"), default="off")
    ap.add_argument("--ids", help="file with one draft id per line; judge only these")
    a = ap.parse_args()
    extra = {"thinking": {"type": "disabled"}} if a.thinking == "off" else None
    budget = 600 if a.thinking == "off" else 24000
    wanted = set(Path(a.ids).read_text(encoding="utf-8").split()) if a.ids else None
    out = Path(a.out)
    done = {json.loads(line)["id"] for line in out.open(encoding="utf-8")} if out.exists() else set()
    with out.open("a", encoding="utf-8") as fh:
        for d in map(Path, a.dirs):
            for line in (d / "drafts_scored.jsonl").open(encoding="utf-8"):
                r = json.loads(line)
                png = d / "png" / f"{r['id']}.png"
                if r["id"] in done or not png.exists() or (wanted is not None and r["id"] not in wanted):
                    continue
                pg = make_page(int(r["ref"][1:]))
                img = np.asarray(Image.open(png).convert("RGB"))
                texts = "\n".join(f"- {t}" for t in pg.units)
                try:
                    res = chat(a.model, [{"role": "user", "content": [
                        {"type": "text", "text": PROMPT.format(texts=texts)},
                        {"type": "image_url", "image_url": {"url": image_url(img)}}]}],
                        max_tokens=budget, extra=extra)
                    j = json_block(res["text"]) or {}
                    rec = {"id": r["id"], "scores": {k: float(v) / 100 for k, v in j.items()}, "parsed": bool(j),
                           "usage": res["usage"], "seconds": res["seconds"], "finish": res.get("finish"),
                           "thinking": a.thinking}
                except Exception as e:  # noqa: BLE001
                    rec = {"id": r["id"], "error": str(e)[:300]}
                fh.write(json.dumps(rec) + "\n")
                fh.flush()


if __name__ == "__main__":
    main()
