"""Re-run vtcheck on saved draft HTML (after a detector change). No LLM calls.

    python scripts/rescore_drafts.py runs/drafts_0 runs/drafts_1 runs/drafts_2

Writes <dir>/drafts_scored.jsonl: the original record with vt / units / align replaced.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image  # noqa: E402

from vtbench.detect import align, check  # noqa: E402
from vtbench.generate import make_page  # noqa: E402
from vtbench.render import Browser  # noqa: E402


def main(dirs):
    with Browser() as br:
        for d in map(Path, dirs):
            out = (d / "drafts_scored.jsonl").open("w", encoding="utf-8")
            for line in (d / "drafts.jsonl").open(encoding="utf-8"):
                r = json.loads(line)
                f = d / "html" / f"{r['id']}.html"
                if f.exists():
                    pg = make_page(int(r["ref"][1:]))
                    html = f.read_text(encoding="utf-8")
                    aligned, notes = align(br, html, pg.units, r["viewport"])
                    rep, shots = check(br, html, aligned, r["viewport"])
                    Image.fromarray(shots["normal"]).save(d / "png" / f"{r['id']}.png")
                    r["align"] = notes
                    r["vt"] = rep.kind_scores
                    r["page"] = {k: v for k, v in rep.page.items() if k != "geometry"}
                    r["units"] = [{"expected": n["expected"], "text": u["text"], "s": u["scores"], "found": u["found"],
                                   "absent": n["dom"] is None, "contrast": u["contrast"], "ink": [u["ink_seen"], u["ink_unocc"], u["ink_full"]]}
                                  for u, n in zip(rep.units, notes)]
                out.write(json.dumps(r) + "\n")
            out.close()


if __name__ == "__main__":
    main(sys.argv[1:])
