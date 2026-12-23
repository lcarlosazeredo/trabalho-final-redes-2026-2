#!/bin/bash
# Parte 1: confere se a maquina tem o que o trabalho precisa e registra o ambiente.
# Uso: sudo ./verifica_ambiente.sh [arquivo de saida]   (padrao: ambiente.txt)
OUT=${1:-ambiente.txt}
PY=${PY:-python3}
ok=1
falta() { echo "FALTA: $*"; ok=0; }
{
  echo "data: $(date -Iseconds)"
  echo "kernel: $(uname -r)"
  grep PRETTY_NAME /etc/os-release 2>/dev/null
  echo "cpus: $(nproc)"
  echo "mininet: $($PY -c "from mininet.net import VERSION; print(VERSION)" 2>/dev/null || echo ausente)"
  echo "iperf3: $(iperf3 --version 2>/dev/null | head -1)"
  echo "python: $($PY --version 2>&1)"
  echo "algoritmos: $(sysctl -n net.ipv4.tcp_available_congestion_control)"
} | tee "$OUT"

for b in iperf3 ethtool tc ss ping "$PY"; do
  command -v "$b" >/dev/null || falta "programa $b"
done
$PY -c "import mininet.net, numpy, pandas, matplotlib, scipy" 2>/dev/null || falta "numpy/pandas/matplotlib/scipy"

# qdiscs: tenta instalar cada uma numa interface dummy de teste
ip link add igteste type veth peer name igteste2 2>/dev/null
for q in "netem delay 1ms" "red limit 150000 min 30000 max 45000 avpkt 1500 burst 25" "codel" "fq_codel" "pfifo limit 10"; do
  if tc qdisc replace dev igteste root $q 2>/dev/null; then
    echo "qdisc ${q%% *}: ok" | tee -a "$OUT"
  else
    falta "qdisc ${q%% *} (sudo modprobe sch_${q%% *} ou linux-modules-extra)"
  fi
done
ip link del igteste 2>/dev/null

for cc in reno cubic scalable; do
  sysctl -n net.ipv4.tcp_available_congestion_control | grep -qw "$cc" \
    || modprobe "tcp_$cc" 2>/dev/null \
    || falta "algoritmo $cc"
done
sysctl -qw net.ipv4.tcp_no_metrics_save=1 && echo "tcp_no_metrics_save=1" | tee -a "$OUT"

if [ $ok = 1 ]; then echo "ambiente pronto (registrado em $OUT)"; else echo "ambiente incompleto"; exit 1; fi
