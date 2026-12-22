# Parte 5 — Leis de escala janela × perda

[Repositório do grupo](https://github.com/lcarlosazeredo/trabalho-final-redes-2026-2/tree/parte5/lcarlos) · Série de lcarlos no WSL2 · 22/12/2026

**Ao multiplicarmos a probabilidade de perda por 100, a janela média do TCP Reno caiu de 89,76 para 8,55 pacotes.** A redução por um fator de 10,50 ficou próxima do fator 10 previsto pela lei de Mathis. O ajuste dos quatro pontos deu $\hat{\alpha}=1{,}9652$, com intervalo de confiança de 95% de 1,8995 a 2,0356. A previsão $\alpha=2$ é compatível com essas medições.

## Montagem e controle das medições

Usamos a topologia haltere com um fluxo TCP Reno de $h_1$ até o receptor $r$. Na saída de $s_1$ para $s_2$, configuramos a capacidade do gargalo com HTB e aplicamos a perda aleatória independente por pacote com `netem`. Na saída do emissor, o `netem` introduziu o atraso de propagação. Essa separação permite observar a resposta do TCP a perdas no caminho.

| Parâmetro | Configuração |
|---|---|
| Capacidade do gargalo $C$ | 50 Mb/s |
| RTT de propagação | 100 ms |
| Buffer $B$ | 2.000 pacotes |
| Probabilidade $p$ | 0,0002 · 0,001 · 0,005 · 0,02 |
| Argumento `--loss`, em porcentagem | 0,02% · 0,1% · 0,5% · 2% |
| Amostragem nominal de `cwnd` e da fila | 10 ms |
| Duração | 200 s por rodada, com 180 s de análise |
| Ambiente | Ubuntu 24.04.3 LTS no WSL2, Mininet 2.3.0 e iperf3 3.16 |
| Código da coleta | Commit `9a4f5fe` |

Mantivemos as **20 rodadas da [série definitiva](../dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx/)**, cinco por configuração. A rodada piloto serviu apenas para validar a automação. Em todas as repetições usamos o intervalo $20 \leq t < 200$ s. Preservamos os primeiros 20 s nos arquivos brutos para examinar o *slow start*.

### Influência do transiente

A primeira repetição com $p=0{,}0002$ ilustra por que o recorte importa. A janela chegou a 3.176 pacotes e a fila atingiu o limite de 2.000. Dos 826 descartes registrados na rodada, 794 ocorreram antes de 20 s (96,13%). No período analisado, a janela atingiu no máximo 246 pacotes, a fila chegou a 15 e houve 32 descartes.

![Janela e fila na primeira repetição com perda de 0,02%. O pico inicial da fila atinge 2.000 pacotes.](../graficos/p5/lcarlos/p5-cwnd-reno-p2e-4-rep1.png)

*Figura 5.1 — Evolução da janela e da fila durante a rodada completa. O pico inicial está fora do intervalo usado na regressão.*

| $p$ | Descartes antes de 20 s | Descartes de 20 a 200 s | Fila máxima antes de 20 s | Fila máxima de 20 a 200 s |
|---:|---:|---:|---:|---:|
| 0,0002 | 3.269 | 166 | 2.000 | 80 |
| 0,001 | 1.866 | 376 | 2.000 | 17 |
| 0,005 | 100 | 768 | 146 | 10 |
| 0,02 | 179 | 1.448 | 25 | 6 |

Somamos os descartes das cinco repetições e tomamos a maior ocupação observada em cada período, em pacotes. Para determinar os descartes do período útil, calculamos a diferença entre o último valor de `dropped` antes de 200 s e o último antes de 20 s.

Com $p$ pequeno, o *slow start* pode prosseguir por vários RTTs antes da primeira perda aleatória. A concentração de descartes junto ao pico da fila é compatível com transbordamento. O contador agrega as causas de descarte. Após o transiente, a maior ocupação amostrada entre todas as rodadas foi de 80 pacotes, ou 4% do buffer. Isso favorece a interpretação de que as perdas aleatórias predominaram no período analisado.

### CPU, vazão e continuidade temporal

| $p$ | Vazão útil média (Mb/s) | Maior uso de uma CPU lógica |
|---:|---:|---:|
| 0,0002 | 10,331 | 97,92% |
| 0,001 | 4,508 | 96,26% |
| 0,005 | 2,011 | 74,76% |
| 0,02 | 0,934 | 81,37% |

Estimamos a vazão útil pela variação de `bytes_acked` no período analisado. O fluxo ficou abaixo dos 50 Mb/s em todas as configurações. Para pacotes de 1.500 bytes, o produto banda-atraso equivale a cerca de 417 pacotes. Mesmo a maior janela média por configuração foi de aproximadamente 90 pacotes. As reduções provocadas pelas perdas ajudam a explicar a baixa ocupação do enlace.

O `mpstat` registrou uso global médio entre 15,77% e 18,65% por rodada. Houve picos próximos de 100% em uma CPU lógica. A resolução de um segundo limita o que podemos concluir sobre saturação breve. O monitoramento de CPU apresentou lacunas na rep3 de $p=0{,}001$ e na rep2 de $p=0{,}02$.

Em 12 das 20 rodadas, observamos intervalos acima de 100 ms entre amostras de `cwnd` no período útil. Os 21 intervalos somaram 9,6541 s em 3.600 s de análise (0,27%). O maior foi de 1,2698 s na rep4 de $p=0{,}02$. Mantivemos essas rodadas e registramos a limitação, pois lacunas podem ocultar reduções breves e alterar a média amostral.

## 5.1 — Estimação do expoente e comparação com a lei de Mathis

### Janela média por probabilidade de perda

Para cada repetição $j$, calculamos a média das $N_j$ amostras de `cwnd_pkts` no período útil. Em seguida, atribuímos o mesmo peso às cinco repetições de cada ponto. Por exemplo, na rep1 de $p=0{,}0002$, obtivemos $1\,753\,549/17\,989=97{,}4790$ pacotes.

$$
\bar w_j(p)=\frac{1}{N_j}\sum_{i=1}^{N_j} w_{ij},
\qquad
\bar w(p)=\frac{1}{5}\sum_{j=1}^{5}\bar w_j(p).
$$

A lei de Mathis prevê $\bar w(p)\approx 1{,}22/\sqrt{p}$. Usamos a probabilidade configurada em forma decimal. As janelas e os intervalos da tabela estão em pacotes.

| $p$ | Média medida | Desvio padrão entre repetições | IC de 95% da média | Previsão de Mathis | Erro relativo absoluto |
|---:|---:|---:|---:|---:|---:|
| 0,0002 | 89,7650 | 7,2957 | 80,7062 a 98,8238 | 86,2670 | 4,05% |
| 0,001 | 39,3714 | 2,3362 | 36,4706 a 42,2722 | 38,5798 | 2,05% |
| 0,005 | 17,7558 | 0,5299 | 17,0978 a 18,4138 | 17,2534 | 2,91% |
| 0,02 | 8,5458 | 0,3946 | 8,0558 a 9,0358 | 8,6267 | 0,94% |

Construímos as barras de erro com a distribuição t de Student, usando $\bar w \pm 2{,}7764\,s/\sqrt{5}$, em que $s$ é o desvio padrão amostral das cinco médias. O cálculo supõe repetições independentes e médias aproximadamente normais. Cada previsão de Mathis ficou dentro do intervalo individual correspondente.

![Gráfico log-log das quatro médias do TCP Reno com barras de erro de 95%, ajuste experimental e lei de Mathis.](../graficos/p5/p5-scaling.png)

*Figura 5.2 — Os pontos representam as médias experimentais. A reta azul corresponde ao ajuste e a tracejada à previsão de Mathis.*

### Ajuste da reta e intervalo de confiança do expoente

A partir de $\bar w=Kp^{-1/\alpha}$, definimos $x=\ln p$ e $y=\ln\bar w$. Ajustamos $y=a+bx$ por mínimos quadrados, com um ponto por probabilidade. Assim, $a=\ln K$ e $b=-1/\alpha$.

$$
b=\frac{\sum_i (x_i-\bar x)(y_i-\bar y)}{\sum_i(x_i-\bar x)^2}
=\frac{-6{,}061118}{11{,}911390}
=-0{,}508851,
\qquad a=\bar y-b\bar x=0{,}164177.
$$

A curva experimental e o expoente estimado foram

$$
\widehat{\bar w}(p)=1{,}178423\,p^{-0{,}508851},
\qquad \hat{\alpha}=-\frac{1}{b}=1{,}965213.
$$

O ajuste teve $R^2=0{,}999871$ na escala logarítmica. O erro relativo de $\hat{\alpha}$ em relação a 2 foi de 1,74%.

Para estimar a incerteza da inclinação, usamos o erro padrão da inclinação $EP(b)=0{,}0040893$, calculado a partir dos resíduos da regressão. Com quatro pontos e dois parâmetros ajustados, restam dois graus de liberdade. O intervalo $b\pm 4{,}30265\,EP(b)$ vai de $-0{,}526445$ a $-0{,}491256$. Como ambos os extremos são negativos, aplicamos a transformação crescente $-1/b$ aos dois limites e obtivemos

$$
\boxed{IC_{95\%}(\alpha)=[1{,}899532,\ 2{,}035600].}
$$

O intervalo inclui a previsão do Reno, $\alpha=2$. Ele expressa a incerteza do ajuste aos quatro pontos sob as hipóteses de erros independentes, aproximadamente normais e com variância constante na escala logarítmica. Com apenas quatro pontos, temos pouca informação para avaliar essas hipóteses. As barras da figura, por sua vez, descrevem a variação das médias entre as cinco repetições de cada configuração.

## 5.2 — Eventos de perda, duração e precisão

### Como contamos os eventos

Um pacote descartado no gargalo e uma redução de janela no emissor são observações distintas. Vários descartes podem produzir uma única resposta do TCP. Para cada ponto, estimamos o número de eventos de perda percebidos pelo Reno a partir das reduções da janela. Aplicamos o detector à série completa e selecionamos os eventos iniciados no intervalo $20 \leq t < 200$ s.

O detector da Parte 4 agrupa quedas graduais de `cwnd` durante a recuperação. Na rep1 de $p=0{,}0002$, ele contou 30 eventos. Ao comparar `flow1.csv` com `queue.csv`, encontramos duas sequências em que a janela atingiu o primeiro limiar e sofreu outra redução antes de voltar a crescer.

| Inícios das reduções (s) | Evolução de `cwnd` (pacotes) | Novos valores de `ssthresh` |
|---|---|---|
| 50,5882 e 50,6983 | 160 → 80 → 40 | 80 → 40 |
| 115,5860 e 115,7460 | 88 → 44 → 22 | 44 → 22 |

Na Parte 5, separamos uma nova redução quando a janela já alcançou ou ficou abaixo do limiar anterior e, na amostra seguinte, tanto `cwnd` quanto `ssthresh` diminuem. Preservamos o critério original de queda acumulada com mudança de limiar ou queda superior a 20%. Uma redução que começa com uma janela acima de dois segmentos e termina com no máximo dois segmentos é classificada separadamente como possível *timeout* e entra uma única vez no total. Essa indicação é heurística, pois uma redução ordinária de quatro para dois segmentos também satisfaz o critério.

A adaptação recuperou os dois instantes identificados manualmente e elevou a contagem daquela repetição para 32. Nas 20 rodadas, o total passou de 2.228 para 2.317, uma diferença de 89 eventos (3,99%). Os dois casos inspecionados justificam o ajuste, mas os demais eventos adicionais não foram verificados individualmente.

### Quantos eventos cada ponto contém?

Cada ponto reúne cinco períodos úteis de 180 s, totalizando 900 s de observação por configuração. A coluna de possíveis *timeouts* é um subconjunto do total adaptado.

| $p$ | Eventos adaptados nas repetições 1 a 5 | Total original | Total adaptado | Possíveis *timeouts* | Média por rodada |
|---:|---|---:|---:|---:|---:|
| 0,0002 | 32, 33, 33, 29, 36 | 160 | **163** | 0 | 32,6 |
| 0,001 | 65, 69, 70, 73, 73 | 344 | **350** | 0 | 70,0 |
| 0,005 | 136, 137, 136, 135, 135 | 656 | **679** | 1 | 135,8 |
| 0,02 | 226, 223, 218, 229, 229 | 1.068 | **1.125** | 87 | 225,0 |

No menor valor de $p$, observamos 166 descartes e estimamos 163 eventos. No maior, observamos 1.448 descartes e estimamos 1.125 eventos. A diferença pode refletir tanto a ocorrência de várias perdas na mesma recuperação quanto os limites da amostragem e do detector.

### Compromisso entre duração e precisão

Com $p=0{,}0002$, observamos cerca de 33 eventos por rodada. Com $p=0{,}02$, foram 225 no mesmo tempo. Quando há poucos ciclos, uma sequência longa de crescimento da janela pode deslocar a média de uma rodada. Como a inclinação depende da posição dos pontos extremos no gráfico log-log, essa variação também afeta $\hat{\alpha}$.

O coeficiente de variação das cinco médias, $100s/\bar w$, foi de 8,13%, 5,93%, 2,98% e 4,62%, em ordem crescente de $p$. A menor probabilidade apresentou a maior dispersão relativa. A dispersão voltou a subir no último ponto, embora ele tenha mais eventos. A contagem, por si só, não determina a precisão da estimativa.

Com mais tempo de máquina, priorizaríamos rodadas mais longas no menor valor de $p$ para observar mais ciclos. Repetições independentes também permitem estimar a variação entre execuções. Aumentar a frequência de amostragem dentro de um mesmo ciclo fornece mais detalhes da trajetória, mas não acrescenta ciclos independentes.

### Duração equivalente à simulação AIMD

Usando o RTT de propagação nominal de 100 ms, os $2\times10^5$ RTTs por ponto de `simula_aimd.py` correspondem a

$$
T=2\times10^5 \times 0{,}1\ \mathrm{s}=20\,000\ \mathrm{s}.
$$

São **5 h 33 min 20 s por ponto**, ou 22 h 13 min 20 s para quatro pontos executados em sequência. Nossa exposição útil acumulada foi de 900 s por ponto, equivalente a 9.000 RTTs nominais. A referência é, portanto, cerca de 22,2 vezes maior. Essa conversão usa o RTT nominal e não inclui o tempo de montagem das topologias.

## Reprodução dos resultados

A série usada nesta análise está em `dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx/`. Na raiz do repositório, os comandos abaixo recalculam as tabelas e as duas figuras a partir das medições preservadas.

```bash
python3 -m analises.analisar_p5
python3 -m analises.eventos_p5
mkdir -p graficos/p5/lcarlos
python3 ig_starter/plot_cwnd.py \
    dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx/reno-p2e-4/rep1 \
    -o graficos/p5/lcarlos/p5-cwnd-reno-p2e-4-rep1.png
```

Os [resultados consolidados](../resultados/p5/lcarlos/) incluem `repeticoes_p5.csv`, `resumo_p5.csv` e `regressao_p5.csv` para a questão 5.1, além de `eventos_p5.csv` e `resumo_eventos_p5.csv` para a questão 5.2. O [registro de execução](../diagnosticos/lcarlos/p5/execucao-20261222-134017.txt) contém os parâmetros, as verificações de CPU e os avisos por rodada.

Para uma nova coleta, `sudo ./run_p5.sh --verificar` confere o ambiente e `sudo ./run_p5.sh` executa as 20 rodadas em uma nova pasta. Para analisar a nova série, atualize `SERIE` em `analises/analisar_p5.py`. O módulo `eventos_p5.py` importa essa mesma variável. Os arquivos consolidados e as figuras têm nomes fixos, portanto uma nova análise pode substituir os resultados gerados anteriormente.

**Uso de IA nesta parte.** Utilizamos o ChatGPT (Codex) como apoio na elaboração dos scripts, na conferência dos cálculos, na análise das saídas e na redação do texto. As medições desta série foram executadas por lcarlos no WSL2.
