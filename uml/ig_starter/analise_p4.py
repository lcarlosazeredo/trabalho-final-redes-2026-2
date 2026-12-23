#!/usr/bin/env python3
"""Analise da Parte 4: decomposicao pitagorica U + I = D_IS e contracao por ciclo.

Para cada rodada em dados/p4/<config>/rep<k>/ (por exemplo reno-n2-B100):
  * alinha as cwnd dos fluxos numa grade de 10 ms e calcula U(t), I(t), D_IS(t)
    com mu = 1 e c = BDP + B (pacotes); confere a identidade D = U + I;
  * detecta as reducoes de janela (mudancas de ssthresh) e agrupa em eventos de perda
    (reducoes a menos de delta segundos, delta ~ 1 RTT medio);
  * para cada evento compara U imediatamente antes e imediatamente depois da reducao
    multiplicativa (depois = ssthresh novo dos fluxos que reduziram, cwnd dos outros);
  * calcula a razao U_{m+1}/U_m entre estados logo antes de perdas consecutivas, so nos
    ciclos "limpos": todos os fluxos fora do slow start e U acima do piso de ruido.

Grava resultados/p4_*.csv e, para a primeira rodada de cada configuracao, as figuras
figuras/p4-cwnd-<config>.png e figuras/p4-decomp-<config>.png.

    python3 analise_p4.py [--dados dados/p4] [--config reno-n2-B100 ...]
"""

from __future__ import annotations

import argparse
import glob
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from estatistica import ic95  # noqa: E402
from ig_metrics import (aligned, backoffs_of_run, decompose_series, group_events,  # noqa: E402
                        load_run, throughput_mbps, unfairness)

MTU_BITS = 1500 * 8
BETA = {"reno": 0.5, "cubic": 0.7}


def capacidade(meta: dict) -> float:
    a = meta["args"]
    rtt = float(meta["rtt_prop_ms_por_fluxo"][0])
    return a["bw"] * 1e6 * rtt / 1e3 / MTU_BITS + a["buffer"]


def eventos_da_rodada(flows, meta, t, X, names, delta):
    """Uma linha por evento de perda, com U antes/depois e quantos fluxos reduziram."""
    n = len(names)
    _, SS, _ = aligned(flows, "ssthresh_pkts")
    backoffs = backoffs_of_run(flows)
    # fim do slow start: primeira reducao do ultimo fluxo a sair dele
    primeira = {f: min(tb for tb, g in backoffs if g == f) for f in names
                if any(g == f for _, g in backoffs)}
    t_ss = max(primeira.values()) if len(primeira) == n else np.inf
    linhas = []
    for ev in group_events(backoffs, delta):
        t_ev = ev[0][0]
        k0 = np.searchsorted(t, t_ev - 0.015) - 1   # ultima amostra antes da reducao
        if k0 < 0:
            continue
        x_antes = X[k0].copy()
        if np.any(~np.isfinite(x_antes)) or np.any(x_antes <= 0):
            continue
        atingidos = sorted({f for _, f in ev})
        x_depois = x_antes.copy()
        k1 = min(t.size - 1, np.searchsorted(t, ev[-1][0] + 0.015))
        for f in atingidos:
            j = names.index(f)
            x_depois[j] = SS[k1, j]  # alvo da reducao multiplicativa
        if np.any(~np.isfinite(x_depois)) or np.any(x_depois <= 0):
            continue
        linhas.append({
            "t": t_ev, "m": len(atingidos), "fluxos": "+".join(atingidos),
            "limpo_ss": bool(t_ev > t_ss + 1e-9),
            "soma_antes": float(x_antes.sum()),
            "U_antes": unfairness(x_antes, np.ones(n)),
            "U_depois": unfairness(x_depois, np.ones(n)),
            **{f"x{j + 1}_antes": float(x_antes[j]) for j in range(n)},
        })
    return pd.DataFrame(linhas), t_ss


def ciclos(ev: pd.DataFrame, piso: float, n: int, fator: float) -> pd.DataFrame:
    """Razoes U_{m+1}/U_m entre eventos consecutivos fora do slow start.

    A previsao U_{m+1}/U_m = beta^2 vale para perdas sincronizadas: entre os dois estados
    vem a reducao do evento m (todos os fluxos) e o aumento aditivo. Um ciclo e "limpo"
    se o evento m atingiu todos os fluxos e U_m e U_{m+1} estao acima de fator x piso,
    o piso de ruido da cwnd inteira, (2 w_bar)^-2.
    """
    e = ev[ev["limpo_ss"]].reset_index(drop=True)
    linhas = []
    for k in range(len(e) - 1):
        u0, u1 = e.loc[k, "U_antes"], e.loc[k + 1, "U_antes"]
        sinc = bool(e.loc[k, "m"] == n)
        acima = bool(u0 > fator * piso and u1 > fator * piso)
        linhas.append({"t": e.loc[k, "t"], "U_m": u0, "U_m1": u1,
                       "razao": u1 / u0 if u0 > 0 else np.nan,
                       "m_evento": int(e.loc[k, "m"]), "sincronizado": sinc,
                       "acima_do_piso": acima, "limpo": sinc and acima})
    return pd.DataFrame(linhas)


def figuras(config, t, X, names, dec, ev, c, meta):
    cc = meta["cc_por_fluxo"][0]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for j, nm in enumerate(names):
        ax.plot(t, X[:, j], lw=0.8, label=f"fluxo {j + 1} ({cc})")
    ax.plot(t, np.nansum(X, axis=1), color="0.55", lw=0.6, label="soma")
    ax.axhline(c, color="k", ls="--", lw=0.8, label=f"c = BDP + B = {c:.0f}")
    for _, r in ev.iterrows():
        ax.axvline(r["t"], color="tab:red" if r["m"] > 1 else "0.7", lw=0.5, alpha=0.7, zorder=0)
    ax.set_xlabel("tempo (s)")
    ax.set_ylabel("cwnd (pacotes)")
    ax.set_title(f"{config}: linhas verticais = eventos de perda (vermelho: todos os fluxos reduziram)",
                 fontsize=9)
    ax.legend(loc="upper left", fontsize=8, ncol=4)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(f"figuras/p4-cwnd-{config}.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.semilogy(t, dec["D"], color="k", lw=0.9, label=r"$D_{IS}(x\|x^\star)$")
    ax.semilogy(t, dec["I"], color="tab:orange", lw=0.7, label="I (ineficiência)")
    ax.semilogy(t, dec["U"], color="tab:blue", lw=0.9, label="U (injustiça)")
    ax.set_ylim(1e-5, 10)
    ax.set_xlabel("tempo (s)")
    ax.set_ylabel("valor (escala log)")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.3, which="both")
    ax.set_title(f"{config}: decomposição pitagórica, c = {c:.1f} pacotes", fontsize=9)
    fig.tight_layout()
    fig.savefig(f"figuras/p4-decomp-{config}.png", dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", default="dados/p4")
    ap.add_argument("--config", nargs="*", help="configuracoes (padrao: todas em --dados)")
    ap.add_argument("--delta", type=float, default=None,
                    help="janela de agrupamento em s (padrao: 2 x srtt mediano da rodada)")
    ap.add_argument("--piso-fator", type=float, default=10.0,
                    help="ciclo limpo exige U > fator x (2 w_bar)^-2 (padrao 10)")
    args = ap.parse_args()
    os.makedirs("resultados", exist_ok=True)
    os.makedirs("figuras", exist_ok=True)
    configs = args.config or sorted(os.path.basename(p) for p in glob.glob(os.path.join(args.dados, "*")))

    rod_linhas, todos_ev, todos_ci = [], [], []
    for config in configs:
        runs = sorted(glob.glob(os.path.join(args.dados, config, "rep*")),
                      key=lambda p: int(re.sub(r"\D", "", os.path.basename(p))))
        for run in runs:
            if not os.path.exists(os.path.join(run, "metadata.json")):
                continue
            flows, meta = load_run(run)
            n = len(flows)
            c = capacidade(meta)
            t, X, names = aligned(flows, "cwnd_pkts")
            dec = decompose_series(X, np.ones(n), c)
            ok = np.isfinite(dec["D"])
            erro_id = float(np.nanmax(np.abs(dec["D"][ok] - dec["U"][ok] - dec["I"][ok])))
            # as reducoes de um mesmo evento chegam espalhadas por ate ~1,3 RTT (cada fluxo
            # so detecta a perda com os dupacks, e as perdas da rajada nao sao simultaneas);
            # entre eventos diferentes ha segundos. 2 RTTs separa bem os dois casos.
            srtt = pd.concat([df["srtt_ms"] for df in flows.values()]).median() / 1e3
            delta = args.delta if args.delta else 2.0 * srtt
            ev, t_ss = eventos_da_rodada(flows, meta, t, X, names, delta)
            w_bar = float(np.nanmean(X[t > t_ss])) if np.isfinite(t_ss) else np.nan
            piso = (1.0 / (2.0 * w_bar)) ** 2
            ci = ciclos(ev, piso, n, args.piso_fator) if len(ev) else pd.DataFrame()
            rep = os.path.basename(run)
            if rep == os.path.basename(runs[0]):
                figuras(config, t, X, names, dec, ev, c, meta)
            depois_ss = ev[ev["limpo_ss"]] if len(ev) else ev
            # previsao (i): so faz sentido comparar U antes/depois longe do piso de ruido
            medivel = depois_ss[depois_ss["U_antes"] > args.piso_fator * piso] if len(ev) else ev
            md = medivel[medivel["m"] == n] if len(ev) else ev
            md1 = medivel[medivel["m"] < n] if len(ev) else ev
            limpos = ci[ci["limpo"]] if len(ci) else ci
            t_end = max(df["t_s"].max() for df in flows.values())
            linha = {
                "config": config, "rep": rep, "n": n, "cc": meta["cc_por_fluxo"][0], "c_pkts": c,
                "delta_s": delta, "erro_identidade": erro_id, "eventos": len(ev),
                "eventos_pos_ss": len(depois_ss),
                "frac_eventos_todos": float((depois_ss["m"] == n).mean()) if len(depois_ss) else np.nan,
                "eventos_todos_medivel": len(md), "eventos_parciais_medivel": len(md1),
                "dU_rel_todos_mediana": float(np.median(np.abs(md["U_depois"] / md["U_antes"] - 1)))
                if len(md) else np.nan,
                "Udep_sobre_Uant_parcial_mediana": float(np.median(md1["U_depois"] / md1["U_antes"]))
                if len(md1) else np.nan,
                "soma_antes_media": float(depois_ss["soma_antes"].mean()) if len(depois_ss) else np.nan,
                "w_bar": w_bar, "piso_U": piso, "ciclos_limpos": len(limpos),
                "razao_media": float(limpos["razao"].mean()) if len(limpos) else np.nan,
                "razao_geom": float(np.exp(np.log(limpos["razao"]).mean())) if len(limpos) else np.nan,
                "vazao_total_mbps": sum(throughput_mbps(df, t_from=t_ss if np.isfinite(t_ss) else 0,
                                                        t_to=t_end - 1) for df in flows.values()),
                "load_fim": meta.get("loadavg_fim", [np.nan])[0],
            }
            rod_linhas.append(linha)
            if len(ev):
                todos_ev.append(ev.assign(config=config, rep=rep))
            if len(ci):
                todos_ci.append(ci.assign(config=config, rep=rep))
            print(f"{config}/{rep}: eventos={len(ev)} ciclos limpos={len(limpos)} "
                  f"razao media={linha['razao_media']:.3f} erro identidade={erro_id:.1e}")

    rod = pd.DataFrame(rod_linhas)
    rod.to_csv("resultados/p4_rodadas.csv", index=False, float_format="%.5g")
    if todos_ev:
        pd.concat(todos_ev).to_csv("resultados/p4_eventos.csv", index=False, float_format="%.6g")
    if todos_ci:
        pd.concat(todos_ci).to_csv("resultados/p4_ciclos.csv", index=False, float_format="%.6g")

    resumo = []
    for config, g in rod.groupby("config"):
        m, h = ic95(g["razao_media"])
        mg, hg = ic95(g["razao_geom"])
        beta = BETA.get(g["cc"].iloc[0], np.nan)
        resumo.append({"config": config, "rodadas": len(g), "ciclos_limpos_total": int(g["ciclos_limpos"].sum()),
                       "razao_media": m, "razao_media_ic95": h, "razao_geom": mg, "razao_geom_ic95": hg,
                       "previsao_beta2": beta ** 2,
                       "frac_eventos_todos": g["frac_eventos_todos"].mean(),
                       "dU_rel_todos_mediana": g["dU_rel_todos_mediana"].mean(),
                       "Udep_sobre_Uant_parcial_mediana": g["Udep_sobre_Uant_parcial_mediana"].mean(),
                       "eventos_todos_medivel": int(g["eventos_todos_medivel"].sum()),
                       "eventos_parciais_medivel": int(g["eventos_parciais_medivel"].sum()),
                       "soma_antes_media": g["soma_antes_media"].mean(), "c_pkts": g["c_pkts"].iloc[0],
                       "vazao_total_mbps": g["vazao_total_mbps"].mean(),
                       "erro_identidade_max": g["erro_identidade"].max()})
    res = pd.DataFrame(resumo)
    res.to_csv("resultados/p4_resumo.csv", index=False, float_format="%.5g")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(res.T.to_string())

    # razoes por ciclo nos ciclos limpos, por rodada, com a previsao beta^2
    if todos_ci:
        c_all = pd.concat(todos_ci)
        for config, g in c_all[c_all["limpo"]].groupby("config"):
            beta = BETA.get(rod[rod["config"] == config]["cc"].iloc[0], np.nan)
            fig, ax = plt.subplots(figsize=(6, 3.6))
            reps = sorted(g["rep"].unique(), key=lambda r: int(re.sub(r"\D", "", r)))
            for k, rp in enumerate(reps):
                v = g[g["rep"] == rp]["razao"]
                ax.plot(np.full(v.size, k + 1) + np.linspace(-0.15, 0.15, v.size), v, "o", ms=4, alpha=0.6)
                ax.plot([k + 0.7, k + 1.3], [v.mean()] * 2, "k-", lw=1.5)
            ax.axhline(beta ** 2, color="tab:red", ls="--", lw=1, label=rf"$\beta^2$ = {beta ** 2:.2f}")
            ax.set_xticks(range(1, len(reps) + 1), reps)
            ax.set_ylabel(r"$U_{m+1}/U_m$ (ciclos limpos)")
            ax.set_yscale("log")
            ax.grid(alpha=0.3, which="both")
            ax.legend(fontsize=8)
            ax.set_title(f"{config}: traço preto = média da rodada", fontsize=9)
            fig.tight_layout()
            fig.savefig(f"figuras/p4-razoes-{config}.png", dpi=150)
            plt.close(fig)

    # U antes x depois de cada evento (todas as rodadas de cada configuracao)
    if todos_ev:
        e = pd.concat(todos_ev)
        e = e[e["limpo_ss"]]
        for config, g in e.groupby("config"):
            fig, ax = plt.subplots(figsize=(5, 4.5))
            n = int(rod[rod["config"] == config]["n"].iloc[0])
            for m, gm in g.groupby("m"):
                lab = "todos os fluxos reduziram" if m == n else f"{m} de {n} fluxos reduziram"
                ax.loglog(gm["U_antes"], gm["U_depois"], "o", ms=3, alpha=0.6, label=lab)
            lo = max(1e-6, min(g["U_antes"].min(), g["U_depois"].min()))
            hi = max(g["U_antes"].max(), g["U_depois"].max())
            ax.plot([lo, hi], [lo, hi], "k--", lw=0.8, label="U depois = U antes")
            ax.set_xlabel("U imediatamente antes da redução")
            ax.set_ylabel("U imediatamente depois")
            ax.legend(fontsize=8)
            ax.grid(alpha=0.3, which="both")
            ax.set_title(config, fontsize=9)
            fig.tight_layout()
            fig.savefig(f"figuras/p4-U-antes-depois-{config}.png", dpi=150)
            plt.close(fig)


if __name__ == "__main__":
    main()
