# Parte 2 — Bufferbloat e o dente de serra do Reno

## Objetivo

Investigar a influência do tamanho do buffer do enlace gargalo
sobre a janela de congestionamento, a ocupação da fila, o RTT
e a vazão de um fluxo TCP Reno.

## Configuração experimental

| Parâmetro | Valor |
|---|---|
| Número de fluxos | 1 |
| Algoritmo de controle de congestionamento | TCP Reno |
| Capacidade do enlace gargalo | 1,5 Mb/s |
| RTT de propagação | 20 ms |
| Tamanho do buffer | 20 e 100 pacotes |
| Disciplina de fila | Drop-tail (pfifo) |
| Duração de cada experimento | 200 s |
| Intervalo nominal de amostragem da cwnd | 10 ms |
| Frequência dos pings | 10 Hz |

## Resultados experimentais

### Buffer de 100 pacotes

![Resultados para q = 100](../graficos/p2/p2-q100.png)

### Buffer de 20 pacotes

![Resultados para q = 20](../graficos/p2/p2-q20.png)

## 2.1. Topologia e configuração do enlace gargalo

A topologia implementada pela classe Dumbbell, no arquivo
ig_starter/dumbbell.py, é composta, para n = 1, por um emissor
h1, dois switches s1 e s2 e um receptor r.

O enlace gargalo corresponde à conexão entre os switches s1 e s2,
no sentido de transmissão do emissor para o receptor.

A análise dos comandos tc registrados nos arquivos metadata.json
das rodadas permitiu identificar a interface s1-eth2 como a
interface de saída na qual está localizado o buffer de q pacotes.

Nessa interface, a disciplina HTB (Hierarchical Token Bucket)
controla a taxa de transmissão, configurada em 1,5 Mb/s, enquanto
a disciplina pfifo implementa uma fila FIFO com descarte na chegada
de novos pacotes quando a capacidade do buffer é atingida
(drop-tail).

Foram utilizadas duas configurações para o tamanho do buffer,
q = 100 e q = 20 pacotes, mantendo-se os demais parâmetros
experimentais constantes.

O atraso de propagação é aplicado integralmente na interface
h1-eth0, na saída do emissor, por meio do netem, com atraso
configurado em 20 ms.

Essa escolha está relacionada ao mecanismo TCP Small Queues (TSQ)
do Linux. Como os dispositivos emulados pelo Mininet compartilham
o mesmo kernel, os pacotes armazenados na fila do gargalo podem
continuar sendo contabilizados como pendentes na transmissão
local do emissor.

Nesse caso, o TSQ pode limitar prematuramente o envio de novos
pacotes, impedindo o preenchimento da fila do gargalo.

A aplicação do netem na saída do emissor permite desvincular
os pacotes dessa contabilização, aproximando o comportamento
do ambiente emulado daquele observado em uma rede física, na
qual o emissor e o roteador possuem recursos independentes.

Nas rodadas selecionadas, os RTTs mínimos medidos antes do início
do tráfego TCP foram de 20,208 ms para q = 100 e 20,086 ms para
q = 20, valores próximos ao RTT de propagação configurado.

## 2.2. Relação entre o RTT e a ocupação da fila

A partir dos registros contidos nos arquivos `ping.txt` e
`queue.csv`, calculamos a média e o desvio padrão amostral
do RTT, bem como a ocupação média da fila do enlace gargalo.

Foram utilizadas as seguintes expressões:

$$
\overline{RTT} = \frac{1}{N}\sum_{i=1}^{N}RTT_i
$$

$$
s = \sqrt{\frac{\sum_{i=1}^{N}(RTT_i-\overline{RTT})^2}{N-1}}
$$

As estatísticas foram calculadas com o script
`analises/analisar_p2.py` e verificadas manualmente por meio
dos somatórios extraídos dos arquivos brutos.

### Resultados experimentais

| Buffer (q) | Repetição | Amostras de RTT | RTT médio (ms) | Desvio padrão (ms) | Fila média (pacotes) |
|---|---|---:|---:|---:|---:|
| 20 | 1 | 1971 | 133,1 | 39,7 | 14,42 |
| 20 | 2 | 1973 | 132,5 | 27,5 | 14,52 |
| 100 | 3 | 2000 | 593,6 | 126,8 | 75,57 |
| 100 | 4 | 2003 | 591,1 | 127,0 | 75,55 |

Para o buffer de 100 pacotes, foram consideradas as
repetições posteriores à correção das anomalias de
temporização, documentadas em `DIFICULDADES.md`.

### Relação entre RTT e ocupação da fila

Seja Q(t) a ocupação da fila em pacotes no instante t,
C a capacidade do enlace e L o tamanho de um pacote em bits.

Considerando pacotes de 1500 bytes, obtemos a seguinte
taxa de serviço:

$$
\mu = \frac{C}{L}
= \frac{1{,}5 \cdot 10^6}{1500 \cdot 8}
= 125 \text{ pacotes/s}
$$

O atraso de enfileiramento pode ser aproximado por:

$$
d_{fila}(t)=\frac{Q(t)}{\mu}
$$

Assim, considerando o RTT de propagação de 20 ms,
cada pacote na fila acrescenta aproximadamente 8 ms
ao RTT.

$$
RTT(t) \approx 20 + 8Q(t)
$$

Consequentemente, para a ocupação média da fila:

$$
\overline{RTT} \approx 20 + 8\overline{Q}
$$

### Verificação experimental

Utilizando as rodadas correspondentes aos gráficos
apresentados, obtivemos:

| Grandeza | q = 20 | q = 100 |
|---|---:|---:|
| Ocupação média (pacotes) | 14,52 | 75,55 |
| RTT médio medido (ms) | 132,49 | 591,11 |
| RTT estimado (ms) | 136,16 | 624,39 |
| Erro relativo | 2,77% | 5,63% |

Adicionalmente, utilizamos a ocupação da fila em bytes,
registrada na coluna `backlog_bytes`, para avaliar a
influência da hipótese de tamanho constante dos pacotes.

$$
\overline{RTT} \approx 20 +
\frac{8000\overline{Q}_{bytes}}{C}
$$

| Grandeza | q = 20 | q = 100 |
|---|---:|---:|
| Ocupação média (bytes) | 20419,40 | 106351,93 |
| RTT estimado (ms) | 128,90 | 587,21 |
| Erro relativo | 2,70% | 0,66% |

A utilização da ocupação efetiva em bytes permitiu
reduzir o erro relativo das estimativas, especialmente
para o buffer de 100 pacotes.

Uma possível explicação para essa diferença é a presença
de pacotes de tamanhos distintos na fila, incluindo os
pacotes ICMP utilizados para a medição do RTT.

Além disso, os diferentes instantes de amostragem da fila
e do RTT podem contribuir para as divergências observadas.

Os resultados experimentais apresentam concordância com
a relação aproximadamente linear entre a ocupação da fila
e o atraso de enfileiramento, evidenciando o impacto do
aumento do buffer sobre a latência.

## 2.3. Janela de congestionamento e comportamento AIMD

O TCP Reno utiliza o mecanismo AIMD (Additive Increase,
Multiplicative Decrease), caracterizado pelo aumento aditivo
da janela de congestionamento e pela redução multiplicativa
diante da detecção de perdas.

No modelo idealizado, durante a fase de prevenção de
congestionamento, a janela cresce aproximadamente um segmento
por RTT e, diante de uma redução multiplicativa, temos:

$$
w \leftarrow \beta w
$$

Para o TCP Reno, espera-se que $\beta = 1/2$.

### Previsão teórica

O produto banda-atraso (BDP), expresso em pacotes de
1500 bytes, é dado por:

$$
BDP = \frac{C \cdot RTT_{prop}}{L}
$$

$$
BDP = \frac{1{,}5 \cdot 10^6 \cdot 0{,}020}{1500 \cdot 8}
= 2{,}5 \text{ pacotes}
$$

Considerando a capacidade do buffer, esperamos que o pico
e o vale da janela sejam aproximadamente:

$$
w_{\max} = BDP + q
$$

$$
w_{\min} = \beta(BDP + q)
$$

| Grandeza teórica | q = 20 | q = 100 |
|---|---:|---:|
| BDP (pacotes) | 2,5 | 2,5 |
| Pico da janela | 22,5 | 102,5 |
| Vale da janela | 11,25 | 51,25 |
| Razão vale/pico | 0,5 | 0,5 |

### Verificação experimental

Inicialmente, identificamos manualmente um ciclo de redução
da janela nos arquivos flow1.csv das rodadas selecionadas.

Para q = 20, observamos uma redução de 22 para 11 segmentos,
entre os instantes 10,7813 s e 10,9412 s.

Para q = 100, observamos uma redução de 96 para 48 segmentos,
entre os instantes 33,1586 s e 33,9347 s.

Em ambos os casos, obtivemos:

$$
\hat{\beta} = \frac{w_{\min}}{w_{\max}} = 0{,}5
$$

Adicionalmente, desenvolvemos o script
`analises/ciclos_p2.py` para identificar os máximos e mínimos
locais da janela de congestionamento.

Consideramos o intervalo de 10 s até antes de 199 s, evitando
a influência do slow start inicial e do encerramento da conexão.

As amostras consecutivas com valores idênticos de cwnd foram
agrupadas durante a análise. Cada máximo local foi associado
ao mínimo local seguinte.

O período foi calculado pela diferença de tempo entre picos
consecutivos. Utilizamos a mediana para representar o
comportamento típico dos ciclos.

| q | Repetição | Pares pico/vale | Pico mediano | Vale mediano | Beta mediano | Período mediano (s) |
|---|---|---:|---:|---:|---:|---:|
| 20 | 1 | 114 | 22 | 11 | 0,5 | 1,6200 |
| 20 | 2 | 114 | 22 | 11 | 0,5 | 1,6200 |
| 100 | 3 | 6 | 96 | 48 | 0,5 | 29,0381 |
| 100 | 4 | 6 | 96 | 48 | 0,5 | 28,6509 |

### Discussão

Os resultados experimentais apresentaram concordância com
o fator de redução multiplicativa previsto pelo modelo AIMD
em todas as configurações analisadas.

Os picos medianos apresentaram desvios relativos de 2,22%
e 6,34% em relação à previsão BDP + q, para os buffers de
20 e 100 pacotes, respectivamente.

Entre os possíveis fatores que contribuem para essa diferença
estão a representação inteira da janela de congestionamento
e a presença de pacotes ICMP na fila do gargalo, que ocupam
espaço no buffer sem integrar a janela TCP.

Também observamos que a redução da janela ocorre gradualmente
ao longo de diversas amostras, comportamento compatível com
o mecanismo Proportional Rate Reduction (PRR) do Linux.

Para q = 20, identificamos eventos em que o ssthresh permaneceu
constante durante a redução da janela, uma vez que o novo
limiar coincidiu com o anterior.

Essa observação evidencia uma limitação da detecção de perdas
baseada exclusivamente em mudanças do ssthresh, aspecto que
será considerado na Parte 4.

Finalmente, o aumento do buffer resultou em ciclos AIMD mais
longos, em decorrência do maior intervalo de recuperação da
janela e do aumento do RTT associado ao enfileiramento.

## 2.4. Bufferbloat e dimensionamento do buffer

A capacidade do enlace gargalo determina a taxa máxima de
transmissão dos dados. Quando a fila já possui pacotes
suficientes para manter o enlace ocupado, o aumento da
capacidade do buffer permite armazenar uma quantidade maior
de pacotes, aumentando o atraso de enfileiramento sem
necessariamente proporcionar ganho de vazão.

Esse fenômeno é denominado bufferbloat.

### Dimensionamento mínimo do buffer

Considerando um único fluxo TCP Reno, imediatamente antes
de uma perda, esperamos que a janela de congestionamento
seja aproximadamente:

$$
w_{\max}=BDP+B
$$

Após a redução multiplicativa, com fator beta igual a 1/2,
temos:

$$
w_{\min}=\frac{BDP+B}{2}
$$

Para que o enlace permaneça completamente utilizado após
a redução da janela, é necessário que:

$$
w_{\min}\geq BDP
$$

Substituindo:

$$
\frac{BDP+B}{2}\geq BDP
$$

$$
BDP+B\geq2BDP
$$

$$
B\geq BDP
$$

Obtemos, portanto, a regra clássica de dimensionamento
do buffer para um único fluxo Reno:

$$
B_{\min}=C\cdot RTT_{prop}
$$

Para os parâmetros utilizados no experimento:

$$
B_{\min}=1{,}5\cdot10^6\cdot0{,}020
=30000\text{ bits}
$$

Convertendo para pacotes de 1500 bytes:

$$
B_{\min}=\frac{30000}{1500\cdot8}=2{,}5
$$

Assim, considerando uma capacidade inteira de pacotes,
o modelo idealizado prevê um buffer mínimo de 3 pacotes.

### Verificação experimental

Para verificar a ocupação do gargalo, analisamos os registros
do arquivo queue.csv no intervalo de 10 s até antes de 199 s,
utilizando o mesmo critério temporal da questão anterior.

A vazão útil foi obtida a partir do campo
end.sum_received.bits_per_second do arquivo iperf_flow1.json,
considerando a conexão completa.

| q | Repetição | Amostras | Fila mínima | Amostras com fila vazia | Vazão recebida (Mb/s) |
|---|---|---:|---:|---:|---:|
| 20 | 1 | 18044 | 2 | 0 | 1,414906 |
| 20 | 2 | 18281 | 6 | 0 | 1,425156 |
| 100 | 3 | 17818 | 46 | 0 | 1,420848 |
| 100 | 4 | 18084 | 46 | 0 | 1,426154 |

Das 72.227 amostras analisadas, nenhuma apresentou ocupação
nula da fila. Esse resultado é compatível com a manutenção
do gargalo ocupado nas duas configurações durante os
instantes observados.

Os resultados médios das repetições foram:

| Grandeza | q = 20 | q = 100 |
|---|---:|---:|
| RTT médio (ms) | 132,77 | 592,34 |
| Vazão média recebida (Mb/s) | 1,420031 | 1,423501 |

O aumento da capacidade do buffer de 20 para 100 pacotes
resultou em um RTT médio aproximadamente 4,46 vezes maior,
enquanto a diferença percentual entre as vazões médias
foi de apenas 0,24%.

A diferença absoluta entre as vazões médias das configurações
foi de 0,003470 Mb/s, inferior às diferenças observadas entre
as repetições de cada configuração, de 0,010250 Mb/s e
0,005306 Mb/s, respectivamente.

Portanto, os resultados obtidos não apresentam evidências
de um ganho relevante de vazão associado ao aumento do
buffer, embora indiquem um aumento expressivo da latência.

Ambos os tamanhos de buffer avaliados são superiores ao BDP
calculado, em concordância com a previsão de dimensionamento.

Entretanto, como não foram realizadas medições com buffers
próximos de 2,5 pacotes, o valor mínimo previsto pelo modelo
não foi diretamente validado experimentalmente.

## Considerações experimentais

Os experimentos foram realizados utilizando Ubuntu 24.04.3
LTS sobre WSL2, com Mininet 2.3.0 e Open vSwitch.

Durante as primeiras rodadas com buffer de 100 pacotes,
foram identificadas anomalias periódicas na medição do RTT,
associadas à sincronização dos relógios do ambiente
virtualizado.

As repetições 1 e 2 dessa configuração foram preservadas
para fins de diagnóstico, mas excluídas da comparação de
desempenho após a identificação do problema.

Para o buffer de 20 pacotes, foi observado um pico isolado
de RTT de 1.023 ms na primeira repetição, coincidente com
lacunas na coleta das demais métricas. Essa repetição foi
mantida na análise, sem remoção de amostras.

Os gráficos apresentados correspondem à repetição 4 para
q = 100 e à repetição 2 para q = 20.

A investigação das dificuldades experimentais e os
procedimentos utilizados para sua correção encontram-se
documentados em [DIFICULDADES.md](../DIFICULDADES.md).

## Reprodução automatizada da Parte 2

Em 22/12/2026, repetimos as medições no mesmo ambiente WSL2 com o
[`run_p2.sh`](../run_p2.sh) do commit `d5738b0`. Mantivemos um fluxo TCP
Reno, capacidade do gargalo de 1,5 Mb/s, RTT de propagação de 20 ms,
fila FIFO com descarte na cauda e duração de 200 s por rodada.
O intervalo nominal de amostragem da janela e da fila foi de 10 ms.

Após uma rodada piloto com $q=100$, executamos uma série completa
(`reno-ASjDJwMi`) com duas repetições por tamanho de fila. A tabela
inclui somente a série completa. Calculamos o RTT médio e o desvio
padrão amostral sobre as respostas de ping de cada rodada. A vazão
útil corresponde à taxa recebida pelo iperf3.

| q (pacotes) | Repetição | Respostas de ping | RTT médio (ms) | Desvio padrão (ms) | Vazão útil (Mb/s) |
|---:|---:|---:|---:|---:|---:|
| 100 | 1 | 2.003 | 590,87 | 126,87 | 1,426231 |
| 100 | 2 | 2.000 | 592,42 | 126,51 | 1,426182 |
| 20 | 1 | 1.986 | 132,40 | 27,66 | 1,425442 |
| 20 | 2 | 1.977 | 132,90 | 27,42 | 1,424937 |

Atribuindo o mesmo peso às duas repetições de cada configuração,
obtivemos RTTs médios de aproximadamente 591,65 ms e 132,65 ms
para $q=100$ e $q=20$, respectivamente. As rodadas originais
selecionadas para os gráficos apresentaram 591,11 ms e 132,49 ms.
Na reprodução, aumentar o buffer de 20 para 100 pacotes multiplicou
o RTT médio por 4,46, com diferença de apenas 0,001 Mb/s entre as
vazões úteis médias. Esse resultado reproduz o efeito de *bufferbloat*
observado na coleta original.

### Verificação do RTT máximo

Nas quatro rodadas, a ocupação máxima amostrada atingiu o limite
configurado. Na primeira repetição com $q=20$, o maior RTT do ping
foi de 182 ms. A referência de 180 ms resulta da soma dos 20 ms de
propagação com o tempo de transmissão de 20 pacotes de 1.500 bytes
a 1,5 Mb/s, ou seja, 8 ms por pacote. Essa aproximação deixa de fora
componentes como o tempo residual de transmissão de um pacote já em
serviço e o processamento nos hosts. Os dados disponíveis não permitem
atribuir os 2 ms excedentes a uma causa específica.

O script não detectou intervalos de amostragem superiores a 100 ms
em `flow1.csv` ou `queue.csv`. Mantivemos a rodada na análise e
preservamos os dados e gráficos originais do relatório.

### Como repetir a coleta

Na raiz do repositório, executamos os comandos abaixo. O primeiro
verifica o ambiente. O segundo cria uma nova série em
`dados/p2/reproducao/` e registra a utilização da CPU com o mpstat.

```bash
sudo ./run_p2.sh --verificar
sudo ./run_p2.sh
```

Para conferir as rodadas originais usadas nos gráficos sem iniciar
o Mininet, executamos o comando abaixo.

```bash
./run_p2.sh --conferir \
    dados/p2/lcarlos/q100/rep4 \
    dados/p2/lcarlos/q20/rep2
```
