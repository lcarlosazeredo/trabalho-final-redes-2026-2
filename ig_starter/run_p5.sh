#!/bin/bash
# Parte 5: lei de escala janela x perda com um unico fluxo (RTT 100 ms, C = 50 Mb/s,
# buffer de 2000 pacotes, perda aleatoria no gargalo). ~40 min com CCS=reno e REPS=3.
# Uso: sudo ./run_p5.sh      (CCS="reno cubic" para incluir o CUBIC)
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
REPS=${REPS:-3}
CCS=${CCS:-reno}
SWITCH=${SWITCH:-ovsbr}
DUR=${DUR:-200}
# perda em PORCENTO (netem): 2e-4, 1e-3, 5e-3 e 2e-2
declare -A NOME=([0.02]=2e-4 [0.1]=1e-3 [0.5]=5e-3 [2]=2e-2)

for cc in $CCS; do
  for loss in 0.02 0.1 0.5 2; do
    for rep in $(seq 1 "$REPS"); do
      out="dados/p5/${cc}-p${NOME[$loss]}/rep${rep}"
      [ -f "$out/metadata.json" ] && continue
      $PY dumbbell.py --n 1 --cc "$cc" --rtt-ms 100 --bw 50 --buffer 2000 \
          --loss "$loss" --duration "$DUR" --switch "$SWITCH" --out "$out"
      mn -c >/dev/null 2>&1 || true
    done
  done
done
