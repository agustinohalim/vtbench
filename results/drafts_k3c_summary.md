# vtcheck on LLM drafts

Flag rule: vt:any ≥ dev threshold 4.94e-324 (from the benchmark).

| setting | drafts | with HTML | truncated | flagged | missing | clipped | covered | overlap | contrast | fallback | hoverflow | texts misread/absent | texts present but not visible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen-shot | 120 | 118 | 1 | 100 | 48 | 25 | 0 | 0 | 68 | 0 | 47 | 241 / 3130 | 34 |
| qwen-shotpal | 120 | 119 | 1 | 87 | 58 | 20 | 2 | 0 | 41 | 0 | 26 | 292 / 3201 | 18 |

Low-contrast texts (vt contrast score > 0): 556; contrast ratio 10/50/90th percentile 1.27/3.43/4.3; below 3:1 189, 3–4 266, 4–4.5 101.
