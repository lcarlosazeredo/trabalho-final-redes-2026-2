#!/usr/bin/env python3
"""Parte 3 (aquecimento) e bonus B3: confere as contas da Secao 3 com o ig_metrics.py.

    python3 parte3.py            # imprime as tabelas e grava resultados/p3.txt
"""

from __future__ import annotations

import math
import os

import numpy as np

from ig_metrics import inefficiency, itakura_saito, optimum, unfairness


def exercicio_31(out: list[str]) -> None:
    c, mu = 10.0, np.ones(2)
    out.append("== 3.1  exemplo da Secao 3 (c = 10, mu = 1)")
    for x in ([8.0, 2.0], [4.0, 1.0]):
        x = np.asarray(x)
        am, gm = x.mean(), math.sqrt(x.prod())
        u_mao = 2 * math.log(am / gm)
        rho = x.sum() / c
        i_mao = 2 * (rho - math.log(rho) - 1)
        u, i = unfairness(x, mu), inefficiency(x, mu, c)
        d = itakura_saito(x, optimum(mu, c))
        out.append(f"x = {x.tolist()}: AM = {am:g}, GM = {gm:g}, rho = {rho:g}")
        out.append(f"   a mao:       U = {u_mao:.6f}  I = {i_mao:.6f}")
        out.append(f"   ig_metrics:  U = {u:.6f}  I = {i:.6f}  D_IS = {d:.6f}  U+I = {u + i:.6f}")
    rng = np.random.default_rng(1)
    pior = 0.0
    for _ in range(1000):
        x = rng.uniform(0.1, 100, size=rng.integers(2, 6))
        lam = rng.uniform(0.01, 100)
        pior = max(pior, abs(unfairness(lam * x, np.ones(x.size)) - unfairness(x, np.ones(x.size))))
    out.append(f"   U(lambda x) - U(x): maior diferenca em 1000 sorteios = {pior:.1e}")


def exercicio_32(out: list[str]) -> None:
    out.append("\n== 3.2  n = 2, x = (1+u, 1-u):  U = -log(1-u^2) ~ u^2")
    out.append("   u       U            u^2        U/u^2")
    for u in (0.2, 0.1, 0.05):
        U = unfairness([1 + u, 1 - u], np.ones(2))
        out.append(f"   {u:<6}  {U:.6f}   {u * u:.6f}   {U / (u * u):.4f}")
    out.append("   se u -> beta u a cada ciclo, U -> beta^2 U: razao por ciclo beta^2 = 0,25 no Reno")


def bonus_b3(out: list[str]) -> None:
    out.append("\n== B3  amplitude de I no regime permanente, n (beta - log beta - 1)")
    for nome, beta in (("Reno", 0.5), ("CUBIC", 0.7)):
        for n in (2, 3):
            out.append(f"   {nome:5s} beta = {beta}  n = {n}:  {n * (beta - math.log(beta) - 1):.4f}")


def main() -> None:
    out: list[str] = []
    exercicio_31(out)
    exercicio_32(out)
    bonus_b3(out)
    texto = "\n".join(out)
    print(texto)
    os.makedirs("resultados", exist_ok=True)
    with open("resultados/p3.txt", "w") as fh:
        fh.write(texto + "\n")


if __name__ == "__main__":
    main()
