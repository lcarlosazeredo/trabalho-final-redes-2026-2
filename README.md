# Trabalho Final de Redes de Computadores — 2026.2

Universidade Federal do Rio de Janeiro (UFRJ)  
Instituto de Computação (IC)

## 1. Sobre o projeto

Este trabalho tem como objetivo investigar o comportamento dos mecanismos
de controle de congestionamento TCP por meio de experimentos realizados
no Mininet, abordando bufferbloat, justiça, eficiência e geometria da
informação do AIMD.

Para reproduzir os 21 gráficos com as medições preservadas, consulte a
[seção 7](#7-reprodução-dos-gráficos-a-partir-dos-dados-brutos). Para
coletar novos dados no Mininet, siga as seções 3 e 4. A Parte 3 contém
a [verificação teórica](relatorio/parte3.md), que pode ser conferida
na raiz do projeto com `/usr/bin/python3 -m analises.analisar_p3`.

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
    python3-scipy \
    python3-pil \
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

Os scripts de coleta registram a CPU automaticamente em `cpu.txt`.
Para acompanhar uma execução manual em outro terminal, use

```bash
mpstat -P ALL 1
```

Caso esteja utilizando o Conda, recomenda-se desativar o ambiente
antes de executar os experimentos, para utilizar as dependências
Python instaladas pelo gerenciador de pacotes do Ubuntu.

```bash
conda deactivate
```

### 4.1. Novas coletas com TCP Reno

Execute os scripts na raiz de um clone Git para registrar o commit em
cada rodada. O `run_p2.sh` verifica a existência de `HEAD` mesmo no modo
`--verificar`. Uma pasta extraída com `git archive` serve para regenerar os
gráficos, mas não contém o histórico Git necessário para essa verificação.

Antes das coletas, confira o relógio e a configuração das métricas TCP.
Usamos o comando abaixo para evitar o reaproveitamento de métricas entre
conexões. Ele altera a configuração do sistema até a próxima reinicialização
ou alteração do parâmetro. O `dumbbell.py` também o configura nos hosts virtuais.

```bash
timedatectl status
sudo sysctl -w net.ipv4.tcp_no_metrics_save=1
```

A opção `--verificar` confere o ambiente sem iniciar rodadas. Por exemplo,
`sudo ./run_p4.sh --verificar` verifica os pré-requisitos da Parte 4.
Execute uma série por vez em um ambiente dedicado ao Mininet.

| Parte | Comando | Rodadas por série | Duração nominal por rodada | Saída |
|---|---|---:|---|---|
| 2 | `sudo ./run_p2.sh` | 4 | 200 s | `dados/p2/reproducao/` |
| 4 | `sudo ./run_p4.sh` | 5 | 165 s, incluindo a defasagem de 15 s | `dados/p4/reproducao/` |
| 5 | `sudo ./run_p5.sh` | 20 | 200 s, incluindo o transiente de 20 s | `dados/p5/lcarlos/` |

Cada execução cria uma nova pasta. O `plot_all.sh` continua usando as
séries originais indicadas na seção 7. O arquivo
[DIFICULDADES.md](DIFICULDADES.md) registra as verificações de temporização
no WSL2 e os critérios adotados para tratar anomalias nas coletas.

## 5. Código de referência e contribuições

A pasta [ig_starter/](ig_starter/) partiu do material fornecido pela
disciplina no [repositório do professor, versão 03413b9](https://github.com/danielsadoc/trabalho-redes-ig/tree/03413b9b3e96a29c9909867799f9796c2049c962/ig_starter).
Registramos a importação no [commit c7cbd60](https://github.com/lcarlosazeredo/trabalho-final-redes-2026-2/commit/c7cbd606ba7149c1e01b9796b0079cc78ccb0fad).

Na etapa individual de Carlos Vítor Lopes Azeredo (`lcarlos`), a única
alteração dentro dessa pasta foi em [ig_metrics.py](ig_starter/ig_metrics.py).
A implementação de `detect_backoffs` para a questão 4.3 acompanha a
queda acumulada de `cwnd` ao longo de amostras consecutivas, considera
as mudanças de `ssthresh` e separa os possíveis timeouts das demais
reduções. A função `sync_estimate` da Parte 6 permanece como fornecida.

Na raiz do projeto, o [run_p4.sh](run_p4.sh) adapta o exemplo da disciplina
para a configuração estudada. O [run_p5.sh](run_p5.sh) aproveita essa
adaptação para variar a probabilidade de perda. Os scripts de análise
estão em [analises/](analises/).

## 6. Licenciamento

- **Código original desenvolvido por lcarlos** — [licença MIT](LICENSE).
- **Medições e tabelas de lcarlos** — [CC BY 4.0](LICENSE-DADOS.md).
  A declaração identifica as pastas, a versão dos dados e a forma de atribuição.

O material da disciplina e as contribuições de terceiros preservam
a autoria e as condições de uso de origem.

## 7. Reprodução dos gráficos a partir dos dados brutos

Para regenerar os gráficos das coletas de `lcarlos`, execute os comandos
abaixo na raiz do projeto, sem `sudo`. Essa etapa utiliza o Python do
sistema (`/usr/bin/python3`) e dispensa uma nova execução do Mininet.
No Ubuntu, as bibliotecas necessárias são `python3-numpy`, `python3-pandas`,
`python3-scipy`, `python3-matplotlib` e `python3-pil`.

```bash
./plot_all.sh --verificar
./plot_all.sh
```

O primeiro comando confere as dependências, a sintaxe dos módulos e a
presença dos arquivos de entrada. O segundo executa as análises em uma
pasta temporária e exibe o caminho dos gráficos e do arquivo `execucao.log`.
Para guardar os resultados em uma pasta permanente, escolha um diretório
que ainda não exista e use, por exemplo, `./plot_all.sh --saida ~/figuras-redes`.

| Parte | Rodadas disponíveis | Figuras | Dados usados |
|---|---:|---:|---|
| 2 | 6 | 8 | [Janela, fila e RTT](dados/p2/lcarlos/). As figuras principais correspondem a `q100/rep4` e `q20/rep2`. |
| 4 | 6 | 11 | [Dois fluxos Reno](dados/p4/lcarlos/reno-n2-B100/). Os cinco gráficos detalhados usam a rep4 e a análise dos ciclos usa as repetições 2 a 6. |
| 5 | 20 | 2 | [Quatro probabilidades de perda](dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx/), com cinco repetições por configuração. A figura do transiente usa `reno-p2e-4/rep1`. |

As figuras individuais incluem rodadas preservadas para diagnóstico.
Os critérios de seleção das medições estão descritos nos relatórios das
[Partes 2](relatorio/parte2.md), [4](relatorio/parte4.md) e
[5](relatorio/parte5.md).

### Conferência das imagens

Testamos o [commit 19084ab](https://github.com/lcarlosazeredo/trabalho-final-redes-2026-2/commit/19084abb32f913a64767d17d39acd9243f27c5f7)
no WSL2 em duas condições. Primeiro usamos a pasta de trabalho. Depois
extraímos o conteúdo versionado com `git archive HEAD` em uma pasta vazia
e repetimos a geração no mesmo ambiente.

| Execução | Figuras idênticas em pixels | Diferentes | Sem referência |
|---|---:|---:|---:|
| Pasta de trabalho | 21 | 0 | 0 |
| Cópia extraída do Git | 21 | 0 | 0 |

O script compara as dimensões e os valores RGBA de cada pixel com os
das imagens em [graficos/](graficos/). A compressão e os metadados dos
PNGs ficam fora da comparação. Confira o resumo no terminal, pois o
código de saída pode ser zero mesmo quando há diferenças visuais.

O segundo teste mostrou que os arquivos versionados bastaram para
regenerar as figuras no ambiente descrito na seção 2. Os dois testes
usaram as mesmas medições e as mesmas bibliotecas instaladas.
