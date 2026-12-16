#!/bin/bash
# Parte 4: decomposicao pitagorica. Por padrao roda so a configuracao obrigatoria
# (Reno, n = 2, B = 100, 5 repeticoes, ~3 min cada). Com BONUS=1 roda tambem as
# configuracoes dos bonus B7 (CUBIC) e B8 (n = 3 e B = 20), com 3 repeticoes.
# Uso: sudo ./run_p4.sh      ou      sudo BONUS=1 ./run_p4.sh
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
REPS=${REPS:-5}
SWITCH=${SWITCH:-ovsbr}
RTT=40        # ms, igual para todos os fluxos
BW=10         # Mb/s
STAGGER=15    # s entre os inicios dos fluxos
DUR=150       # s apos o inicio do ultimo fluxo (minimo do enunciado: 120)

roda() {  # roda <cc> <n> <B> <reps>
  for rep in $(seq 1 "$4"); do
    out="dados/p4/$1-n$2-B$3/rep${rep}"
    [ -f "$out/metadata.json" ] && continue   # retoma de onde parou
    $PY dumbbell.py --n "$2" --cc "$1" --rtt-ms "$RTT" --bw "$BW" --buffer "$3" \
        --stagger "$STAGGER" --duration "$DUR" --qmon --switch "$SWITCH" --out "$out"
    mn -c >/dev/null 2>&1 || true
  done
}

roda reno 2 100 "$REPS"
if [ "${BONUS:-0}" = 1 ]; then
  roda cubic 2 100 3
  roda reno 3 100 3
  roda reno 2 20 3
fi
