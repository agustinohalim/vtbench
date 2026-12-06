# vtcheck on LLM drafts

Flag rule: vt:any ≥ dev threshold 4.94e-324 (from the benchmark).

| setting | drafts | with HTML | truncated | flagged | missing | clipped | covered | overlap | contrast | fallback | hoverflow | texts misread/absent | texts present but not visible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flash-mobile | 120 | 120 | 0 | 35 | 5 | 0 | 0 | 0 | 31 | 0 | 0 | 5 / 3222 | 0 |
| flash-shot | 120 | 119 | 1 | 29 | 6 | 1 | 0 | 1 | 25 | 0 | 1 | 12 / 3176 | 0 |
| pro-spec | 120 | 120 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 3222 | 0 |

Low-contrast texts (vt contrast score > 0): 210; contrast ratio 10/50/90th percentile 2.81/4.13/4.48; below 3:1 30, 3–4 61, 4–4.5 119.
