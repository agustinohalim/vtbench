# RV1–RV2: drafts with a text below 4.5:1

Share = drafts with a violation / measured drafts, 95 % CI bootstrap over references. Differences paired by reference.

## vtcheck, 4.5:1, alignment 0.8

| setting | measured drafts | lost | with a violation | share (95 % CI) |
|---|---|---|---|---|
| flash-mobile | 120 | 0 | 31 | 0.258 (0.175–0.342) |
| flash-shot | 119 | 1 | 25 | 0.210 (0.134–0.288) |
| flash-shotpal | 114 | 6 | 1 | 0.009 (0.000–0.027) |
| flash-spec | 120 | 0 | 2 | 0.017 (0.000–0.050) |
| flash-specnohex | 120 | 0 | 42 | 0.350 (0.250–0.450) |
| pro-spec | 120 | 0 | 0 | 0 (Clopper–Pearson upper over 60 references 0.060) |
| qwen-shot | 118 | 2 | 68 | 0.576 (0.483–0.672) |
| qwen-shotpal | 119 | 1 | 41 | 0.345 (0.256–0.437) |
| qwenbf-shot | 119 | 1 | 81 | 0.681 (0.583–0.767) |
| qwenbf-shotpal | 119 | 1 | 20 | 0.168 (0.101–0.237) |
| qwenbf-spec | 120 | 0 | 39 | 0.325 (0.242–0.417) |
| qwenbf-specnohex | 120 | 0 | 68 | 0.567 (0.467–0.667) |

Protocol differences:

- RV1: flash-shot − flash-specnohex: -0.140 (-0.264 to -0.017; below 0; 60 references)
- RV1 descriptive: flash-shotpal − flash-spec: -0.008 (-0.050 to +0.026; contains 0; 60 references)
- RV1 descriptive: flash-shot − flash-spec: +0.193 (+0.117 to +0.274; above 0; 60 references)
- RV1 descriptive: flash-mobile − flash-shot: +0.048 (-0.040 to +0.128; contains 0; 60 references)
- RV2 (i): qwenbf-shotpal − flash-shotpal: +0.159 (+0.092 to +0.233; above 0; 60 references)
- RV2 (ii): qwenbf-shotpal − qwenbf-spec: -0.157 (-0.274 to -0.042; below 0; 60 references)
- RV2 (iii): qwenbf-shot − qwenbf-shotpal: +0.513 (+0.396 to +0.624; above 0; 60 references)
- RV2 (iv): qwenbf-shot − qwenbf-specnohex: +0.114 (+0.000 to +0.231; contains 0; 60 references)

