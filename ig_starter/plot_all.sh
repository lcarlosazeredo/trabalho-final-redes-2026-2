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
$PY parte3.py > /dev/null
[ -d dados/p4 ] && $PY analise_p4.py
[ -d dados/p4 ] && $PY analise_sync.py
$PY simula_aimd.py --skip-interpolation > resultados/b6_simula_aimd.txt
[ -d dados/p5 ] && $PY analise_p5.py
# comparacao com o WSL2 (dados da branch parte2/lcarlos, na raiz do repositorio)
WSL2=${WSL2:-../dados/p2/lcarlos}
[ -d "$WSL2" ] && $PY compara_ambientes.py --wsl2 "$WSL2"
# graficos simplificados dos slides preliminares
$PY figuras_apresentacao.py --wsl2 "$WSL2"
mkdir -p ../slides/figuras && cp figuras/ap-*.png ../slides/figuras/
echo "figuras em figuras/, tabelas em resultados/"
