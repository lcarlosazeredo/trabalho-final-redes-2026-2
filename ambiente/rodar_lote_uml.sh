#!/bin/bash
# Roda uma lista de rodadas do dumbbell.py (uma por linha, so os argumentos) em
# paralelo, cada uma no seu proprio kernel UML (1 CPU virtual cada).
#   uso: P=3 ./rodar_lote_uml.sh lista.txt
# Rodadas cujo --out ja tem metadata.json sao puladas (retomada).
set -u
AQUI=$(cd "$(dirname "$0")" && pwd)
IG=$(cd "$AQUI/../ig_starter" && pwd)
P=${P:-3}
roda() {
  args="$1"
  out=$(sed -n 's/.*--out \([^ ]*\).*/\1/p' <<< "$args")
  [ -f "$IG/$out/metadata.json" ] && { echo "pula $out"; return; }
  rm -rf "${IG:?}/$out"
  ini=$(date +%s)
  if "$AQUI/rodar_uml.sh" "$IG" "python3.12 dumbbell.py $args --switch lxbr" > /dev/null 2>&1; then
    echo "ok   $out ($(( $(date +%s) - ini )) s)"
  else
    echo "FALHOU $out"
  fi
}
export -f roda
export AQUI IG
grep -v '^\s*#' "$1" | grep -v '^\s*$' | xargs -P "$P" -I{} bash -c 'roda "$@"' _ {}
