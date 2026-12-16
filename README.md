# Trabalho Final de Redes de Computadores — 2026.2

Universidade Federal do Rio de Janeiro (UFRJ)  
Instituto de Computação (IC)

## 1. Sobre o projeto

Este trabalho tem como objetivo investigar o comportamento dos mecanismos
de controle de congestionamento TCP por meio de experimentos realizados
no Mininet, abordando bufferbloat, justiça, eficiência e geometria da
informação do AIMD.

## 2. Ambiente de desenvolvimento

O ambiente utilizado inicialmente para a realização dos experimentos
possui as seguintes configurações.

| Componente | Versão |
|---|---|
| Ambiente de virtualização | WSL2 |
| Sistema operacional | Ubuntu 24.04.3 LTS |
| Kernel Linux | 6.18.58.1-microsoft-standard-WSL2 |
| Python | 3.12.3 |
| Mininet | 2.3.0 |
| Open vSwitch | 3.3.9 |
| iperf3 | 3.16 |
| Pandas | 2.1.4 |
| Matplotlib | 3.6.3 |
| CPUs virtuais | 4 |

Também é possível utilizar Ubuntu 24.04 instalado diretamente
na máquina ou em uma máquina virtual.

Cada integrante deverá verificar a compatibilidade do ambiente e
registrar as versões utilizadas em seus experimentos.

### 2.1. Ambiente das rodadas do relatório

As rodadas usadas no relatório foram feitas numa máquina Ubuntu 24.04.5 (4 vCPUs)
cujo kernel não tem `sch_netem`, `sch_red` nem `tcp_scalable` e não carrega módulos.
Nela, o Mininet roda dentro de um kernel Linux 6.18 compilado em modo usuário (UML),
com os mesmos pacotes do Ubuntu 24.04 (Mininet 2.3.0, iperf3 3.16, Python 3.12.3) e a
bridge do Linux como switch (`--switch lxbr`). Detalhes em
[`ambiente/README.md`](ambiente/README.md).

## 3. Configuração do ambiente

### 3.1. Instalação do Ubuntu pelo WSL2

Para usuários Windows que ainda não possuem o WSL instalado,
executar no PowerShell como administrador:

```powershell
wsl --install -d Ubuntu-24.04
```

Após a instalação, reiniciar o computador caso solicitado e
configurar o usuário e a senha do Ubuntu.

Para verificar a versão do WSL:

```powershell
wsl --list --verbose
```

### 3.2. Verificação do ambiente Linux

Dentro do terminal Ubuntu:

```bash
cat /etc/os-release
uname -r
python3 --version
```

### 3.3. Instalação das dependências

Atualizar a lista de pacotes:

```bash
sudo apt update
```

Instalar as ferramentas necessárias:

```bash
sudo apt install -y \
    mininet \
    openvswitch-switch \
    openvswitch-testcontroller \
    iperf \
    iperf3 \
    iproute2 \
    iputils-ping \
    ethtool \
    git \
    sysstat \
    python3-numpy \
    python3-pandas \
    python3-matplotlib
```

### 3.4. Configuração dos módulos do kernel

Carregar os módulos necessários para controle de filas,
limitação de banda e emulação de atrasos:

```bash
sudo modprobe openvswitch
sudo modprobe sch_htb
sudo modprobe sch_netem
```

Inicializar o Open vSwitch:

```bash
sudo service openvswitch-switch start
```

Verificar seu funcionamento:

```bash
sudo ovs-vsctl show
```

### 3.5. Verificação do TCP Reno

```bash
sysctl net.ipv4.tcp_available_congestion_control
```

O resultado deve incluir o algoritmo Reno.

Exemplo:

```text
net.ipv4.tcp_available_congestion_control = reno cubic
```

### 3.6. Teste de funcionamento do Mininet

Executar o teste de conectividade:

```bash
sudo mn --switch ovsbr --controller none --test pingall
```

Resultado esperado:

```text
*** Results: 0% dropped (2/2 received)
```

Caso uma execução do Mininet seja interrompida ou apresente
erros, realizar a limpeza do ambiente antes de tentar novamente,
desde que não existam outros experimentos em andamento:

```bash
sudo mn -c
```

## 4. Recomendações para os experimentos

- Utilizar preferencialmente o Ubuntu 24.04.
- Manter as repetições de cada configuração no mesmo ambiente.
- Evitar aplicações que consumam muitos recursos durante as coletas.
- Não executar experimentos simultaneamente na mesma máquina virtual.
- Registrar as versões das ferramentas utilizadas.
- Preservar os dados brutos de cada experimento.
- Monitorar a utilização da CPU durante as execuções.

Para monitorar a CPU em outro terminal:

```bash
mpstat -P ALL 1
```

Caso esteja utilizando o Conda, recomenda-se desativar o ambiente
antes de executar os experimentos, para utilizar as dependências
Python instaladas pelo gerenciador de pacotes do Ubuntu.

```bash
conda deactivate
```

## 5. Código de referência

O código inicial disponibilizado pelos professores está disponível
no seguinte repositório:

https://github.com/danielsadoc/trabalho-redes-ig

## 6. Licenciamento

- Código desenvolvido pelo grupo: MIT.
- Dados experimentais: CC BY 4.0 (`ig_starter/dados/LICENSE`).

O código fornecido por terceiros mantém suas respectivas condições
de uso e autoria.

## 7. Estrutura do repositório

| pasta | conteúdo |
|---|---|
| `ig_starter/` | código fornecido + `run_p2.sh`, `run_p4.sh`, `run_p5.sh`, análises, testes e `plot_all.sh` |
| `ambiente/` | verificação do ambiente (Parte 1) e execução dentro de um kernel UML |
| `relatorio/` | relatório em LaTeX (`make -C relatorio`) |
| `slides/` | slides em LaTeX/Beamer (`make -C slides`) |

## 8. Como reproduzir

```bash
cd ig_starter
sudo ./run_p2.sh      # Parte 2: q = 20 e q = 100, 3 repetições (~25 min)
sudo ./run_p4.sh      # Parte 4: Reno, n = 2, B = 100, 5 repetições (~15 min)
sudo ./run_p5.sh      # Parte 5: Reno, 4 valores de p, 3 repetições (~40 min)
./plot_all.sh         # regenera figuras/ e resultados/ a partir de dados/, sem Mininet
python3 -m pytest -q  # testes das métricas
```

Sem Open vSwitch, use `SWITCH=lxbr`; para outro interpretador, `PY=python3.12`.
Cada rodada grava em `ig_starter/dados/...` os CSVs brutos (`t_s, flow_id, cc, cwnd_pkts,
ssthresh_pkts, srtt_ms, bytes_acked`), a fila, o ping e um `metadata.json` com kernel,
versões, comandos `tc`, parâmetros, data e commit.
