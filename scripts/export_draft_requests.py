"""Draft requests for an offline GPU run, byte-identical to what make_drafts.py would send to an endpoint.

    python scripts/export_draft_requests.py --settings qwenbf-shot,qwenbf-shotpal,qwenbf-spec,qwenbf-specnohex \
        --out colab/draft_requests.jsonl

One JSON object per draft: id, model, OpenAI-style messages, sampling settings. Replies come back as
colab/draft_replies.jsonl and are scored with `make_drafts.py --replies`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vtbench.drafting import SETTINGS, load_reference, request_content  # noqa: E402
from vtbench.render import Browser  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", type=int, default=60)
    ap.add_argument("--start", type=int, default=5000)
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--settings", required=True, help="comma-separated setting names")
    ap.add_argument("--max-tokens", type=int, default=24000)
    ap.add_argument("--out", default="colab/draft_requests.jsonl")
    a = ap.parse_args()
    settings = [s for s in SETTINGS if s in a.settings.split(",")]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with Browser() as br, out.open("w", encoding="utf-8") as fh:
        for seed in range(a.start, a.start + a.refs):
            ref = load_reference(br, seed)
            for setting in settings:
                for k in range(a.samples):
                    request = {"id": f"{ref.page.page_id}_{setting}_{k}", "model": SETTINGS[setting][0],
                               "messages": [{"role": "user", "content": request_content(setting, ref)}],
                               "temperature": 0.7, "top_p": 1.0, "max_tokens": a.max_tokens}
                    fh.write(json.dumps(request) + "\n")


if __name__ == "__main__":
    main()
