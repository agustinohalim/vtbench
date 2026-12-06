"""Real LLM drafts: models re-create screenshots of synthetic reference pages as HTML.

    python scripts/make_drafts.py --refs 60 --out runs/drafts
    python scripts/make_drafts.py --settings qwenbf-shot --replies colab/draft_replies.jsonl --out runs/drafts_rv2

References are fresh synthetic pages (seeds 5000+), so the expected transcript is exact and nothing
third-party is involved. Each reference gets two independent drafts per model (temperature 0.7), which
also feeds the draft-selection experiment. Every draft is then scored by vtcheck.

With --replies, model output is read from a JSONL file of replies generated offline (one object per draft
id, from `scripts/export_draft_requests.py` + the Colab notebook) instead of calling an endpoint; scoring is
identical.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image  # noqa: E402

from vtbench.detect import align, check  # noqa: E402
from vtbench.drafting import SETTINGS, load_reference, request_content, viewport_for  # noqa: E402
from vtbench.llm import chat, html_block  # noqa: E402
from vtbench.render import Browser  # noqa: E402


class ApiReplies:
    def __init__(self, max_tokens: int):
        self.max_tokens = max_tokens

    def reply(self, draft_id: str, model: str, content) -> dict:
        return chat(model, [{"role": "user", "content": content}], max_tokens=self.max_tokens, temperature=0.7)


class RecordedReplies:
    def __init__(self, path: Path):
        lines = path.read_text(encoding="utf-8").splitlines()
        self.by_id = {r["id"]: r for r in map(json.loads, lines)}

    def reply(self, draft_id: str, model: str, content) -> dict:
        if draft_id not in self.by_id:
            raise KeyError(f"no recorded reply for {draft_id}")
        return self.by_id[draft_id]


class DraftScorer:
    def __init__(self, br, replies, out: Path):
        self.br, self.replies, self.out = br, replies, out
        for sub in ("html", "png", "raw"):
            (out / sub).mkdir(parents=True, exist_ok=True)

    def record(self, ref, setting: str, sample: int) -> dict:
        model = SETTINGS[setting][0]
        did = f"{ref.page.page_id}_{setting}_{sample}"
        rec = {"id": did, "ref": ref.page.page_id, "setting": setting, "model": model, "sample": sample,
               "family": ref.page.family, "viewport": viewport_for(setting, ref)}
        try:
            t = time.time()
            res = self.replies.reply(did, model, request_content(setting, ref))
            html = html_block(res["text"])
            rec.update({"usage": res["usage"], "seconds": res.get("seconds", time.time() - t),
                        "finish": res["finish"], "model_reported": res["model_reported"], "has_html": html is not None})
            (self.out / "raw" / f"{did}.txt").write_text(res["text"], encoding="utf-8")
            if html:
                rec.update(self.scored(did, html, ref, rec["viewport"]))
        except Exception as e:  # noqa: BLE001
            rec["error"] = str(e)[:300]
        return rec

    def scored(self, did: str, html: str, ref, viewport: int) -> dict:
        (self.out / "html" / f"{did}.html").write_text(html, encoding="utf-8")
        aligned, notes = align(self.br, html, ref.page.units, viewport)
        rep, shots = check(self.br, html, aligned, viewport)
        Image.fromarray(shots["normal"]).save(self.out / "png" / f"{did}.png")
        units = [{"expected": n["expected"], "text": u["text"], "s": u["scores"], "found": u["found"],
                  "absent": n["dom"] is None} for u, n in zip(rep.units, notes)]
        return {"align": notes, "vt": rep.kind_scores, "units": units}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", type=int, default=60)
    ap.add_argument("--start", type=int, default=5000)
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--out", default="runs/drafts")
    ap.add_argument("--settings", default="flash-shot,pro-spec,flash-mobile", help="comma-separated setting names")
    ap.add_argument("--max-tokens", type=int, default=32000, help="completion budget (lower for a local model)")
    ap.add_argument("--replies", help="JSONL of offline replies keyed by draft id; no endpoint is called")
    a = ap.parse_args()
    settings = [s for s in SETTINGS if s in a.settings.split(",")]
    replies = RecordedReplies(Path(a.replies)) if a.replies else ApiReplies(a.max_tokens)
    out = Path(a.out)
    meta_path = out / "drafts.jsonl"
    done = {json.loads(line)["id"] for line in meta_path.open(encoding="utf-8")} if meta_path.exists() else set()
    with Browser() as br:
        scorer = DraftScorer(br, replies, out)
        with meta_path.open("a", encoding="utf-8") as fh:
            for seed in range(a.start, a.start + a.refs):
                ref = load_reference(br, seed)
                Image.fromarray(ref.shot).save(out / "png" / f"{ref.page.page_id}_ref.png")
                for setting in settings:
                    for k in range(a.samples):
                        if f"{ref.page.page_id}_{setting}_{k}" not in done:
                            fh.write(json.dumps(scorer.record(ref, setting, k)) + "\n")
                            fh.flush()


if __name__ == "__main__":
    main()
