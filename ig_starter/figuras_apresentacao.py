#!/usr/bin/env python3
"""Graficos simplificados para os slides: fonte grande, poucas curvas, uma mensagem por figura.

Usa os dados brutos e os CSVs ja gerados por plot_all.sh (resultados/). Grava figuras/ap-*.png:
    ap-p2-serra.png            cwnd e RTT de uma rodada com q = 100 (90 s)
    ap-p2-bufferbloat.png      RTT medio e vazao para q = 20 e q = 100
    ap-p4-janelas.png          janelas dos dois fluxos Reno e perdas sincronizadas (30 s)
    ap-p4-razoes.png           histograma da razao U_{m+1}/U_m nos ciclos limpos
    ap-p5-escala.png           janela media x perda do Reno, com a lei de Mathis
    ap-comparacao-p2.png       UML x WSL2 (se resultados/comparacao_p2.csv existir)
    ap-p2-serra-ambientes.png  dente de serra nos dois ambientes (se --wsl2 existir)

    python3 figuras_apresentacao.py [--wsl2 ../dados/p2/lcarlos]
"""

from __future__ import annotations

import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ig_metrics import detect_backoffs, load_run  # noqa: E402
from plot_cwnd import load_ping  # noqa: E402

plt.rcParams.update({"font.size": 16, "axes.titlesize": 17, "axes.labelsize": 16, "legend.fontsize": 14,
                     "lines.linewidth": 2.2, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 110})
AZUL, LARANJA, CINZA, VERMELHO = "#1f5fa8", "#e07b16", "#8a8a8a", "#c0392b"
TAM = (12, 5.6)   # 16:9 aproximado, ocupa o slide inteiro


def salva(fig, nome):
    fig.tight_layout()
    fig.savefig(os.path.join("figuras", nome), dpi=110)
    plt.close(fig)
    print("figuras/" + nome)


def serra(run: str, t0: float, dur: float, nome: str) -> None:
    flows, meta = load_run(run)
    df = flows["flow1"]
    ping = load_ping(os.path.join(run, "ping.txt"), float(meta["inicio_epoch"]))
    w = df[(df.t_s >= t0) & (df.t_s <= t0 + dur)]
    p = ping[(ping.t_s >= t0) & (ping.t_s <= t0 + dur)]
    fig, (a, b) = plt.subplots(2, 1, figsize=TAM, sharex=True)
    a.plot(w.t_s - t0, w.cwnd_pkts, color=AZUL)
    a.axhline(102.5, ls="--", color=CINZA)
    a.text(dur, 104, "BDP + q = 102,5", ha="right", va="bottom", color=CINZA, fontsize=14)
    a.set_ylabel("cwnd (pacotes)")
    a.set_ylim(0, 120)
    b.plot(p.t_s - t0, p.rtt_ms, color=LARANJA, lw=1.6)
    b.axhline(20, ls="--", color=CINZA)
    b.text(dur, 30, "RTT de propagação = 20 ms", ha="right", va="bottom", color=CINZA, fontsize=14)
    b.set_ylabel("RTT do ping (ms)")
    b.set_xlabel("tempo (s)")
    b.set_ylim(0, 900)
    a.set_title("1 fluxo Reno, q = 100: a janela enche a fila e o RTT acompanha")
    salva(fig, nome)


def bufferbloat() -> None:
    r = pd.read_csv("resultados/p2_resumo.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=TAM)
    x = np.arange(len(r))
    rot = [f"q = {q}" for q in r.q]
    a.bar(x, r.rtt_media_ms, yerr=r.rtt_media_ms_ic95, color=[AZUL, LARANJA], width=0.6, capsize=6)
    for i, v in enumerate(r.rtt_media_ms):
        a.text(i, v + 15, f"{v:.0f} ms".replace(".", ","), ha="center")
    a.set_xticks(x, rot)
    a.set_ylabel("RTT médio (ms)")
    a.set_title("Atraso: 4,5 vezes maior")
    b.bar(x, r.vazao_mbps, color=[AZUL, LARANJA], width=0.6)
    b.axhline(1.5, ls="--", color=CINZA)
    b.text(1.4, 1.52, "C = 1,5 Mb/s", ha="right", color=CINZA, fontsize=14)
    for i, v in enumerate(r.vazao_mbps):
        b.text(i, v - 0.15, f"{v:.3f}".replace(".", ","), ha="center", color="white")
    b.set_xticks(x, rot)
    b.set_ylim(0, 1.7)
    b.set_ylabel("vazão (Mb/s)")
    b.set_title("Vazão: igual")
    salva(fig, "ap-p2-bufferbloat.png")


def janelas_p4(run: str, t0: float, dur: float) -> None:
    flows, _ = load_run(run)
    ev = pd.read_csv("resultados/p4_eventos.csv")
    cfg, rep = run.rstrip("/").split("/")[-2:]
    ev = ev[(ev.config == cfg) & (ev.rep == rep) & (ev.t >= t0) & (ev.t <= t0 + dur)]
    fig, a = plt.subplots(figsize=TAM)
    for (nome, df), cor in zip(flows.items(), (AZUL, LARANJA)):
        w = df[(df.t_s >= t0) & (df.t_s <= t0 + dur)]
        a.plot(w.t_s - t0, w.cwnd_pkts, color=cor, label=f"fluxo {nome[-1]}")
    for _, e in ev.iterrows():
        sinc = "+" in e.fluxos
        a.axvline(e.t - t0, color=VERMELHO if sinc else CINZA, lw=1.4, ls="-" if sinc else ":")
    a.plot([], [], color=VERMELHO, lw=1.4, label="perda nos dois fluxos")
    a.plot([], [], color=CINZA, lw=1.4, ls=":", label="perda em um só")
    a.set_xlabel("tempo (s)")
    a.set_ylabel("cwnd (pacotes)")
    a.set_ylim(0, 125)
    a.legend(loc="upper center", ncol=4, fontsize=13, framealpha=1, edgecolor="white")
    a.set_title("2 fluxos Reno: as perdas costumam atingir os dois ao mesmo tempo")
    salva(fig, "ap-p4-janelas.png")


def razoes_p4(cfg: str = "reno-n2-B100") -> None:
    c = pd.read_csv("resultados/p4_ciclos.csv")
    c = c[(c.config == cfg) & c.limpo]
    res = pd.read_csv("resultados/p4_resumo.csv").set_index("config").loc[cfg]
    fig, a = plt.subplots(figsize=TAM)
    a.hist(c.razao, bins=np.arange(0.1, 0.70, 0.025), color=AZUL, alpha=0.85)
    a.axvline(0.25, color=VERMELHO, lw=3, label="previsão β² = 0,25")
    a.axvline(res.razao_media, color="black", ls="--", lw=2.4,
              label=f"medido: {res.razao_media:.3f} ± {res.razao_media_ic95:.3f}".replace(".", ","))
    a.set_xlabel("razão por ciclo  $U_{m+1}/U_m$")
    a.set_ylabel("ciclos")
    a.legend(frameon=False)
    a.set_title(f"A injustiça encolhe por β² a cada perda sincronizada ({len(c)} ciclos, 5 rodadas)")
    salva(fig, "ap-p4-razoes.png")


def escala_p5(cc: str = "reno") -> None:
    rod = pd.read_csv("resultados/p5_rodadas.csv")
    rod = rod[rod.cc == cc]
    aj = pd.read_csv("resultados/p5_ajuste.csv").set_index("cc").loc[cc]
    med = rod.groupby("p").w_bar.mean()
    fig, a = plt.subplots(figsize=TAM)
    a.scatter(rod.p, rod.w_bar, s=40, color=AZUL, alpha=0.45, label="cada rodada")
    a.scatter(med.index, med.values, s=140, color=AZUL, zorder=3, label="média por p")
    ps = np.logspace(np.log10(rod.p.min()) - 0.15, np.log10(rod.p.max()) + 0.15, 50)
    a.plot(ps, 1.22 / np.sqrt(ps), "--", color=CINZA, label=r"Mathis: $1{,}22/\sqrt{p}$")
    a.plot(ps, np.exp(aj.intercepto) * ps ** aj.inclinacao, color=VERMELHO,
           label=f"ajuste: inclinação {aj.inclinacao:.3f}, α̂ = {aj.alpha_hat:.2f}".replace(".", ","))
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlabel("probabilidade de perda por pacote p")
    a.set_ylabel("janela média (pacotes)")
    a.legend(frameon=False)
    a.set_title("Reno: janela média cai com 1/√p, como prevê a lei de Mathis (α = 2)")
    salva(fig, "ap-p5-escala.png")


def comparacao() -> None:
    """Diferenca relativa WSL2 - UML de cada metrica (as escalas de q = 20 e q = 100 nao cabem juntas)."""
    caminho = "resultados/comparacao_p2.csv"
    if not os.path.exists(caminho):
        return
    r = pd.read_csv(caminho).set_index(["ambiente", "q"])
    met = [("rtt_media_ms", "RTT médio"), ("fila_media_pkts", "fila média"), ("vazao_mbps", "vazão"),
           ("pico_pkts", "pico da cwnd"), ("vale_sobre_pico", "β medido"), ("periodo_ciclo_s", "duração do dente")]
    fig, a = plt.subplots(figsize=TAM)
    larg = 0.38
    y = np.arange(len(met))
    for k, (q, cor) in enumerate(((20, AZUL), (100, LARANJA))):
        d = [100 * (r.loc[("WSL2", q), c] / r.loc[("UML", q), c] - 1) for c, _ in met]
        a.barh(y + (k - 0.5) * larg, d, height=larg, color=cor, label=f"q = {q}")
        for yi, v in zip(y + (k - 0.5) * larg, d):
            a.text(v + (0.08 if v >= 0 else -0.08), yi, f"{v:+.1f}%".replace(".", ","),
                   va="center", ha="left" if v >= 0 else "right", fontsize=13)
    a.axvline(0, color="black", lw=1)
    a.set_yticks(y, [n for _, n in met])
    a.invert_yaxis()
    a.set_xlim(-3, 3)
    a.set_xlabel("diferença WSL2 em relação ao UML (%)")
    a.legend(frameon=False, loc="lower right")
    a.set_title("Parte 2 nos dois ambientes, mesma análise: diferenças abaixo de 2%")
    salva(fig, "ap-comparacao-p2.png")


def serra_ambientes(uml: str, wsl2: str, dur: float = 90.0) -> None:
    fig, a = plt.subplots(figsize=TAM)
    for run, cor, nome in ((uml, AZUL, "UML"), (wsl2, LARANJA, "WSL2")):
        flows, _ = load_run(run)
        df = flows["flow1"]
        tb, _ = detect_backoffs(df.t_s.to_numpy(), df.cwnd_pkts.to_numpy(float), df.ssthresh_pkts.to_numpy(float))
        t0 = tb[tb > 20][0]          # alinha as duas curvas na primeira perda depois do slow start
        w = df[(df.t_s >= t0 - 2) & (df.t_s <= t0 + dur)]
        a.plot(w.t_s - t0, w.cwnd_pkts, color=cor, label=nome)
    a.set_xlabel("tempo desde a primeira perda (s)")
    a.set_ylabel("cwnd (pacotes)")
    a.set_ylim(0, 120)
    a.legend(frameon=False, loc="upper right", ncol=2)
    a.set_title("q = 100: o mesmo dente de serra nos dois ambientes")
    salva(fig, "ap-p2-serra-ambientes.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wsl2", default="../dados/p2/lcarlos")
    args = ap.parse_args()
    os.makedirs("figuras", exist_ok=True)
    serra("dados/p2/q100/rep1", 20.0, 90.0, "ap-p2-serra.png")
    bufferbloat()
    janelas_p4("dados/p4/reno-n2-B100/rep1", 20.0, 30.0)
    razoes_p4()
    if os.path.exists("resultados/p5_ajuste.csv"):
        escala_p5()
    comparacao()
    if os.path.isdir(os.path.join(args.wsl2, "q100", "rep3")):
        serra_ambientes("dados/p2/q100/rep1", os.path.join(args.wsl2, "q100", "rep3"))


if __name__ == "__main__":
    main()
