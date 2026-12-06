# Colour drift: reference vs draft, per expected text

Same colour = every RGB channel within 3 of the reference. Violation = draft contrast < 4.5:1.

| setting | drafts | texts | ref < 4.5 | draft < 4.5 | drafts with a violation | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|
| qwen-shot | 119 | 2767 | 0 | 342 | 70 | 0.051 | 0.308 | 1.106 (0.414–1.716) |
| qwen-shotpal | 119 | 2726 | 0 | 181 | 45 | 0.440 | 0.694 | 1.0 (0.424–2.05) |

Cause of each violating text (luminance change relative to the reference):

- qwen-shot: {'both moved': 107, 'text colour moved': 144, 'background moved': 91}
- qwen-shotpal: {'text colour moved': 109, 'both moved': 50, 'background moved': 22}
