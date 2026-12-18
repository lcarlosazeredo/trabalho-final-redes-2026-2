import csv
import json
import re
import sys
from pathlib import Path
from statistics import mean, stdev


def analisar(rodada):

    # Parâmetros do experimento
    meta = json.loads((rodada / "metadata.json").read_text())

    C = meta["args"]["bw"] * 1_000_000
    rtt_prop = float(meta["args"]["rtt_ms"])

    # Leitura das amostras de RTT
    texto = (rodada / "ping.txt").read_text()

    tempos = re.findall(
        r"^\[\d+\.\d+\].*time=([\d.]+) ms",
        texto,
        re.M
    )

    rtt = [float(t) for t in tempos]

    # Leitura das amostras da fila
    with (rodada / "queue.csv").open() as arquivo:
        fila = list(csv.DictReader(arquivo))

    # Ocupação média da fila
    Q = mean(int(linha["backlog_pkts"]) for linha in fila)

    octetos = mean(
        int(linha["backlog_bytes"]) for linha in fila
    )

    # Estimativa do RTT considerando pacotes de 1500 bytes
    por_pacotes = rtt_prop + 1000 * Q * 1500 * 8 / C

    # Estimativa utilizando a ocupação real em bytes
    por_bytes = rtt_prop + 1000 * octetos * 8 / C

    # Resultados
    print(f"\n{rodada} ({len(rtt)} respostas)")
    print(f"RTT médio medido: {mean(rtt):.1f} ms")
    print(f"Desvio padrão amostral: {stdev(rtt):.1f} ms")
    print(f"Ocupação média: {Q:.2f} pacotes")
    print(f"RTT estimado por pacotes: {por_pacotes:.1f} ms")
    print(f"RTT estimado por bytes: {por_bytes:.1f} ms")


if __name__ == "__main__":
    for pasta in sys.argv[1:]:
        analisar(Path(pasta))