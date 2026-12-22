from pathlib import Path
import json
import math
import re

import numpy as np
import pandas as pd

from ig_starter import ig_metrics as ig

from analises.ciclos_p4 import verificar_cpu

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