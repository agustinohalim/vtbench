"""VLM-judge requests for an offline GPU run: same prompt, image and text list as vlm_judge.py / judge_drafts.py.

    python scripts/export_judge_requests.py --bench runs/v2 --drafts runs/drafts_0 runs/drafts_1 runs/drafts_2 \
        --draft-ids runs/drafts_judge.jsonl --out colab/judge_requests.jsonl

Three groups, marked in each request's "group": bench-dev (20 dev base pages, for the 5 % FPR threshold),
bench-test (the 40 test base pages the DeepSeek judge saw), drafts (the drafts listed in --draft-ids).
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.generate import make_page  # noqa: E402
from vtbench.llm import image_url  # noqa: E402
from vtbench.render import Browser  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vlm_judge import PROMPT, base_seed, bench_records  # noqa: E402

DEV_BASES = 20
TEST_BASES = 40


def judge_request(request_id: str, group: str, seed: int, img: np.ndarray) -> dict:
    texts = "\n".join(f"- {t}" for t in make_page(seed).units)
    content = [{"type": "text", "text": PROMPT.format(texts=texts)},
               {"type": "image_url", "image_url": {"url": image_url(img)}}]
    return {"id": request_id, "group": group, "messages": [{"role": "user", "content": content}]}


def bench_requests(run: Path):
    with Browser() as br:
        for group, split, bases in (("bench-dev", "dev", DEV_BASES), ("bench-test", "test", TEST_BASES)):
            for r in bench_records(run, split, bases):
                html = gzip.open(run / "pages" / f"{r['id']}.html.gz", "rt", encoding="utf-8").read()
                br.load(html, make_page(base_seed(r)).viewport, scripts=())
                yield judge_request(r["id"], group, base_seed(r), br.shot())


def draft_requests(dirs: list[Path], wanted: set[str]):
    for d in dirs:
        for r in map(json.loads, (d / "drafts_scored.jsonl").open(encoding="utf-8")):
            png = d / "png" / f"{r['id']}.png"
            if r["id"] in wanted and png.exists():
                yield judge_request(r["id"], "drafts", int(r["ref"][1:]), np.asarray(Image.open(png).convert("RGB")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", required=True)
    ap.add_argument("--drafts", nargs="+", required=True)
    ap.add_argument("--draft-ids", required=True, help="JSONL whose 'id' fields name the drafts to judge")
    ap.add_argument("--out", default="colab/judge_requests.jsonl")
    a = ap.parse_args()
    wanted = {json.loads(line)["id"] for line in Path(a.draft_ids).open(encoding="utf-8")}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for request in bench_requests(Path(a.bench)):
            fh.write(json.dumps(request) + "\n")
        for request in draft_requests([Path(d) for d in a.drafts], wanted):
            fh.write(json.dumps(request) + "\n")


if __name__ == "__main__":
    main()
