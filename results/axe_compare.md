# vtcheck contrast vs axe-core (color-contrast, WCAG 2 AA)

## Drafts (axe 4.10.2, 359 drafts)

| | axe violation | axe pass |
|---|---|---|
| vtcheck contrast flag | 55 | 1 |
| vtcheck no flag | 2 | 301 |

| setting | drafts | vtcheck | axe | both | axe incomplete |
|---|---|---|---|---|---|
| flash-mobile | 120 | 31 | 31 | 31 | 1 |
| flash-shot | 119 | 25 | 26 | 24 | 5 |
| pro-spec | 120 | 0 | 0 | 0 | 0 |

Text units matched to an axe violation node by text: 203; |vtcheck ratio − axe ratio| median 0.0050360827244011475, 95th percentile 0.0093366759613982. Units vtcheck flags but axe passes: 7; axe violation but vtcheck passes: 0. Required ratio on axe violations: {'4.5:1': 369}.

## Benchmark subset (1338 pages from 40 test base pages; same pages as the VLM judge)

| kind | axe (shortfall) | vtcheck contrast | vtcheck any |
|---|---|---|---|
| missing | 0.500 (0.500–0.500) | 0.500 (0.500–0.500) | 1.000 (1.000–1.000) |
| clipped | 0.500 (0.500–0.500) | 0.500 (0.500–0.500) | 0.997 (0.990–1.000) |
| covered | 0.500 (0.500–0.500) | 0.500 (0.500–0.500) | 1.000 (1.000–1.000) |
| overlap | 0.500 (0.500–0.500) | 0.500 (0.500–0.500) | 0.988 (0.975–0.997) |
| contrast | 0.997 (0.991–1.000) | 1.000 (1.000–1.000) | 1.000 (1.000–1.000) |
| fallback | 0.500 (0.500–0.500) | 0.500 (0.500–0.500) | 1.000 (1.000–1.000) |
| hoverflow | 0.500 (0.500–0.500) | 0.500 (0.500–0.500) | 1.000 (1.000–1.000) |
| any | 0.571 (0.570–0.572) | 0.572 (0.571–0.572) | 0.998 (0.996–1.000) |

Detection rate by level 1–4 (axe: any violation; vtcheck: dev threshold)

| kind | axe | vtcheck contrast | vtcheck any |
|---|---|---|---|
| missing | 0.00/0.00/0.00/0.00 | 0.00/0.00/0.00/0.00 | 1.00/1.00/1.00/1.00 |
| clipped | 0.00/0.00/0.00/0.00 | 0.00/0.00/0.00/0.00 | 0.97/1.00/1.00/1.00 |
| covered | 0.00/0.00/0.00/0.00 | 0.00/0.00/0.00/0.00 | 1.00/1.00/1.00/1.00 |
| overlap | 0.00/0.00/0.00/0.00 | 0.00/0.00/0.00/0.00 | 1.00/1.00/1.00/0.90 |
| contrast | 0.97/1.00/1.00/1.00 | 1.00/1.00/1.00/1.00 | 1.00/1.00/1.00/1.00 |
| fallback | 0.00/0.00/0.00/0.00 | 0.00/0.00/0.00/0.00 | 1.00/1.00/1.00/1.00 |
| hoverflow | 0.00/0.00/0.00/0.00 | 0.00/0.00/0.00/0.00 | 1.00/1.00/1.00/1.00 |

False-positive rate on clean and benign pages

| perturbation | n | axe violation | axe incomplete | vtcheck contrast |
|---|---|---|---|---|
| aa_recolor | 40 | 0.000 | 0.000 | 0.000 |
| box_overlap | 29 | 0.000 | 0.000 | 0.000 |
| clean | 40 | 0.000 | 0.000 | 0.000 |
| fitting_overflow | 35 | 0.000 | 0.000 | 0.000 |
| stacking | 40 | 0.000 | 0.000 | 0.000 |
| transparent_overlay | 40 | 0.000 | 1.000 | 0.000 |

axe 'incomplete' rate on defective pages: clipped 0.00, contrast 0.00, covered 0.68, fallback 0.00, hoverflow 0.00, missing 0.38, overlap 0.63
