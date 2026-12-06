# Colour drift: reference vs draft, per expected text

Same colour = every RGB channel within 3 of the reference. Violation = draft contrast < 4.5:1.

| setting | drafts | texts | ref < 4.5 | draft < 4.5 | drafts with a violation | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|
| qwen-shot | 118 | 2786 | 0 | 391 | 68 | 0.047 | 0.297 | 1.061 (0.402–1.836) |
| qwen-shotpal | 119 | 2793 | 0 | 165 | 41 | 0.430 | 0.707 | 1.0 (0.428–1.817) |

Cause of each violating text (luminance change relative to the reference):

- qwen-shot: {'text colour moved': 142, 'both moved': 145, 'background moved': 104}
- qwen-shotpal: {'both moved': 43, 'text colour moved': 101, 'background moved': 21}
