"""Pequenas funcoes estatisticas usadas nas analises (IC de 95% com t de Student)."""

from __future__ import annotations

import numpy as np
from scipy import stats


def ic95(valores) -> tuple[float, float]:
    """Media e meia-largura do IC de 95% (t de Student). Com 1 valor, meia-largura = nan."""
    v = np.asarray(valores, float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return float("nan"), float("nan")
    if v.size == 1:
        return float(v[0]), float("nan")
    h = stats.t.ppf(0.975, v.size - 1) * v.std(ddof=1) / np.sqrt(v.size)
    return float(v.mean()), float(h)
