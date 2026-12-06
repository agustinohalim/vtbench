# vtcheck on LLM drafts

Flag rule: vt:any ≥ dev threshold 4.94e-324 (from the benchmark).

| setting | drafts | with HTML | truncated | flagged | missing | clipped | covered | overlap | contrast | fallback | hoverflow | texts misread/absent | texts present but not visible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen-shot | 120 | 119 | 1 | 104 | 53 | 27 | 0 | 0 | 70 | 0 | 49 | 281 / 3176 | 31 |
| qwen-shotpal | 120 | 119 | 1 | 91 | 56 | 19 | 1 | 0 | 45 | 0 | 28 | 353 / 3201 | 26 |

Low-contrast texts (vt contrast score > 0): 523; contrast ratio 10/50/90th percentile 1.14/3.12/4.29; below 3:1 253, 3–4 184, 4–4.5 86.
