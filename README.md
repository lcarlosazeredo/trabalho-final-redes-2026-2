# Bufferbloat e a geometria da informação do AIMD

**Bárbara Barsi Duarte Batista da Silva e Carlos Vítor Lopes Azeredo**

Redes de Computadores · IC/UFRJ · 2026.2

**[Relatório da dupla em PDF](relatorio/final/relatorio.pdf)** · [Fontes em LaTeX](relatorio/final/) · [Resultados UML](uml/ig_starter/resultados/) · [Resultados WSL2](resultados/)

Aumentar a fila de 20 para 100 pacotes multiplicou o RTT médio por cerca de 4,5 nos dois ambientes, com variação de vazão abaixo de 0,2% em cada um. O relatório compara também a divisão de capacidade entre dois fluxos e a relação entre perda aleatória e janela média do Reno.

## Guia para a correção

A raiz reúne os experimentos WSL2 com Open vSwitch. A pasta [uml/](uml/) preserva a implementação em Linux em modo usuário com a bridge do Linux. Os relatórios por ambiente são registros técnicos da análise. O PDF em `relatorio/final/` contém as respostas conjuntas, a comparação, os bônus B3 a B6 e a declaração de contribuição.

### Por onde começar

Use o Bash na raiz do projeto. Os comandos de instalação usam os pacotes do Ubuntu 24.04.

| Objetivo | Procedimento |
|---|---|
| Ler as respostas | [Abrir o PDF](relatorio/final/relatorio.pdf). Nenhuma instalação é necessária. |
| Gerar gráficos e testar as métricas | [Instalar as bibliotecas Python](#bibliotecas-python) e executar os comandos de análise. Essa etapa dispensa o Mininet. |
| Recompilar o PDF | [Instalar o LaTeX e compilar](#compilar-o-relatório). As imagens já estão no projeto. |
| Comparar as plataformas | [Consultar os dois ambientes](#2-ambientes-de-execução). |
| Fazer novas medições | Escolher [WSL2](#3-configuração-do-wsl2) ou [UML](#42-novas-coletas-no-uml). |

### Bibliotecas Python

O script da raiz usa `/usr/bin/python3`. No Ubuntu, instale as dependências das análises, dos gráficos e dos testes em uma única etapa.

```bash
sudo apt update &&
sudo apt install python3 python3-numpy python3-pandas python3-scipy \
    python3-matplotlib python3-pil python3-pytest
```

### Recriar as oito figuras do relatório

Execute sem `sudo`. O primeiro comando confere os arquivos e as dependências. O segundo gera os gráficos. Usar `bash` também funciona quando a extração do ZIP não preserva as permissões de execução.

```bash
bash plot_all.sh --verificar &&
bash plot_all.sh
```

O terminal mostra o diretório de saída. O script usa 32 rodadas do WSL2 e 23 do UML. Ele regenera as oito figuras do PDF, incluindo o diagrama de Chiu–Jain e a comparação dos dentes de serra. Também confere os valores de [12 tabelas de referência](resultados/comparacao/reno/). A [seção 7](#7-reprodução-dos-gráficos-a-partir-dos-dados-brutos) detalha as saídas.

| Figura | Arquivo no repositório | Origem |
|---|---|---|
| 1 | [p2-q20.png](graficos/p2/p2-q20.png) | 20 pacotes, rep2 |
| 2 | [p2-q100.png](graficos/p2/p2-q100.png) | 100 pacotes, rep4 |
| 3 | [ap-p2-serra-ambientes.png](graficos/uml/ap-p2-serra-ambientes.png) | Dentes de serra com q = 100, rep1 UML e rep3 WSL2 |
| 4 | [p4-cwnd-reno-n2-B100.png](graficos/p4/p4-cwnd-reno-n2-B100.png) | Janelas e descartes, rep4 |
| 5 | [p4-chiu-jain-primeiros-ciclos.png](graficos/p4/p4-chiu-jain-primeiros-ciclos.png) | Primeiros 20 s de competição, rep4 |
| 6 | [p4-decomp-reno-n2-B100.png](graficos/p4/p4-decomp-reno-n2-B100.png) | Decomposição da divergência, rep4 |
| 7 | [p4-razoes-reno-n2-B100.png](graficos/uml/p4-razoes-reno-n2-B100.png) | Razões de 69 ciclos nas cinco rodadas UML |
| 8 | [p5-scaling.png](graficos/p5/p5-scaling.png) | 4 probabilidades, 5 repetições por ponto |

### Medições originais do UML

Bárbara forneceu as [23 rodadas Reno](uml/ig_starter/dados/) da apresentação, com seis rodadas da Parte 2, cinco da Parte 4 e doze da Parte 5. Preservamos os 96 arquivos das rodadas sem alterações. O [inventário](resultados/comparacao/inventario_uml.csv) complementa os metadados com a topologia e a repetição identificada pelo diretório. Os [hashes SHA-256](resultados/comparacao/sha256_uml.txt) permitem verificar a integridade com `sha256sum -c resultados/comparacao/sha256_uml.txt`.

Na figura 3, a [rotina de comparação](uml/ig_starter/figuras_apresentacao.py) alinha os fluxos pela primeira redução após 20 s. A figura 7 usa os 69 ciclos que o [detector UML](uml/ig_starter/analise_p4.py) selecionou entre 181. As duas imagens em [graficos/uml/](graficos/uml/) foram geradas no Ubuntu a partir dos dados da dupla. Preservamos também as versões da apresentação e do relatório preliminar em `uml/`.

**Rastreabilidade.** Os metadados UML registram o commit `0c791d9`, que não localizamos no histórico da integração. A análise usa o código de `checkpoint-5` (`824894e`). As rodadas registram a carga média ao fim da coleta, sem uma série de utilização por CPU. Na Parte 5, o UML não monitorou a fila.

**Continuidade das medições.** Houve intervalos entre amostras de janela acima de 100 ms em `p2/q20/rep3` (118,6 ms) e nos dois fluxos da rep2 da Parte 4 (113,9 e 114,5 ms). Na Parte 4, o segundo fluxo das repetições 1 e 5 traz `cubic` apenas na primeira amostra. O mesmo ocorre na rep2 com perda de 2% da Parte 5. Essas três amostras registram um byte confirmado. As seguintes indicam Reno. Mantivemos os registros originais.

### Conferir as demais análises

Os módulos que calculam os ciclos e eventos podem regravar tabelas. Para preservar uma cópia intacta, rode em uma extração separada do ZIP.

```bash
/usr/bin/python3 -m analises.analisar_p2 dados/p2/lcarlos/q20/rep{1,2} dados/p2/lcarlos/q100/rep{3,4}
/usr/bin/python3 -m analises.ciclos_p2 dados/p2/lcarlos/q20/rep{1,2} dados/p2/lcarlos/q100/rep{3,4}
/usr/bin/python3 -m analises.analisar_p3
/usr/bin/python3 -m analises.ciclos_p4
/usr/bin/python3 -m analises.eventos_p5
(
    cd uml/ig_starter &&
    /usr/bin/python3 -m pytest -q test_ig_metrics.py &&
    /usr/bin/python3 simula_aimd.py --skip-interpolation
)
```

O último bloco usa `python3-pytest` e testa a versão UML das métricas. A simulação mantém o item 3 usado em B6. As comparações entre ambientes usam [RTT e vazão](resultados/comparacao/reno/comparacao_p2.csv), [ciclos UML](resultados/comparacao/reno/p4_resumo.csv), [ciclos WSL2 com o mesmo detector](resultados/comparacao/reno/p4_resumo_wsl2.csv) e [expoentes UML](resultados/comparacao/reno/p5_ajuste.csv). Os resultados WSL2 com o detector próprio estão em [resultados/p4/lcarlos/](resultados/p4/lcarlos/).

### Compilar o relatório

O PDF pronto e as oito imagens já acompanham a entrega. Para recompilar as fontes no Ubuntu, instale os pacotes abaixo.

```bash
sudo apt update &&
sudo apt install --no-install-recommends latexmk texlive-latex-recommended \
    texlive-latex-extra texlive-lang-portuguese lmodern
```

Na raiz do projeto, execute

```bash
(
    cd relatorio/final &&
    mkdir -p build &&
    latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error -outdir=build relatorio.tex
)
```

O arquivo gerado fica em `relatorio/final/build/relatorio.pdf`. A versão entregue fica um nível acima.

---

## 1. Desenho dos experimentos

Cada integrante configurou um ambiente, executou os experimentos obrigatórios e implementou as rotinas de análise a partir do código da disciplina. Comparamos as medições para identificar quais conclusões se mantiveram e como o recorte temporal e a detecção de perdas afetaram os resultados.

A Parte 2 estuda a relação entre a fila e o RTT. A Parte 3 verifica as identidades usadas na análise. A Parte 4 acompanha a divisão de capacidade entre dois fluxos. A Parte 5 mede a relação entre a janela média e a probabilidade de perda.

## 2. Ambientes de execução

| Componente | WSL2 | Linux em modo usuário (UML) |
|---|---|---|
| Máquina hospedeira | Acer Aspire A315-51, Core i5-7200U, 2 núcleos, 4 threads, 8 GB de RAM | Servidor Xeon de 2,3 GHz com 4 vCPUs e 15 GB de RAM |
| Sistema | Windows 10 com Ubuntu 24.04.3 LTS no WSL2 | Ubuntu 24.04.5 LTS com o sistema de arquivos do hospedeiro via `hostfs` |
| Kernel do experimento | `6.18.58.1-microsoft-standard-WSL2` | Linux 6.18.0 compilado com `ARCH=um` |
| Recursos de execução | 4 CPUs lógicas e 3,8 GiB no WSL2, uma rodada por vez | 1 CPU virtual e 1.536 MiB por instância, HZ = 100, até 3 instâncias em paralelo |
| Switch | Open vSwitch 3.3.9 (`ovsbr`) | Bridge do Linux (`lxbr`) |
| Mininet, iperf3 e Python | 2.3.0, 3.16 e 3.12.3 | 2.3.0, 3.16 e 3.12.3 |
| Janela TCP | `ss -tin` em cada emissor, intervalo configurado de 10 ms | Netlink (`sock_diag`), intervalo mediano de 10 ms |
| Fila, quando monitorada | `tc`, intervalo configurado de 10 ms | `tc`, intervalo observado de cerca de 80 ms |
| Código e registros | [Scripts de análise](analises/) e [dificuldades experimentais](DIFICULDADES.md) | [Scripts UML](uml/ig_starter/), [registro do ambiente](uml/ambiente/ambiente_uml.txt) e [configuração do kernel](uml/ambiente/uml.config) |

No WSL2 usamos pandas 2.1.4 e Matplotlib 3.6.3. No servidor, o kernel do provedor não permitia carregar os módulos necessários à emulação de atraso e perda. A compilação em modo usuário permitiu incluir esses recursos. Como a plataforma e a instrumentação variaram juntas, a comparação não isola o efeito de cada componente.

## 3. Configuração do WSL2

Esta seção orienta novas medições. Para analisar os dados que acompanham o trabalho, bastam as [bibliotecas Python](#bibliotecas-python).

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

### 3.3. Instalação das dependências de coleta no WSL2

O bloco inclui as bibliotecas usadas pelos scripts de coleta e as ferramentas de monitoramento. Execute no Ubuntu do WSL2.

```bash
sudo apt update &&
sudo apt install mininet openvswitch-switch openvswitch-testcontroller \
    iperf iperf3 iproute2 iputils-ping ethtool git sysstat \
    kmod procps util-linux coreutils python3 python3-numpy \
    python3-pandas python3-scipy python3-pil python3-matplotlib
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

Os scripts de coleta da raiz registram a CPU automaticamente em `cpu.txt`.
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

### 4.1. Novas coletas no WSL2 com TCP Reno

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

### 4.2. Novas coletas no UML

Para verificar os resultados já registrados, consulte as [tabelas UML](uml/ig_starter/resultados/). Os passos abaixo servem para preparar novas medições no servidor Ubuntu 24.04. Se você já dispõe de um executável UML compatível, pode pular a compilação.

Primeiro, instale as [bibliotecas Python](#bibliotecas-python). No hospedeiro, instale também as ferramentas para o Mininet, a bridge do Linux e a compilação do kernel.

```bash
sudo apt update &&
sudo apt install git mininet bridge-utils iperf3 iproute2 iputils-ping \
    ethtool kmod procps build-essential flex bison bc libssl-dev libelf-dev \
    libcap-dev libaio-dev libpcap-dev
```

O [guia de montagem do UML](uml/ambiente/README.md) descreve a compilação do Linux `v6.18` com a configuração da dupla. Execute os comandos de compilação daquele guia a partir de `uml/ambiente/`. O script procura o executável em `uml/ambiente/linux-uml/linux` ou no caminho fornecido pela variável `UML`.

Depois da compilação, para testar o ambiente sem iniciar as rodadas, execute o bloco abaixo a partir da raiz. Ele cria um registro temporário e preserva o arquivo original `ambiente_uml.txt`.

```bash
(
    cd uml/ambiente &&
    registro=$(mktemp /tmp/ambiente-uml-XXXXXXXX) &&
    ./rodar_uml.sh /tmp "PY=python3.12 '$PWD/verifica_ambiente.sh' '$registro'" &&
    cat "$registro"
)
```

A [lista de experimentos](uml/ambiente/lista_experimentos.txt) inclui 44 rodadas, contando as configurações extras. O [script de lote](uml/ambiente/rodar_lote_uml.sh) pula rodadas com `metadata.json` e remove a pasta de uma rodada incompleta antes de refazê-la. Para preservar as medições, use um clone separado e mova nele a pasta `uml/ig_starter/dados/` para um caminho de reserva antes de iniciar o lote. O kernel UML compartilha arquivos com o hospedeiro via `hostfs`.

Para iniciar uma nova coleta, já com o kernel preparado nesse clone, execute na raiz

```bash
(
    cd uml/ambiente &&
    P=1 ./rodar_lote_uml.sh lista_experimentos.txt
)
```

`P=1` executa uma rodada por vez. No servidor original, usamos até três instâncias simultâneas (`P=3`). As novas medições ficam em `uml/ig_starter/dados/`. Os resultados podem variar entre execuções.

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

- **Implementação UML** — [licença do código](uml/LICENSE) e [licença dos dados](uml/ig_starter/dados/LICENSE).
- **Código original desenvolvido por lcarlos** — [licença MIT](LICENSE).
- **Medições e tabelas de lcarlos** — [CC BY 4.0](LICENSE-DADOS.md).
  A declaração identifica as pastas, a versão dos dados e a forma de atribuição.

O material da disciplina e as contribuições de terceiros preservam
a autoria e as condições de uso de origem.

## 7. Reprodução dos gráficos a partir dos dados brutos

Para regenerar os gráficos dos dois ambientes, execute os comandos
abaixo na raiz do projeto, sem `sudo`. Essa etapa utiliza o Python do
sistema (`/usr/bin/python3`) e dispensa uma nova execução do Mininet.
Veja o [comando de instalação das bibliotecas Python](#bibliotecas-python).

```bash
./plot_all.sh --verificar
./plot_all.sh
```

O primeiro comando confere as dependências, a sintaxe dos módulos e a
presença dos arquivos de entrada. O segundo executa as análises em uma
pasta temporária e exibe o caminho dos gráficos e do arquivo `execucao.log`.
Para guardar os resultados em uma pasta permanente, escolha um diretório
que ainda não exista e use, por exemplo, `./plot_all.sh --saida ~/figuras-redes`.

| Parte | Rodadas WSL2 | Figuras | Dados usados |
|---|---:|---:|---|
| 2 | 6 | 8 | [Janela, fila e RTT](dados/p2/lcarlos/). As figuras principais correspondem a `q100/rep4` e `q20/rep2`. |
| 4 | 6 | 11 | [Dois fluxos Reno](dados/p4/lcarlos/reno-n2-B100/). Os cinco gráficos detalhados usam a rep4 e a análise dos ciclos usa as repetições 2 a 6. |
| 5 | 20 | 2 | [Quatro probabilidades de perda](dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx/), com cinco repetições por configuração. A figura do transiente usa `reno-p2e-4/rep1`. |

As figuras individuais incluem rodadas preservadas para diagnóstico.
Os critérios de seleção das medições estão descritos nos relatórios das
[Partes 2](relatorio/parte2.md), [4](relatorio/parte4.md) e
[5](relatorio/parte5.md).

### Conferência das imagens e das tabelas

A saída `graficos/` contém 21 imagens WSL2 e as duas figuras adicionais do PDF em `graficos/uml/`. Estas duas também aparecem entre as 16 imagens de `uml/figuras/`, produzidas com os scripts UML. O programa compara os pixels RGBA das 23 imagens em `graficos/` com as referências do projeto. Diferenças de renderização geram avisos. Elas podem ocorrer em outras instalações do Matplotlib.

O [módulo de reprodução](analises/reproduzir_uml.py) trabalha em uma cópia temporária. Em `uml/resultados/` da saída, ele compara os valores das 12 tabelas Reno com as referências fornecidas, com tolerância relativa de `1e-9` e absoluta de `1e-12`. Uma divergência interrompe a execução. As tabelas históricas em [uml/ig_starter/resultados/](uml/ig_starter/resultados/) abrangem também configurações que ficaram fora das 23 rodadas entregues.
