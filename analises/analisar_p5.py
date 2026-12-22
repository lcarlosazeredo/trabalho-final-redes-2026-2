from pathlib import Path
import json
import math
import re

import numpy as np
import pandas as pd

from ig_starter import ig_metrics as ig

from analises.ciclos_p4 import verificar_cpu

from scipy.stats import t, linregress

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Verificação dos parâmetros experimentais
def verificar_rodada(pasta):

    pasta = Path(pasta)

    fluxos, meta = ig.load_run(str(pasta))

    parametros = meta["args"]

    # Parâmetros estabelecidos para a Parte 5
    esperados = {
        "n": 1,
        "cc": "reno",
        "bw": 50,
        "buffer": 2000,
        "duration": 200,
        "interval": 0.01,
        "qmon": True
    }

    for nome, esperado in esperados.items():

        observado = parametros.get(nome)

        if observado != esperado:

            raise ValueError(
                f"{pasta}: parâmetro {nome} incorreto. "
                f"Esperado: {esperado}. "
                f"Encontrado: {observado}"
            )

    # Verificação do RTT de propagação
    if meta["rtt_prop_ms_por_fluxo"] != [100.0]:

        raise ValueError(
            f"{pasta}: RTT de propagação incorreto"
        )

    # Verificação do algoritmo
    if meta["cc_por_fluxo"] != ["reno"]:

        raise ValueError(
            f"{pasta}: algoritmo diferente de Reno"
        )

    # Verificação dos fluxos
    if set(fluxos) != {"flow1"}:

        raise ValueError(
            f"{pasta}: conjunto de fluxos inesperado"
        )

    # Verificação da probabilidade de perda
    p = meta["p"]

    perda = parametros["loss"]

    probabilidades = [
        2e-4,
        1e-3,
        5e-3,
        2e-2
    ]

    if p not in probabilidades:

        raise ValueError(
            f"{pasta}: probabilidade de perda inesperada"
        )

    if not math.isclose(100 * p, perda):

        raise ValueError(
            f"{pasta}: conversão incorreta da perda"
        )

    if meta["transiente_s"] != 20:

        raise ValueError(
            f"{pasta}: transiente incorreto"
        )

    print()
    print("Parâmetros experimentais verificados")
    print(f"Probabilidade de perda: {p}")
    print(f"Perda percentual: {perda}%")

    # Verificação da disciplina de fila do gargalo
    gargalo = meta["qdisc_gargalo"]

    if "qdisc netem" not in gargalo:

        raise ValueError(
            f"{pasta}: netem ausente no gargalo"
        )

    # Verificação da perda informada pelo tc
    resultado = re.search(
        r"loss\s+(?:random\s+)?([0-9.]+)%",
        gargalo
    )

    if resultado is None:

        raise ValueError(
            f"{pasta}: perda ausente na configuração do tc"
        )

    perda_tc = float(resultado.group(1))

    if not math.isclose(
        perda_tc,
        perda,
        rel_tol=1e-4,
        abs_tol=1e-6
    ):

        raise ValueError(
            f"{pasta}: perda configurada no gargalo "
            f"difere da solicitada"
        )

    print(f"Perda configurada no tc: {perda_tc}%")

    # Leitura das séries temporais
    fluxo = fluxos["flow1"]

    fila = pd.read_csv(
        pasta / "queue.csv"
    )

    if set(fluxo["cc"].dropna()) != {"reno"}:

        raise ValueError(
            f"{pasta}: Reno não confirmado pelo kernel"
        )

    # Verificação da continuidade temporal
    for nome, dados in [
        ("flow1", fluxo),
        ("fila", fila)
    ]:

        tempos = dados["t_s"].to_numpy()

        if len(tempos) < 2:

            raise ValueError(
                f"{pasta}: amostras insuficientes em {nome}"
            )

        if not np.isfinite(tempos).all():

            raise ValueError(
                f"{pasta}: tempos inválidos em {nome}"
            )

        intervalos = np.diff(tempos)

        if np.any(intervalos <= 0):

            raise ValueError(
                f"{pasta}: tempos fora de ordem em {nome}"
            )

        if tempos[0] > 3 or tempos[-1] < 198:

            raise ValueError(
                f"{pasta}: cobertura temporal incompleta "
                f"em {nome}"
            )

        lacunas = np.sum(
            intervalos > 0.1000001
        )

        print()
        print(nome)
        print(f"Amostras: {len(tempos)}")
        print(f"Início: {tempos[0]:.4f} s")
        print(f"Fim: {tempos[-1]:.4f} s")
        print(
            f"Intervalo médio: "
            f"{intervalos.mean():.6f} s"
        )
        print(
            f"Maior intervalo: "
            f"{intervalos.max():.6f} s"
        )
        print(f"Intervalos acima de 100 ms: {lacunas}")

        if lacunas > 0:

            print(
                "Atenção: lacunas temporais detectadas"
            )

    # Descarte do transiente inicial
    transiente = meta["transiente_s"]

    duracao = parametros["duration"]

    dados = fluxo[
        (fluxo["t_s"] >= transiente)
        & (fluxo["t_s"] < duracao)
    ]

    # Janela de congestionamento
    janela = dados["cwnd_pkts"].to_numpy()

    if len(janela) < 2:

        raise ValueError(
            f"{pasta}: janela sem amostras suficientes"
        )

    if not np.isfinite(janela).all():

        raise ValueError(
            f"{pasta}: valores inválidos de cwnd"
        )

    if np.any(janela <= 0):

        raise ValueError(
            f"{pasta}: janela não positiva"
        )

    W_media = janela.mean()

    # Vazão útil
    vazao = ig.throughput_mbps(
        fluxo,
        transiente,
        duracao
    )

    if not np.isfinite(vazao) or vazao <= 0:

        raise ValueError(
            f"{pasta}: vazão útil inválida"
        )

    utilizacao = 100 * vazao / parametros["bw"]

    print()
    print("Resultados experimentais")
    print(f"Amostras após o transiente: {len(janela)}")
    print(f"Janela média: {W_media:.6f} pacotes")
    print(f"Janela mínima: {janela.min()} pacotes")
    print(f"Janela máxima: {janela.max()} pacotes")
    print(f"Vazão útil: {vazao:.6f} Mb/s")
    print(f"Utilização útil: {utilizacao:.2f}%")

    # Verificação da saída do iperf3
    iperf = json.loads(
        (pasta / "iperf_flow1.json").read_text()
    )

    if "error" in iperf:

        raise ValueError(
            f"{pasta}: erro no iperf3: {iperf['error']}"
        )

    recebido = iperf["end"]["sum_received"]

    if recebido["bytes"] <= 0:

        raise ValueError(
            f"{pasta}: nenhum dado recebido"
        )

    # Verificação da utilização da CPU
    cpu = verificar_cpu(pasta, meta)

    # Consolidação dos resultados
    info = {
        "rep": meta["repeticao"],
        "p": p,
        "perda_percentual": perda,
        "W_media": W_media,
        "amostras": len(janela),
        "vazao_Mbps": vazao,
        "utilizacao_util_pct": utilizacao,
        "commit": meta["commit"],
        **cpu
    }

    return fluxos, info

# ============================================
# Questão 5.1 - Lei de escala janela x perda
# ============================================
SERIE = Path(
    "dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx"
)

PROBABILIDADES = [
    "2e-4",
    "1e-3",
    "5e-3",
    "2e-2"
]

# Consolidação das repetições experimentais
def analisar_serie():

    resultados = []

    for probabilidade in PROBABILIDADES:

        configuracao = SERIE / f"reno-p{probabilidade}"

        for rep in range(1, 6):

            pasta = configuracao / f"rep{rep}"

            fluxos, info = verificar_rodada(pasta)

            if not math.isclose(
                info["p"],
                float(probabilidade)
            ):

                raise ValueError(
                    f"{pasta}: probabilidade inconsistente"
                )

            if info["rep"] != rep:

                raise ValueError(
                    f"{pasta}: repetição inconsistente"
                )

            resultados.append(info)

    tabela = pd.DataFrame(resultados)

    return tabela

# Estatísticas da janela de congestionamento
def estatisticas_janela(tabela):

    resultados = []

    for p, grupo in tabela.groupby("p"):

        janelas = grupo["W_media"].to_numpy()

        n = len(janelas)

        # Média das repetições
        W_media = janelas.mean()

        # Desvio padrão amostral
        s = janelas.std(ddof=1)

        # Distribuição t de Student
        graus_liberdade = n - 1

        t_critico = t.ppf(
            0.975,
            graus_liberdade
        )

        # Erro padrão e margem de erro
        erro_padrao = s / np.sqrt(n)

        margem = t_critico * erro_padrao

        # Intervalo de confiança
        inferior = W_media - margem

        superior = W_media + margem

        # Previsão teórica para o TCP Reno
        W_teorica = 1.22 / np.sqrt(p)

        # Erro relativo percentual
        erro_relativo = (
            abs(W_media - W_teorica)
            / W_teorica
        ) * 100

        resultados.append({

            "p": p,

            "repeticoes": n,

            "W_media": W_media,

            "desvio_padrao": s,

            "erro_padrao": erro_padrao,

            "margem": margem,

            "IC_inferior": inferior,

            "IC_superior": superior,

            "W_teorica": W_teorica,

            "erro_relativo_pct": erro_relativo

        })

    return pd.DataFrame(resultados)

# ============================================
# Questão 5.1 - Estimação do expoente alpha
# ============================================
def ajustar_lei_escala(resumo):

    # Probabilidades de perda e janelas médias
    p = resumo["p"].to_numpy()

    W = resumo["W_media"].to_numpy()

    # Linearização da lei de escala
    x = np.log(p)

    y = np.log(W)

    # Regressão linear por mínimos quadrados
    ajuste = linregress(x, y)

    a = ajuste.intercept

    b = ajuste.slope

    # Expoente e constante de proporcionalidade
    alpha = -1 / b

    K = np.exp(a)

    # Coeficiente de determinação
    R2 = ajuste.rvalue**2

    # Tabela auxiliar para conferência manual
    tabela_log = pd.DataFrame({

        "p": p,

        "W_media": W,

        "ln_p": x,

        "ln_W": y,

        "dx2": (x - x.mean())**2,

        "dx_dy": (x - x.mean()) * (y - y.mean())

    })

    print()
    print("=" * 80)
    print("QUESTÃO 5.1 - REGRESSÃO LINEAR")
    print("=" * 80)

    print(
        tabela_log.round(6).to_string(index=False)
    )

    print()

    print(f"Média de x: {x.mean():.6f}")

    print(f"Média de y: {y.mean():.6f}")

    print(
        f"Soma de dx²: "
        f"{tabela_log['dx2'].sum():.6f}"
    )

    print(
        f"Soma de dx dy: "
        f"{tabela_log['dx_dy'].sum():.6f}"
    )

    print()

    print(f"Coeficiente linear: {a:.6f}")

    print(f"Coeficiente angular: {b:.6f}")

    print(f"Constante K: {K:.6f}")

    print(f"Alpha estimado: {alpha:.6f}")

    print(f"Alpha teórico: {2:.6f}")

    print(f"R²: {R2:.6f}")

    erro_relativo = abs(alpha - 2) / 2 * 100

    print(f"Erro relativo: {erro_relativo:.4f}%")

    return {

        "a": a,

        "b": b,

        "K": K,

        "alpha": alpha,

        "R2": R2,

        "erro_padrao_b": ajuste.stderr

    }

# ============================================
# Questão 5.1 - Intervalo de confiança de alpha
# ============================================
def intervalo_confianca_alpha(resumo, ajuste):

    n = len(resumo)

    graus_liberdade = n - 2

    # Coeficiente angular
    b = ajuste["b"]

    # Erro padrão da inclinação
    erro_padrao = ajuste["erro_padrao_b"]

    # Valor crítico da distribuição t de Student
    t_critico = t.ppf(
        0.975,
        graus_liberdade
    )

    # Margem de erro da inclinação
    margem = t_critico * erro_padrao

    # Intervalo de confiança da inclinação
    b_inferior = b - margem

    b_superior = b + margem

    # Verificação do domínio da transformação
    if b_superior >= 0:

        raise ValueError(
            "O intervalo da inclinação não está "
            "inteiramente no domínio negativo"
        )

    # Transformação para o expoente alpha
    alpha_inferior = -1 / b_inferior

    alpha_superior = -1 / b_superior

    alpha_teorico = 2

    compativel = (
        alpha_inferior
        <= alpha_teorico
        <= alpha_superior
    )

    print()
    print("=" * 80)
    print("QUESTÃO 5.1 - INTERVALO DE CONFIANÇA DE ALPHA")
    print("=" * 80)

    print(f"Número de pontos: {n}")

    print(f"Graus de liberdade: {graus_liberdade}")

    print(f"Valor crítico: {t_critico:.6f}")

    print(f"Erro padrão da inclinação: {erro_padrao:.9f}")

    print(f"Margem de erro da inclinação: {margem:.9f}")

    print(
        f"IC 95% da inclinação: "
        f"[{b_inferior:.6f}, {b_superior:.6f}]"
    )

    print(f"Alpha estimado: {ajuste['alpha']:.6f}")

    print(
        f"IC 95% de alpha: "
        f"[{alpha_inferior:.6f}, "
        f"{alpha_superior:.6f}]"
    )

    print(f"Alpha teórico: {alpha_teorico}")

    print(f"Compatível com a previsão: {compativel}")

    return {

        "b_inferior": b_inferior,

        "b_superior": b_superior,

        "alpha_inferior": alpha_inferior,

        "alpha_superior": alpha_superior,

        "compativel": compativel

    }

# ============================================
# Questão 5.1 - Gráfico da lei de escala
# ============================================
def plotar_escala(resumo, ajuste, intervalo):

    # Dados experimentais
    p = resumo["p"].to_numpy()

    W = resumo["W_media"].to_numpy()

    margem = resumo["margem"].to_numpy()

    # Grade de probabilidades em escala logarítmica
    grade = np.geomspace(
        p.min(),
        p.max(),
        300
    )

    # Lei de Mathis
    W_mathis = 1.22 / np.sqrt(grade)

    # Lei de escala ajustada experimentalmente
    W_ajuste = ajuste["K"] * grade ** ajuste["b"]

    # Construção da figura
    fig, ax = plt.subplots(
        figsize=(9, 5.5),
        constrained_layout=True
    )

    # Escala log-log
    ax.set_xscale("log")

    ax.set_yscale("log")

    # Reta experimental
    ax.plot(
        grade,
        W_ajuste,
        color="tab:blue",
        linewidth=2.2,
        label="Reta ajustada por mínimos quadrados"
    )

    # Reta teórica
    ax.plot(
        grade,
        W_mathis,
        color="tab:orange",
        linestyle="--",
        linewidth=2,
        label=r"Lei de Mathis  $1{,}22/\sqrt{p}$"
    )

    # Médias experimentais e barras de erro
    ax.errorbar(
        p,
        W,
        yerr=margem,
        fmt="o",
        markersize=5,
        color="black",
        capsize=6,
        elinewidth=1.5,
        capthick=1.5,
        zorder=4,
        label="Média de 5 repetições e IC de 95%"
    )

    # Marcações do eixo horizontal
    ax.set_xticks(
        p,
        [
            r"$2\times10^{-4}$",
            r"$10^{-3}$",
            r"$5\times10^{-3}$",
            r"$2\times10^{-2}$"
        ]
    )

    # Marcações do eixo vertical
    ax.set_yticks(
        [8, 10, 20, 40, 60, 100],
        ["8", "10", "20", "40", "60", "100"]
    )

    ax.minorticks_off()

    # Limites dos eixos
    ax.set_xlim(1.4e-4, 2.9e-2)

    ax.set_ylim(6, 130)

    # Identificação dos eixos
    ax.set_xlabel(
        r"Probabilidade de perda por pacote $p$"
    )

    ax.set_ylabel(
        r"Janela média de congestionamento $\overline{W}$ (pacotes)"
    )

    # Título
    ax.set_title(
        "TCP Reno — Janela média em função da perda",
        pad=12
    )

    # Grade e legenda
    ax.grid(
        True,
        alpha=0.22
    )

    ax.legend(
        loc="upper right",
        frameon=False,
        fontsize=9
    )

    # Resultados da estimação
    nota = (
        f"α estimado = {ajuste['alpha']:.4f}\n"
        f"IC de 95% de α = "
        f"[{intervalo['alpha_inferior']:.4f}"
        f" a {intervalo['alpha_superior']:.4f}]"
    ).replace(".", ",")

    ax.text(
        0.035,
        0.06,
        nota,
        transform=ax.transAxes,
        fontsize=10
    )

    # Salvamento do gráfico
    arquivo = Path("graficos/p5/p5-scaling.png")

    arquivo.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.savefig(
        arquivo,
        dpi=200,
        facecolor="white"
    )

    plt.close(fig)

    print()
    print(f"Gráfico salvo em {arquivo}")

# ============================================
# Salvamento dos resultados da Parte 5
# ============================================
def salvar_resultados(tabela, resumo, ajuste, intervalo):

    diretorio = Path("resultados/p5/lcarlos")

    diretorio.mkdir(
        parents=True,
        exist_ok=True
    )

    # Resultados individuais das repetições
    tabela.to_csv(
        diretorio / "repeticoes_p5.csv",
        index=False
    )

    # Estatísticas por probabilidade de perda
    resumo.to_csv(
        diretorio / "resumo_p5.csv",
        index=False
    )

    # Resultados da regressão linear
    regressao = pd.DataFrame([{

        "serie": SERIE.name,

        "numero_pontos": len(resumo),

        "graus_liberdade": len(resumo) - 2,

        "coeficiente_linear": ajuste["a"],

        "coeficiente_angular": ajuste["b"],

        "K": ajuste["K"],

        "alpha_estimado": ajuste["alpha"],

        "alpha_teorico": 2.0,

        "R2": ajuste["R2"],

        "erro_padrao_b": ajuste["erro_padrao_b"],

        "b_inferior": intervalo["b_inferior"],

        "b_superior": intervalo["b_superior"],

        "alpha_inferior": intervalo["alpha_inferior"],

        "alpha_superior": intervalo["alpha_superior"],

        "erro_relativo_pct": (
            abs(ajuste["alpha"] - 2) / 2 * 100
        ),

        "compativel": intervalo["compativel"]

    }])

    regressao.to_csv(
        diretorio / "regressao_p5.csv",
        index=False
    )

    print()
    print("Resultados salvos em:")

    print(diretorio / "repeticoes_p5.csv")

    print(diretorio / "resumo_p5.csv")

    print(diretorio / "regressao_p5.csv")

if __name__ == "__main__":

    tabela = analisar_serie()

    resumo = estatisticas_janela(tabela)

    print()
    print("=" * 80)
    print("QUESTÃO 5.1 - RESULTADOS EXPERIMENTAIS")
    print("=" * 80)

    print(
        tabela[
            ["p", "rep", "amostras", "W_media"]
        ].to_string(index=False)
    )

    print()
    print("=" * 80)
    print("ESTATÍSTICAS POR CONFIGURAÇÃO")
    print("=" * 80)

    print(
        resumo.round(6).to_string(index=False)
    )

    ajuste = ajustar_lei_escala(resumo)

    intervalo = intervalo_confianca_alpha(
    resumo,
    ajuste
)

    plotar_escala(
    resumo,
    ajuste,
    intervalo
)
    salvar_resultados(
    tabela,
    resumo,
    ajuste,
    intervalo
)