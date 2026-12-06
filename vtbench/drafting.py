"""Draft settings and prompts: what each model is shown when it re-creates a synthetic reference page.

One source for every way a draft request is built, so API runs (`scripts/make_drafts.py`) and requests
exported for an offline GPU run (`scripts/export_draft_requests.py`) send byte-identical prompts.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from vtbench.generate import make_page
from vtbench.llm import image_url

PROMPT_SHOT = ("Reproduce this web page screenshot as one self-contained HTML file (inline CSS, no external "
               "resources, no JavaScript). The page is {w}px wide. Reproduce every text exactly as shown. "
               "Reply with the HTML in a single ```html code block.")
PROMPT_SPEC = ("Build this web page as one self-contained HTML file (inline CSS, no external resources, no "
               "JavaScript). The page is {w}px wide.\n\n{spec}\n\nUse every text exactly as given, each visible. "
               "Reply with the HTML in a single ```html code block.")
PROMPT_PALETTE = ("\n\nThe page uses exactly these colours: background {bg}, cards {surface}, text {text}, secondary "
                  "text {muted}, accent {accent}, text on accent {on_accent}, borders {border}.")
PROMPT_MOBILE = ("This screenshot shows a desktop web page. Build its mobile version as one self-contained HTML "
                 "file (inline CSS, no external resources, no JavaScript) for a {w}px wide screen. Keep every text "
                 "exactly as shown, each visible. Reply with the HTML in a single ```html code block.")

MOBILE_WIDTH = 390
QWEN_UNQUANTIZED = "Qwen/Qwen2.5-VL-7B-Instruct"

SETTINGS = {
    "flash-shot": ("deepseek-v4-flash-openai", "shot"),
    "pro-spec": ("deepseek-v4-pro-openai", "spec"),
    "flash-mobile": ("deepseek-v4-flash-openai", "mobile"),
    "flash-spec": ("deepseek-v4-flash-openai", "spec"),
    "flash-shotpal": ("deepseek-v4-flash-openai", "shotpal"),
    "flash-specnohex": ("deepseek-v4-flash-openai", "specnohex"),
    "qwen-shot": ("qwen2.5-vl-7b-instruct", "shot"),
    "qwen-shotpal": ("qwen2.5-vl-7b-instruct", "shotpal"),
    "qwenbf-shot": (QWEN_UNQUANTIZED, "shot"),
    "qwenbf-shotpal": (QWEN_UNQUANTIZED, "shotpal"),
    "qwenbf-spec": (QWEN_UNQUANTIZED, "spec"),
    "qwenbf-specnohex": (QWEN_UNQUANTIZED, "specnohex"),
}

ROLE_BY_TAG = {"h1": "page title", "h2": "large value", "h3": "section heading", "th": "table header",
               "td": "table cell", "label": "form label", "p": "paragraph"}


@dataclass
class Reference:
    page: object
    shot: np.ndarray
    desktop_shot: np.ndarray
    spec: str
    spec_without_colours: str


def load_reference(br, seed: int) -> Reference:
    pg = make_page(seed)
    br.load(pg.html, pg.viewport, scripts=())
    shot = br.shot()
    content = content_outline(br, pg)
    desktop = make_page(seed, viewport=1280)
    br.load(desktop.html, 1280, scripts=())
    return Reference(page=pg, shot=shot, desktop_shot=br.shot(),
                     spec="\n".join([theme_sentence(pg, colour_sentence(pg.tokens)), *content]),
                     spec_without_colours="\n".join([theme_sentence(pg, ""), *content]))


def theme_sentence(pg, colours: str) -> str:
    t = pg.tokens
    return (f"A {pg.family} page, {'dark' if t['dark'] else 'light'} theme.{colours} Font {t['font']} {t['base']}px, "
            f"corner radius {t['radius']}px, spacing {t['gap']}px.")


def colour_sentence(t: dict) -> str:
    return (f" Background {t['bg']}, cards {t['surface']}, text {t['text']}, secondary text {t['muted']}, accent "
            f"{t['accent']} (text on accent {t['on_accent']}), borders {t['border']}.")


def content_outline(br, pg) -> list[str]:
    br.load(pg.html, pg.viewport)
    items = br.page.evaluate("() => window.__vt.geometry()")["items"]
    return ["Content, top to bottom (role: text):", *(f"- {text_role(it['path'])}: {it['text']}" for it in items)]


def text_role(path: str) -> str:
    tag, cls = (path.split(">")[-1].split(".", 1) + [""])[:2]
    if "btn" in cls:
        return "primary button" if cls == "btn" else "secondary button"
    role = ROLE_BY_TAG.get(tag, "text")
    return role + " (secondary)" if "muted" in cls else role


def viewport_for(setting: str, ref: Reference) -> int:
    return MOBILE_WIDTH if SETTINGS[setting][1] == "mobile" else ref.page.viewport


def request_content(setting: str, ref: Reference):
    kind = SETTINGS[setting][1]
    w = ref.page.viewport
    if kind == "shot":
        return image_message(PROMPT_SHOT.format(w=w), ref.shot)
    if kind == "shotpal":
        return image_message(PROMPT_SHOT.format(w=w) + PROMPT_PALETTE.format(**ref.page.tokens), ref.shot)
    if kind == "mobile":
        return image_message(PROMPT_MOBILE.format(w=MOBILE_WIDTH), ref.desktop_shot)
    if kind == "spec":
        return PROMPT_SPEC.format(w=w, spec=ref.spec)
    return PROMPT_SPEC.format(w=w, spec=ref.spec_without_colours)


def image_message(text: str, img: np.ndarray) -> list:
    return [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": image_url(img)}}]
