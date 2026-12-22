#!/bin/bash

# Trabalho Final de Redes de Computadores - 2026.2
# Parte 5 - Leis de escala janela x perda
#
# Adaptado do run_p4.sh desenvolvido.
# Base original: ig_starter/run_p4.sh
# Origem: https://github.com/danielsadoc/trabalho-redes-ig
# Versão original: 03413b9
#
# Uso: sudo ./run_p5.sh
# Verificação: sudo ./run_p5.sh --verificar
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
REPS=5          # Repetições por probabilidade de perda
CC=reno         # Algoritmo de congestionamento
N=1             # Número de fluxos
RTT=100         # RTT de propagação em ms
BW=50           # Capacidade do gargalo em Mb/s
B=2000          # Buffer em pacotes
STAGGER=0       # Sem defasagem entre fluxos
DUR=200         # Duração de cada experimento em segundos
INTERVAL=0.01   # Intervalo de amostragem em segundos
TRANSIENTE=20   # Período inicial descartado na análise

# Probabilidades de perda e respectivos valores percentuais
CONFIGURACOES=(
    "2e-4 0.02"
    "1e-3 0.1"
    "5e-3 0.5"
    "2e-2 2"
)

# ============================================
# Modos de execução
# ============================================

MODO="completo"

BASE="dados/p5/lcarlos"

if [[ "${1:-}" == "--piloto" ]]; then

    MODO="piloto"

    REPS=1

    CONFIGURACOES=(
        "1e-3 0.1"
    )

    BASE="dados/p5/piloto"

    shift

fi

# Duração total de cada rodada
TOTAL=$((DUR + (N - 1) * STAGGER))

# Número total de experimentos
EXPERIMENTOS=$((${#CONFIGURACOES[@]} * REPS))

# Apresentação dos parâmetros experimentais
echo "========================================"
echo "Parte 5 - Leis de escala janela x perda"
echo "========================================"

echo "Diretório atual: $PWD"
echo "Algoritmo: $CC"
echo "Número de fluxos: $N"
echo "RTT: $RTT ms"
echo "Capacidade: $BW Mb/s"
echo "Buffer: $B pacotes"
echo "Duração de cada rodada: $DUR s"
echo "Transiente: $TRANSIENTE s"
echo "Intervalo de amostragem: $INTERVAL s"
echo "Repetições por configuração: $REPS"
echo "Total de experimentos: $EXPERIMENTOS"
echo "Diretório de saída: $BASE"

echo "Modo de execução: $MODO"

echo
echo "Configurações de perda:"

for configuracao in "${CONFIGURACOES[@]}"; do

    read -r P LOSS <<< "$configuracao"

    echo "p = $P | --loss = $LOSS%"

done

# Verificação de privilégios administrativos
if [[ $EUID -ne 0 ]]; then

    echo "Erro: execute o script com sudo."
    echo "Uso: sudo ./run_p5.sh"
    echo "Uso: sudo ./run_p5.sh [--piloto] [--verificar]"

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

    echo "Uso: sudo ./run_p5.sh [--verificar]"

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

    echo "Probabilidade de perda: $P"
    echo "Perda configurada no netem: $LOSS%"

    "$PYTHON" ig_starter/dumbbell.py \
        --n "$N" \
        --cc "$CC" \
        --rtt-ms "$RTT" \
        --bw "$BW" \
        --buffer "$B" \
        --loss "$LOSS" \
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
        "iperf_flow1.json"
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

from analises.analisar_p5 import verificar_rodada

pasta = Path(sys.argv[1])

fluxos, info = verificar_rodada(pasta)

print()
print("Resumo da validação experimental")

print(f"Probabilidade de perda: {info['p']}")

print(
    f"Janela média: "
    f"{info['W_media']:.6f} pacotes"
)

print(
    f"CPU média: "
    f"{info['cpu_media_pct']:.2f}%"
)

print(
    f"CPU máxima individual: "
    f"{info['cpu_max_nucleo_pct']:.2f}%"
)

print(
    f"Vazão útil: "
    f"{info['vazao_Mbps']:.6f} Mb/s"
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

    "$PYTHON" - "$RODADA" "$REP" "$TZ" \
        "$P" "$LOSS" "$TRANSIENTE" <<'PY'
import sys
import json
import math

from pathlib import Path

pasta = Path(sys.argv[1])

repeticao = int(sys.argv[2])

fuso = sys.argv[3]

p = float(sys.argv[4])

perda_percentual = float(sys.argv[5])

transiente = float(sys.argv[6])

arquivo = pasta / "metadata.json"

meta = json.loads(arquivo.read_text())

# Verificação da conversão entre probabilidade e porcentagem

if not math.isclose(p * 100, perda_percentual):
    raise ValueError(
        "Inconsistência entre p e a perda percentual"
    )

# Verificação da perda configurada no experimento

if not math.isclose(meta["args"]["loss"], perda_percentual):
    raise ValueError(
        "A perda registrada difere da perda solicitada"
    )

# Informações complementares da rodada

meta["repeticao"] = repeticao

meta["topologia"] = "haltere (dumbbell)"

meta["parte"] = 5

meta["serie"] = pasta.parent.parent.name

meta["configuracao"] = pasta.parent.name

meta["fuso"] = fuso

meta["p"] = p

meta["perda_percentual"] = perda_percentual

meta["transiente_s"] = transiente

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
# Execução dos experimentos da Parte 5
# ============================================
criar_serie

CONTADOR=0

# Percorrendo as probabilidades de perda
for configuracao in "${CONFIGURACOES[@]}"; do

    read -r P LOSS <<< "$configuracao"

    echo
    echo "========================================"
    echo "Nova configuração experimental"
    echo "========================================"

    echo "Probabilidade de perda: $P"
    echo "Perda percentual: $LOSS%"

    # Diretório da configuração
    DIRETORIO="$SERIE/${CC}-p${P}"

    mkdir "$DIRETORIO"

    if [[ -n "${SUDO_UID:-}" ]]; then

        chown "$SUDO_UID:$SUDO_GID" "$DIRETORIO"

    fi

    # Repetições da configuração atual
    for REP in $(seq 1 "$REPS"); do

        CONTADOR=$((CONTADOR + 1))

        echo
        echo "========================================"
        echo "Experimento $CONTADOR de $EXPERIMENTOS"
        echo "Repetição $REP de $REPS"
        echo "========================================"

        # Criação do diretório da rodada
        RODADA="$DIRETORIO/rep${REP}"

        mkdir "$RODADA"

        echo "Diretório: $RODADA"

        # Registro das condições experimentais
        registrar_ambiente

        # Inicialização do monitoramento da CPU
        iniciar_cpu

        # Execução do Mininet
        executar_experimento

        # Encerramento do monitoramento
        encerrar_cpu

        # Verificação dos arquivos produzidos
        verificar_arquivos

        # Complementação dos metadados
        complementar_metadados

        # Validação experimental
        validar_rodada

        # Devolução das permissões
        devolver_permissoes

        echo
        echo "Experimento $CONTADOR concluído com sucesso."

        echo "Resultados em: $RODADA"

        RODADA=""

    done

done

# ============================================
# Finalização dos experimentos
# ============================================

echo
echo "========================================"
echo "Experimentos da Parte 5 concluídos"
echo "========================================"

echo "Modo de execução: $MODO"

echo "Configurações: ${#CONFIGURACOES[@]}"

echo "Repetições por configuração: $REPS"

echo "Total de experimentos: $CONTADOR"

echo "Resultados armazenados em: $SERIE"
