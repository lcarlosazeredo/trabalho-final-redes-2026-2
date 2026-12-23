#!/usr/bin/env python3
"""Amostra a janela de congestionamento de UM fluxo TCP com `ss -tin`.

Roda DENTRO do host emissor do Mininet (o dumbbell.py chama via h.popen), porque
cada host tem seu proprio namespace de rede e o `ss` so enxerga os sockets dele.

Saida: CSV com as colunas
    t_s, flow_id, cc, cwnd_pkts, ssthresh_pkts, srtt_ms, bytes_acked

  t_s           segundos desde --t0 (relogio de parede; todos os hosts do Mininet
                compartilham o mesmo relogio, entao os fluxos ficam alinhados)
  flow_id       porta de origem do fluxo
  cc            algoritmo de controle de congestionamento reportado pelo kernel
  cwnd_pkts     janela de congestionamento, em segmentos
  ssthresh_pkts limiar de slow start, em segmentos (vazio enquanto nao definido)
  srtt_ms       RTT suavizado do kernel
  bytes_acked   bytes confirmados ate agora (derive para obter a vazao)

Exemplos (dentro do host emissor, por exemplo na CLI do Mininet: h1 python3 ...):
    python3 cwnd_monitor.py --dst 10.0.0.3 --sport 50001 --out f1.csv --duration 60
    python3 cwnd_monitor.py --dst 10.0.0.2 --out cwnd.csv --duration 60   # todas as conexoes
"""

from __future__ import annotations

import argparse
import csv
import re
import signal
import socket
import struct
import subprocess
import sys
import time

# tokens sem ":" que aparecem na linha de detalhes do ss e NAO sao o nome do algoritmo
_NOT_CC = {"ts", "sack", "ecn", "ecnseen", "fastopen", "noecn", "app_limited", "ce", "ecnseen"}
_RE_KV = re.compile(r"(\w+):(\S+)")


def parse_ss(output: str, sport: int | None) -> list[dict]:
    """Extrai os campos dos sockets na saida do `ss -tin`.

    Com `sport`, so o socket cuja porta local e `sport`; sem `sport`, todos (flow_id = porta
    local de cada um).
    """
    found = []
    lines = output.splitlines()
    for k, line in enumerate(lines):
        if line.startswith(("State", "Recv-Q", "Netid")) or not line.strip() or line[0].isspace():
            continue
        # colunas: [State] Recv-Q Send-Q Local:Port Peer:Port [Process]
        # (com filtro de estado, o ss omite a coluna State)
        cols = line.split()
        locais = [tok for tok in cols[:5] if ":" in tok]
        if not locais:
            continue
        porta_local = locais[0].rsplit(":", 1)[1]
        if sport is not None and porta_local != str(sport):
            continue
        if k + 1 >= len(lines):
            break
        info = lines[k + 1].split()
        kv = dict(_RE_KV.findall(lines[k + 1]))
        cc = next((tok for tok in info if ":" not in tok and tok not in _NOT_CC), "")
        rtt = kv.get("rtt", "")
        found.append({
            "flow_id": porta_local,
            "cc": cc,
            "cwnd_pkts": kv.get("cwnd", ""),
            "ssthresh_pkts": kv.get("ssthresh", ""),
            "srtt_ms": rtt.split("/")[0] if rtt else "",
            "bytes_acked": kv.get("bytes_acked", "0"),
        })
    return found


# ----------------------------------------------------------------------------- netlink
# Consulta direta ao kernel por sock_diag (o mesmo mecanismo que o `ss` usa), sem criar
# um processo por amostra. Em maquinas lentas (ou em kernel UML) criar o processo `ss` a
# cada 10 ms custa mais que o proprio intervalo e a amostragem cai para ~15 Hz.
_SOCK_DIAG_BY_FAMILY = 20
_NLM_F_REQUEST, _NLM_F_DUMP = 0x1, 0x300
_NLMSG_DONE, _NLMSG_ERROR = 3, 2
_INET_DIAG_INFO, _INET_DIAG_CONG = 2, 4
_TCP_ESTABLISHED = 1
_NETLINK_SOCK_DIAG = 4  # o modulo socket do Python nao exporta essa constante
_SSTHRESH_INF = 0x7FFFFFFF  # TCP_INFINITE_SSTHRESH: ainda em slow start, sem ssthresh


class NetlinkSampler:
    """Le cwnd, ssthresh, srtt, bytes_acked e o algoritmo de cada socket TCP para --dst."""

    def __init__(self, dst: str, sport: int | None):
        self.dst = socket.inet_aton(dst)
        self.sport = sport
        self.sock = socket.socket(socket.AF_NETLINK, socket.SOCK_DGRAM, _NETLINK_SOCK_DIAG)
        ext = (1 << (_INET_DIAG_INFO - 1)) | (1 << (_INET_DIAG_CONG - 1))
        sockid = struct.pack("!HH16s16sI8s", sport or 0, 0, b"", b"", 0, b"\xff" * 8)
        req = struct.pack("=BBBxI", socket.AF_INET, socket.IPPROTO_TCP, ext,
                          1 << _TCP_ESTABLISHED) + sockid
        self.msg = struct.pack("=IHHII", 16 + len(req), _SOCK_DIAG_BY_FAMILY,
                               _NLM_F_REQUEST | _NLM_F_DUMP, 1, 0) + req

    def sample(self) -> list[dict]:
        self.sock.send(self.msg)
        found = []
        while True:
            data = self.sock.recv(65536)
            off = 0
            while off + 16 <= len(data):
                ln, typ = struct.unpack_from("=IH", data, off)
                if typ in (_NLMSG_DONE, _NLMSG_ERROR):
                    return found
                row = self._parse(data[off + 16: off + ln])
                if row:
                    found.append(row)
                off += (ln + 3) & ~3

    def _parse(self, msg: bytes) -> dict | None:
        # inet_diag_msg: family, state, timer, retrans, sockid (48 bytes), 5 x u32
        sport, _dport = struct.unpack_from("!HH", msg, 4)
        dst = msg[24:28]
        if dst != self.dst or (self.sport is not None and sport != self.sport):
            return None
        info, cc = None, ""
        off = 72
        while off + 4 <= len(msg):
            rlen, rtype = struct.unpack_from("=HH", msg, off)
            if rlen < 4:
                break
            payload = msg[off + 4: off + rlen]
            if rtype == _INET_DIAG_INFO:
                info = payload
            elif rtype == _INET_DIAG_CONG:
                cc = payload.split(b"\0", 1)[0].decode()
            off += (rlen + 3) & ~3
        if info is None or len(info) < 128:
            return None
        rtt_us, _rttvar, ssthresh, cwnd = struct.unpack_from("=IIII", info, 68)
        (bytes_acked,) = struct.unpack_from("=Q", info, 120)
        return {
            "flow_id": str(sport),
            "cc": cc,
            "cwnd_pkts": str(cwnd),
            "ssthresh_pkts": "" if ssthresh >= _SSTHRESH_INF else str(ssthresh),
            "srtt_ms": f"{rtt_us / 1000:.3f}",
            "bytes_acked": str(bytes_acked),
        }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dst", required=True, help="IP do receptor")
    ap.add_argument("--sport", type=int, default=None,
                    help="porta de origem do fluxo (iperf3 --cport); sem ela, grava todas as conexoes "
                         "para --dst (inclusive a conexao de controle do iperf3, com pouco trafego)")
    ap.add_argument("--out", required=True, help="arquivo CSV de saida")
    ap.add_argument("--interval", type=float, default=0.01, help="periodo de amostragem em s (padrao 0.01)")
    ap.add_argument("--duration", type=float, default=60.0, help="tempo maximo de coleta em s")
    ap.add_argument("--t0", type=float, default=None, help="instante de referencia (epoch); padrao: agora")
    ap.add_argument("--metodo", choices=["netlink", "ss"], default="netlink",
                    help="netlink (sock_diag direto, padrao) ou ss (um processo `ss -tin` por amostra)")
    args = ap.parse_args()

    t0 = args.t0 if args.t0 is not None else time.time()
    stop = False

    def _stop(*_):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    cmd = ["ss", "-tin", "state", "established", "dst", args.dst]
    sampler = NetlinkSampler(args.dst, args.sport) if args.metodo == "netlink" else None
    fields = ["t_s", "flow_id", "cc", "cwnd_pkts", "ssthresh_pkts", "srtt_ms", "bytes_acked"]
    with open(args.out, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        next_tick = time.time()
        deadline = time.time() + args.duration
        n = 0
        while not stop and time.time() < deadline:
            now = time.time()
            if sampler is not None:
                rows = sampler.sample()
            else:
                rows = parse_ss(subprocess.run(cmd, capture_output=True, text=True).stdout, args.sport)
            for row in rows:
                row["t_s"] = f"{now - t0:.4f}"
                writer.writerow(row)
                n += 1
                if n % 100 == 0:
                    fh.flush()
            next_tick += args.interval
            delay = next_tick - time.time()
            if delay > 0:
                time.sleep(delay)
            else:  # atrasou (CPU ocupada): realinha sem acumular atraso
                next_tick = time.time()
    print(f"cwnd_monitor: {n} amostras gravadas em {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
