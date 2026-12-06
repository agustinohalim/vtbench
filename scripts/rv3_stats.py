"""Proportion and AUROC intervals for the RV3 judge report (Hasil_TeksTampak_6)."""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np
from scipy.stats import beta
from sklearn.metrics import roc_auc_score

BOOT = 2000
Z = 1.959964


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    centre = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def clopper_upper(n: int) -> float:
    return float(beta.ppf(0.975, 1, n)) if n else float("nan")


def rate(k: int, n: int) -> str:
    if n == 0:
        return "— (n = 0)"
    if k == 0:
        return f"0/{n} = 0 (Clopper–Pearson upper {clopper_upper(n):.3f}; Wilson 0.000–{wilson(0, n)[1]:.3f})"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.3f} (Wilson {lo:.3f}–{hi:.3f})"


def auroc_ci(rows: list[tuple[object, int, float]]) -> str:
    """rows: (group, label, score); the bootstrap resamples whole groups."""
    y = np.array([r[1] for r in rows])
    s = np.array([r[2] for r in rows])
    if not 0 < y.sum() < len(y):
        return "—"
    groups = defaultdict(list)
    for i, (group, _, _) in enumerate(rows):
        groups[group].append(i)
    members = list(groups.values())
    rng = np.random.default_rng(0)
    draws = []
    for _ in range(BOOT):
        idx = np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))])
        if 0 < y[idx].sum() < len(idx):
            draws.append(roc_auc_score(y[idx], s[idx]))
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return f"{roc_auc_score(y, s):.3f} ({lo:.3f}–{hi:.3f})"
