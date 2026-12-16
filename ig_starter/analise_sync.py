#!/usr/bin/env python3
"""Bonus B8 e B13: fracao de perdas sincronizadas, s_hat = (m_bar - 1)/(n - 1).

Para cada configuracao em dados/p4/ e cada rodada, agrupa as reducoes de janela em
eventos com janelas Delta de 0,5 a 3 RTTs (RTT = srtt mediano da rodada) e calcula s_hat
com o sync_estimate do ig_metrics.py. Descarta as reducoes ate o fim do slow start do
ultimo fluxo. Grava resultados/sync_s_vs_delta.csv e figuras/b13-s-vs-delta.png.

    python3 analise_sync.py [--dados dados/p4]
"""

from __future__ import annotations

import argparse
import glob
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from estatistica import ic95  # noqa: E402
from ig_metrics import backoffs_of_run, load_run, sync_estimate  # noqa: E402

FATORES = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", default="dados/p4")
    args = ap.parse_args()
    os.makedirs("resultados", exist_ok=True)
    os.makedirs("figuras", exist_ok=True)

    linhas = []
    for run in sorted(glob.glob(os.path.join(args.dados, "*", "rep*"))):
        if not os.path.exists(os.path.join(run, "metadata.json")):
            continue
        flows, meta = load_run(run)
        n = len(flows)
        b = backoffs_of_run(flows)
        primeira = [min(t for t, f in b if f == nm) for nm in flows if any(f == nm for _, f in b)]
        t_ss = max(primeira) if len(primeira) == n else np.inf
        b = [(t, f) for t, f in b if t > t_ss + 1e-9]
        srtt = pd.concat([df["srtt_ms"] for df in flows.values()]).median() / 1e3
        for k in FATORES:
            s, m = sync_estimate(b, n, k * srtt)
            linhas.append({"config": os.path.basename(os.path.dirname(run)), "rep": os.path.basename(run),
                           "n": n, "srtt_s": srtt, "fator_rtt": k, "delta_s": k * srtt,
                           "m_bar": m, "s_hat": s, "reducoes": len(b)})
    df = pd.DataFrame(linhas)
    resumo = []
    for (config, k), g in df.groupby(["config", "fator_rtt"]):
        mm, h = ic95(g["s_hat"])
        resumo.append({"config": config, "fator_rtt": k, "s_hat": mm, "s_hat_ic95": h, "rodadas": len(g)})
    res = pd.DataFrame(resumo)
    df.to_csv("resultados/sync_rodadas.csv", index=False, float_format="%.5g")
    res.to_csv("resultados/sync_s_vs_delta.csv", index=False, float_format="%.5g")
    print(res.pivot(index="config", columns="fator_rtt", values="s_hat").round(3).to_string())

    fig, ax = plt.subplots(figsize=(6, 4))
    for config, g in res.groupby("config"):
        ax.errorbar(g["fator_rtt"], g["s_hat"], yerr=np.nan_to_num(g["s_hat_ic95"]), marker="o",
                    capsize=3, label=config)
    ax.set_xlabel(r"janela de agrupamento $\Delta$ (em RTTs)")
    ax.set_ylabel(r"$\hat s = (\bar m - 1)/(n - 1)$")
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig("figuras/b13-s-vs-delta.png", dpi=150)
    print("gravado figuras/b13-s-vs-delta.png")


if __name__ == "__main__":
    main()
