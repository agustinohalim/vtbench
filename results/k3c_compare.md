# K3: second model family (local Qwen2.5-VL 7B), screenshot with and without the palette

Violation = a text with draft contrast < 4.5:1 (every reference text is >= 4.5:1). CI = 95 % bootstrap over references.

## Each setting on the references it covers

| setting | references | drafts | texts | texts < 4.5 | drafts with a violation | share (95 % CI) | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|---|
| qwen-shot | 60 | 118 | 2786 | 391 | 68 | 0.576 (0.483–0.672) | 0.047 | 0.297 | 1.061 (0.402–1.836) |
| qwen-shotpal | 60 | 119 | 2793 | 165 | 41 | 0.345 (0.256–0.437) | 0.430 | 0.707 | 1.0 (0.428–1.817) |
| flash-shot | 60 | 119 | 3164 | 87 | 25 | 0.210 (0.134–0.288) | 0.103 | 0.425 | 0.996 (0.731–1.234) |
| flash-shotpal | 60 | 114 | 3002 | 1 | 1 | 0.009 (0.000–0.027) | 0.958 | 0.901 | 1.0 (1.0–1.0) |

## Paired on the 60 references every setting covers

| setting | references | drafts | texts | texts < 4.5 | drafts with a violation | share (95 % CI) | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|---|
| qwen-shot | 60 | 118 | 2786 | 391 | 68 | 0.576 (0.483–0.672) | 0.047 | 0.297 | 1.061 (0.402–1.836) |
| qwen-shotpal | 60 | 119 | 2793 | 165 | 41 | 0.345 (0.256–0.437) | 0.430 | 0.707 | 1.0 (0.428–1.817) |
| flash-shot | 60 | 119 | 3164 | 87 | 25 | 0.210 (0.134–0.288) | 0.103 | 0.425 | 0.996 (0.731–1.234) |
| flash-shotpal | 60 | 114 | 3002 | 1 | 1 | 0.009 (0.000–0.027) | 0.958 | 0.901 | 1.0 (1.0–1.0) |

Difference in share, screenshot minus screenshot with palette (same bootstrap draws):

- qwen-shot − qwen-shotpal: 0.232 (0.097–0.367)
- flash-shot − flash-shotpal: 0.201 (0.126–0.282)
- qwen-shot − flash-shot: 0.366 (0.246–0.480)

The same difference on the references both settings of the pair cover:

- qwen-shot − qwen-shotpal, 60 references: 0.232 (0.097–0.367)
- flash-shot − flash-shotpal, 60 references: 0.201 (0.126–0.282)
