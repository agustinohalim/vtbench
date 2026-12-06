# K3: second model family (local Qwen2.5-VL 7B), screenshot with and without the palette

Violation = a text with draft contrast < 4.5:1 (every reference text is >= 4.5:1). CI = 95 % bootstrap over references.

## Each setting on the references it covers

| setting | references | drafts | texts | texts < 4.5 | drafts with a violation | share (95 % CI) | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|---|
| qwen-shot | 60 | 119 | 2767 | 342 | 70 | 0.588 (0.487–0.683) | 0.051 | 0.308 | 1.106 (0.414–1.716) |
| qwen-shotpal | 60 | 119 | 2726 | 181 | 45 | 0.378 (0.286–0.475) | 0.440 | 0.694 | 1.0 (0.424–2.05) |
| flash-shot | 60 | 119 | 3164 | 87 | 25 | 0.210 (0.134–0.288) | 0.103 | 0.425 | 0.996 (0.731–1.234) |
| flash-shotpal | 25 | 46 | 1094 | 0 | 0 | 0.000 (0.000–0.000) | 0.949 | 0.984 | 1.0 (1.0–1.0) |

## Paired on the 25 references every setting covers

| setting | references | drafts | texts | texts < 4.5 | drafts with a violation | share (95 % CI) | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|---|
| qwen-shot | 25 | 50 | 1014 | 148 | 32 | 0.640 (0.460–0.800) | 0.065 | 0.255 | 1.059 (0.384–1.809) |
| qwen-shotpal | 25 | 50 | 1054 | 79 | 19 | 0.380 (0.220–0.540) | 0.486 | 0.676 | 1.0 (0.424–2.11) |
| flash-shot | 25 | 50 | 1173 | 43 | 11 | 0.220 (0.100–0.360) | 0.092 | 0.459 | 1.027 (0.748–1.379) |
| flash-shotpal | 25 | 46 | 1094 | 0 | 0 | 0.000 (0.000–0.000) | 0.949 | 0.984 | 1.0 (1.0–1.0) |

Difference in share, screenshot minus screenshot with palette (same bootstrap draws):

- qwen-shot − qwen-shotpal: 0.260 (0.040–0.500)
- flash-shot − flash-shotpal: 0.220 (0.100–0.360)
- qwen-shot − flash-shot: 0.420 (0.200–0.620)

The same difference on the references both settings of the pair cover:

- qwen-shot − qwen-shotpal, 60 references: 0.210 (0.072–0.342)
- flash-shot − flash-shotpal, 25 references: 0.220 (0.100–0.360)
