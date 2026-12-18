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


# Questão 4.2 - Decomposição pitagórica
duracao_total = (
    meta["args"]["duration"]
    + (n - 1) * meta["args"]["stagger"]
)

intervalo = t < duracao_total

t = t[intervalo]
X = X[intervalo]

#Utilizando função disponibilizada
metricas = ig.decompose_series(X, mu, c)

U = metricas["U"]
I = metricas["I"]
D = metricas["D"]

#Verificando a identidade
erro = np.abs(D - (U + I))

print()
print("Questão 4.2 - Decomposição pitagórica")
print()

print(f"Amostras: {len(t)}")

print(f"U médio = {np.mean(U):.8f}")
print(f"I médio = {np.mean(I):.8f}")
print(f"D_IS médio = {np.mean(D):.8f}")

print()
print(f"Erro máximo = {np.max(erro):.6e}")
print(f"Erro médio = {np.mean(erro):.6e}")

#Verificando a igualdade
identidade = np.allclose(
    D,
    U + I,
    atol=1e-12,
    rtol=1e-12
)

print(f"Identidade verificada: {identidade}")

#Obs. sobre U = 0
janelas_iguais = X[:, 0] == X[:, 1]

quantidade = np.sum(janelas_iguais)

percentual = 100 * quantidade / len(X)

tempo_igualdade = quantidade * 0.01

print()
print("Análise da justiça")

print(f"Amostras com U = 0: {quantidade}")
print(f"Percentual: {percentual:.2f}%")
print(f"Tempo acumulado: {tempo_igualdade:.2f} s")

# Gráfico da decomposição pitagórica

fig, (ax, faixa) = plt.subplots(
    2, 1,
    figsize=(14, 7),
    sharex=True,
    gridspec_kw={"height_ratios": [12, 1]},
    layout="constrained"
)

#Divergência de Itakura-Saito
ax.plot(
    t,
    np.where(D > 0, D, np.nan),
    color="green",
    linewidth=1.2,
    label=r"$D_{IS}(x(t)\parallel x^\star)$"
)

#Ineficiência
ax.plot(
    t,
    np.where(I > 0, I, np.nan),
    color="tab:orange",
    linestyle="--",
    linewidth=1.2,
    label=r"Ineficiência $I(t)$"
)

#Injustiça
ax.plot(
    t,
    np.where((U > 0) & ~janelas_iguais, U, np.nan),
    color="tab:blue",
    linewidth=1.2,
    label=r"Injustiça $U(t)$"
)
#Config. escala log
ax.set_yscale("log")

ax.set_ylabel("Valor das métricas (escala logarítmica)")

ax.set_title(
    "Decomposição pitagórica do AIMD\n"
    "TCP Reno, n = 2, C = 10 Mb/s, B = 100 pacotes"
)

ax.grid(True, alpha=0.3)

ax.legend(loc="upper right")

#instantes de justiça perfeita
# Instantes em que U = 0

faixa.vlines(
    t[janelas_iguais],
    0,
    1,
    color="tab:blue",
    linewidth=0.5
)

faixa.set_ylim(0, 1)

faixa.set_yticks([0.5])

faixa.set_yticklabels([r"$U = 0$"])

faixa.set_xlabel("Tempo (s)")

faixa.set_xlim(15, 165)

faixa.set_xticks(np.arange(15, 166, 15))

#Salvando gráfico
arquivo = Path(
    "graficos/p4/p4-decomp-reno-n2-B100.png"
)

fig.savefig(arquivo, dpi=200)

plt.close(fig)

print(f"Gráfico salvo em {arquivo}")

# Questão 4.3 - Detecção das reduções de janela

print()
print("Questão 4.3 - Detecção de backoffs")

backoffs = {}

for nome, dados in fluxos.items():

    reducoes, timeouts = ig.detect_backoffs(
        dados["t_s"],
        dados["cwnd_pkts"],
        dados["ssthresh_pkts"]
    )

    backoffs[nome] = reducoes

    print()
    print(nome)

    print(f"Reduções detectadas: {len(reducoes)}")
    print(f"Timeouts detectados: {len(timeouts)}")

    print("Primeiras reduções:")

    print(reducoes[:10])


# Agrupamento dos eventos de congestionamento

delta = 0.25

reducoes_ordenadas = []

for nome, reducoes in backoffs.items():

    for instante in reducoes:

        if t[0] < instante < t[-1]:

            reducoes_ordenadas.append(
                (instante, nome)
            )

reducoes_ordenadas.sort()

#Agrupando os eventos próximos
eventos = []

for instante, nome in reducoes_ordenadas:

    if not eventos or instante - eventos[-1][0][0] > delta:

        eventos.append(
            [(instante, nome)]
        )

    else:

        eventos[-1].append(
            (instante, nome)
        )

#Contabilizando os eventos
sincronizados = 0
individuais = 0

for evento in eventos:

    envolvidos = {
        nome for instante, nome in evento
    }

    if len(envolvidos) == n:

        sincronizados += 1

    else:

        individuais += 1

#Saídas
print()
print("Agrupamento dos eventos")

print(f"Total de eventos: {len(eventos)}")

print(f"Eventos sincronizados: {sincronizados}")

print(f"Eventos individuais: {individuais}")

print(
    f"Percentual sincronizado: "
    f"{100 * sincronizados / len(eventos):.2f}%"
)


#Identificando o final da redução
def fim_reducao(dados, instante):

    tempos = dados["t_s"].to_numpy()

    janelas = dados["cwnd_pkts"].to_numpy()

    i = np.searchsorted(tempos, instante)

    j = i

    while (
        j + 1 < len(janelas)
        and janelas[j + 1] <= janelas[j]
    ):

        j += 1

    minimo = i + np.argmin(janelas[i:j + 1])

    return tempos[minimo]

#Construindo a tabela dos eventos
resultados = []

for numero, evento in enumerate(eventos, start=1):

    inicio_evento = evento[0][0]

    fim_evento = max(
        fim_reducao(fluxos[nome], instante)
        for instante, nome in evento
    )

    envolvidos = {
        nome for instante, nome in evento
    }

    i = np.searchsorted(t, inicio_evento) - 1

    j = np.searchsorted(t, fim_evento)

    if i < 0 or j >= len(t):
        continue

    resultados.append({

        "evento": numero,

        "t_antes": t[i],
        "t_depois": t[j],

        "fluxos": len(envolvidos),

        "x1_antes": X[i, 0],
        "x2_antes": X[i, 1],

        "x1_depois": X[j, 0],
        "x2_depois": X[j, 1],

        "U_antes": U[i],
        "U_depois": U[j],

        "delta_U": U[j] - U[i],

        "soma_antes": X[i, 0] + X[i, 1]

    })

#Resultados
tabela = pd.DataFrame(resultados)

print()
print("Eventos de congestionamento")
print()

print(tabela.round(6).to_string(index=False))

#Salvando a tabela
pasta = Path("resultados/p4/lcarlos")

pasta.mkdir(parents=True, exist_ok=True)

# Comparação entre capacidade teórica e experimental

c_medido = tabela["soma_antes"].mean()

erro_relativo = 100 * abs(c_medido - c) / c

print()
print("Verificação da capacidade")

print(f"Capacidade teórica: {c:.4f} pacotes")

print(f"Capacidade experimental: {c_medido:.4f} pacotes")

print(f"Erro relativo: {erro_relativo:.2f}%")

# Classificação da variação da injustiça

tolerancia = 1e-10

tabela["variacao"] = np.select(

    [
        tabela["delta_U"] > tolerancia,
        tabela["delta_U"] < -tolerancia
    ],

    [
        "Aumentou",
        "Diminuiu"
    ],

    default="Constante"
)

print()
print("Variação da injustiça")

print(
    pd.crosstab(
        tabela["fluxos"],
        tabela["variacao"]
    )
)

tabela.to_csv(
    pasta / "eventos-rep4.csv",
    index=False
)

# Questão 4.4 - Razão entre ciclos

razoes = []

for i in range(1, len(tabela) - 1):

    atual = tabela.iloc[i]
    seguinte = tabela.iloc[i + 1]

    if atual["fluxos"] != 2:
        continue

    U_m = atual["U_antes"]
    U_seguinte = seguinte["U_antes"]

    piso = 1 / atual["soma_antes"]**2

    piso_seguinte = 1 / seguinte["soma_antes"]**2

    if U_m <= 10 * piso:
        continue

    if U_seguinte <= 10 * piso_seguinte:
        continue

    razao = U_seguinte / U_m

    razoes.append(razao)

    print(
        f"Ciclo {i + 1}: "
        f"Razão = {razao:.6f}"
    )

beta = 0.5

print()
print("Questão 4.4")

print(f"Ciclos limpos: {len(razoes)}")

print(f"Razão média: {np.mean(razoes):.6f}")

print(f"Previsão teórica: {beta**2:.6f}")

# Questão 4.4 - Intervalo de confiança de 95%

from scipy.stats import t as student

medias = np.array([
    0.282750,
    0.303579,
    0.240131,
    0.267302,
    0.308520
])

media = np.mean(medias)

desvio = np.std(medias, ddof=1)

N = len(medias)

critico = student.ppf(0.975, N - 1)

margem = critico * desvio / np.sqrt(N)

print()
print("Intervalo de confiança de 95%")

print(f"Média: {media:.6f}")
print(f"Desvio padrão: {desvio:.6f}")
print(f"Margem: {margem:.6f}")

print(
    f"IC 95%: "
    f"[{media-margem:.6f}, {media+margem:.6f}]"
)