#!/bin/bash
# Regenera todos os graficos e tabelas a partir dos dados brutos em dados/,
# sem rodar o Mininet de novo. Uso: ./plot_all.sh
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p figuras resultados
for q in 20 100; do
  [ -d dados/p2/q$q/rep1 ] && $PY plot_cwnd.py dados/p2/q$q/rep1 -o figuras/p2-q$q.png
done
[ -d dados/p2 ] && $PY analise_p2.py
echo "figuras em figuras/, tabelas em resultados/"
