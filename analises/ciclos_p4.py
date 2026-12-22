from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import argparse
import json

import numpy as np
import pandas as pd

from scipy.stats import t as student

from ig_starter import ig_metrics as ig

# Diretórios dos dados experimentais e resultados
BASE = Path("dados/p4/lcarlos/reno-n2-B100")

DESTINO = Path("resultados/p4/lcarlos")

# Verificação da utilização da CPU
def verificar_cpu(pasta, meta):

    arquivo = pasta / "cpu.txt"

    if not arquivo.is_file():

        raise FileNotFoundError(
            f"{pasta}: arquivo cpu.txt ausente"
        )

    # Horário de início do experimento
    fuso = ZoneInfo(
        meta.get("fuso", "America/Sao_Paulo")
    )

    inicio = datetime.fromtimestamp(
        meta["inicio_epoch"],
        fuso
    )

    # Duração total do experimento
    parametros = meta["args"]

    duracao_total = (
        parametros["duration"]
        + (parametros["n"] - 1)
        * parametros["stagger"]
    )

    # Conversão do horário de início para segundos
    inicio_segundos = (
        inicio.hour * 3600
        + inicio.minute * 60
        + inicio.second
        + inicio.microsecond / 10**6
    )

    print()
    print("Verificação da CPU")
    print(f"Início: {inicio}")
    print(f"Duração total: {duracao_total} s")
    print(f"Início em segundos: {inicio_segundos:.4f}")

    # Armazenamento das amostras de CPU
    amostras = {}

    # Leitura do arquivo cpu.txt
    for linha in arquivo.read_text().splitlines():

        campos = linha.split()

        # Ignorando cabeçalhos e linhas inválidas
        if len(campos) < 4:
            continue

        if campos[0].count(":") != 2:
            continue

        if not campos[0][0].isdigit():
            continue

        # Separação de horas, minutos e segundos
        h, m, s = map(int, campos[0].split(":"))

        # Compatibilidade com horários AM/PM
        if campos[1] in ("AM", "PM"):

            periodo = campos.pop(1)

            h = h % 12

            if periodo == "PM":
                h += 12

        # Identificação da CPU
        cpu = campos[1]

        if cpu != "all" and not cpu.isdigit():
            continue

        # Conversão do horário para segundos
        horario = h * 3600 + m * 60 + s

        # Tempo relativo ao início do experimento
        t = (
            horario - inicio_segundos + 43200
        ) % 86400 - 43200

        # Seleção das amostras durante o experimento
        if 1 <= t <= duracao_total:

            idle = float(campos[-1].replace(",", "."))

            uso = 100 - idle

            amostras.setdefault(cpu, []).append(
                (t, uso)
            )

    # Verificação da existência de amostras
    if "all" not in amostras:

        raise ValueError(
            f"{pasta}: sem amostras de CPU"
        )

    # Estatísticas da utilização da CPU
    print()
    print(f"Utilização da CPU - {pasta.name}")

    for cpu, serie in amostras.items():

        tempos, usos = np.asarray(serie).T

        print(
            f"CPU {cpu}: "
            f"Amostras = {len(usos)} | "
            f"Média = {usos.mean():.2f}% | "
            f"Máxima = {usos.max():.2f}%"
        )

    # Verificação da cobertura temporal da CPU
    processadores = [
        cpu for cpu in amostras
        if cpu.isdigit()
    ]

    if not processadores:

        raise ValueError(
            f"{pasta}: sem dados individuais de CPU"
        )

    for cpu, serie in amostras.items():

        tempos, usos = np.asarray(serie).T

        if not np.isfinite(usos).all():

            raise ValueError(
                f"{pasta}: valores inválidos na CPU {cpu}"
            )

        if tempos[0] > 3 or tempos[-1] < duracao_total - 2:

            raise ValueError(
                f"{pasta}: cobertura incompleta da CPU {cpu}"
            )

        intervalos = np.diff(tempos)

        if np.any(intervalos <= 0):

            raise ValueError(
                f"{pasta}: tempos fora de ordem na CPU {cpu}"
            )

        if np.any(intervalos > 1.5):

            print(
                f"Atenção: lacunas no monitoramento "
                f"da CPU {cpu}"
            )

    # Consolidação dos resultados de CPU
    uso_global = np.asarray(amostras["all"])[:, 1]

    maxima_individual = max(
        uso
        for cpu in processadores
        for tempo, uso in amostras[cpu]
    )

    quantidade_minima = min(
        len(amostras[cpu])
        for cpu in processadores
    )

    return {
        "cpu_media_pct": uso_global.mean(),
        "cpu_max_global_pct": uso_global.max(),
        "cpu_max_nucleo_pct": maxima_individual,
        "cpu_amostras_min": quantidade_minima
    }

# Verificação dos parâmetros experimentais
def verificar_rodada(pasta):

    fluxos, meta = ig.load_run(str(pasta))

    esperado = {
        "n": 2,
        "bw": 10,
        "buffer": 100,
        "qdisc": "pfifo",
        "stagger": 15,
        "duration": 150,
        "interval": 0.01,
        "qmon": True,
        "loss": 0,
        "ecn": False
    }

    for parametro, valor in esperado.items():

        if meta["args"].get(parametro) != valor:

            raise ValueError(
                f"{pasta}: parâmetro {parametro} "
                f"diferente do esperado"
            )

    if meta["rtt_prop_ms_por_fluxo"] != [40, 40]:
        raise ValueError(f"{pasta}: RTT incorreto")

    if meta["cc_por_fluxo"] != ["reno", "reno"]:
        raise ValueError(f"{pasta}: algoritmo incorreto")

    if list(fluxos) != ["flow1", "flow2"]:
        raise ValueError(f"{pasta}: verificar arquivos dos fluxos")

    # Verificação da continuidade temporal
    fila = pd.read_csv(pasta / "queue.csv")

    arquivos = {
        **fluxos,
        "fila": fila
    }

    for nome, dados in arquivos.items():

        tempos = dados["t_s"].to_numpy()

        if len(tempos) < 2:
            raise ValueError(
                f"{pasta}/{nome}: amostras insuficientes"
            )

        if not np.isfinite(tempos).all():
            raise ValueError(
                f"{pasta}/{nome}: tempos inválidos"
            )

        intervalos = np.diff(tempos)

        if np.any(intervalos <= 0):
            raise ValueError(
                f"{pasta}/{nome}: tempo fora de ordem"
            )

        inicio_maximo = 16 if nome == "flow2" else 1

        if tempos[0] > inicio_maximo or tempos[-1] < 164:
            raise ValueError(
                f"{pasta}/{nome}: verificar duração da coleta"
            )

        print(f"\n{nome}")
        print(f"Amostras: {len(tempos)}")
        print(f"Início: {tempos[0]:.4f} s")
        print(f"Fim: {tempos[-1]:.4f} s")
        print(f"Intervalo médio: {intervalos.mean():.6f} s")
        print(f"Maior intervalo: {intervalos.max():.6f} s")
        print(
            f"Intervalos acima de 100 ms: "
            f"{np.sum(intervalos > 0.1000001)}"
        )
    # Verificação da vazão útil dos fluxos

    taxas = []

    for nome, dados in fluxos.items():

        arquivo = pasta / f"iperf_{nome}.json"

        iperf = json.loads(arquivo.read_text())

        # Verificação de erros do iperf3

        if iperf.get("error"):
            raise ValueError(
                f"{pasta}/{nome}: erro no iperf3"
            )

        # Verificação do algoritmo de congestionamento

        if set(dados["cc"]) != {"reno"}:
            raise ValueError(
                f"{pasta}/{nome}: algoritmo diferente de Reno"
            )

        # Verificação da duração da transmissão

        duracao = iperf["end"]["sum_received"]["seconds"]

        duracao_esperada = 165 if nome == "flow1" else 150

        if duracao < duracao_esperada - 1:
            raise ValueError(
                f"{pasta}/{nome}: transmissão incompleta"
            )

        # Cálculo da vazão útil

        vazao = ig.throughput_mbps(
            dados,
            16,
            165
        )

        if not np.isfinite(vazao) or vazao <= 0:
            raise ValueError(
                f"{pasta}/{nome}: vazão inválida"
            )

        taxas.append(vazao)

    # Vazão agregada e utilização útil do enlace

    C = meta["args"]["bw"]

    vazao_total = sum(taxas)

    utilizacao = 100 * vazao_total / C

    print()
    print("Verificação da vazão útil")

    print(f"Fluxo 1: {taxas[0]:.6f} Mb/s")
    print(f"Fluxo 2: {taxas[1]:.6f} Mb/s")
    print(f"Vazão agregada: {vazao_total:.6f} Mb/s")
    print(f"Capacidade do gargalo: {C} Mb/s")
    print(f"Utilização útil: {utilizacao:.2f}%")

    # Verificação da utilização da CPU
    cpu = verificar_cpu(pasta, meta)

    # Consolidação das informações experimentais
    info = {
        **cpu,
        "vazao1_Mbps": taxas[0],
        "vazao2_Mbps": taxas[1],
        "total_Mbps": vazao_total,
        "utilizacao_util_pct": utilizacao,
        "commit": meta["commit"]
    }

    return fluxos, info

# Análise dos ciclos do AIMD
def analisar_ciclos(rep, pasta, fluxos, margem=10, delta=0.25, filtrar_extras=True):

    # Alinhamento temporal das janelas
    t, X, nomes = ig.aligned(
        fluxos,
        dt=0.01
    )

    # Intervalo comum de atividade dos fluxos
    inicio = max(
        dados["t_s"].min()
        for dados in fluxos.values()
    )

    fim = min(
        165,
        *(dados["t_s"].max()
          for dados in fluxos.values())
    )

    # Armazenamento dos eventos
    sinais = []
    lacunas = []
    primeiras = []

    # Detecção das reduções de janela
    for nome, dados in fluxos.items():

        reducoes, timeouts = ig.detect_backoffs(
            dados["t_s"],
            dados["cwnd_pkts"],
            dados["ssthresh_pkts"]
        )

        if len(timeouts) > 0 or len(reducoes) == 0:

            raise ValueError(
                f"{pasta}/{nome}: revisar timeouts "
                f"ou ausência de reduções"
            )

        # Primeira redução de cada fluxo
        primeiras.append(reducoes[0])

        # Reduções durante a competição
        sinais.extend(
            (instante, nome)
            for instante in reducoes
            if inicio < instante < fim
        )

        # Identificação das lacunas temporais
        tempos = dados["t_s"].to_numpy()

        for k in np.where(np.diff(tempos) > 0.1000001)[0]:

            lacunas.append(
                (tempos[k], tempos[k + 1])
            )

    # Agrupamento dos eventos de congestionamento
    eventos = []

    for instante, nome in sorted(sinais):

        if (
            not eventos
            or instante - eventos[-1][0][0] > delta
        ):

            eventos.append([])

        eventos[-1].append(
            (instante, nome)
        )

    # Contabilização dos eventos sincronizados
    sincronizados = sum(
        len({nome for instante, nome in evento}) == 2
        for evento in eventos
    )

    individuais = len(eventos) - sincronizados

    # Resultados preliminares
    print()
    print(f"Análise dos ciclos - rep{rep}")
    print(f"Total de sinais: {len(sinais)}")
    print(f"Total de eventos: {len(eventos)}")
    print(f"Eventos sincronizados: {sincronizados}")
    print(f"Eventos individuais: {individuais}")
    print(f"Lacunas temporais: {len(lacunas)}")
    print(f"Primeiras reduções: {primeiras}")

    # Identificação de reduções adicionais
    extras = []

    for nome, dados in fluxos.items():

        w = dados["cwnd_pkts"]

        s = dados["ssthresh_pkts"]

        nova_reducao = (
            (w.diff() < 0)
            & (s.diff() < 0)
            & (w.shift() <= s.shift())
        )

        extras.extend(
            dados["t_s"][nova_reducao]
        )
    # Construção dos ciclos consecutivos

    linhas = []

    for m, (a, b) in enumerate(
        zip(eventos, eventos[1:]),
        start=1
    ):

        # Instantes dos eventos consecutivos
        ta = a[0][0]
        tb = b[0][0]

        # Últimas amostras antes das reduções
        i, j = np.searchsorted(t, [ta, tb]) - 1

        # Vetores das janelas de congestionamento
        x = X[i]
        y = X[j]

        # Direção justa
        mu = np.ones(2)

        # Cálculo da injustiça
        U_m = ig.unfairness(x, mu)

        U_seguinte = ig.unfairness(y, mu)

        # Critérios de seleção dos ciclos
        motivo = "limpo"

        # Ciclos iniciais
        if ta <= max(primeiras):

            motivo = "inicial"

        # Redução conjunta dos dois fluxos
        elif (
            len(a) != 2
            or len({nome for instante, nome in a}) != 2
        ):

            motivo = "sem reducao conjunta inicial"

        # Lacunas temporais
        elif any(
            inicio_lacuna < tb
            and fim_lacuna > t[i]
            for inicio_lacuna, fim_lacuna in lacunas
        ):

            motivo = "lacuna"

        # Reduções adicionais
        elif filtrar_extras and any(
            ta < z < tb
            and z not in [instante for instante, nome in a]
            for z in extras
        ):

            motivo = "queda adicional"

        # Piso de ruído
        elif (
            U_m <= margem / x.sum()**2
            or U_seguinte <= margem / y.sum()**2
        ):

            motivo = "piso"

        # Razão entre injustiças consecutivas
        if motivo == "limpo":

            razao = U_seguinte / U_m

        else:

            razao = np.nan

        # Armazenamento dos resultados
        linhas.append({
            "rep": rep,
            "m": m,
            "t_m": t[i],
            "t_seguinte": t[j],
            "U_m": U_m,
            "U_seguinte": U_seguinte,
            "criterio": motivo,
            "razao": razao
        })
    return pd.DataFrame(linhas)

# Intervalo de confiança de 95%
def intervalo_confianca(resumo):

    # Médias das repetições
    medias = resumo["media"].to_numpy()

    n = len(medias)

    # Verificação das repetições
    if n < 3:

        raise ValueError(
            "São necessárias pelo menos três repetições"
        )

    if not np.isfinite(medias).all():

        raise ValueError(
            "Existem médias inválidas"
        )

    if resumo["rep"].duplicated().any():

        raise ValueError(
            "Existem repetições duplicadas"
        )

    # Média das repetições
    media = np.mean(medias)

    # Desvio padrão amostral
    desvio = np.std(medias, ddof=1)

    # Graus de liberdade
    gl = n - 1

    # Valor crítico da distribuição t de Student
    critico = student.ppf(0.975, gl)

    # Erro padrão
    erro_padrao = desvio / np.sqrt(n)

    # Margem de erro
    margem = critico * erro_padrao

    # Limites do intervalo de confiança
    inferior = media - margem

    superior = media + margem

    return {
        "n": n,
        "media": media,
        "desvio": desvio,
        "gl": gl,
        "critico": critico,
        "erro_padrao": erro_padrao,
        "margem": margem,
        "inferior": inferior,
        "superior": superior
    }

def analisar_serie():

    controles = []
    registros = []

    for rep in range(2, 7):

        pasta = BASE / f"rep{rep}"

        fluxos, info = verificar_rodada(pasta)

        ciclos = analisar_ciclos(
            rep,
            pasta,
            fluxos
        )

        registros.append(ciclos)

        controles.append({
            "rep": rep,
            "limpos": ciclos["razao"].count(),
            "media": ciclos["razao"].mean(),
            **info
        })

    todos = pd.concat(
        registros,
        ignore_index=True
    )

    resumo = pd.DataFrame(controles)

    print()
    print("=" * 60)
    print("CLASSIFICAÇÃO DOS CICLOS")
    print("=" * 60)

    print(todos["criterio"].value_counts())

    print()
    print(f"Total de ciclos: {len(todos)}")

    print(
        f"Ciclos limpos: "
        f"{todos['razao'].count()}"
    )

    print()
    print("RESULTADOS POR REPETIÇÃO")

    print(
        resumo[
            ["rep", "limpos", "media"]
        ].round(6).to_string(index=False)
    )

    # Estatísticas da questão 4.4
    estatisticas = intervalo_confianca(resumo)

    # Média considerando todos os ciclos
    media_ciclos = todos["razao"].mean()

    # Previsão teórica do TCP Reno
    beta = 0.5

    previsao = beta**2

    # Verificação da compatibilidade com a teoria
    compativel = (
        estatisticas["inferior"]
        <= previsao
        <= estatisticas["superior"]
    )

    print()
    print("=" * 60)
    print("QUESTÃO 4.4 - INTERVALO DE CONFIANÇA")
    print("=" * 60)

    print(f"Repetições: {estatisticas['n']}")

    print(f"Graus de liberdade: {estatisticas['gl']}")

    print(f"Média dos ciclos: {media_ciclos:.6f}")

    print(
        f"Média das repetições: "
        f"{estatisticas['media']:.6f}"
    )

    print(
        f"Desvio padrão amostral: "
        f"{estatisticas['desvio']:.6f}"
    )

    print(
        f"Valor crítico: "
        f"{estatisticas['critico']:.6f}"
    )

    print(
        f"Erro padrão: "
        f"{estatisticas['erro_padrao']:.6f}"
    )

    print(
        f"Margem de erro: "
        f"{estatisticas['margem']:.6f}"
    )

    print(
        f"IC 95%: "
        f"[{estatisticas['inferior']:.6f}, "
        f"{estatisticas['superior']:.6f}]"
    )

    print(f"Previsão teórica: {previsao:.6f}")

    print(f"Compatível com a previsão: {compativel}")

    # Salvando os resultados experimentais
    DESTINO.mkdir(
        parents=True,
        exist_ok=True
    )

    # Todos os ciclos analisados
    arquivo_ciclos = DESTINO / "ciclos_p4.csv"

    todos.to_csv(
        arquivo_ciclos,
        index=False
    )

    # Estatísticas de cada repetição
    arquivo_resumo = DESTINO / "resumo_p4.csv"

    resumo.to_csv(
        arquivo_resumo,
        index=False
    )

    print()
    print("Resultados salvos em:")

    print(arquivo_ciclos)
    print(arquivo_resumo)

# Análise de sensibilidade dos critérios metodológicos
def analisar_sensibilidade():

    # Configurações investigadas
    cenarios = {

        "Referencia": {
            "delta": 0.25,
            "margem": 10,
            "filtrar_extras": True
        },

        "Delta 200 ms": {
            "delta": 0.20,
            "margem": 10,
            "filtrar_extras": True
        },

        "Delta 300 ms": {
            "delta": 0.30,
            "margem": 10,
            "filtrar_extras": True
        },

        "Margem 4": {
            "delta": 0.25,
            "margem": 4,
            "filtrar_extras": True
        },

        "Sem filtro adicional": {
            "delta": 0.25,
            "margem": 10,
            "filtrar_extras": False
        }

    }

    resultados = []

    # Análise das cinco repetições originais
    for rep in range(2, 7):

        pasta = BASE / f"rep{rep}"

        fluxos, info = verificar_rodada(pasta)

        # Avaliação de cada cenário
        for nome, parametros in cenarios.items():

            ciclos = analisar_ciclos(
                rep,
                pasta,
                fluxos,
                **parametros
            )

            media = ciclos["razao"].mean()

            quantidade = ciclos["razao"].count()

            if quantidade == 0 or not np.isfinite(media):

                raise ValueError(
                    f"Resultado inválido em {nome}, rep{rep}"
                )

            resultados.append({
                "cenario": nome,
                "rep": rep,
                "limpos": quantidade,
                "media": media,
                **parametros
            })

    # Construção da tabela
    tabela = pd.DataFrame(resultados)

    # Estatísticas por cenário
    consolidado = []

    for nome in cenarios:

        dados = tabela[
            tabela["cenario"] == nome
        ]

        estatisticas = intervalo_confianca(dados)

        consolidado.append({

            "cenario": nome,

            "ciclos": dados["limpos"].sum(),

            "media": estatisticas["media"],

            "desvio": estatisticas["desvio"],

            "inferior": estatisticas["inferior"],

            "superior": estatisticas["superior"]

        })

    resumo = pd.DataFrame(consolidado)

    # Apresentação dos resultados
    print()
    print("=" * 80)
    print("ANÁLISE DE SENSIBILIDADE")
    print("=" * 80)

    print(
        resumo.round(6).to_string(index=False)
    )

    # Salvando os resultados
    DESTINO.mkdir(
        parents=True,
        exist_ok=True
    )

    tabela.to_csv(
        DESTINO / "sensibilidade_repeticoes.csv",
        index=False
    )

    resumo.to_csv(
        DESTINO / "sensibilidade_resumo.csv",
        index=False
    )

    print()
    print("Resultados da análise de sensibilidade salvos.")

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Análise experimental dos ciclos AIMD"
    )

    parser.add_argument(
        "--sensibilidade",
        action="store_true",
        help="Executa a análise de sensibilidade da Parte 4"
    )

    args = parser.parse_args()

    if args.sensibilidade:

        analisar_sensibilidade()

    else:

        analisar_serie()