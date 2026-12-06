"""Headless Chromium wrapper. Every network request is aborted: pages must be self-contained."""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

JS = Path(__file__).parent / "js"
VIEW_H = 900


class Browser:
    def __init__(self):
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(args=["--font-render-hinting=none", "--disable-lcd-text"])
        self._ctx = self._browser.new_context(device_scale_factor=1, java_script_enabled=True)
        self._ctx.route("**/*", lambda route: route.abort() if not route.request.url.startswith(("data:", "about:"))
                        else route.continue_())
        self.page = self._ctx.new_page()

    def load(self, html: str, vw: int, scripts=("vt.js",)):
        p = self.page
        p.set_viewport_size({"width": vw, "height": VIEW_H})
        p.set_content(html, wait_until="load")
        for s in scripts:
            p.add_script_tag(content=(JS / s).read_text(encoding="utf-8"))
        p.evaluate("document.fonts.ready.then(() => true)")
        return p

    def shot(self) -> np.ndarray:
        png = self.page.screenshot(full_page=True, type="png", animations="disabled", caret="hide")
        return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))

    def html(self) -> str:
        return "<!doctype html>" + self.page.evaluate("document.documentElement.outerHTML")

    def close(self):
        self._ctx.close()
        self._browser.close()
        self._pw.stop()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
