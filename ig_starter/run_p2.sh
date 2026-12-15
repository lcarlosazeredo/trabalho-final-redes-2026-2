#!/bin/bash
# Parte 2: bufferbloat com um unico fluxo Reno (C = 1,5 Mb/s, RTT de 20 ms).
# Uso: sudo ./run_p2.sh        (REPS=3 por padrao; cada rodada leva ~3,5 min)
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
REPS=${REPS:-3}
SWITCH=${SWITCH:-ovsbr}      # lxbr se o Open vSwitch nao estiver disponivel
DUR=${DUR:-200}

for q in 20 100; do
  for rep in $(seq 1 "$REPS"); do
    out="dados/p2/q${q}/rep${rep}"
    [ -f "$out/metadata.json" ] && continue   # retoma de onde parou
    $PY dumbbell.py --n 1 --cc reno --rtt-ms 20 --bw 1.5 --buffer "$q" \
        --duration "$DUR" --qmon --ping --switch "$SWITCH" --out "$out"
    mn -c >/dev/null 2>&1 || true
  done
done
