#!/bin/bash
# Roda um comando dentro de um kernel Linux em modo usuario (UML) que usa o proprio
# sistema de arquivos do host como raiz (hostfs). Usado porque o kernel da maquina
# de experimentos nao tem sch_netem/sch_red/tcp_scalable e nao carrega modulos.
#   uso: ./rodar_uml.sh <diretorio de trabalho> <comando...>
set -e
UML=${UML:-$(dirname "$0")/linux-uml/linux}
MEM=${MEM:-1536M}
AQUI=$(cd "$(dirname "$0")" && pwd)
WD=$1; shift
ID=$(date +%s%N)
mkdir -p /tmp/uml   # fora de /tmp/*.log, que o "mn -c" apaga
CMDF=/tmp/uml/cmd_${ID}.sh
{ echo "cd '$WD'"; echo "$*"; } > "$CMDF"
TMPDIR=/dev/shm "$UML" mem=$MEM rootfstype=hostfs rootflags=/ rw \
    init="$AQUI/uml_init.sh" uml_cmd="$CMDF" con=null con0=null,fd:2 > /tmp/uml/console_${ID}.txt 2>&1 || true
cat "${CMDF%.sh}.log"
cat "${CMDF%.sh}.rc"
grep -q '^rc=0$' "${CMDF%.sh}.rc"
