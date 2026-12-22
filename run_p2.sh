#!/bin/bash
# Parte 2 — Bufferbloat e o dente de serra do Reno
# A coleta cria uma série exclusiva. Os gráficos do relatório permanecem intactos.
set -euo pipefail
cd -- "$(dirname -- "$0")"
export LC_ALL=C S_TIME_FORMAT=ISO PYTHONDONTWRITEBYTECODE=1
PYTHON=/usr/bin/python3
BASE=dados/p2/reproducao
FILAS=(100 20)
REPS=2
MODO=completo

uso() {
    echo "sudo ./run_p2.sh               duas repetições por buffer"
    echo "sudo ./run_p2.sh --verificar   checar o ambiente sem iniciar a coleta"
    echo "sudo ./run_p2.sh --piloto      uma rodada de 200 s com q=100"
    echo "./run_p2.sh --conferir PASTA [PASTA ...]   ler rodadas existentes"
}

erro() { echo "Erro: $*" >&2; exit 1; }

# Sem argumentos extras, esta função apenas lê os dados.
# Para uma nova coleta, recebe também q, repetição, série e fuso horário.
conferir_rodada() {
    "$PYTHON" - "$@" <<'PY'
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

pasta = Path(sys.argv[1])
nova = len(sys.argv) > 2

def exigir(condicao, mensagem):
    if not condicao:
        raise SystemExit(f"Erro em {pasta}: {mensagem}")

def aviso(mensagem):
    print(f"Atenção: {mensagem}")

print(f"\nConferindo {pasta}")
arquivos = ["metadata.json", "flow1.csv", "queue.csv", "ping.txt", "iperf_flow1.json"]
if nova:
    arquivos += ["cpu.txt", "uptime.txt", "relogio.txt"]
for nome in arquivos:
    arq = pasta / nome
    exigir(arq.is_file() and arq.stat().st_size, f"{nome} ausente ou vazio")

arquivo = pasta / "metadata.json"
meta = json.loads(arquivo.read_text(encoding="utf-8"))
args = meta["args"]
q = args["buffer"]
exigir(q in (20, 100), "buffer diferente de 20 ou 100 pacotes")
if nova:
    exigir(q == int(sys.argv[2]), "buffer diferente do solicitado")
if pasta.parent.name in ("q20", "q100"):
    exigir(pasta.parent.name == f"q{q}", "rótulo da pasta e buffer incompatíveis")

esperados = dict(n=1, cc="reno", bw=1.5, duration=200, interval=0.01,
                 qmon=True, ping=True, qdisc="pfifo", loss=0)
for chave, valor in esperados.items():
    exigir(args.get(chave) == valor, f"parâmetro {chave} inesperado")
exigir(meta["rtt_prop_ms_por_fluxo"] == [20], "RTT de propagação diferente de 20 ms")
exigir(re.search(rf"qdisc pfifo .*limit {q}p\b", meta["qdisc_gargalo"]),
       "limite da pfifo não confirmado pelo tc")

def ler_csv(nome):
    with (pasta / nome).open(newline="", encoding="utf-8") as f:
        dados = list(csv.DictReader(f))
    tempos = [float(linha["t_s"]) for linha in dados]
    exigir(len(tempos) > 1 and all(map(math.isfinite, tempos)), f"tempos inválidos em {nome}")
    exigir(tempos[0] < 5 and tempos[-1] >= 198, f"cobertura incompleta em {nome}")
    intervalos = [b - a for a, b in zip(tempos, tempos[1:])]
    exigir(min(intervalos) > 0, f"tempos fora de ordem em {nome}")
    lacunas = sum(dt > 0.1000001 for dt in intervalos)
    if lacunas:
        aviso(f"{nome}, intervalos acima de 100 ms: {lacunas}, maior {max(intervalos):.4f} s")
    return dados

fluxo = ler_csv("flow1.csv")
exigir({r["cc"] for r in fluxo} == {"reno"}, "conferir algoritmo no flow1.csv")
exigir(all(float(r["cwnd_pkts"]) > 0 for r in fluxo), "cwnd inválida")
fila = ler_csv("queue.csv")
pico = max(int(r["backlog_pkts"]) for r in fila)
exigir(pico <= q, "fila observada acima do limite")
if pico < q:
    aviso("o maior valor amostrado da fila ficou abaixo do limite")

texto = (pasta / "ping.txt").read_text(encoding="utf-8", errors="replace")
rtts = [float(v) for v in re.findall(r"\btime=([0-9.]+) ms", texto)]
exigir(len(rtts) >= 2, "faltam respostas de ping")
# Referência aproximada com pacotes de 1500 bytes e C = 1,5 Mb/s.
# Os limiares de diagnóstico não são critérios de exclusão de rodadas.
referencia_ms = 20 + 8*q
if len(rtts) < 1800:
    aviso(f"revisar ping.txt, apenas {len(rtts)} respostas")
if max(rtts) > referencia_ms:
    aviso(f"RTT máximo {max(rtts):.1f} ms, referência com fila cheia ≈ {referencia_ms} ms")
iperf = json.loads((pasta / "iperf_flow1.json").read_text(encoding="utf-8"))
exigir("error" not in iperf, iperf.get("error", "erro no iperf3"))
vazao = iperf["end"]["sum_received"]["bits_per_second"] / 1e6
exigir(math.isfinite(vazao) and vazao > 0, "vazão recebida inválida")
if vazao > args["bw"] or vazao < 0.9 * args["bw"]:
    aviso("verificar a vazão recebida, a CPU e a configuração do gargalo")

if nova:
    cpu = (pasta / "cpu.txt").read_text(encoding="utf-8", errors="replace")
    n = len(re.findall(r"^\d\d:\d\d:\d\d\s+all\s+", cpu, re.M))
    exigir(n > 0, "mpstat sem amostras globais")
    if n < 198:
        aviso(f"apenas {n} registros globais de CPU, conferir a cobertura")
    meta.update(parte=2, repeticao=int(sys.argv[3]), serie=sys.argv[4],
                fuso=sys.argv[5], topologia="haltere (dumbbell)")
    temporario = pasta / "metadata.json.tmp"
    temporario.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
    temporario.replace(arquivo)

print(f"q={q} | fila máxima={pico} | respostas de ping={len(rtts)}")
print(f"RTT médio={statistics.mean(rtts):.2f} ms | desvio amostral={statistics.stdev(rtts):.2f} ms")
print(f"Vazão recebida={vazao:.6f} Mb/s | utilização útil={100*vazao/args['bw']:.2f}%")
PY
}

case "${1:-}" in
    --conferir)
        shift
        (( $# > 0 )) || erro "Informe pelo menos uma pasta de rodada."
        for pasta in "$@"; do
            conferir_rodada "$pasta"
        done
        exit 0 ;;
    --verificar) MODO=verificar ;;
    --piloto) MODO=piloto; FILAS=(100); REPS=1 ;;
    --ajuda|-h|--help) uso; exit 0 ;;
    "") ;;
    *) uso >&2; exit 2 ;;
esac
(( $# <= 1 )) || erro "Argumentos extras. Consulte ./run_p2.sh --ajuda."
(( EUID == 0 )) || erro "Execute com sudo para verificar o ambiente ou coletar."
echo "Parte 2 | Reno | RTT 20 ms | 1,5 Mb/s | 200 s | amostragem 10 ms"
echo "Modo $MODO | buffers ${FILAS[*]} | repetições por buffer $REPS | saída $BASE"
for cmd in mn iperf3 ping tc ss ethtool ovs-vsctl ovs-appctl mpstat stdbuf flock pgrep git modprobe; do
    command -v "$cmd" >/dev/null || erro "Dependência ausente: $cmd"
done
for arquivo in ig_starter/dumbbell.py ig_starter/cwnd_monitor.py; do
    [[ -r "$arquivo" ]] || erro "Arquivo ausente: $arquivo"
done
"$PYTHON" -c 'import mininet.net, mininet.node'
"$PYTHON" ig_starter/dumbbell.py --help >/dev/null
ovs-vsctl --timeout=5 show >/dev/null || erro "Verifique o serviço openvswitch-switch."
ovs-appctl -t ovs-vswitchd version >/dev/null || erro "Verifique o ovs-vswitchd."
grep -qw reno /proc/sys/net/ipv4/tcp_available_congestion_control || erro "Reno indisponível."
for modulo in sch_netem sch_htb; do
    modprobe -n "$modulo" || erro "Módulo indisponível: $modulo"
done
echo "tcp_no_metrics_save no sistema: $(cat /proc/sys/net/ipv4/tcp_no_metrics_save)"
# dumbbell.py também configura tcp_no_metrics_save=1 nos hosts virtuais.
FUSO=$(timedatectl show --property=Timezone --value 2>/dev/null || true)
export TZ="${FUSO:-UTC}"
uptime
timedatectl status 2>/dev/null || date -Is
if grep -qi microsoft /proc/version && systemctl is-active --quiet systemd-timesyncd; then
    echo "Atenção: timesyncd ativo no WSL. Confira a temporização antes da coleta."
fi
exec 9>>/run/trabalho-redes-mininet.lock
flock -n 9 || erro "Outra coleta já está em execução."
if pgrep -x 'mn|iperf3|iperf' >/dev/null || pgrep -f '(^|[[:space:]/])dumbbell[.]py([[:space:]]|$)' >/dev/null; then
    erro "Mininet, dumbbell.py ou iperf em execução. Confira antes de iniciar."
fi
# O código do professor chama cleanup() antes de criar a rede.
bridges=$(ovs-vsctl --timeout=5 list-br) || erro "Falha ao consultar as bridges OVS."
[[ -z "$bridges" ]] || erro "Há bridges OVS ativas. Confira o ambiente."
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$PWD"
git rev-parse --verify HEAD
if [[ $MODO == verificar ]]; then
    echo "[OK] Verificações concluídas. Nenhuma rodada foi iniciada."
    exit 0
fi

modprobe sch_netem
modprobe sch_htb
mkdir -p "$BASE"
SERIE=$(mktemp -d "$BASE/reno-XXXXXXXX")
echo "Diretório da série: $SERIE"
PID_CPU=""
encerrar_cpu() {
    if [[ -n "$PID_CPU" ]]; then
        kill "$PID_CPU" 2>/dev/null || true
        wait "$PID_CPU" 2>/dev/null || true
        PID_CPU=""
    fi
}
finalizar() {
    encerrar_cpu
    if [[ -n "${SUDO_UID:-}" && -n "${SUDO_GID:-}" ]]; then
        chown -hR "$SUDO_UID:$SUDO_GID" "$SERIE"
    fi
}
trap finalizar EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

for q in "${FILAS[@]}"; do
    mkdir "$SERIE/q$q"
    for ((rep=1; rep<=REPS; rep++)); do
        RODADA="$SERIE/q$q/rep$rep"
        mkdir "$RODADA"
        echo "Iniciando $RODADA"
        uptime > "$RODADA/uptime.txt"
        timedatectl status > "$RODADA/relogio.txt" 2>/dev/null || date -Is > "$RODADA/relogio.txt"
        stdbuf -oL mpstat -P ALL 1 > "$RODADA/cpu.txt" 9>&- &
        PID_CPU=$!
        sleep 2
        kill -0 "$PID_CPU" 2>/dev/null || erro "O monitor de CPU parou."
        grep -Eq '[[:space:]]all[[:space:]]' "$RODADA/cpu.txt" || erro "mpstat sem amostras."
        "$PYTHON" -u ig_starter/dumbbell.py \
            --n 1 --cc reno --rtt-ms 20 --bw 1.5 --buffer "$q" \
            --duration 200 --interval 0.01 --qmon --ping \
            --out "$RODADA" 9>&- 2>&1 | tee "$RODADA/coleta.log"
        encerrar_cpu
        conferir_rodada "$RODADA" "$q" "$rep" "${SERIE##*/}" "$TZ"
    done
done
echo "[OK] Coleta concluída em $SERIE"
