#!/bin/bash

# Trabalho Final de Redes de Computadores - 2026.2
# Parte 4 - Medindo a decomposição pitagórica
#
# Adaptado de ig_starter/run_p4.sh
# Origem: https://github.com/danielsadoc/trabalho-redes-ig
# Versão original: 03413b9
#
# Uso: sudo ./run_p4.sh
set -euo pipefail

# Diretório raiz do projeto
cd -- "$(dirname -- "$0")"

# Configuração do ambiente
export LC_ALL=C
export S_TIME_FORMAT=ISO
export PYTHONDONTWRITEBYTECODE=1

# Identificação do fuso horário
FUSO=$(timedatectl show --property=Timezone --value 2>/dev/null || true)

export TZ="${FUSO:-UTC}"

# Parâmetros experimentais
REPS=5          # Número de repetições
CC=reno         # Algoritmo de congestionamento
N=2             # Número de fluxos
RTT=40          # RTT de propagação em ms
BW=10           # Capacidade do gargalo em Mb/s
B=100           # Buffer em pacotes
STAGGER=15      # Defasagem entre os fluxos em segundos
DUR=150         # Duração após o último início em segundos
INTERVAL=0.01   # Intervalo de amostragem em segundos

# Duração total de cada rodada
TOTAL=$((DUR + (N - 1) * STAGGER))

# Diretório reservado para novas execuções
BASE="dados/p4/reproducao"

# Apresentação dos parâmetros experimentais
echo "========================================"
echo "Parte 4 - Decomposição pitagórica"
echo "========================================"

echo "Diretório atual: $PWD"
echo "Algoritmo: $CC"
echo "Número de fluxos: $N"
echo "RTT: $RTT ms"
echo "Capacidade: $BW Mb/s"
echo "Buffer: $B pacotes"
echo "Defasagem: $STAGGER s"
echo "Duração: $DUR s"
echo "Duração total: $TOTAL s"
echo "Intervalo de amostragem: $INTERVAL s"
echo "Repetições: $REPS"
echo "Diretório de saída: $BASE"

# Verificação de privilégios administrativos
if [[ $EUID -ne 0 ]]; then

    echo "Erro: execute o script com sudo."
    echo "Uso: sudo ./run_p4.sh"

    exit 1

fi

# Verificação dos programas necessários
echo
echo "Verificando dependências..."

PROGRAMAS=(
    mn
    iperf3
    ovs-vsctl
    ovs-appctl
    mpstat
    tc
    ss
    ethtool
    git
    flock
    pgrep
    stdbuf
    modprobe
    sysctl
)

for programa in "${PROGRAMAS[@]}"; do

    if ! command -v "$programa" > /dev/null 2>&1; then

        echo "Erro: programa ausente - $programa"

        exit 1

    fi

    echo "[OK] $programa"

done

# Utilização do Python do sistema

PYTHON=/usr/bin/python3

echo
echo "Verificando ambiente Python..."

if [[ ! -x "$PYTHON" ]]; then

    echo "Erro: Python do sistema indisponível."

    exit 1

fi

"$PYTHON" --version

# Verificação das bibliotecas
"$PYTHON" -c "
import mininet
import numpy
import pandas
import matplotlib
import scipy
"

echo "[OK] Bibliotecas Python disponíveis"

# Verificação do Open vSwitch
echo
echo "Verificando Open vSwitch..."

if ! ovs-vsctl --timeout=5 show > /dev/null 2>&1; then

    echo "Erro: banco de dados do Open vSwitch indisponível."
    echo "Verifique o serviço openvswitch-switch."

    exit 1

fi

if ! ovs-appctl -t ovs-vswitchd version > /dev/null 2>&1; then

    echo "Erro: processo ovs-vswitchd indisponível."

    exit 1

fi

echo "[OK] Open vSwitch disponível"

# Verificação do algoritmo de congestionamento
echo
echo "Verificando algoritmo de congestionamento..."

ALGORITMOS=$(sysctl -n net.ipv4.tcp_available_congestion_control)

echo "Algoritmos disponíveis: $ALGORITMOS"

if ! grep -qw "$CC" <<< "$ALGORITMOS"; then

    echo "Erro: algoritmo $CC indisponível."

    exit 1

fi

echo "[OK] TCP $CC disponível"

# Carregamento dos módulos do kernel
echo
echo "Verificando módulos do kernel..."

MODULOS=(
    sch_netem
    sch_htb
)

for modulo in "${MODULOS[@]}"; do

    if modprobe "$modulo"; then

        echo "[OK] $modulo disponível"

    elif [[ -d "/sys/module/$modulo" ]]; then

        echo "[OK] $modulo integrado ao kernel"

    else

        echo "Aviso: não foi possível confirmar $modulo."
        echo "Verificar a configuração do controle de tráfego."

    fi

done

# Verificação das métricas TCP
echo
echo "Verificando configuração das métricas TCP..."

METRICAS=$(sysctl -n net.ipv4.tcp_no_metrics_save)

echo "tcp_no_metrics_save = $METRICAS"

if [[ "$METRICAS" == "1" ]]; then

    echo "[OK] Salvamento de métricas TCP desativado"

else

    echo "Aviso: salvamento de métricas ativo no sistema."
    echo "O dumbbell.py configura esse parâmetro nos hosts."

fi

# Verificação do ambiente e do relógio

echo
echo "Verificando ambiente experimental..."

echo "Kernel Linux:"
uname -r

echo "Tempo de atividade:"
uptime

echo
echo "Estado do relógio:"

if command -v timedatectl > /dev/null 2>&1; then

    timedatectl status || echo "Aviso: timedatectl indisponível"

else

    date -Is

fi

# Identificação do WSL
if grep -qi microsoft /proc/sys/kernel/osrelease; then

    echo
    echo "Ambiente WSL identificado"

    # Estado do serviço de sincronização
    if systemctl is-active --quiet systemd-timesyncd; then

        echo "Aviso: systemd-timesyncd ativo no WSL."
        echo "Recomenda-se verificar possíveis saltos do relógio."

    else

        echo "systemd-timesyncd não está ativo"

    fi

    # Sincronização implícita do Hyper-V
    ARQUIVO_HV="/sys/module/hv_utils/parameters/timesync_implicit"

    if [[ -r "$ARQUIVO_HV" ]]; then

        TIMESYNC=$(cat "$ARQUIVO_HV")

        echo "Hyper-V timesync_implicit = $TIMESYNC"

    fi

else

    echo "Ambiente Linux fora do WSL"

fi

# Proteção contra execuções simultâneas
echo
echo "Verificando execuções simultâneas..."

ARQUIVO_LOCK="/run/trabalho-redes-mininet.lock"

exec 9>>"$ARQUIVO_LOCK"

if ! flock -n 9; then

    echo "Erro: outra coleta já está em execução."

    exit 1

fi

# Verificação de instâncias do Mininet
if pgrep -x mn > /dev/null ||
   pgrep -f '(^|[[:space:]/])dumbbell[.]py([[:space:]]|$)' > /dev/null; then

    echo "Erro: foi identificada outra execução do Mininet."
    echo "Encerre a execução anterior antes de prosseguir."

    exit 1

fi

echo "[OK] Nenhuma execução conflitante identificada"

# Finalização das verificações preliminares
echo
echo "========================================"
echo "Verificações preliminares concluídas"
echo "========================================"

# Execução exclusiva das verificações
if [[ "${1:-}" == "--verificar" && $# -eq 1 ]]; then

    echo "Modo de verificação concluído."
    echo "Nenhuma rodada foi iniciada."

    exit 0

fi

# Verificação de argumentos inválidos
if [[ $# -ne 0 ]]; then

    echo "Uso: sudo ./run_p4.sh [--verificar]"

    exit 1

fi

# Criação de uma série independente de experimentos
criar_serie() {

    mkdir -p "$BASE"

    SERIE=$(mktemp -d "$BASE/${CC}-n${N}-B${B}-XXXXXXXX")

    # Permissões do usuário responsável pela execução

    if [[ -n "${SUDO_UID:-}" ]]; then

        chown "$SUDO_UID:$SUDO_GID" "$SERIE"

    fi

    echo
    echo "Diretório da série: $SERIE"

}

# Identificador do processo de monitoramento
PID_CPU=""

# Inicialização do monitoramento da CPU
iniciar_cpu() {

    echo "Iniciando monitoramento da CPU..."

    stdbuf -oL mpstat -P ALL 1 > "$RODADA/cpu.txt" &

    PID_CPU=$!

    sleep 2

    # Verificação do processo
    if ! kill -0 "$PID_CPU" 2>/dev/null; then

        echo "Erro: falha ao iniciar o monitoramento da CPU."

        exit 1

    fi

    # Verificação da existência de amostras
    if ! grep -Eq '[[:space:]]all[[:space:]]' "$RODADA/cpu.txt"; then

        echo "Erro: nenhuma amostra de CPU registrada."

        exit 1

    fi

    echo "[OK] Monitoramento iniciado. PID: $PID_CPU"

}

# Encerramento do monitoramento da CPU
encerrar_cpu() {

    if [[ -n "$PID_CPU" ]]; then

        echo "Encerrando monitoramento da CPU..."

        kill "$PID_CPU" 2>/dev/null || true

        wait "$PID_CPU" 2>/dev/null || true

        PID_CPU=""

        echo "[OK] Monitoramento encerrado"

    fi

}

# Registro das condições experimentais
registrar_ambiente() {

    echo "Registrando condições experimentais..."

    uptime > "$RODADA/uptime.txt"

    if command -v timedatectl > /dev/null 2>&1; then

        timedatectl status > "$RODADA/relogio.txt" 2>&1 ||
            date -Is >> "$RODADA/relogio.txt"

    else

        date -Is > "$RODADA/relogio.txt"

    fi

    echo "[OK] Condições experimentais registradas"

}

# Diretório da rodada atual
RODADA=""

# Devolução da propriedade dos arquivos ao usuário
devolver_permissoes() {

    if [[ -n "${SUDO_UID:-}" &&
          -n "$RODADA" &&
          -d "$RODADA" ]]; then

        chown --no-dereference \
            "$SUDO_UID:$SUDO_GID" \
            "$RODADA"

        find "$RODADA" -maxdepth 1 -type f \
            -exec chown --no-dereference \
            "$SUDO_UID:$SUDO_GID" {} +

    fi

}

# Tratamento de interrupções e encerramentos
trap 'encerrar_cpu; devolver_permissoes' EXIT

trap 'exit 130' INT

trap 'exit 143' TERM

# Execução do experimento no Mininet
executar_experimento() {

    echo
    echo "Iniciando experimento no Mininet..."

    "$PYTHON" ig_starter/dumbbell.py \
        --n "$N" \
        --cc "$CC" \
        --rtt-ms "$RTT" \
        --bw "$BW" \
        --buffer "$B" \
        --stagger "$STAGGER" \
        --duration "$DUR" \
        --interval "$INTERVAL" \
        --qmon \
        --out "$RODADA"

    echo
    echo "[OK] Experimento finalizado"

}

# Verificação dos arquivos produzidos
verificar_arquivos() {

    echo
    echo "Verificando arquivos da rodada..."

    local arquivos=(
        "flow1.csv"
        "flow2.csv"
        "iperf_flow1.json"
        "iperf_flow2.json"
        "metadata.json"
        "queue.csv"
        "cpu.txt"
        "uptime.txt"
        "relogio.txt"
    )

    local arquivo

    for arquivo in "${arquivos[@]}"; do

        if [[ ! -s "$RODADA/$arquivo" ]]; then

            echo "Erro: arquivo ausente ou vazio - $arquivo"

            exit 1

        fi

        echo "[OK] $arquivo"

    done

}

# Validação dos dados experimentais
validar_rodada() {

    echo
    echo "Validando dados experimentais..."

    "$PYTHON" - "$RODADA" <<'PY'
import sys
from pathlib import Path

from analises.ciclos_p4 import verificar_rodada

pasta = Path(sys.argv[1])

fluxos, info = verificar_rodada(pasta)

print()
print("Resumo da validação experimental")

print(
    f"CPU média: "
    f"{info['cpu_media_pct']:.2f}%"
)

print(
    f"CPU máxima individual: "
    f"{info['cpu_max_nucleo_pct']:.2f}%"
)

print(
    f"Vazão agregada: "
    f"{info['total_Mbps']:.6f} Mb/s"
)

print(
    f"Utilização útil: "
    f"{info['utilizacao_util_pct']:.2f}%"
)

print(f"Commit: {info['commit']}")

PY

    echo "[OK] Dados experimentais verificados"

}

# Complementação dos metadados experimentais
complementar_metadados() {

    echo "Complementando metadados..."

    "$PYTHON" - "$RODADA" "$REP" "$TZ" <<'PY'
import sys
import json

from pathlib import Path

pasta = Path(sys.argv[1])

repeticao = int(sys.argv[2])

fuso = sys.argv[3]

arquivo = pasta / "metadata.json"

meta = json.loads(arquivo.read_text())

meta["repeticao"] = repeticao

meta["topologia"] = "haltere (dumbbell)"

meta["parte"] = 4

meta["serie"] = pasta.parent.name

meta["fuso"] = fuso

arquivo.write_text(
    json.dumps(
        meta,
        indent=2,
        ensure_ascii=False
    ) + "\n"
)

PY

    echo "[OK] Metadados complementados"

}

# ============================================
# Execução dos experimentos da Parte 4
# ============================================
criar_serie

for REP in $(seq 1 "$REPS"); do

    echo
    echo "========================================"
    echo "Repetição $REP de $REPS"
    echo "========================================"

    # Criação do diretório da rodada
    RODADA="$SERIE/rep${REP}"

    mkdir "$RODADA"

    echo "Diretório: $RODADA"

    # Registro das condições experimentais
    registrar_ambiente

    # Inicialização do monitoramento
    iniciar_cpu

    # Execução do Mininet
    executar_experimento

    # Encerramento do monitoramento
    encerrar_cpu

    # Verificação dos arquivos produzidos
    verificar_arquivos

    # Complementação dos metadados
    complementar_metadados

    # Validação dos dados experimentais
    validar_rodada

    # Devolução das permissões
    devolver_permissoes

    echo
    echo "Repetição $REP concluída com sucesso."

    echo "Resultados em: $RODADA"

    RODADA=""

done

# Finalização dos experimentos
echo
echo "========================================"
echo "Experimentos da Parte 4 concluídos"
echo "========================================"

echo "Total de repetições: $REPS"

echo "Resultados armazenados em: $SERIE"
