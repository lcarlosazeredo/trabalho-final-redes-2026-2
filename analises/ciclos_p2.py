import csv
import sys
from pathlib import Path
from statistics import median


def identificar_ciclos(rodada):

    # Leitura das amostras da janela de congestionamento
    with (rodada / "flow1.csv").open() as arquivo:

        leitor = csv.DictReader(arquivo)

        dados = [
            (float(linha["t_s"]), int(linha["cwnd_pkts"]))
            for linha in leitor
            if 10 <= float(linha["t_s"]) < 199
            and linha["cwnd_pkts"]
        ]

    # Remover valores consecutivos repetidos da janela
    janela = [dados[0]]

    for i in range(1, len(dados)):

        if dados[i][1] != dados[i - 1][1]:
            janela.append(dados[i])

    ciclos = []
    pico = None

    # Identificação dos máximos e mínimos locais
    for i in range(1, len(janela) - 1):

        anterior = janela[i - 1][1]
        atual = janela[i][1]
        seguinte = janela[i + 1][1]

        # Máximo local
        if anterior < atual > seguinte:
            pico = janela[i]

        # Mínimo local
        if anterior > atual < seguinte and pico is not None:

            vale = janela[i]

            ciclos.append({
                "tempo_pico": pico[0],
                "tempo_vale": vale[0],
                "pico": pico[1],
                "vale": vale[1],
                "beta": vale[1] / pico[1],
                "duracao_reducao": vale[0] - pico[0]
            })

            pico = None

    return ciclos


def analisar_ciclos(rodada):

    ciclos = identificar_ciclos(rodada)

    print(f"\n{rodada}")
    print(f"Pares de pico e vale: {len(ciclos)}")

    if not ciclos:
        return

    picos = [c["pico"] for c in ciclos]
    vales = [c["vale"] for c in ciclos]
    betas = [c["beta"] for c in ciclos]

    periodos = [
        ciclos[i]["tempo_pico"] - ciclos[i - 1]["tempo_pico"]
        for i in range(1, len(ciclos))
    ]

    print(f"Pico mediano: {median(picos):.2f}")
    print(f"Vale mediano: {median(vales):.2f}")
    print(f"Beta mediano: {median(betas):.4f}")

    if periodos:
        print(f"Periodo mediano: {median(periodos):.4f} s")


if __name__ == "__main__":

    for pasta in sys.argv[1:]:
        analisar_ciclos(Path(pasta))