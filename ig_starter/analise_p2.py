#!/usr/bin/env python3
"""Analise da Parte 2 (bufferbloat): RTT do ping, fila, dente de serra e vazao.

Le dados/p2/q<q>/rep<k>/ e grava:
    resultados/p2_rodadas.csv   uma linha por rodada
    resultados/p2_resumo.csv    media e IC 95% por buffer
    figuras/p2-rtt-fila.png     RTT do ping contra ocupacao da fila (todas as rodadas)

    python3 analise_p2.py [--dados dados/p2] [--warmup 20]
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

from ig_metrics import detect_backoffs, load_run, throughput_mbps  # noqa: E402
from plot_cwnd import load_ping  # noqa: E402

MTU_BITS = 1500 * 8


def ic95(valores) -> tuple[float, float]:
    """Media e meia-largura do IC de 95% (t de Student)."""
    v = np.asarray(valores, float)
    v = v[np.isfinite(v)]
    if v.size < 2:
        return float(v.mean()) if v.size else float("nan"), float("nan")
    h = stats.t.ppf(0.975, v.size - 1) * v.std(ddof=1) / np.sqrt(v.size)
    return float(v.mean()), float(h)


def dente_de_serra(df: pd.DataFrame, warmup: float) -> pd.DataFrame:
    """Pico (cwnd maxima antes de cada reducao) e vale (cwnd minima ate a proxima)."""
    t = df["t_s"].to_numpy()
    cw = df["cwnd_pkts"].to_numpy(float)
    tb, _ = detect_backoffs(t, cw, df["ssthresh_pkts"].to_numpy(float))
    linhas = []
    for k, t_b in enumerate(tb):
        if t_b < warmup:
            continue  # descarta a saida do slow start
        t_next = tb[k + 1] if k + 1 < len(tb) else t[-1]
        antes = cw[(t >= t_b - 1.0) & (t <= t_b)]
        depois = cw[(t > t_b) & (t < t_next)]
        if antes.size and depois.size:
            linhas.append({"t": t_b, "pico": antes.max(), "vale": depois.min()})
    return pd.DataFrame(linhas)


def analisa_rodada(run: str, warmup: float) -> tuple[dict, pd.DataFrame]:
    flows, meta = load_run(run)
    df = flows["flow1"]
    a = meta["args"]
    q, bw, rtt = a["buffer"], a["bw"], meta["rtt_prop_ms_por_fluxo"][0]
    ping = load_ping(os.path.join(run, "ping.txt"), float(meta["inicio_epoch"]))
    fila = pd.read_csv(os.path.join(run, "queue.csv"))
    # so o intervalo com o fluxo ativo: o ping e o monitor da fila seguem por ~1 s depois
    # que o iperf3 termina, com a fila vazia, e puxariam a media e o minimo para 20 ms
    t_fim = df["t_s"].max() - 1.0
    ping = ping[(ping["t_s"] >= warmup) & (ping["t_s"] <= t_fim)]
    fila_w = fila[(fila["t_s"] >= warmup) & (fila["t_s"] <= t_fim)]
    # O ping -D carimba a RESPOSTA; o pacote entrou na fila do gargalo um RTT antes,
    # mais o atraso de propagacao aplicado na saida de h1. A fila que ele encontrou e a
    # amostra imediatamente anterior a esse instante.
    t_fila = ping["t_s"].to_numpy() - ping["rtt_ms"].to_numpy() / 1e3 + rtt / 1e3
    idx = np.searchsorted(fila["t_s"].to_numpy(), t_fila, side="right") - 1
    ok = idx >= 0
    par = pd.DataFrame({"fila": fila["backlog_pkts"].to_numpy()[idx[ok]],
                        "rtt": ping["rtt_ms"].to_numpy()[ok], "q": q})
    inc, intercepto = np.polyfit(par["fila"], par["rtt"], 1)
    ds = dente_de_serra(df, warmup)
    bdp = bw * 1e6 * rtt / 1e3 / MTU_BITS
    linha = {
        "rodada": run, "q": q, "bdp_pkts": bdp,
        "rtt_media_ms": ping["rtt_ms"].mean(), "rtt_desvio_ms": ping["rtt_ms"].std(),
        "rtt_min_ms": ping["rtt_ms"].min(), "rtt_max_ms": ping["rtt_ms"].max(),
        "rtt_previsto_max_ms": rtt + q * MTU_BITS / (bw * 1e3),
        "fila_media_pkts": fila_w["backlog_pkts"].mean(), "fila_max_pkts": fila_w["backlog_pkts"].max(),
        "fila_frac_vazia": float((fila_w["backlog_pkts"] == 0).mean()),
        "descartes": int(fila["dropped"].iloc[-1]),
        "inclinacao_ms_por_pkt": inc, "intercepto_ms": intercepto,
        "vazao_mbps": throughput_mbps(df, t_from=warmup),
        "ciclos": len(ds),
        "periodo_ciclo_s": float(np.diff(ds["t"]).mean()) if len(ds) > 1 else np.nan,
        "pico_pkts": ds["pico"].mean() if len(ds) else np.nan,
        "vale_pkts": ds["vale"].mean() if len(ds) else np.nan,
        "vale_sobre_pico": (ds["vale"] / ds["pico"]).mean() if len(ds) else np.nan,
        "load_fim": meta.get("loadavg_fim", [np.nan])[0],
    }
    return linha, par


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", default="dados/p2")
    ap.add_argument("--warmup", type=float, default=20.0, help="segundos iniciais descartados")
    args = ap.parse_args()
    os.makedirs("resultados", exist_ok=True)
    os.makedirs("figuras", exist_ok=True)

    linhas, pares = [], []
    for run in sorted(glob.glob(os.path.join(args.dados, "q*", "rep*"))):
        if not os.path.exists(os.path.join(run, "metadata.json")):
            continue
        linha, par = analisa_rodada(run, args.warmup)
        linhas.append(linha)
        pares.append(par)
    rod = pd.DataFrame(linhas)
    rod.to_csv("resultados/p2_rodadas.csv", index=False, float_format="%.4f")

    resumo = []
    for q, g in rod.groupby("q"):
        r = {"q": q, "rodadas": len(g)}
        for col in ("rtt_media_ms", "rtt_desvio_ms", "fila_media_pkts", "vazao_mbps", "pico_pkts",
                    "vale_pkts", "vale_sobre_pico", "periodo_ciclo_s", "inclinacao_ms_por_pkt"):
            m, h = ic95(g[col].to_numpy())
            r[col] = m
            r[col + "_ic95"] = h
        r["bdp_mais_q"] = g["bdp_pkts"].iloc[0] + q
        resumo.append(r)
    res = pd.DataFrame(resumo)
    res.to_csv("resultados/p2_resumo.csv", index=False, float_format="%.4f")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(res.T.to_string())

    par = pd.concat(pares)
    fig, ax = plt.subplots(figsize=(6, 4))
    for q, g in par.groupby("q"):
        ax.plot(g["fila"], g["rtt"], ".", ms=2, alpha=0.3, label=f"q = {q}")
    xs = np.linspace(0, par["fila"].max(), 50)
    ax.plot(xs, 20 + 8 * xs, "k--", lw=1, label="20 ms + 8 ms/pacote")
    ax.set_xlabel("ocupação da fila (pacotes)")
    ax.set_ylabel("RTT do ping (ms)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig("figuras/p2-rtt-fila.png", dpi=150)
    print("gravado figuras/p2-rtt-fila.png")


if __name__ == "__main__":
    main()
