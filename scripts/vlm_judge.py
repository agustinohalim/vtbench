"""VLM-judge baseline on a stratified test subsample of a vtbench run.

    python scripts/vlm_judge.py runs/v1 --model deepseek-v4-flash-openai --bases 40

For each sampled test base page, every variant (clean, 7 kinds x 4 levels, 5 benign) is rendered and
shown to the judge with the same information vtcheck gets: the page and the list of texts that should
be visible. The judge returns a probability per defect kind. Results: <run>/vlm_<model>.jsonl.
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.llm import chat, image_url, json_block  # noqa: E402
from vtbench.render import Browser  # noqa: E402
from vtbench.generate import make_page  # noqa: E402

PROMPT = """You are checking a rendered web page for visible text defects.
The page SHOULD visibly show every one of these texts:
{texts}

Look at the screenshot and judge, for each defect kind, the probability (0-100) that it is present anywhere:
- missing: an expected text is not visible at all
- clipped: an expected text is cut off by its container
- covered: an expected text is partly or fully hidden under another element
- overlap: two texts are drawn on top of each other
- contrast: an expected text is hard to read because its colour is too close to the background
- fallback: some text is rendered in a clearly different typeface from the rest of its kind
- hoverflow: the page is wider than the viewport (content runs off the right edge)
Reply with JSON only: {{"missing":p,"clipped":p,"covered":p,"overlap":p,"contrast":p,"fallback":p,"hoverflow":p,"any":p}}"""


def base_seed(record: dict) -> int:
    return int(record["label"]["page_id"][1:])


def bench_records(run: Path, split: str, bases: int) -> list[dict]:
    """Every variant of `bases` base pages drawn (seed 0) from the split; dev = seed % 5 == 0, as in evaluate.py."""
    recs = [json.loads(line) for f in sorted(run.glob("records_*.jsonl")) for line in f.open(encoding="utf-8")]
    recs = [r for r in recs if "error" not in r and (base_seed(r) % 5 == 0) == (split == "dev")]
    seeds = sorted({base_seed(r) for r in recs})
    random.Random(0).shuffle(seeds)
    pick = set(seeds[:bases])
    return [r for r in recs if base_seed(r) in pick]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--model", default="deepseek-v4-flash-openai")
    ap.add_argument("--bases", type=int, default=40)
    ap.add_argument("--thinking", choices=("off", "on"), default="off")
    ap.add_argument("--split", choices=("test", "dev"), default="test")
    a = ap.parse_args()
    run = Path(a.run)
    todo = bench_records(run, a.split, a.bases)
    suffix = "_dev" if a.split == "dev" else ""
    out = run / f"vlm_{a.model}_think-{a.thinking}{suffix}.jsonl"
    extra = {"thinking": {"type": "disabled"}} if a.thinking == "off" else None
    budget = 600 if a.thinking == "off" else 24000
    done = {json.loads(line)["id"] for line in out.open(encoding="utf-8")} if out.exists() else set()
    with Browser() as br, out.open("a", encoding="utf-8") as fh:
        for r in todo:
            if r["id"] in done:
                continue
            seed = int(r["label"]["page_id"][1:])
            pg = make_page(seed)
            html = gzip.open(run / "pages" / f"{r['id']}.html.gz", "rt", encoding="utf-8").read()
            br.load(html, pg.viewport, scripts=())
            img = br.shot()
            texts = "\n".join(f"- {t}" for t in pg.units)
            try:
                res = chat(a.model, [{"role": "user", "content": [
                    {"type": "text", "text": PROMPT.format(texts=texts)},
                    {"type": "image_url", "image_url": {"url": image_url(img)}}]}], max_tokens=budget, extra=extra)
                j = json_block(res["text"]) or {}
                rec = {"id": r["id"], "scores": {k: float(v) / 100 for k, v in j.items()}, "usage": res["usage"],
                       "seconds": res["seconds"], "parsed": bool(j), "finish": res["finish"]}
            except Exception as e:  # noqa: BLE001
                rec = {"id": r["id"], "error": str(e)[:300]}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()


if __name__ == "__main__":
    main()
