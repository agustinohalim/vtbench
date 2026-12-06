# RV3: reasoning VLM judges at dev-calibrated thresholds

Decisive score: `contrast` at the dev threshold, unparsed replies dropped. Proportions with Wilson 95 % CI; zero counts also with the exact Clopper–Pearson upper bound. AUROC CI: 2,000 bootstrap draws, seed 0.

## qwen3-vl-8b-thinking

Dev verdicts 678 (errors 0, unparsed 0); test 1354 (errors 0, unparsed 0); drafts 359: violating 58 (unparsed 0), clean 301 (unparsed 0), errors 0. Undecided by the 10 % rule: no.

### Unparsed replies dropped

Dev contrast threshold (5 % FPR on dev negatives): 4.94066e-324.

- vtbench test, contrast AUROC (95 % CI over base pages): 0.500 (0.500–0.500)
- vtbench test at dev threshold: contrast TPR 0/160 = 0 (Clopper–Pearson upper 0.023; Wilson 0.000–0.023); FPR 0/224 = 0 (Clopper–Pearson upper 0.016; Wilson 0.000–0.017)
- Drafts at dev threshold: catch on violating 0/58 = 0 (Clopper–Pearson upper 0.062; Wilson 0.000–0.062)
  - FPR clean flash-mobile: 0/89 = 0 (Clopper–Pearson upper 0.041; Wilson 0.000–0.041)
  - FPR clean flash-shot: 0/92 = 0 (Clopper–Pearson upper 0.039; Wilson 0.000–0.040)
  - FPR clean pro-spec: 0/120 = 0 (Clopper–Pearson upper 0.030; Wilson 0.000–0.031)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/181 = 0 (Clopper–Pearson upper 0.020; Wilson 0.000–0.021)
  - descriptive `any`: flags on violating 30/58 = 0.517 (Wilson 0.392–0.641); FPR on drafts with no vtcheck or axe-core flag of any kind 103/293 = 0.352 (Wilson 0.299–0.408)
- Drafts at 0.5: catch on violating 0/58 = 0 (Clopper–Pearson upper 0.062; Wilson 0.000–0.062)
  - FPR clean flash-mobile: 0/89 = 0 (Clopper–Pearson upper 0.041; Wilson 0.000–0.041)
  - FPR clean flash-shot: 0/92 = 0 (Clopper–Pearson upper 0.039; Wilson 0.000–0.040)
  - FPR clean pro-spec: 0/120 = 0 (Clopper–Pearson upper 0.030; Wilson 0.000–0.031)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/181 = 0 (Clopper–Pearson upper 0.020; Wilson 0.000–0.021)
  - descriptive `any`: flags on violating 30/58 = 0.517 (Wilson 0.392–0.641); FPR on drafts with no vtcheck or axe-core flag of any kind 101/293 = 0.345 (Wilson 0.293–0.401)
- Drafts, contrast AUROC violating vs clean (95 % CI over references): 0.500 (0.500–0.500)

### Unparsed replies zero

Dev contrast threshold (5 % FPR on dev negatives): 4.94066e-324.

- vtbench test, contrast AUROC (95 % CI over base pages): 0.500 (0.500–0.500)
- vtbench test at dev threshold: contrast TPR 0/160 = 0 (Clopper–Pearson upper 0.023; Wilson 0.000–0.023); FPR 0/224 = 0 (Clopper–Pearson upper 0.016; Wilson 0.000–0.017)
- Drafts at dev threshold: catch on violating 0/58 = 0 (Clopper–Pearson upper 0.062; Wilson 0.000–0.062)
  - FPR clean flash-mobile: 0/89 = 0 (Clopper–Pearson upper 0.041; Wilson 0.000–0.041)
  - FPR clean flash-shot: 0/92 = 0 (Clopper–Pearson upper 0.039; Wilson 0.000–0.040)
  - FPR clean pro-spec: 0/120 = 0 (Clopper–Pearson upper 0.030; Wilson 0.000–0.031)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/181 = 0 (Clopper–Pearson upper 0.020; Wilson 0.000–0.021)
  - descriptive `any`: flags on violating 30/58 = 0.517 (Wilson 0.392–0.641); FPR on drafts with no vtcheck or axe-core flag of any kind 103/293 = 0.352 (Wilson 0.299–0.408)
- Drafts at 0.5: catch on violating 0/58 = 0 (Clopper–Pearson upper 0.062; Wilson 0.000–0.062)
  - FPR clean flash-mobile: 0/89 = 0 (Clopper–Pearson upper 0.041; Wilson 0.000–0.041)
  - FPR clean flash-shot: 0/92 = 0 (Clopper–Pearson upper 0.039; Wilson 0.000–0.040)
  - FPR clean pro-spec: 0/120 = 0 (Clopper–Pearson upper 0.030; Wilson 0.000–0.031)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/181 = 0 (Clopper–Pearson upper 0.020; Wilson 0.000–0.021)
  - descriptive `any`: flags on violating 30/58 = 0.517 (Wilson 0.392–0.641); FPR on drafts with no vtcheck or axe-core flag of any kind 101/293 = 0.345 (Wilson 0.293–0.401)
- Drafts, contrast AUROC violating vs clean (95 % CI over references): 0.500 (0.500–0.500)

## deepseek-v4-flash-openai

Dev verdicts 678 (errors 0, unparsed 7); test 338 (errors 0, unparsed 7); drafts 118: violating 58 (unparsed 0), clean 60 (unparsed 0), errors 0. Undecided by the 10 % rule: no.

### Unparsed replies dropped

Dev contrast threshold (5 % FPR on dev negatives): 4.94066e-324.

- vtbench test, contrast AUROC (95 % CI over base pages): 0.925 (0.887–0.963)
- vtbench test at dev threshold: contrast TPR 34/40 = 0.850 (Wilson 0.709–0.929); FPR 0/57 = 0 (Clopper–Pearson upper 0.063; Wilson 0.000–0.063)
- Drafts at dev threshold: catch on violating 3/58 = 0.052 (Wilson 0.018–0.141)
  - FPR clean flash-mobile: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean flash-shot: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean pro-spec: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/40 = 0 (Clopper–Pearson upper 0.088; Wilson 0.000–0.088)
  - descriptive `any`: flags on violating 8/58 = 0.138 (Wilson 0.072–0.249); FPR on drafts with no vtcheck or axe-core flag of any kind 2/57 = 0.035 (Wilson 0.010–0.119)
- Drafts at 0.5: catch on violating 3/58 = 0.052 (Wilson 0.018–0.141)
  - FPR clean flash-mobile: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean flash-shot: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean pro-spec: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/40 = 0 (Clopper–Pearson upper 0.088; Wilson 0.000–0.088)
  - descriptive `any`: flags on violating 8/58 = 0.138 (Wilson 0.072–0.249); FPR on drafts with no vtcheck or axe-core flag of any kind 2/57 = 0.035 (Wilson 0.010–0.119)
- Drafts, contrast AUROC violating vs clean (95 % CI over references): 0.526 (0.500–0.558)

### Unparsed replies zero

Dev contrast threshold (5 % FPR on dev negatives): 4.94066e-324.

- vtbench test, contrast AUROC (95 % CI over base pages): 0.925 (0.887–0.963)
- vtbench test at dev threshold: contrast TPR 34/40 = 0.850 (Wilson 0.709–0.929); FPR 0/58 = 0 (Clopper–Pearson upper 0.062; Wilson 0.000–0.062)
- Drafts at dev threshold: catch on violating 3/58 = 0.052 (Wilson 0.018–0.141)
  - FPR clean flash-mobile: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean flash-shot: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean pro-spec: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/40 = 0 (Clopper–Pearson upper 0.088; Wilson 0.000–0.088)
  - descriptive `any`: flags on violating 8/58 = 0.138 (Wilson 0.072–0.249); FPR on drafts with no vtcheck or axe-core flag of any kind 2/57 = 0.035 (Wilson 0.010–0.119)
- Drafts at 0.5: catch on violating 3/58 = 0.052 (Wilson 0.018–0.141)
  - FPR clean flash-mobile: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean flash-shot: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean pro-spec: 0/20 = 0 (Clopper–Pearson upper 0.168; Wilson 0.000–0.161)
  - FPR clean screenshot-origin (flash-shot + flash-mobile): 0/40 = 0 (Clopper–Pearson upper 0.088; Wilson 0.000–0.088)
  - descriptive `any`: flags on violating 8/58 = 0.138 (Wilson 0.072–0.249); FPR on drafts with no vtcheck or axe-core flag of any kind 2/57 = 0.035 (Wilson 0.010–0.119)
- Drafts, contrast AUROC violating vs clean (95 % CI over references): 0.526 (0.500–0.558)

