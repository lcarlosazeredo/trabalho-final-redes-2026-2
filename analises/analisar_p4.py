#Importações
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ig_starter import ig_metrics as ig

#Carregando Dados Experimentais
rodada = Path("dados/p4/lcarlos/reno-n2-B100/rep4")

fluxos, meta = ig.load_run(str(rodada))

fila = pd.read_csv(rodada / "queue.csv")

#Parâmetros do experrimento
n = meta["args"]["n"]

C = meta["args"]["bw"] * 10**6

RTT = float(meta["args"]["rtt_ms"]) / 1000

B = meta["args"]["buffer"]

L = 1500 * 8

#Calulo da capacidade e alocação ótima
BDP = C * RTT / L

c = BDP + B

mu = np.ones(n)

x_estrela = ig.optimum(mu, c)

#Results
print("Parte 4 - Decomposição pitagórica")
print()

print(f"Número de fluxos: {n}")
print(f"Capacidade do gargalo: {C} bits/s")
print(f"RTT de propagação: {RTT} s")
print(f"Buffer: {B} pacotes")

print()
print(f"BDP = {BDP:.4f} pacotes")
print(f"c = {c:.4f} pacotes")
print(f"mu = {mu}")
print(f"x* = {x_estrela}")

print()

for nome, dados in fluxos.items():
    print(nome)
    print(dados.head())
    print()

print("Fila do gargalo")
print(fila.head())

# Questão 4.1
# Identificação dos descartes no gargalo
descartes = fila[fila["dropped"].diff() > 0]

print()
print("Descartes no gargalo")
print(descartes.head(10))

print()
print(f"Total de pacotes descartados: {fila['dropped'].max()}")
print(f"Amostras com novos descartes: {len(descartes)}")

# Gráfico das janelas de congestionamento
fig, ax = plt.subplots(figsize=(14, 6))

for nome, dados in fluxos.items():

    ax.plot(
        dados["t_s"],
        dados["cwnd_pkts"],
        label=nome,
        linewidth=1.2
    )

# Instantes de descarte na fila do gargalo
ax.plot(
    descartes["t_s"],
    np.full(len(descartes), 0.96),
    "|",
    color="red",
    markersize=10,
    transform=ax.get_xaxis_transform(),
    label="Descartes no gargalo"
)

# Entrada do segundo fluxo
ax.axvline(
    x=meta["args"]["stagger"],
    color="black",
    linestyle="--",
    linewidth=1,
    label="Entrada do segundo fluxo"
)

ax.set_xlabel("Tempo (s)")

ax.set_ylabel("Janela de congestionamento (pacotes)")

ax.set_title(
    "Evolução das janelas de congestionamento\n"
    "TCP Reno, n = 2, C = 10 Mb/s, B = 100 pacotes"
)

ax.set_xlim(0, 165)

ax.set_xticks(np.arange(0, 166, 15))

ax.grid(True, alpha=0.3)

ax.legend(
    loc="upper right",
    bbox_to_anchor=(1, 0.9)
)

fig.tight_layout()

#Salvando
arquivo = Path("graficos/p4/p4-cwnd-reno-n2-B100.png")

arquivo.parent.mkdir(parents=True, exist_ok=True)

fig.savefig(arquivo, dpi=200)

# Visualização ampliada das janelas

ax.set_xlim(15, 165)

ax.set_ylim(0, 140)

ax.set_title(
    "Evolução das janelas durante a competição entre os fluxos\n"
    "TCP Reno, n = 2, C = 10 Mb/s, B = 100 pacotes"
)

fig.tight_layout()

fig.savefig(
    "graficos/p4/p4-cwnd-reno-n2-B100-ampliado.png",
    dpi=200
)

plt.close(fig)

print()
print(f"Gráfico salvo em {arquivo}")

# Diagrama de Chiu-Jain
# Alinhamento temporal das janelas
t, X, nomes = ig.aligned(
    fluxos,
    column="cwnd_pkts",
    dt=0.01
)

# Intervalo comum aos dois fluxos
inicio = max(
    dados["t_s"].min()
    for dados in fluxos.values()
)

fim = min(
    dados["t_s"].max()
    for dados in fluxos.values()
)

validos = (
    (t >= inicio)
    & (t <= fim)
    & np.all(np.isfinite(X), axis=1)
    & np.all(X > 0, axis=1)
)

t = t[validos]
X = X[validos]

#Separando as janelas
x1 = X[:, 0]
x2 = X[:, 1]

print()
print("Diagrama de Chiu-Jain")
print()

print(f"Fluxos: {nomes}")
print(f"Dimensões da matriz X: {X.shape}")

print(f"Instante inicial: {t[0]:.4f} s")
print(f"Instante final: {t[-1]:.4f} s")

print()
print("Primeiras alocações:")

for i in range(10):
    print(
        f"t = {t[i]:.2f} s | "
        f"x1 = {x1[i]:.0f} | "
        f"x2 = {x2[i]:.0f}"
    )

# Retas de justiça e eficiência
x = np.linspace(0, c, 500)

reta_justica = x

reta_eficiencia = c - x    

fig, ax = plt.subplots(figsize=(9, 9))

# Reta de justiça
ax.plot(
    x,
    reta_justica,
    color="green",
    linestyle="--",
    linewidth=1.5,
    label=r"Reta justa: $x_1 = x_2$"
)

# Reta de eficiência
ax.plot(
    x,
    reta_eficiencia,
    color="red",
    linestyle="--",
    linewidth=1.5,
    label=r"Reta eficiente: $x_1 + x_2 = c$"
)

#Trajetória AIMD
ax.plot(
    x1,
    x2,
    color="tab:blue",
    linewidth=0.8,
    alpha=0.6,
    label="Trajetória experimental"
)

#Alocação inicial
ax.scatter(
    x1[0],
    x2[0],
    color="black",
    s=70,
    zorder=5,
    label=r"Alocação inicial $x_0$"
)

#Alocação ótima
ax.scatter(
    x_estrela[0],
    x_estrela[1],
    color="red",
    marker="*",
    s=220,
    zorder=6,
    label=r"Alocação ótima $x^\star$"
)

#Gráfico
ax.set_xlabel(r"$x_1$ — cwnd do fluxo 1 (pacotes)")
ax.set_ylabel(r"$x_2$ — cwnd do fluxo 2 (pacotes)")

ax.set_title(
    "Diagrama de Chiu–Jain\n"
    "Trajetória experimental do TCP Reno"
)

limite = max(c, x1.max(), x2.max()) + 5

ax.set_xlim(0, limite)
ax.set_ylim(0, limite)

ax.set_aspect("equal")

ax.grid(True, alpha=0.3)

ax.legend(loc="upper right")

fig.tight_layout()

arquivo = Path(
    "graficos/p4/p4-chiu-jain-reno-n2-B100.png"
)

fig.savefig(arquivo, dpi=200)

plt.close(fig)

print(f"Gráfico salvo em {arquivo}")

# Diagrama de Chiu-Jain - primeiros ciclos
selecao = t <= t[0] + 20

t_inicial = t[selecao]

x1_inicial = x1[selecao]
x2_inicial = x2[selecao]

#Gráfico
fig, ax = plt.subplots(figsize=(10, 9))

ax.plot(
    x,
    reta_justica,
    color="green",
    linestyle="--",
    label=r"Reta justa: $x_1 = x_2$"
)

ax.plot(
    x,
    reta_eficiencia,
    color="red",
    linestyle="--",
    label=r"Reta eficiente: $x_1+x_2=c$"
)

#Trajetória com evolução
ax.plot(
    x1_inicial,
    x2_inicial,
    color="gray",
    linewidth=0.8,
    alpha=0.5
)

pontos = ax.scatter(
    x1_inicial,
    x2_inicial,
    c=t_inicial,
    cmap="viridis",
    s=12,
    zorder=3
)

fig.colorbar(
    pontos,
    ax=ax,
    label="Tempo (s)",
    shrink=0.8
)

#Pontos de referência
ax.scatter(
    x1[0],
    x2[0],
    color="black",
    s=70,
    zorder=5,
    label=r"Alocação inicial $x_0$"
)

ax.scatter(
    x_estrela[0],
    x_estrela[1],
    color="red",
    marker="*",
    s=220,
    zorder=6,
    label=r"Alocação ótima $x^\star$"
)

#Gerando
ax.set_xlabel(r"$x_1$ — cwnd do fluxo 1 (pacotes)")
ax.set_ylabel(r"$x_2$ — cwnd do fluxo 2 (pacotes)")

ax.set_title(
    "Diagrama de Chiu–Jain\n"
    "Primeiros 20 segundos de competição"
)

ax.set_xlim(0, limite)
ax.set_ylim(0, limite)

ax.set_aspect("equal")

ax.grid(True, alpha=0.3)

ax.legend(loc="upper right")

fig.tight_layout()

arquivo = Path(
    "graficos/p4/p4-chiu-jain-primeiros-ciclos.png"
)

fig.savefig(arquivo, dpi=200)

plt.close(fig)

print(f"Gráfico salvo em {arquivo}")