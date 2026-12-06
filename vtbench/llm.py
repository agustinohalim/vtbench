"""Minimal OpenAI-compatible chat client. Only synthetic pages and their renders are ever sent.

The key is read from $VT_LLM_KEY, else from the file named by $VT_LLM_KEY_FILE (default
~/.secrets/DEEPSEEK_API_KEY), which may be a bare key or a config containing "apiKey": "...".
It is never printed or logged.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

BASE = os.environ.get("VT_LLM_BASE", "https://api.deepseek.com/v1")


def _key() -> str:
    if os.environ.get("VT_LLM_KEY"):
        return os.environ["VT_LLM_KEY"]
    raw = Path(os.environ.get("VT_LLM_KEY_FILE", Path.home() / ".secrets" / "DEEPSEEK_API_KEY")).read_text().strip()
    m = re.search(r'"apiKey"\s*:\s*"([^"]+)"', raw)
    return m.group(1) if m else raw.splitlines()[0].strip()


def image_url(img: np.ndarray, max_w=1280, max_h=2400) -> str:
    im = Image.fromarray(img)
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)))
    im = im.crop((0, 0, im.width, min(im.height, max_h)))
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def chat(model: str, messages: list, max_tokens=4000, temperature=0.0, retries=4, extra=None) -> dict:
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, **(extra or {})}
    req = urllib.request.Request(BASE + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json",
                                          "User-Agent": "vtbench/0.1"})
    last = None
    # A slow local server keeps generating after the client gives up, so a retry there only adds load:
    # VT_LLM_TIMEOUT (seconds) and VT_LLM_RETRIES let a local run wait longer and try once.
    timeout = float(os.environ.get("VT_LLM_TIMEOUT", "600"))
    retries = int(os.environ.get("VT_LLM_RETRIES", retries))
    for a in range(retries):
        try:
            t = time.time()
            with urllib.request.urlopen(req, timeout=timeout) as f:
                out = json.loads(f.read())
            msg = out["choices"][0]["message"]
            return {"text": msg.get("content") or "", "usage": out.get("usage", {}), "seconds": time.time() - t,
                    "finish_reason": out["choices"][0].get("finish_reason"),
                    "model_reported": out.get("model"), "finish": out["choices"][0].get("finish_reason")}
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read()[:200]!r}"
            if e.code in (400, 401, 403):
                break
        except Exception as e:  # noqa: BLE001
            last = str(e)[:200]
        time.sleep(5 * (a + 1))
    raise RuntimeError(f"LLM call failed: {last}")


def json_block(text: str):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else None


def html_block(text: str) -> str | None:
    for pat in (r"```html\s*(.*?)```", r"(<!doctype html.*?</html>)", r"(<html.*?</html>)", r"```\s*(<.*?)```"):
        m = re.search(pat, text, re.S | re.I)
        if m:
            return m.group(1).strip()
    return None
