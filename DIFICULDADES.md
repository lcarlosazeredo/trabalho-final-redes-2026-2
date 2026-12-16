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
A validação do desempenho sob restrições de capacidade e atraso será
realizada durante os experimentos da Parte 2.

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

**Estado:** Correção validada nas repetições 3 e 4 do experimento
com buffer de 100 pacotes. Os picos periódicos de RTT deixaram
de ser observados.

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

## Parte 3 — Aquecimento teórico e computacional

## Parte 4 — Medindo a decomposição pitagórica

## Parte 5 — Leis de escala janela × perda