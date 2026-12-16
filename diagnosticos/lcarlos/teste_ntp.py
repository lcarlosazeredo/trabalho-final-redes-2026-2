import os
import subprocess
import time

duracao = 105

inicio = time.monotonic()
diferenca_anterior = time.time() - time.monotonic()
pacotes_anterior = None

print("Iniciando monitoramento do NTP...\n")

while time.monotonic() - inicio < duracao:

    resultado = subprocess.check_output(
        ["timedatectl", "timesync-status"],
        text=True,
        env={**os.environ, "LC_ALL": "C"}
    )

    dados = {}

    for linha in resultado.splitlines():
        chave, _, valor = linha.partition(":")
        dados[chave.strip()] = valor.strip()

    pacotes = int(dados["Packet count"])
    offset = dados["Offset"]

    agora = time.monotonic()
    diferenca = time.time() - agora
    salto = diferenca - diferenca_anterior

    if pacotes != pacotes_anterior or abs(salto) > 0.1:
        print(f"Tempo: {agora - inicio:.3f} s")
        print(f"Pacotes NTP: {pacotes}")
        print(f"Offset NTP: {offset}")
        print(f"Salto do relogio: {salto * 1000:.3f} ms")
        print(flush=True)

    diferenca_anterior = diferenca
    pacotes_anterior = pacotes

    time.sleep(0.5)

print("Monitoramento finalizado.")