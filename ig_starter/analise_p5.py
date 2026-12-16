#!/usr/bin/env python3
"""Analise da Parte 5: lei de escala janela x perda, w_bar ~ p^(-1/alpha).

Le dados/p5/<cc>-p<p>/rep<k>/ (um fluxo, perda aleatoria no gargalo) e grava:
    resultados/p5_rodadas.csv   janela media, eventos de perda, vazao por rodada
    resultados/p5_ajuste.csv    inclinacao, alpha_hat e IC 95% por algoritmo
    figuras/p5-scaling.png      log w_bar x log p, barras de erro, reta ajustada e Mathis

    python3 analise_p5.py [--dados dados/p5] [--warmup 20]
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
from scipy import stats  # noqa: E402

from estatistica import ic95  # noqa: E402
from ig_metrics import detect_backoffs, load_run, throughput_mbps  # noqa: E402

ALPHA_TEORICO = {"reno": 2.0, "cubic": 4.0 / 3.0, "scalable": 1.0}


def ajuste(logp: np.ndarray, logw: np.ndarray) -> dict:
    """Minimos quadrados de log w contra log p; IC 95% da inclinacao com t de Student."""
    r = stats.linregress(logp, logw)
    tcrit = stats.t.ppf(0.975, logp.size - 2)
    lo, hi = r.slope - tcrit * r.stderr, r.slope + tcrit * r.stderr
    return {"inclinacao": r.slope, "inclinacao_lo": lo, "inclinacao_hi": hi,
            "intercepto": r.intercept, "r2": r.rvalue ** 2,
            "alpha_hat": -1.0 / r.slope, "alpha_lo": -1.0 / lo, "alpha_hi": -1.0 / hi}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", default="dados/p5")
    ap.add_argument("--warmup", type=float, default=20.0)
    args = ap.parse_args()
    os.makedirs("resultados", exist_ok=True)
    os.makedirs("figuras", exist_ok=True)

    linhas = []
    for run in sorted(glob.glob(os.path.join(args.dados, "*", "rep*"))):
        if not os.path.exists(os.path.join(run, "metadata.json")):
            continue
        flows, meta = load_run(run)
        df = flows["flow1"]
        a = meta["args"]
        p = a["loss"] / 100.0
        d = df[df["t_s"] >= args.warmup]
        tb, tto = detect_backoffs(df["t_s"], df["cwnd_pkts"], df["ssthresh_pkts"])
        rtt_s = float(meta["rtt_prop_ms_por_fluxo"][0]) / 1e3
        dur = d["t_s"].iloc[-1] - d["t_s"].iloc[0]
        linhas.append({
            "rodada": run, "cc": meta["cc_por_fluxo"][0], "p": p,
            "w_bar": d["cwnd_pkts"].mean(), "w_desvio": d["cwnd_pkts"].std(),
            "reducoes": int((tb >= args.warmup).sum()), "timeouts": int((tto >= args.warmup).sum()),
            "duracao_s": dur, "rtts_medidos": dur / (d["srtt_ms"].mean() / 1e3),
            "rtts_propagacao": dur / rtt_s,
            "srtt_medio_ms": d["srtt_ms"].mean(),
            "vazao_mbps": throughput_mbps(df, t_from=args.warmup),
            "mathis_pkts": 1.22 / np.sqrt(p),
            "load_fim": meta.get("loadavg_fim", [np.nan])[0],
        })
    rod = pd.DataFrame(linhas).sort_values(["cc", "p", "rodada"])
    rod.to_csv("resultados/p5_rodadas.csv", index=False, float_format="%.5g")

    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    ajustes = []
    cores = {"reno": "tab:blue", "cubic": "tab:orange", "scalable": "tab:green"}
    for cc, g in rod.groupby("cc"):
        pts = []
        for p, gp in g.groupby("p"):
            m, h = ic95(gp["w_bar"])
            pts.append((p, m, h, len(gp), gp["reducoes"].mean()))
        pts = np.array(pts)
        aj = ajuste(np.log(g["p"].to_numpy()), np.log(g["w_bar"].to_numpy()))
        aj.update({"cc": cc, "rodadas": len(g), "alpha_teorico": ALPHA_TEORICO.get(cc, np.nan)})
        ajustes.append(aj)
        cor = cores.get(cc, None)
        ax.errorbar(pts[:, 0], pts[:, 1], yerr=np.nan_to_num(pts[:, 2]), fmt="o", color=cor,
                    capsize=3, label=f"{cc} medido (média e IC 95%)")
        ps = np.logspace(np.log10(g["p"].min()) - 0.2, np.log10(g["p"].max()) + 0.2, 50)
        ax.plot(ps, np.exp(aj["intercepto"]) * ps ** aj["inclinacao"], "-", color=cor, lw=1,
                label=f"{cc} ajuste: inclinação {aj['inclinacao']:.3f}, "
                      rf"$\hat\alpha$ = {aj['alpha_hat']:.2f}")
    ps = np.logspace(-4, -1.4, 50)
    ax.plot(ps, 1.22 / np.sqrt(ps), "k--", lw=1, label=r"Mathis: $1{,}22/\sqrt{p}$ (inclinação $-1/2$)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("probabilidade de perda por pacote p")
    ax.set_ylabel(r"janela média $\bar w$ (pacotes)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig("figuras/p5-scaling.png", dpi=150)
    aj = pd.DataFrame(ajustes)
    aj.to_csv("resultados/p5_ajuste.csv", index=False, float_format="%.5g")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(rod.drop(columns=["rodada"]).to_string(index=False))
        print(aj.to_string(index=False))
    print("gravado figuras/p5-scaling.png")


if __name__ == "__main__":
    main()
