# Colour drift: reference vs draft, per expected text

Same colour = every RGB channel within 3 of the reference. Violation = draft contrast < 4.5:1.

| setting | drafts | texts | ref < 4.5 | draft < 4.5 | drafts with a violation | text colour same | background same | contrast ratio draft/ref, median (p10–p90) |
|---|---|---|---|---|---|---|---|---|
| flash-mobile | 120 | 3217 | 0 | 123 | 31 | 0.073 | 0.483 | 0.984 (0.707–1.253) |
| flash-shot | 119 | 3164 | 0 | 87 | 25 | 0.103 | 0.425 | 0.996 (0.731–1.234) |
| pro-spec | 120 | 3222 | 0 | 0 | 0 | 0.935 | 0.804 | 1.0 (0.853–1.06) |

Cause of each violating text (luminance change relative to the reference):

- flash-mobile: {'both moved': 28, 'text colour moved': 88, 'background moved': 7}
- flash-shot: {'text colour moved': 49, 'both moved': 33, 'background moved': 5}
- pro-spec: no violations
