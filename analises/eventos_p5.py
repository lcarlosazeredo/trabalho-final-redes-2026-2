from pathlib import Path

import numpy as np
import pandas as pd

from ig_starter import ig_metrics as ig

from analises.analisar_p5 import (
    SERIE,
    PROBABILIDADES
)

# ============================================
# Questão 5.2 - Detecção de eventos de perda
# ============================================

def detectar_reducoes_p5(
    t,
    cwnd,
    ssthresh,
    drop_frac=0.2,
    timeout_cwnd=2
):

    """
    Adaptação do detector desenvolvido na Parte 4.

    Permite distinguir reduções multiplicativas
    consecutivas quando uma nova redução de
    ssthresh ocorre após a janela atingir
    o limiar anterior.

    A classificação de timeout é heurística.
    """

    t = np.asarray(t, float)

    w = np.asarray(cwnd, float)

    s = np.asarray(ssthresh, float)

    reducoes = []

    timeouts = []

    i = 1

    while i < len(w):

        mudou = (
            np.isfinite(s[i])
            and s[i] != s[i-1]
        )

        if not mudou and w[i] >= w[i-1]:

            i += 1

            continue

        # Identificação da queda acumulada

        j = i

        while j + 1 < len(w) and w[j+1] <= w[j]:

            # Identificação de uma nova redução
            # após atingir o limiar anterior

            nova_reducao = (
                np.isfinite(s[j])
                and np.isfinite(s[j+1])
                and s[j+1] < s[j]
                and w[j] <= s[j]
                and w[j+1] < w[j]
            )

            if nova_reducao:

                break

            j += 1

            if np.isfinite(s[j]) and s[j] != s[j-1]:

                mudou = True

        # Classificação dos eventos

        if w[j] <= timeout_cwnd and w[i-1] > timeout_cwnd:

            timeouts.append(t[i])

        elif w[j] < w[i-1] and (
            mudou or w[j] < (1 - drop_frac) * w[i-1]
        ):

            reducoes.append(t[i])

        i = j + 1

    return np.array(reducoes), np.array(timeouts)

# Seleção dos eventos no intervalo de análise
def selecionar_eventos(eventos, inicio, fim):

    return eventos[
        (eventos >= inicio)
        & (eventos < fim)
    ]

# Análise individual de uma rodada
def analisar_eventos(pasta):

    fluxos, meta = ig.load_run(str(pasta))

    fluxo = fluxos["flow1"]

    fila = pd.read_csv(
        pasta / "queue.csv"
    )

    # Parâmetros experimentais
    p = meta["p"]

    rep = meta["repeticao"]

    inicio = meta["transiente_s"]

    fim = meta["args"]["duration"]

    B = meta["args"]["buffer"]

    # Separação dos períodos
    transiente = fila[
        fila["t_s"] < inicio
    ]

    regime = fila[
        (fila["t_s"] >= inicio)
        & (fila["t_s"] < fim)
    ]

    # Contadores acumulados de descartes
    descartes_iniciais = transiente["dropped"].iloc[-1]

    descartes_finais = regime["dropped"].iloc[-1]

    descartes = (
        descartes_finais - descartes_iniciais
    )

    # Ocupação máxima da fila
    fila_inicial = transiente["backlog_pkts"].max()

    fila_regime = regime["backlog_pkts"].max()

    # Mudanças de ssthresh
    s = fluxo["ssthresh_pkts"]

    mudou = (
        s.notna()
        & s.shift().notna()
        & (s != s.shift())
    )

    periodo = (
        (fluxo["t_s"] >= inicio)
        & (fluxo["t_s"] < fim)
    )

    mudancas = (mudou & periodo).sum()

    # Argumentos dos detectores
    argumentos = (
        fluxo["t_s"],
        fluxo["cwnd_pkts"],
        fluxo["ssthresh_pkts"]
    )

    # Detector original da Parte 4
    r_original, t_original = ig.detect_backoffs(
        *argumentos
    )

    r_original = selecionar_eventos(
        r_original, inicio, fim
    )

    t_original = selecionar_eventos(
        t_original, inicio, fim
    )

    original = len(r_original) + len(t_original)

    # Detector adaptado para a Parte 5
    reducoes, timeouts = detectar_reducoes_p5(
        *argumentos
    )

    reducoes = selecionar_eventos(
        reducoes, inicio, fim
    )

    timeouts = selecionar_eventos(
        timeouts, inicio, fim
    )

    eventos = len(reducoes) + len(timeouts)

    # Consolidação dos resultados
    return {

        "p": p,

        "rep": rep,

        "duracao_util_s": fim - inicio,

        "descartes_transiente": descartes_iniciais,

        "descartes_regime": descartes,

        "fila_max_transiente": fila_inicial,

        "fila_max_regime": fila_regime,

        "ocupacao_max_pct": 100 * fila_regime / B,

        "mudancas_ssthresh": mudancas,

        "eventos_original": original,

        "reducoes": len(reducoes),

        "possiveis_timeouts": len(timeouts),

        "eventos_adaptado": eventos,

        "diferenca": eventos - original

    }

# ============================================
# Consolidação dos eventos de perda
# ============================================
def analisar_serie():

    resultados = []

    for probabilidade in PROBABILIDADES:

        configuracao = SERIE / f"reno-p{probabilidade}"

        for rep in range(1, 6):

            pasta = configuracao / f"rep{rep}"

            resultado = analisar_eventos(pasta)

            # Verificação da configuração
            if resultado["p"] != float(probabilidade):

                raise ValueError(
                    f"{pasta}: probabilidade inconsistente"
                )

            if resultado["rep"] != rep:

                raise ValueError(
                    f"{pasta}: repetição inconsistente"
                )

            resultados.append(resultado)

    return pd.DataFrame(resultados)

# Estatísticas dos eventos por configuração
def estatisticas_eventos(tabela):

    resultados = []

    for p, grupo in tabela.groupby("p"):

        eventos = grupo["eventos_adaptado"].to_numpy()

        n = len(eventos)

        # Duração útil acumulada
        duracao = grupo["duracao_util_s"].sum()

        # Contagem dos eventos
        total_original = grupo["eventos_original"].sum()

        total_adaptado = eventos.sum()

        # Estatísticas por repetição
        media = eventos.mean()

        desvio = eventos.std(ddof=1)

        # Taxa de eventos por segundo
        taxa = total_adaptado / duracao

        # Comparação entre os detectores
        diferenca = total_adaptado - total_original

        aumento = (
            100 * diferenca / total_original
            if total_original > 0
            else np.nan
        )

        resultados.append({

            "p": p,

            "repeticoes": n,

            "duracao_util_s": duracao,

            "descartes_transiente":
                grupo["descartes_transiente"].sum(),

            "descartes_regime":
                grupo["descartes_regime"].sum(),

            "fila_max_transiente":
                grupo["fila_max_transiente"].max(),

            "fila_max_regime":
                grupo["fila_max_regime"].max(),

            "ocupacao_max_pct":
                grupo["ocupacao_max_pct"].max(),

            "mudancas_ssthresh":
                grupo["mudancas_ssthresh"].sum(),

            "eventos_original": total_original,

            "reducoes": grupo["reducoes"].sum(),

            "possiveis_timeouts":
                grupo["possiveis_timeouts"].sum(),

            "eventos_adaptado": total_adaptado,

            "diferenca": diferenca,

            "aumento_pct": aumento,

            "media_eventos": media,

            "desvio_eventos": desvio,

            "eventos_por_segundo": taxa

        })

    return pd.DataFrame(resultados)

# Salvamento dos resultados da questão 5.2
def salvar_eventos(tabela, resumo):

    diretorio = Path("resultados/p5/lcarlos")

    diretorio.mkdir(
        parents=True,
        exist_ok=True
    )

    tabela.to_csv(
        diretorio / "eventos_p5.csv",
        index=False
    )

    resumo.to_csv(
        diretorio / "resumo_eventos_p5.csv",
        index=False
    )

    print()
    print("Resultados salvos em:")

    print(diretorio / "eventos_p5.csv")

    print(diretorio / "resumo_eventos_p5.csv")

if __name__ == "__main__":

    tabela = analisar_serie()

    resumo = estatisticas_eventos(tabela)

    print()
    print("=" * 90)
    print("QUESTÃO 5.2 - EVENTOS POR REPETIÇÃO")
    print("=" * 90)

    print(
        tabela[
            [
                "p",
                "rep",
                "descartes_regime",
                "mudancas_ssthresh",
                "eventos_original",
                "eventos_adaptado",
                "diferenca"
            ]
        ].to_string(index=False)
    )

    print()
    print("=" * 90)
    print("COMPARAÇÃO ENTRE OS DETECTORES")
    print("=" * 90)

    print(
        resumo[
            [
                "p",
                "descartes_regime",
                "eventos_original",
                "eventos_adaptado",
                "diferenca",
                "aumento_pct"
            ]
        ].round(4).to_string(index=False)
    )

    print()
    print("=" * 90)
    print("ESTATÍSTICAS DOS EVENTOS DE PERDA")
    print("=" * 90)

    print(
        resumo[
            [
                "p",
                "reducoes",
                "possiveis_timeouts",
                "eventos_adaptado",
                "media_eventos",
                "desvio_eventos",
                "eventos_por_segundo"
            ]
        ].round(6).to_string(index=False)
    )

    print()
    print("=" * 90)
    print("INFLUÊNCIA DO TRANSIENTE")
    print("=" * 90)

    print(
        resumo[
            [
                "p",
                "descartes_transiente",
                "descartes_regime",
                "fila_max_transiente",
                "fila_max_regime",
                "ocupacao_max_pct"
            ]
        ].to_string(index=False)
    )

    salvar_eventos(tabela, resumo)