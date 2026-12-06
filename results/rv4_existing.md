# RV4: analyses of existing data

## 1. Dropped benign variants: 105

| perturbation | split | reason | n |
|---|---|---|---|
| box_overlap | dev | horizontal overflow | 12 |
| box_overlap | dev | pixel difference | 5 |
| box_overlap | test | horizontal overflow | 41 |
| box_overlap | test | pixel difference | 17 |
| fitting_overflow | dev | pixel difference | 6 |
| fitting_overflow | test | pixel difference | 24 |

## 2. Reasoning-off judge on the 359 drafts

- contrast AUROC violating vs clean (95 % CI over references): 0.500 (0.500–0.500); parsed 359
- reasoning-off contrast scores, violating: 0: 58
- reasoning-off contrast scores, clean: 0: 301
- reasoning-on contrast scores on the 58 violating: 0: 55, 0.72: 1, 0.85: 1, 0.95: 1

## 3. Drafts taller than the 2,400 px judge crop

- judged drafts taller than 2400 px: 0 of 359; of them violating 0: —

## 4. Reference contrast margin

- lowest reference contrast per reference (60): 4.5–5: 8, 5–6: 20, 6–7: 22, ≥ 7: 10

| setting | stratum | drafts with a violation |
|---|---|---|
| flash-mobile | dark | 6/42 = 0.143 (Wilson 0.067–0.278) |
| flash-mobile | light | 25/78 = 0.321 (Wilson 0.227–0.430) |
| flash-mobile | margin 4.5–5 | 5/16 = 0.312 (Wilson 0.142–0.556) |
| flash-mobile | margin 5–6 | 12/40 = 0.300 (Wilson 0.181–0.454) |
| flash-mobile | margin 6–7 | 12/44 = 0.273 (Wilson 0.163–0.418) |
| flash-mobile | margin ≥ 7 | 2/20 = 0.100 (Wilson 0.028–0.301) |
| flash-shot | dark | 5/42 = 0.119 (Wilson 0.052–0.250) |
| flash-shot | light | 20/77 = 0.260 (Wilson 0.175–0.367) |
| flash-shot | margin 4.5–5 | 8/16 = 0.500 (Wilson 0.280–0.720) |
| flash-shot | margin 5–6 | 6/40 = 0.150 (Wilson 0.071–0.291) |
| flash-shot | margin 6–7 | 11/43 = 0.256 (Wilson 0.149–0.402) |
| flash-shot | margin ≥ 7 | 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161) |
| flash-shotpal | dark | 1/37 = 0.027 (Wilson 0.005–0.138) |
| flash-shotpal | light | 0/77 = 0 (Clopper–Pearson upper 0.047; Wilson 0.000–0.048) |
| flash-shotpal | margin 4.5–5 | 0/16 = 0 (Clopper–Pearson upper 0.206; Wilson 0.000–0.194) |
| flash-shotpal | margin 5–6 | 0/39 = 0 (Clopper–Pearson upper 0.090; Wilson 0.000–0.090) |
| flash-shotpal | margin 6–7 | 1/42 = 0.024 (Wilson 0.004–0.123) |
| flash-shotpal | margin ≥ 7 | 0/17 = 0 (Clopper–Pearson upper 0.195; Wilson 0.000–0.184) |
| flash-spec | dark | 2/42 = 0.048 (Wilson 0.013–0.158) |
| flash-spec | light | 0/78 = 0 (Clopper–Pearson upper 0.046; Wilson 0.000–0.047) |
| flash-spec | margin 4.5–5 | 0/16 = 0 (Clopper–Pearson upper 0.206; Wilson 0.000–0.194) |
| flash-spec | margin 5–6 | 0/40 = 0 (Clopper–Pearson upper 0.088; Wilson 0.000–0.088) |
| flash-spec | margin 6–7 | 2/44 = 0.045 (Wilson 0.013–0.151) |
| flash-spec | margin ≥ 7 | 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161) |
| flash-specnohex | dark | 24/42 = 0.571 (Wilson 0.422–0.709) |
| flash-specnohex | light | 18/78 = 0.231 (Wilson 0.151–0.336) |
| flash-specnohex | margin 4.5–5 | 7/16 = 0.438 (Wilson 0.231–0.668) |
| flash-specnohex | margin 5–6 | 12/40 = 0.300 (Wilson 0.181–0.454) |
| flash-specnohex | margin 6–7 | 15/44 = 0.341 (Wilson 0.219–0.489) |
| flash-specnohex | margin ≥ 7 | 8/20 = 0.400 (Wilson 0.219–0.613) |
| pro-spec | dark | 0/42 = 0 (Clopper–Pearson upper 0.084; Wilson 0.000–0.084) |
| pro-spec | light | 0/78 = 0 (Clopper–Pearson upper 0.046; Wilson 0.000–0.047) |
| pro-spec | margin 4.5–5 | 0/16 = 0 (Clopper–Pearson upper 0.206; Wilson 0.000–0.194) |
| pro-spec | margin 5–6 | 0/40 = 0 (Clopper–Pearson upper 0.088; Wilson 0.000–0.088) |
| pro-spec | margin 6–7 | 0/44 = 0 (Clopper–Pearson upper 0.080; Wilson 0.000–0.080) |
| pro-spec | margin ≥ 7 | 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161) |
| qwen-shot | dark | 20/42 = 0.476 (Wilson 0.334–0.623) |
| qwen-shot | light | 48/76 = 0.632 (Wilson 0.519–0.731) |
| qwen-shot | margin 4.5–5 | 12/16 = 0.750 (Wilson 0.505–0.898) |
| qwen-shot | margin 5–6 | 28/39 = 0.718 (Wilson 0.562–0.835) |
| qwen-shot | margin 6–7 | 20/43 = 0.465 (Wilson 0.325–0.611) |
| qwen-shot | margin ≥ 7 | 8/20 = 0.400 (Wilson 0.219–0.613) |
| qwen-shotpal | dark | 16/41 = 0.390 (Wilson 0.257–0.543) |
| qwen-shotpal | light | 25/78 = 0.321 (Wilson 0.227–0.430) |
| qwen-shotpal | margin 4.5–5 | 7/16 = 0.438 (Wilson 0.231–0.668) |
| qwen-shotpal | margin 5–6 | 11/40 = 0.275 (Wilson 0.161–0.428) |
| qwen-shotpal | margin 6–7 | 16/43 = 0.372 (Wilson 0.244–0.521) |
| qwen-shotpal | margin ≥ 7 | 7/20 = 0.350 (Wilson 0.181–0.567) |
| qwenbf-shot | dark | 28/41 = 0.683 (Wilson 0.530–0.804) |
| qwenbf-shot | light | 53/78 = 0.679 (Wilson 0.570–0.773) |
| qwenbf-shot | margin 4.5–5 | 15/16 = 0.938 (Wilson 0.717–0.989) |
| qwenbf-shot | margin 5–6 | 31/40 = 0.775 (Wilson 0.625–0.877) |
| qwenbf-shot | margin 6–7 | 22/44 = 0.500 (Wilson 0.358–0.642) |
| qwenbf-shot | margin ≥ 7 | 13/19 = 0.684 (Wilson 0.460–0.846) |
| qwenbf-shotpal | dark | 7/41 = 0.171 (Wilson 0.085–0.313) |
| qwenbf-shotpal | light | 13/78 = 0.167 (Wilson 0.100–0.265) |
| qwenbf-shotpal | margin 4.5–5 | 2/16 = 0.125 (Wilson 0.035–0.360) |
| qwenbf-shotpal | margin 5–6 | 10/40 = 0.250 (Wilson 0.142–0.402) |
| qwenbf-shotpal | margin 6–7 | 3/43 = 0.070 (Wilson 0.024–0.186) |
| qwenbf-shotpal | margin ≥ 7 | 5/20 = 0.250 (Wilson 0.112–0.469) |
| qwenbf-spec | dark | 12/42 = 0.286 (Wilson 0.172–0.436) |
| qwenbf-spec | light | 27/78 = 0.346 (Wilson 0.250–0.457) |
| qwenbf-spec | margin 4.5–5 | 5/16 = 0.312 (Wilson 0.142–0.556) |
| qwenbf-spec | margin 5–6 | 15/40 = 0.375 (Wilson 0.242–0.530) |
| qwenbf-spec | margin 6–7 | 16/44 = 0.364 (Wilson 0.238–0.511) |
| qwenbf-spec | margin ≥ 7 | 3/20 = 0.150 (Wilson 0.052–0.360) |
| qwenbf-specnohex | dark | 18/42 = 0.429 (Wilson 0.291–0.578) |
| qwenbf-specnohex | light | 50/78 = 0.641 (Wilson 0.530–0.739) |
| qwenbf-specnohex | margin 4.5–5 | 12/16 = 0.750 (Wilson 0.505–0.898) |
| qwenbf-specnohex | margin 5–6 | 29/40 = 0.725 (Wilson 0.572–0.839) |
| qwenbf-specnohex | margin 6–7 | 21/44 = 0.477 (Wilson 0.338–0.621) |
| qwenbf-specnohex | margin ≥ 7 | 6/20 = 0.300 (Wilson 0.145–0.519) |
