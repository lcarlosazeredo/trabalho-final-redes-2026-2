# Ambiente de experimentos

## Ambiente de referência (enunciado)

Ubuntu 24.04 com Mininet, `sch_netem`, `sch_red` e `tcp_scalable` carregáveis. Para conferir
e registrar o ambiente (Parte 1):

```bash
sudo ./verifica_ambiente.sh            # grava ambiente.txt
```

Nesse caso basta usar `sudo ./run_p2.sh`, `sudo ./run_p4.sh` e `sudo ./run_p5.sh` em `ig_starter/`.

## Ambiente usado nas rodadas deste relatório

A máquina de experimentos (Ubuntu 24.04.5, 4 vCPUs, 15 GB) roda um kernel 6.18 do provedor, compilado
**sem** `sch_netem`, `sch_red`, `sch_codel` e `tcp_scalable`, e sem suporte a módulos, então o
`dumbbell.py` não consegue instalar o atraso nem a perda aleatória. A solução foi rodar o
Mininet dentro de um kernel Linux 6.18 em modo usuário (UML, `ARCH=um`), que é o mesmo código
de rede do kernel (TCP Reno/CUBIC, netem, HTB, pfifo, RED), compilado como um programa comum.
O UML usa o sistema de arquivos do próprio Ubuntu como raiz (`hostfs`), então Mininet, iperf3,
ethtool e Python são exatamente os pacotes do Ubuntu 24.04.

```bash
# 1. compilar o kernel UML (uma vez, ~6 min em 4 CPUs)
git clone --depth 1 --branch v6.18 https://github.com/torvalds/linux.git linux-uml
cp uml.config linux-uml/.config
make -C linux-uml ARCH=um olddefconfig && make -C linux-uml ARCH=um -j4 linux

# 2. conferir o ambiente dentro do UML
./rodar_uml.sh /tmp "PY=python3.12 $PWD/verifica_ambiente.sh $PWD/ambiente_uml.txt"

# 3. rodar a lista de rodadas, 3 kernels UML em paralelo (um por núcleo)
P=3 ./rodar_lote_uml.sh lista_experimentos.txt
```

Arquivos:

| arquivo | o que faz |
|---|---|
| `verifica_ambiente.sh` | Parte 1: confere programas, qdiscs e algoritmos e grava o ambiente |
| `uml.config` | configuração do kernel UML (netem, RED, CoDel, fq_codel, HTB, veth, bridge, Reno, CUBIC, Scalable, sock_diag) |
| `uml_init.sh` | processo `init` do UML: monta `/proc`, `/sys`, roda o comando e desliga |
| `rodar_uml.sh` | roda um comando dentro de um UML novo |
| `rodar_lote_uml.sh` | roda as linhas de `lista_experimentos.txt` em paralelo, com retomada |
| `lista_experimentos.txt` | rodadas da Parte 2 |
| `ambiente_uml.txt` | saída do `verifica_ambiente.sh` dentro do UML |

Cuidados e diferenças em relação a uma VM comum:

* cada UML tem 1 CPU virtual; por isso no máximo 3 rodadas em paralelo numa máquina de 4 núcleos;
  a sanidade de CPU de cada rodada é conferida pela vazão total (que deve bater com C) e pelo
  `loadavg_fim` do `metadata.json`;
* o `ss` como processo custa caro no UML (a amostragem caía para ~15 Hz); o `cwnd_monitor.py`
  passou a consultar o kernel direto por netlink (`sock_diag`, o mesmo mecanismo do `ss`) e
  voltou a amostrar a cada 10 ms;
* o monitor de fila (`--qmon`) ainda chama `tc` como processo e amostra a cada ~80 ms;
* o `mn -c` apaga `/tmp/*.log`; por isso o `rodar_uml.sh` guarda seus arquivos em `/tmp/uml/`.
