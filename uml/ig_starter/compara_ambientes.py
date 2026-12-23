#!/usr/bin/env python3
"""Compara a Parte 2 medida em dois ambientes com a MESMA analise (analise_p2.analisa_rodada).

Ambiente A: Mininet dentro do kernel UML (dados/p2/q<q>/rep<k>, deste repositorio).
Ambiente B: Mininet no WSL2 (dados do Carlos, branch parte2/lcarlos, em dados/p2/lcarlos/
na raiz do repositorio). As rodadas q100/rep1 e q100/rep2 do WSL2 foram feitas antes da
correcao do relogio (systemd-timesyncd x Hyper-V, ver DIFICULDADES.md) e ficam marcadas
como invalidas por padrao.

Grava:
    resultados/comparacao_p2_rodadas.csv   uma linha por rodada e ambiente
    resultados/comparacao_p2.csv           media por ambiente e buffer (so rodadas validas)

    python3 compara_ambientes.py [--uml dados/p2] [--wsl2 ../dados/p2/lcarlos]
"""

from __future__ import annotations

import argparse
import glob
import os

import pandas as pd

from analise_p2 import analisa_rodada

COLUNAS = ["rtt_media_ms", "rtt_desvio_ms", "fila_media_pkts", "vazao_mbps", "pico_pkts",
           "vale_pkts", "vale_sobre_pico", "periodo_ciclo_s", "inclinacao_ms_por_pkt", "rtt_max_ms"]


def rodadas(base: str, ambiente: str, invalidas: set[str], warmup: float) -> list[dict]:
    linhas = []
    for run in sorted(glob.glob(os.path.join(base, "q*", "rep*"))):
        if not os.path.exists(os.path.join(run, "metadata.json")):
            continue
        linha, _ = analisa_rodada(run, warmup)
        rel = os.path.relpath(run, base)
        linha.update(ambiente=ambiente, rodada=rel, valida=rel not in invalidas)
        linhas.append(linha)
    return linhas


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uml", default="dados/p2")
    ap.add_argument("--wsl2", default="../dados/p2/lcarlos")
    ap.add_argument("--invalidas-wsl2", default="q100/rep1,q100/rep2")
    ap.add_argument("--warmup", type=float, default=20.0)
    args = ap.parse_args()
    if not os.path.isdir(args.wsl2):
        raise SystemExit(f"sem dados do WSL2 em {args.wsl2} (traga a branch parte2/lcarlos)")
    os.makedirs("resultados", exist_ok=True)

    linhas = rodadas(args.uml, "UML", set(), args.warmup)
    linhas += rodadas(args.wsl2, "WSL2", set(filter(None, args.invalidas_wsl2.split(","))), args.warmup)
    rod = pd.DataFrame(linhas)
    rod[["ambiente", "rodada", "valida", "q"] + COLUNAS].to_csv(
        "resultados/comparacao_p2_rodadas.csv", index=False, float_format="%.4f")

    ok = rod[rod["valida"]]
    res = ok.groupby(["ambiente", "q"])[COLUNAS].mean()
    res.insert(0, "rodadas", ok.groupby(["ambiente", "q"]).size())
    res.to_csv("resultados/comparacao_p2.csv", float_format="%.4f")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(res.round(3))


if __name__ == "__main__":
    main()
