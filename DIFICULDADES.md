# Registro de dificuldades e soluções

Este documento registra as dificuldades encontradas durante o desenvolvimento
do trabalho, as soluções adotadas e os procedimentos utilizados para
verificar os resultados.

## Parte 1 — Configuração do ambiente

### 1.1. Compatibilidade do Mininet com o WSL2

**Contexto**

O ambiente de referência apresentado no enunciado é o Ubuntu 24.04,
instalado em máquina própria ou virtual.

Optamos por testar a execução do Mininet utilizando Ubuntu 24.04.3 LTS
através do WSL2, considerando possíveis limitações relacionadas aos
módulos do kernel, às interfaces virtuais e ao Open vSwitch.

**Procedimento adotado**

- Verificação dos módulos necessários do kernel.
- Instalação e inicialização do Open vSwitch.
- Criação de uma topologia com dois hosts e um switch.
- Verificação das interfaces e tabelas de roteamento.
- Testes de conectividade utilizando ping.
- Estabelecimento de uma conexão TCP Reno utilizando iperf3.

**Resultado**

O teste de conectividade apresentou 0% de perda de pacotes (2/2).
A transmissão TCP Reno foi executada com sucesso durante 10 segundos.

O ambiente apresentou funcionamento adequado nos testes preliminares.
Posteriormente, sua utilização foi validada durante os experimentos
com restrições de capacidade, atraso e tamanho de fila, considerando
as dificuldades de temporização documentadas na Parte 2.

### 1.2. Seleção do interpretador Python

O ambiente utilizado possui uma instalação do Miniconda, cujo
ambiente base é ativado automaticamente em novos terminais.

Como as dependências do Mininet foram instaladas através do
gerenciador de pacotes do Ubuntu, optamos pela utilização do
interpretador Python do sistema durante os experimentos.

A configuração foi verificada através dos comandos:

    conda deactivate
    which python3
    python3 --version

O interpretador utilizado foi `/usr/bin/python3`, versão 3.12.3.

Posteriormente, os scripts de automatização passaram a indicar
explicitamente o caminho do interpretador, evitando depender
do ambiente Python ativo no terminal.

### 1.3. Disponibilidade dos módulos e persistência das configurações

Durante a preparação do ambiente, verificamos a disponibilidade
dos módulos relacionados à emulação de atrasos, ao controle de
tráfego e aos algoritmos de congestionamento.

Após a reinicialização do WSL2, observamos que algumas
configurações realizadas durante a sessão anterior precisavam
ser reaplicadas.

O parâmetro `net.ipv4.tcp_no_metrics_save` retornou ao valor zero
e o algoritmo Scalable deixou de aparecer entre os algoritmos
de congestionamento disponíveis.

As configurações foram reaplicadas conforme necessário.

    sudo modprobe sch_netem
    sudo modprobe sch_red
    sudo modprobe tcp_scalable
    sudo sysctl -w net.ipv4.tcp_no_metrics_save=1

Durante o desenvolvimento da automatização, incluímos verificações
das dependências e dos módulos necessários à configuração utilizada
em cada experimento.

Verificamos também que o código fornecido configura o parâmetro
`tcp_no_metrics_save` individualmente nos hosts do Mininet.

## Parte 2 — Bufferbloat e o dente de serra do Reno

### 2.1. Diferença entre a vazão registrada pelo emissor e pelo receptor

Durante a primeira execução do experimento com q=100 pacotes,
observou-se que o iperf3 registrou uma vazão de aproximadamente
1,6724 Mb/s no emissor e 1,4263 Mb/s no receptor, embora a capacidade
do enlace gargalo estivesse configurada em 1,5 Mb/s.

Uma possível explicação está relacionada à contabilização dos bytes
escritos no socket TCP pelo emissor, que podem permanecer armazenados
nos buffers do sistema operacional durante o encerramento da medição.

Para avaliar a vazão útil efetivamente entregue, adotou-se o campo
sum_received do arquivo iperf_flow1.json.

A vazão recebida correspondeu a aproximadamente 95,09% da capacidade
configurada no enlace.

Os dados originais foram preservados para comparação com as demais
repetições.

### 2.2. Ocorrência de picos de RTT superiores à previsão teórica

Durante a primeira rodada do experimento de bufferbloat com q=100,
foram observados picos de RTT superiores a 1 segundo, embora a
estimativa teórica para a fila completamente ocupada fosse de
aproximadamente 820 ms.

Os resultados obtidos foram:

- RTT médio: 603,8 ms;
- Desvio padrão do RTT: 162,5 ms;
- Ocupação média da fila: 75,51 pacotes;
- Ocupação máxima da fila: 100 pacotes;
- Utilização máxima agregada da CPU: 42,42%.

Os picos apresentam uma periodicidade aparente de aproximadamente
33 segundos e não são acompanhados por aumentos equivalentes na
ocupação da fila.

A causa dessa divergência permanece em investigação.

Os dados brutos foram preservados para análise e comparação com
as demais repetições.

**Estado:** Em investigação.

### Investigação dos picos periódicos de RTT

Com o objetivo de investigar os valores de RTT superiores à previsão
teórica de 820 ms, foram analisados os arquivos ping.txt, queue.csv
e flow1.csv da primeira repetição com q=100.

Das 2.022 respostas ICMP registradas, 40 apresentaram RTT superior
a 820 ms, correspondendo a aproximadamente 1,98% das amostras.
O maior RTT observado foi de 1.443 ms.

Foram identificadas seis interrupções no registro das amostras da
janela de congestionamento e da ocupação da fila, com duração entre
aproximadamente 629 e 687 ms.

Essas interrupções ocorreram com periodicidade média de 32,90 s
e coincidiram temporalmente com os seis grupos de picos de RTT.

Como as anomalias foram observadas simultaneamente nos três
instrumentos de medição, levantou-se a hipótese de uma interferência
relacionada à execução ou à temporização do ambiente virtualizado.

A utilização máxima agregada de CPU registrada foi de 42,42%.

Os dados brutos foram preservados. Serão realizados testes adicionais
para investigar a origem dessa divergência.

**Estado:** Evidências identificadas. Causa em investigação.

### 2.3. Investigação da temporização do ambiente WSL2

Para investigar a origem dos picos periódicos de RTT, foi desenvolvido
um experimento de controle independente do Mininet.

O teste consistiu na comparação entre os relógios time.time() e
time.monotonic() do Python, realizando medições em intervalos
nominais de 10 ms durante 75 segundos.

Foram identificados dois eventos nos quais o relógio do sistema
apresentou avanços de 684,4 ms e 732,8 ms em relação ao relógio
monotônico.

O intervalo observado entre esses eventos, considerando o relógio
do sistema, foi de aproximadamente 32,93 segundos, próximo à
periodicidade média de 32,90 segundos identificada anteriormente
nos experimentos de bufferbloat.

Também foram observados intervalos prolongados registrados
simultaneamente pelos dois relógios, indicando possíveis atrasos
na execução dos processos.

Os resultados reforçam a hipótese de que parte dos picos de RTT
esteja relacionada à temporização do ambiente de execução.

Como essas anomalias também foram observadas sem o Mininet,
tornou-se necessário investigar a sincronização dos relógios
do ambiente virtualizado.

Nenhuma amostra foi removida ou modificada.

**Estado:** Fenômeno reproduzido em experimento de controle.
Causa específica e solução em investigação.

### 2.4. Reprodução da anomalia experimental

Com o objetivo de verificar a reprodutibilidade das anomalias
observadas, realizou-se uma segunda rodada mantendo os mesmos
parâmetros experimentais e a mesma sessão do WSL2, que apresentava
23 horas e 20 minutos de atividade.

Os resultados obtidos foram:

| Métrica | Repetição 1 | Repetição 2 |
|---|---:|---:|
| RTT médio | 603,8 ms | 613,4 ms |
| Desvio padrão | 162,5 ms | 200,1 ms |
| Amostras de RTT | 2022 | 1963 |
| Lacunas na coleta da fila superiores a 100 ms | 6 | 20 |
| Maior lacuna | 687 ms | 1691,4 ms |

Na segunda rodada, identificou-se novamente um conjunto de
interrupções periódicas, apresentando intervalo médio de
aproximadamente 32,98 segundos.

Esse resultado é compatível com a periodicidade de 32,90 segundos
observada na primeira rodada e com os 32,93 segundos identificados
no experimento de controle realizado sem o Mininet.

Diante dessas evidências, decidiu-se realizar uma nova rodada após
a reinicialização completa do WSL2, mantendo os demais parâmetros
experimentais constantes.

**Estado:** Anomalia reproduzida. Aguardando experimento após
reinicialização do ambiente.

### 2.5. Comparação dos relógios do Windows e do WSL2 em 16/12/2026

Após reiniciar o WSL2, o teste de 75 s ainda registrou três saltos de
599,8 a 660,4 ms. No controle seguinte, as três novas respostas NTP
coincidiram com avanços do relógio do sistema de 514,717 ms, 577,326 ms
e 584,883 ms em relação ao relógio monotônico.

Com a sincronização implícita do Hyper-V ativa, comparamos dois intervalos
de aproximadamente 100 s, sem tráfego do Mininet. Entre as medições,
pausamos o cliente NTP adicional do Ubuntu com
`sudo systemctl stop systemd-timesyncd.service`. Mantivemos a sincronização
do WSL com o Windows. A pausa só vale para a sessão atual.

| Medição de tempo decorrido | Antes | Após a pausa |
|---|---:|---:|
| Cronômetro do Windows | 101,922 s | 99,968 s |
| Linux, CLOCK_MONOTONIC_RAW | 101,982 s | 100,001 s |
| Linux, CLOCK_MONOTONIC | 99,999 s | 100,000 s |
| Linux, relógio do sistema | 101,900 s | 100,000 s |
| Saltos acima de 100 ms entre o relógio do sistema e o monotônico | 3 | 0 |

O Windows cronometrou a chegada das linhas. A comunicação entre os
sistemas introduz variação nessa medida. No Linux, a diferença entre os
intervalos bruto e monotônico caiu de 1,983 s para menos de 0,1 ms.
Ao repetir `teste_relogio.py` por 75 s, o maior intervalo observado
foi de 95,7 ms, abaixo do limiar de 100 ms do teste.

Os resultados são compatíveis com um conflito entre os mecanismos de
sincronização, conforme a [documentação do Ubuntu no WSL](https://ubuntu.com/wsl/docs/stable/explanation/time-sync/).
Para restaurar o serviço na mesma sessão, usar
`sudo systemctl start systemd-timesyncd.service` após as coletas.

Em `diagnosticos/lcarlos/`, executar `comparar_relogios.ps1` pelo PowerShell
para repetir a comparação. Os registros `relogios-20261216-175458.txt` e
`relogios-20261216-175837.txt` correspondem a antes e depois da pausa.
O controle adicional está em `resultado_apos_pausa_timesyncd.txt`.

**Estado:** Investigação inicial. A identificação da origem
dos saltos periódicos e a validação da correção são apresentadas
nas Seções 2.5 e 2.6.

### 2.6. Validação da correção e influência da carga computacional

Após a correção da sincronização dos relógios, foram realizadas
duas novas repetições do experimento com buffer de 100 pacotes,
mantendo os mesmos parâmetros experimentais.

Durante a terceira repetição, havia uma operação de extração
de uma imagem ISO em execução no Windows. Na quarta repetição,
essa operação já havia sido encerrada.

Os resultados obtidos foram:

| Métrica | Repetição 3 | Repetição 4 |
|---|---:|---:|
| RTT médio | 593,6 ms | 591,1 ms |
| RTT máximo | 836 ms | 802 ms |
| Desvio padrão do RTT | 126,8 ms | 127,0 ms |
| Ocupação média da fila | 75,57 | 75,55 |
| Ocupação máxima da fila | 100 | 100 |
| Vazão média recebida | 1,421 Mb/s | 1,426 Mb/s |
| Utilização média da CPU | 26,26% | 21,25% |
| Utilização máxima da CPU | 63,60% | 40,85% |
| Maior intervalo de coleta da fila | 143,3 ms | 44,6 ms |

As duas repetições apresentaram resultados próximos quanto à
ocupação média da fila, à vazão e ao RTT médio.

Na quarta repetição, observou-se uma redução da utilização da
CPU e maior regularidade na coleta das amostras.

Embora esses resultados sejam compatíveis com uma possível
interferência de processos concorrentes, as medições realizadas
são insuficientes para estabelecer uma relação causal.

Em ambas as repetições, os picos periódicos de RTT observados
anteriormente desapareceram, reforçando a eficácia da correção
adotada para a sincronização dos relógios.

Decidiu-se preservar todas as repetições e realizar os próximos
experimentos evitando atividades computacionalmente intensivas
em paralelo.

**Estado:** Correção validada experimentalmente.

### 2.7. Persistência da configuração de sincronização

Após os testes iniciais de interrupção temporária do serviço
`systemd-timesyncd`, adotamos a desativação persistente desse
serviço no ambiente WSL2 utilizado nos experimentos.

Mantivemos ativa a sincronização implícita do Hyper-V.

Após reiniciar o ambiente, verificamos a configuração através
dos comandos:

    systemctl is-enabled systemd-timesyncd
    systemctl is-active systemd-timesyncd
    cat /sys/module/hv_utils/parameters/timesync_implicit

Os resultados observados foram:

| Parâmetro | Resultado |
|---|---|
| Inicialização automática do systemd-timesyncd | disabled |
| Estado do systemd-timesyncd | inactive |
| timesync_implicit | Y |

Em uma nova execução do teste de temporização, nenhum evento
acima do limiar de 100 ms foi registrado. O maior intervalo
observado foi de aproximadamente 12,1 ms.

A configuração permaneceu aplicada durante os experimentos
posteriores, inclusive em sessões com mais de três dias
de atividade.

Essa configuração foi adotada especificamente no ambiente
WSL2 investigado. Os scripts de reprodução consultam e
registram o estado da sincronização sem modificar automaticamente
a configuração do computador utilizado.

## Parte 3 — Aquecimento teórico e computacional

### 3.1. Interpretação da contração da injustiça

Durante o desenvolvimento da Parte 3, foi necessário distinguir
o fator de redução multiplicativa da janela do fator de contração
da injustiça entre ciclos consecutivos.

Para dois fluxos com alocação normalizada

$$
x=(1+u,1-u),
$$

obtivemos

$$
U(x)=-\ln(1-u^2).
$$

Nas proximidades da direção justa, temos a aproximação

$$
U(x)\approx u^2.
$$

Consequentemente, se o desvio relativo é reduzido por um fator
$\beta$ a cada ciclo, a injustiça apresenta uma contração
aproximada por um fator $\beta^2$.

A implementação computacional permitiu comparar os valores
analíticos com os resultados obtidos pelas funções fornecidas
em `ig_metrics.py`.

| Desvio inicial | Razão entre injustiças |
|---|---:|
| 0,20 | 0,246199 |
| 0,10 | 0,249059 |
| 0,05 | 0,249765 |

Os resultados demonstraram numericamente a aproximação da
razão ao valor 0,25 para o TCP Reno, à medida que o desvio
se aproxima de zero.

Essa análise fundamentou a interpretação dos resultados
experimentais da questão 4.4.

## Parte 4 — Medindo a decomposição pitagórica

### 4.1. Registro das condições experimentais

Durante a primeira execução da Parte 4, não conseguimos
confirmar o registro adequado da utilização da CPU durante
todo o intervalo de tráfego.

Uma das hipóteses levantadas foi a utilização incorreta da
variável `RODADA` entre terminais diferentes. Cada terminal
possui seu próprio ambiente de variáveis, mesmo quando ambos
estão no mesmo diretório do repositório.

A causa específica da ausência dos registros não pôde ser
confirmada.

Decidimos preservar a primeira repetição como experimento
piloto e realizar cinco repetições adicionais com monitoramento
das condições de execução.

Nas repetições seguintes, verificamos previamente a existência
dos arquivos:

- `cpu.txt`
- `uptime.txt`
- `relogio.txt`

Posteriormente, a criação dos diretórios e o monitoramento
dos recursos computacionais foram incorporados ao script
de automatização.

### 4.2. Identificação do intervalo efetivo de monitoramento

Durante a análise da segunda repetição, identificamos uma
utilização máxima agregada da CPU de 95,02%.

Inicialmente, esse resultado levantou dúvidas sobre a validade
da rodada.

Ao comparar os horários registrados pelo `mpstat` com o campo
`inicio_epoch` do arquivo `metadata.json`, verificamos que o
pico ocorreu antes do início do tráfego experimental.

| Evento | Horário |
|---|---|
| Pico de utilização da CPU | 09:26:16 |
| Início do experimento | 09:26:47 |
| Término nominal | 09:29:32 |

Considerando apenas o intervalo experimental, a utilização
máxima agregada foi de 54,63%, enquanto o maior valor
individual registrado foi de 62,20%.

Implementamos a seleção automática das amostras de CPU
correspondentes ao período experimental, incluindo o tratamento
do fuso horário e de possíveis transições de data.

A análise individual dos processadores lógicos também foi
incorporada à validação das rodadas.

### 4.3. Identificação das reduções da janela de congestionamento

Durante a inspeção das séries temporais, observamos que a
redução da janela de congestionamento do TCP Reno no Linux
pode ocorrer gradualmente ao longo de várias amostras.

Na Parte 2, por exemplo, identificamos uma redução de 96
para 48 pacotes entre os instantes 33,1586 s e 33,9347 s.

Uma estratégia baseada exclusivamente na identificação de
grandes quedas entre duas amostras consecutivas poderia
deixar de detectar esses eventos.

Implementamos a função `detect_backoffs()` considerando as
alterações de `ssthresh`, a redução acumulada da janela e
os intervalos durante os quais a janela permanece constante
ou decrescente.

O comportamento observado é compatível com a recuperação
gradual do TCP no Linux descrita no enunciado.

### 4.4. Agrupamento temporal das reduções

Dois fluxos sujeitos ao mesmo episódio de congestionamento
podem iniciar suas reduções em instantes ligeiramente diferentes.

Na quarta repetição, por exemplo, observamos reduções nos
instantes 33,4365 s e 33,4777 s, correspondentes a uma
diferença de 41,2 ms.

Adotamos uma tolerância de 250 ms para agrupar os sinais de
redução pertencentes ao mesmo evento, tomando como referência
a primeira reação detectada.

O valor foi escolhido considerando a ordem de grandeza dos
RTTs suavizados observados durante a competição.

Também investigamos a sensibilidade dos resultados à escolha
dessa tolerância.

| Tolerância | Média das razões por repetição |
|---|---:|
| 200 ms | 0,28095 |
| 250 ms | 0,28046 |
| 300 ms | 0,28046 |

As estimativas apresentaram pequena variação dentro do
intervalo de tolerâncias investigado.

### 4.5. Representação da injustiça em escala logarítmica

A questão 4.2 solicita a representação da injustiça em escala
logarítmica.

Entretanto, quando os dois fluxos apresentam janelas iguais,
a injustiça assume valor zero, para o qual o logaritmo
não está definido.

Na quarta repetição, identificamos 2.505 amostras com janelas
iguais, correspondentes a 16,77% dos instantes analisados e
aproximadamente 25,05 segundos acumulados.

Para preservar essa informação, representamos os valores
positivos na escala logarítmica e acrescentamos uma faixa
inferior ao gráfico indicando os instantes de justiça perfeita.

Essa solução preservou os valores originais da métrica sem
introduzir constantes artificiais para viabilizar o cálculo
do logaritmo.

### 4.6. Piso de ruído da injustiça

A natureza inteira da janela de congestionamento limita a
precisão da estimativa da razão entre injustiças consecutivas.

Quando a injustiça se aproxima de zero, pequenas variações
de um pacote podem produzir grandes alterações relativas
nessa razão.

Utilizamos o piso de ruído indicado no enunciado,

$$
U_{\mathrm{piso}}=\frac{1}{(x_1+x_2)^2},
$$

e adotamos uma margem de segurança de dez vezes esse valor
nas duas extremidades de cada ciclo.

Dos 193 ciclos candidatos, 45 foram excluídos por esse
critério após a aplicação dos critérios anteriores.

Ao reduzir a margem de segurança de dez para quatro vezes
o piso estimado, a média das razões passou de 0,28046
para 0,27486.

### 4.7. Reduções adicionais durante a recuperação

Durante a análise inicial das razões entre ciclos, identificamos
valores elevados que motivaram a inspeção das séries de
`cwnd` e `ssthresh`.

Observamos casos em que uma nova redução ocorreu antes que
a janela voltasse a crescer, levando o detector a agrupar
reduções sucessivas em um único evento.

Foram identificados dois ciclos com esse comportamento.

| Repetição | Ciclo | Razão aproximada |
|---|---:|---:|
| rep3 | 5 | 44,26 |
| rep6 | 21 | 18,09 |

Na sexta repetição, o limiar do segundo fluxo passou por
31 e 15 pacotes durante a sequência de reduções.

Implementamos um critério adicional de identificação baseado
na diminuição simultânea de `cwnd` e `ssthresh` quando a
janela anterior já havia atingido ou ficado abaixo do limiar
anterior.

A média das médias por repetição apresentou os seguintes
resultados.

| Procedimento | Resultado |
|---|---:|
| Antes do filtro adicional | 0,53445 |
| Após o filtro adicional | 0,28046 |

O critério foi desenvolvido após a inspeção dos dados e
aplicado uniformemente às cinco repetições.

A forte sensibilidade da estimativa a esses dois ciclos
constitui uma limitação metodológica da análise.

Todos os registros foram preservados, incluindo os ciclos
excluídos e seus respectivos motivos de exclusão.

Durante os testes de sensibilidade, verificamos que a retirada
do filtro de reduções adicionais aumentou o número de ciclos
aceitos de 77 para 78.

Embora dois ciclos tenham sido inicialmente classificados como
portadores de reduções adicionais, apenas o ciclo 21 da rep6
foi reincorporado à estimativa. O ciclo 5 da rep3 continuou
excluído pelo critério do piso de ruído.

Na rep6, a inclusão desse único ciclo alterou a média de
0,308520 para 1,578472.

Esse resultado evidencia a sobreposição entre os critérios
de exclusão e a influência que uma única observação pode
exercer sobre a estimativa da razão entre injustiças.

Os resultados individuais dos testes estão disponíveis em
[sensibilidade_repeticoes.csv](resultados/p4/lcarlos/sensibilidade_repeticoes.csv).

### 4.8. Automatização dos experimentos

A execução manual dos experimentos exigia dois terminais,
a configuração das variáveis de ambiente, o monitoramento
da CPU e a verificação individual dos arquivos produzidos.

Adaptamos o script fornecido em `ig_starter/run_p4.sh`
para a configuração experimental utilizada na Parte 4.

Durante o desenvolvimento, incorporamos os seguintes cuidados.

| Dificuldade identificada | Procedimento adotado |
|---|---|
| Seleção do interpretador Python | Utilização explícita do Python do sistema |
| Variáveis independentes entre terminais | Definição automática do diretório de cada rodada |
| Ausência de registros de CPU | Inicialização e verificação do mpstat |
| Execuções simultâneas | Bloqueio exclusivo com flock |
| Interrupção do monitoramento | Tratamento de sinais com trap |
| Arquivos pertencentes ao root | Devolução da propriedade ao usuário |
| Sobrescrita dos dados experimentais | Criação de diretórios exclusivos com mktemp |
| Arquivos ausentes ou vazios | Verificação automática dos arquivos esperados |
| Validação manual das rodadas | Integração com a função verificar_rodada() |

O desenvolvimento foi realizado progressivamente, incluindo
testes das dependências, do bloqueio entre processos, do
monitoramento da CPU e de uma rodada individual antes da
execução da série completa.

Em 21/12/2026, executamos uma série independente de cinco
repetições utilizando o comando `sudo ./run_p4.sh`.

As cinco repetições foram concluídas com sucesso utilizando
a versão do código identificada pelo commit `136d8e5`.

### 4.9. Lacunas simultâneas durante a reprodução experimental

Durante a terceira repetição da série automatizada
`reno-n2-B100-SEhZnvkP`, identificamos lacunas superiores
a 100 ms nos três arquivos de séries temporais.

| Arquivo | Início (s) | Fim (s) | Duração (ms) |
|---|---:|---:|---:|
| flow1.csv | 60,4044 | 60,7154 | 311,0 |
| flow2.csv | 60,5469 | 60,7153 | 168,4 |
| queue.csv | 60,2607 | 60,7163 | 455,6 |

Os instantes de retomada das três séries apresentaram uma
diferença máxima de aproximadamente 1 ms.

Ao comparar os registros com o monitoramento da CPU,
identificamos uma utilização global de 50,00% e uma
utilização individual máxima de 72,73% no registro
das 17:30:24, próximo ao instante da ocorrência.

A sobreposição temporal das lacunas é compatível com uma
possível interferência comum nos processos de coleta.

A resolução temporal do monitoramento e a ausência de
instrumentação adicional impedem determinar a causa exata
da ocorrência.

A rodada foi preservada como parte dos testes de reprodução.
Os resultados principais da questão 4.4 permanecem baseados
nas cinco repetições monitoradas da coleta original.

## Parte 5 — Leis de escala janela × perda

### 5.1. Configuração da perda aleatória no gargalo

A análise usa a probabilidade de perda por pacote `p`, enquanto
o argumento `--loss` de `dumbbell.py` recebe uma porcentagem.
Por exemplo, para `p = 0,001` usamos `--loss 0.1`. Informar o
valor decimal diretamente reduziria a perda configurada por
um fator de 100.

Durante a adaptação de [run_p5.sh](run_p5.sh), identificamos
referências à pasta e ao validador de dois fluxos da Parte 4.
Corrigimos esses pontos antes da coleta e separamos a rodada
piloto das cinco repetições de cada configuração.

O campo `args.qdisc` pode manter o valor padrão `pfifo` mesmo
quando a opção `--loss` instala o `netem`. Por isso, conferimos
a conversão entre probabilidade e porcentagem e a perda
informada pelo `tc` no campo `qdisc_gargalo` de `metadata.json`.
A configuração da perda foi aplicada na saída do switch
para o gargalo. O atraso de propagação foi aplicado no emissor.

### 5.2. Descartes concentrados no transiente

Na primeira repetição com `p = 0,0002`, a fila registrou 826
descartes e 216.506 pacotes transmitidos. A fração de descartes
da rodada completa foi de 0,38%, cerca de 19 vezes a perda
aleatória configurada de 0,02%.

Comparamos os contadores de [queue.csv](dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx/reno-p2e-4/rep1/queue.csv)
com a evolução da janela e da fila no [gráfico da rodada](graficos/p5/lcarlos/p5-cwnd-reno-p2e-4-rep1.png).

| Medição | Antes de 20 s | De 20 s até antes de 200 s |
|---|---:|---:|
| Pacotes descartados | 794 | 32 |
| Ocupação máxima da fila (pacotes) | 2.000 | 15 |
| Janela máxima (pacotes) | 3.176 | 246 |

O buffer atingiu sua capacidade durante o *slow start*.
A concentração de 96,13% dos descartes nos primeiros 20 s
é compatível com transbordamento nesse período. O contador
agregado não permite atribuir uma causa a cada descarte.

Preservamos os arquivos completos e aplicamos o recorte
de 20 a 200 s tanto à janela média quanto à contagem de
eventos. Como `dropped` é cumulativo, subtraímos do último
valor anterior a 200 s o último valor anterior a 20 s.
Nas 20 rodadas, a maior ocupação amostrada após o transiente
foi de 80 pacotes, equivalente a 4% do buffer.

### 5.3. Vazão útil abaixo da capacidade do gargalo

As médias da vazão útil por configuração variaram entre
0,934 e 10,331 Mb/s, com o gargalo configurado em 50 Mb/s.
Para interpretar essa diferença, comparamos a janela com
o produto banda-atraso. Com RTT de propagação de 100 ms e
pacotes de 1.500 bytes, o BDP é de aproximadamente 417 pacotes.

A maior janela média entre as quatro configurações foi de
89,76 pacotes. As reduções provocadas pelas perdas ajudam a
explicar por que um único fluxo não ocupou toda a capacidade
disponível. Mantivemos a verificação da vazão e examinamos
também a fila e a utilização da CPU em cada repetição.

### 5.4. Picos de CPU e lacunas de amostragem

Na série de 22/12/2026, o uso global médio da CPU variou
de 15,77% a 18,65% entre as rodadas. O maior valor registrado
em uma CPU lógica foi de 97,92%. O monitoramento com
`mpstat` apresentou lacunas na rep3 de `p = 0,001` e na rep2
de `p = 0,02`. A resolução de um segundo limita a identificação
de picos breves.

Verificamos separadamente os intervalos superiores a 100 ms
entre amostras consecutivas no período útil das 20 rodadas.

| Série | Rodadas afetadas | Intervalos | Duração acumulada |
|---|---:|---:|---:|
| flow1.csv | 12 | 21 | 9,6541 s |
| queue.csv | 6 | 11 | 4,7744 s |

As durações incluem o intervalo normal entre amostras.
A maior lacuna de `cwnd` foi de 1,2698 s na rep4 de
`p = 0,02`. A causa das lacunas permanece indeterminada.
O [registro da execução](diagnosticos/lcarlos/p5/execucao-20261222-134017.txt)
reúne os avisos e as medições de CPU por repetição.

### 5.5. Sensibilidade do expoente às lacunas

Para avaliar a influência das lacunas, repetimos o ajuste
da questão 5.1 com três seleções das médias por rodada.
Em cada seleção, recalculamos a média de cada configuração
antes de ajustar a reta em escala log-log.

| Seleção | Rodadas | Expoente estimado |
|---|---:|---:|
| Todas as rodadas da série definitiva | 20 | 1,965213 |
| Sem a rep4 de p = 0,02 | 19 | 1,968190 |
| Apenas rodadas sem intervalos de cwnd acima de 100 ms no período útil | 8 | 1,963121 |

Na última seleção, utilizamos as repetições 1 e 3, 1 e 4,
2 e 5, 1 e 3, respectivamente, em ordem crescente de
probabilidade de perda. Essa comparação é exploratória,
pois restam apenas duas repetições por configuração.

Mantivemos as 20 rodadas na análise principal. A estimativa
do expoente variou pouco nesses testes, mas as lacunas ainda
podem ocultar reduções breves da janela.

### 5.6. Reduções multiplicativas consecutivas

O detector da Parte 4 agrupa quedas graduais da janela
durante a recuperação. Na rep1 de `p = 0,0002`, identificamos
dois trechos em que uma segunda redução ocorreu antes da
retomada do crescimento aditivo.

| Instantes das mudanças de ssthresh (s) | Evolução da cwnd (pacotes) |
|---|---|
| 50,5882 e 50,6983 | 160 → 80 → 40 |
| 115,5860 e 115,7460 | 88 → 44 → 22 |

Em ambos os trechos, a janela atingiu o primeiro limiar e
voltou a cair junto com uma nova redução de `ssthresh`.
O detector original agrupou cada par em um único evento.

Preservamos a implementação da Parte 4. Em
[eventos_p5.py](analises/eventos_p5.py), passamos a separar
uma nova redução quando a janela já atingiu o limiar anterior
ou ficou abaixo dele e, na amostra seguinte, tanto `cwnd`
quanto `ssthresh` diminuem.

A contagem da primeira rodada passou de 30 para 32 eventos.
Nas 20 rodadas, passou de 2.228 para 2.317. Conferimos os
dois casos acima manualmente. A diferença de 89 eventos no
conjunto da série mede o efeito da mudança de critério.

### 5.7. Distinção entre descartes, reduções e possíveis timeouts

No período útil, registramos 2.758 pacotes descartados no
gargalo e estimamos 2.317 eventos de redução da janela no
emissor. Vários descartes podem ocorrer durante uma mesma
recuperação. Por isso, apresentamos as duas contagens
separadamente na questão 5.2.

Dos 2.317 eventos, 88 foram classificados como possíveis
*timeouts*. O detector usa como indício uma queda de uma
janela acima de dois segmentos para uma janela de até dois.
Uma redução multiplicativa de quatro para dois segmentos
também satisfaz esse critério. Mantivemos a classificação
como hipótese e contamos cada evento uma única vez.

Os resultados estão disponíveis [por repetição](resultados/p5/lcarlos/eventos_p5.csv)
e [por configuração](resultados/p5/lcarlos/resumo_eventos_p5.csv).
A interpretação das medições está no [relatório da Parte 5](relatorio/parte5.md).
