# Parte 4 — Medindo a decomposição pitagórica

[Repositório do grupo](https://github.com/lcarlosazeredo/trabalho-final-redes-2026-2/tree/parte4/lcarlos) · Coletas de lcarlos no WSL2

**Em cinco repetições, identificamos 77 ciclos que atenderam aos critérios da análise.** A média das razões por repetição foi 0,2805, com intervalo de confiança de 95% de 0,2457 a 0,3152. A previsão do modelo para o Reno, $\beta^2 = 0{,}25$, está contida nesse intervalo.

## Montagem e controle das medições

Usamos a topologia haltere do professor, com dois emissores, um receptor e um gargalo entre os switches $s_1$ e $s_2$. Cada emissor abriu um fluxo TCP Reno. O primeiro iniciou em $t=0$ e o segundo em $t=15$ s, para criar uma alocação inicial desigual. Os dois terminaram por volta de 165 s.

| Parâmetro | Configuração |
|---|---|
| Capacidade do gargalo $C$ | 10 Mb/s |
| RTT de propagação | 40 ms para ambos os fluxos |
| Buffer $B$ | 100 pacotes, fila pfifo em s1-eth3 |
| Amostragem nominal | 10 ms |
| Ambiente | Ubuntu 24.04.3 LTS no WSL2, Mininet 2.3.0, iperf3 3.16 |
| Código usado na coleta | Commit cf096c3 |

Preservamos as [seis rodadas](../dados/p4/lcarlos/reno-n2-B100/)
realizadas durante o experimento.

Na coleta original, o caminho registrado em `args.out` identificava
a repetição. Após a coleta, acrescentamos aos seis arquivos
`metadata.json` o campo `repeticao`, obtido desse caminho, e o campo
`topologia`, definido pela configuração do `dumbbell.py`.
Os valores medidos, os horários e o commit da coleta foram preservados.

A rep1 foi mantida como piloto e excluída da análise estatística
devido à ausência de registros que permitissem verificar a
utilização da CPU durante o tráfego experimental.

Escolhemos a rep4 para ilustrar as questões 4.1 a 4.3 por
apresentar períodos de grande proximidade entre as janelas
de congestionamento e boa regularidade temporal das amostras.

A questão 4.4 considera as cinco repetições monitoradas,
correspondentes às rodadas rep2 a rep6.

### Verificação de sanidade experimental

Conforme a Seção 11 do enunciado, verificamos a utilização da CPU
e a vazão agregada do enlace em cada repetição considerada na análise.

O monitoramento foi realizado com `mpstat -P ALL 1`, registrando
a utilização global e individual dos quatro processadores lógicos
disponíveis no WSL2.

Utilizamos o instante de início registrado no campo `inicio_epoch`
do arquivo `metadata.json` para identificar o intervalo efetivo
de cada experimento. Consideramos os intervalos completos de
monitoramento contidos nos 165 segundos de tráfego, obtendo
164 amostras por processador lógico em cada repetição.

A utilização da CPU foi calculada por

$$
\text{Uso da CPU} = 100 - \%idle.
$$

A vazão útil de cada fluxo foi obtida pela variação dos bytes
reconhecidos, registrados na coluna `bytes_acked`.

$$
x_i = \frac{8\left(B_i(t_f)-B_i(t_0)\right)}
{t_f-t_0}.
$$

Considerando as taxas em bits por segundo, a utilização útil
do enlace é dada por

$$
\eta = \frac{x_1+x_2}{C}\times100.
$$

Adotamos o intervalo de 16 a 165 segundos para o cálculo das
vazões, garantindo a presença dos dois fluxos durante o período
analisado.

| Repetição | CPU média | CPU máxima global | Máxima individual | Vazão agregada (Mb/s) | Utilização útil |
|---|---:|---:|---:|---:|---:|
| rep2 | 41,71% | 54,63% | 62,20% | 9,4424 | 94,42% |
| rep3 | 44,00% | 57,10% | 61,45% | 9,1611 | 91,61% |
| rep4 | 39,31% | 52,91% | 56,70% | 9,5056 | 95,06% |
| rep5 | 43,07% | 57,25% | 58,16% | 9,4113 | 94,11% |
| rep6 | 42,86% | 55,08% | 62,63% | 9,3715 | 93,71% |
| **Média** | **42,19%** | **55,39%** | **60,23%** | **9,3784** | **93,78%** |

A maior utilização individual registrada durante os experimentos
foi de 62,63%. Não observamos evidências de saturação da CPU
nas amostras analisadas. A resolução temporal de um segundo do
monitoramento limita a identificação de picos mais breves.

Na rep2, identificamos uma utilização global de 95,02% às
09:26:16. O tráfego experimental iniciou às 09:26:47, portanto
essa amostra foi excluída da análise por anteceder o experimento.

A vazão útil agregada média correspondeu a 93,78% da capacidade
configurada do gargalo. Cabeçalhos e retransmissões também
consomem capacidade do enlace e não são contabilizados como
novos dados úteis reconhecidos.

Os resultados individuais estão disponíveis na
[tabela consolidada das repetições](../resultados/p4/lcarlos/resumo_p4.csv).

### Continuidade temporal das medições

A amostragem nominal das janelas de congestionamento e da
ocupação da fila foi configurada em 10 ms.

Calculamos os intervalos entre amostras consecutivas para
identificar eventuais irregularidades temporais.

$$
\Delta t_i = t_{i+1}-t_i.
$$

Adotamos como critério de diagnóstico a identificação de
intervalos superiores a 100 ms, correspondentes a dez vezes
o período nominal de amostragem.

| Repetição | Maior intervalo fluxo 1 (ms) | Maior intervalo fluxo 2 (ms) | Maior intervalo fila (ms) | Intervalos acima de 100 ms |
|---|---:|---:|---:|---:|
| rep2 | 165,2 | 72,4 | 101,2 | 4 |
| rep3 | 61,1 | 58,9 | 91,4 | 0 |
| rep4 | 44,5 | 50,5 | 60,7 | 0 |
| rep5 | 54,8 | 42,2 | 73,8 | 0 |
| rep6 | 48,0 | 47,5 | 71,3 | 0 |

Apenas a rep2 apresentou intervalos superiores a 100 ms,
sendo três no primeiro fluxo e um no monitoramento da fila.

Mantivemos essa repetição na análise e verificamos
individualmente a ocorrência de lacunas nas séries de janelas
durante os ciclos considerados na questão 4.4.

O critério de continuidade temporal não resultou em
exclusões adicionais de ciclos após a aplicação dos
critérios anteriores.

As irregularidades periódicas de aproximadamente 600 ms
observadas nas primeiras rodadas da Parte 2 não foram
identificadas nessas cinco repetições.

## 4.1 — Evolução das janelas e eventos de perda

![Janelas de congestionamento dos dois fluxos e instantes de descarte na rep4](../graficos/p4/p4-cwnd-reno-n2-B100.png)

O primeiro fluxo passou pelo crescimento inicial do *slow start* e apresentou o padrão de dente de serra do Reno. Na primeira amostra comum, em 15,59 s, as janelas eram de 121 e 10 pacotes. À medida que o segundo fluxo cresceu, as janelas se aproximaram. Entre cerca de 67 e 100 s, as curvas aparecem frequentemente sobrepostas.

As marcas vermelhas indicam aumentos do contador de descartes da fila. O contador acumulou **326 pacotes descartados em 139 amostras com novos descartes**. Um episódio de congestionamento pode envolver vários pacotes. Além disso, o emissor leva algum tempo para reagir à perda. Por isso, contamos as reduções de janela separadamente na questão 4.3.

### Evolução das janelas durante a competição

![Janelas de congestionamento durante a competição](../graficos/p4/p4-cwnd-reno-n2-B100-ampliado.png)

O início escalonado dos fluxos permitiu observar a evolução
do sistema a partir de uma alocação inicialmente desigual.

Durante os primeiros 15 segundos, apenas o primeiro fluxo
utilizou o enlace. Com a entrada do segundo fluxo, observamos
uma aproximação progressiva entre as janelas de congestionamento.

O crescimento aditivo das janelas e as reduções multiplicativas
associadas aos eventos de congestionamento produziram o padrão
característico de dente de serra do TCP Reno.

Em determinados intervalos, as janelas permaneceram próximas
ou coincidentes. Em outros, a ocorrência de reduções individuais
provocou novos afastamentos da alocação justa.

Essas observações motivam a análise quantitativa da injustiça
e da ineficiência realizada nas questões seguintes.

### Análise complementar — Diagrama de Chiu–Jain

![Trajetória experimental nos primeiros 20 segundos de competição](../graficos/p4/p4-chiu-jain-primeiros-ciclos.png)

Cada ponto representa o par de janelas $(x_1,x_2)$ em um instante. A cor indica o tempo. A alocação inicial $(121,10)$ soma 131 pacotes, valor próximo da capacidade teórica, mas fica distante da reta justa $x_1=x_2$. Os trechos diagonais são compatíveis com o aumento aditivo. Os movimentos horizontais e verticais indicam que as janelas nem sempre variam juntas. A recuperação gradual e a defasagem entre as amostras também influenciam o desenho.

[Diagrama da trajetória completa](../graficos/p4/p4-chiu-jain-reno-n2-B100.png)

## 4.2 — Capacidade e decomposição pitagórica

**Previsão teórica.** Para pacotes de referência de 1.500 bytes, obtemos

$$
BDP=\frac{10^7\cdot 0{,}04}{1500\cdot 8}=33{,}33\ \text{pacotes}.
$$

Assim, $c=BDP+B\approx133{,}33$ pacotes. Como os RTTs de propagação são iguais, usamos $\mu=(1,1)$ e $x^\star=(c/2,c/2)$, aproximadamente 66,67 pacotes por fluxo.

**Medição.** Na rep4, a soma média das janelas na última amostra antes da primeira redução de cada um dos 37 eventos foi de **135,54 pacotes**, 1,66% acima da previsão. Usamos o início da reação dos emissores como aproximação do instante de perda. O descarte no gargalo pode ocorrer antes dessa reação.

Alinhamos as amostras em uma grade de 10 ms, usando a última observação disponível de cada fluxo. Consideramos o período comum até o término nominal do tráfego. Para cada par de janelas, calculamos

$$
U=2\ln\frac{x_1+x_2}{2\sqrt{x_1x_2}},\qquad
\rho=\frac{x_1+x_2}{c},\qquad
I=2(\rho-\ln\rho-1).
$$

Calculamos também a divergência diretamente pelas razões entre as janelas e a alocação ótima e comparamos o resultado com $U+I$.

![Decomposição da divergência em injustiça e ineficiência na rep4](../graficos/p4/p4-decomp-reno-n2-B100.png)

| Métrica da rep4 | Resultado |
|---|---:|
| Instantes alinhados | 14.941 |
| Injustiça média | 0,03572685 |
| Ineficiência média | 0,08343081 |
| Divergência média | 0,11915766 |
| Erro absoluto máximo da identidade | $2{,}22\times10^{-15}$ |

A identidade $D_{IS}(x\Vert x^\star)=U+I$ foi verificada ponto a ponto dentro da precisão numérica. A faixa inferior marca os valores de $U=0$, que não aparecem em escala logarítmica. Foram 2.505 amostras com janelas iguais, ou 16,77% do período analisado, equivalentes a 25,05 s acumulados. Nesses instantes, toda a divergência corresponde à ineficiência. Assim, os dois fluxos podem ter janelas iguais mesmo quando a soma está abaixo de $c$.

### Interpretação dos resultados

A decomposição pitagórica permite distinguir duas componentes
da divergência em relação à alocação ótima.

A injustiça $U$ quantifica o afastamento da direção justa,
enquanto a ineficiência $I$ quantifica o afastamento da
utilização projetada em relação ao valor ótimo.

Na rep4, obtivemos

$$
\overline{D}_{IS}
=
\overline{U}+\overline{I}
=
0{,}03572685+0{,}08343081
=
0{,}11915766.
$$

A componente de ineficiência apresentou maior contribuição
média para a divergência observada nessa repetição.

Mesmo nos instantes em que as duas janelas coincidem, a soma
das janelas pode permanecer inferior à capacidade de referência.
Nessas condições, temos $U=0$ e $I>0$.

Também é possível observar alocações próximas da capacidade
de referência com distribuição desigual entre os fluxos,
resultando em valores reduzidos de $I$ e positivos de $U$.

A verificação numérica da identidade apresentou erro absoluto
máximo de $2{,}22\times10^{-15}$, compatível com a precisão
numérica dos cálculos em ponto flutuante.

## 4.3 — A redução multiplicativa preserva a injustiça?

Implementamos **detect_backoffs** em [ig_metrics.py](../ig_starter/ig_metrics.py). Como a recuperação no Linux pode ocorrer ao longo de várias amostras, agrupamos quedas e patamares até a janela voltar a crescer. Exigimos queda líquida e mudança de ssthresh ou, se o limiar permanecesse igual, queda acumulada superior a 20%. As reduções para um ou dois pacotes foram tratadas como timeouts. Nenhum foi detectado nas cinco rodadas monitoradas.

Na rep4 foram detectadas 35 reduções em cada fluxo. Três do primeiro fluxo antecederam a competição. Agrupamos os 67 sinais restantes em eventos de até 250 ms a partir da primeira reação. Escolhemos essa tolerância por corresponder aproximadamente a dois RTTs suavizados medianos durante a competição. Comparamos $U$ imediatamente antes da primeira reação e ao final da última redução do grupo.

| Fluxos que reduziram | Eventos | $U$ diminuiu | $U$ constante | $U$ aumentou |
|---|---:|---:|---:|---:|
| Dois | 30 | 5 | 20 | 5 |
| Um | 7 | 0 | 0 | 7 |

Consideramos constante uma variação absoluta de até $10^{-10}$. Os dois fluxos reduziram a janela em 81,08% dos eventos. A invariância $U(\lambda x)=U(x)$ exige que as janelas sejam multiplicadas pelo mesmo fator. Três casos da [tabela de eventos](../resultados/p4/lcarlos/eventos-rep4.csv) ilustram a diferença.

| Evento | Antes → depois, em pacotes | $U$ antes → depois | Interpretação |
|---|---|---|---|
| 3 | (82, 54) → (41, 27) | 0,043312 → 0,043312 | As duas janelas caíram pela metade. |
| 2 | (95, 41) → (48, 20) | 0,171566 → 0,185788 | Os fatores de redução foram ligeiramente diferentes. |
| 21 | (67, 67) → (68, 33) | 0 → 0,127931 | Apenas o segundo fluxo reduziu a janela. |

O evento 21 explica o salto da curva de injustiça próximo de 100 s. Em todos os sete eventos individuais da rep4, a injustiça aumentou. Essa observação se refere à rodada analisada.

### Comparação entre as repetições

Aplicamos o mesmo procedimento de detecção e agrupamento
dos eventos de congestionamento às cinco repetições monitoradas.

Consideramos sincronizados os eventos nos quais foram detectadas
reduções das janelas dos dois fluxos dentro da tolerância temporal
de 250 ms, contada a partir da primeira reação do grupo.

| Repetição | Sinais | Eventos | Sincronizados | Individuais | Percentual sincronizado |
|---|---:|---:|---:|---:|---:|
| rep2 | 65 | 40 | 25 | 15 | 62,50% |
| rep3 | 67 | 41 | 26 | 15 | 63,41% |
| rep4 | 67 | 37 | 30 | 7 | 81,08% |
| rep5 | 67 | 41 | 25 | 16 | 60,98% |
| rep6 | 65 | 39 | 26 | 13 | 66,67% |
| **Total** | **331** | **198** | **132** | **66** | **66,67%** |

Dos 198 eventos identificados, 132 envolveram os dois fluxos
e 66 envolveram apenas um dos fluxos.

A contagem de fluxos distintos explica a diferença entre os 331 sinais
e os 330 pares de evento e fluxo distinto (132 × 2 + 66). No evento 36 da rep5,
o fluxo 1 apresentou duas reduções, em 141,5336 s e 141,7062 s.
A separação de 172,6 ms ficou dentro da tolerância de 250 ms. O fluxo 2
não reduziu a janela nesse grupo. Assim, os dois sinais formaram um
único evento individual. O ciclo 36 foi excluído da questão 4.4
por ausência de redução conjunta inicial.

A rep4 apresentou a maior proporção de eventos sincronizados,
resultado consistente com os períodos de proximidade entre as
janelas observados nos gráficos dessa repetição.

A ocorrência de reduções sincronizadas favorece a preservação
da injustiça quando os dois fluxos reduzem suas janelas pelo
mesmo fator multiplicativo.

Entretanto, diferenças nos fatores efetivos de redução,
a natureza inteira da janela de congestionamento e a recuperação
gradual do TCP no Linux podem produzir variações na injustiça
mesmo em eventos classificados como sincronizados.

Os resultados evidenciam os limites da hipótese de sincronização
perfeita utilizada no modelo idealizado do AIMD.

## 4.4 — Razão da injustiça entre ciclos

**Previsão.** Perto da reta justa, a injustiça varia aproximadamente com o quadrado do desvio. Se o desvio encolhe por um fator $\beta=1/2$ a cada ciclo, esperamos $U_{m+1}/U_m\approx0{,}25$.

**Exemplo medido.** Na rep4, antes dos eventos 2 e 3, a razão foi $0{,}043312/0{,}171566\approx0{,}25245$.

Comparamos eventos consecutivos sem saltar os intermediários. Usamos a primeira redução de cada fluxo como referência aproximada para a saída do *slow start*. Exigimos uma redução de cada fluxo no evento inicial do ciclo. O evento seguinte fornece a medição anterior à nova redução. Para afastar o efeito da janela inteira, adotamos nas duas extremidades uma margem de dez vezes o piso de ruído estimado em $1/(x_1+x_2)^2$.

Ao inspecionar os dados, identificamos casos em que a janela atingiu o limiar e sofreu nova redução antes de voltar a crescer. Na rep6, o limiar do segundo fluxo passou por 31 e 15 pacotes e o detector juntou as duas quedas. Isso produziu uma razão de 18,09. Na análise exploratória, acrescentamos um filtro para identificar esse padrão nas cinco rodadas. A média das médias antes desse ajuste era 0,53445. A sensibilidade ao tratamento dessas quedas é uma limitação do resultado.

### Seleção dos ciclos

Os 198 eventos de congestionamento identificados nas cinco
repetições forneceram 193 pares de eventos consecutivos.

Aplicamos os critérios de seleção na ordem apresentada a seguir,
registrando o primeiro motivo de exclusão aplicável a cada ciclo.

| Classificação | Quantidade |
|---|---:|
| Ciclos iniciais | 5 |
| Ausência de redução conjunta inicial | 64 |
| Lacunas temporais | 0 |
| Reduções adicionais | 2 |
| Piso de ruído | 45 |
| Ciclos limpos | 77 |
| **Total** | **193** |

Os 77 ciclos considerados limpos correspondem a aproximadamente
39,90% dos ciclos candidatos.

O critério de redução conjunta exige exatamente uma redução
de cada fluxo no evento inicial do ciclo.

Para avaliar o efeito da natureza inteira da janela de
congestionamento, utilizamos o piso de ruído indicado no
enunciado.

$$
U_{\text{piso}}
=
\frac{1}{(2\overline{w})^2}
=
\frac{1}{(x_1+x_2)^2}.
$$

Adotamos uma margem de segurança de dez vezes esse valor,
aplicada separadamente às duas extremidades de cada ciclo.

Durante a investigação, identificamos dois ciclos contendo
indícios de reduções adicionais.

| Repetição | Ciclo | $U_m$ | $U_{m+1}$ | Razão aproximada |
|---|---:|---:|---:|---:|
| rep3 | 5 | 0,00049395 | 0,02186357 | 44,26 |
| rep6 | 21 | 0,00097704 | 0,01767254 | 18,09 |

A exclusão desses ciclos foi motivada pelo comportamento
observado nas séries de `cwnd` e `ssthresh`. O critério foi
desenvolvido durante a análise exploratória e posteriormente
aplicado de maneira uniforme às cinco repetições.

Todos os ciclos candidatos, inclusive os excluídos, foram
preservados na [tabela de ciclos](../resultados/p4/lcarlos/ciclos_p4.csv),
permitindo a verificação independente dos critérios empregados.

### Resultados por repetição

| Repetição | Ciclos aceitos | Média de $U_{m+1}/U_m$ |
|---|---:|---:|
| rep2 | 13 | 0,282750 |
| rep3 | 14 | 0,303579 |
| rep4 | 16 | 0,240131 |
| rep5 | 21 | 0,267302 |
| rep6 | 13 | 0,308520 |
| **Total** | **77** | **0,277819 por ciclo** |

A média direta dos 77 ciclos dá mais peso às rodadas com mais ciclos. Para estimar a incerteza, atribuímos o mesmo peso a cada uma das cinco repetições, supondo independência entre execuções. Com desvio padrão amostral de 0,027958 e distribuição t de Student com quatro graus de liberdade, obtivemos

$$
\bar R=0{,}280456,\qquad IC_{95\%}=[0{,}245742\,,\,0{,}315171].
$$

### Análise de sensibilidade

Investigamos a influência dos critérios de seleção dos ciclos
sobre a estimativa da razão entre injustiças consecutivas.

Variamos individualmente a tolerância temporal de agrupamento
dos eventos, a margem de segurança do piso de ruído e a aplicação
do filtro de reduções adicionais, mantendo os demais parâmetros
constantes.

Para cada cenário, calculamos novamente as médias das cinco
repetições e os respectivos intervalos de confiança de 95%.

| Cenário | Ciclos limpos | Média | Desvio padrão | IC 95% |
|---|---:|---:|---:|---|
| Referência | 77 | 0,280456 | 0,027958 | [0,245742; 0,315171] |
| Tolerância de 200 ms | 76 | 0,280946 | 0,027691 | [0,246563; 0,315328] |
| Tolerância de 300 ms | 77 | 0,280456 | 0,027958 | [0,245742; 0,315171] |
| Margem de quatro vezes o piso | 94 | 0,274861 | 0,025366 | [0,243366; 0,306357] |
| Sem filtro de reduções adicionais | 78 | 0,534447 | 0,584087 | [-0,190792; 1,259686] |

A estimativa apresentou pequena variação diante das alterações
na tolerância temporal e na margem de segurança do piso de ruído.

A retirada do filtro de reduções adicionais apresentou o maior
impacto sobre os resultados, tanto na média quanto na dispersão
das estimativas.

Nesse cenário, o intervalo de confiança apresentou limite
inferior negativo, embora a razão entre injustiças seja uma
grandeza não negativa. Esse resultado decorre da construção
simétrica do intervalo t de Student diante da elevada dispersão
observada em uma amostra de cinco repetições.

A análise evidencia a importância da identificação adequada dos
eventos de redução e a sensibilidade dos resultados aos critérios
metodológicos adotados.

Os critérios foram investigados de forma exploratória e aplicados
uniformemente às cinco repetições, preservando os dados originais
e os resultados dos diferentes cenários.

### Discussão dos resultados

A média experimental das razões apresentou uma diferença
relativa de aproximadamente 12,18% em relação à previsão
teórica do TCP Reno.

A previsão de contração da injustiça por um fator próximo
de $\beta^2$ encontra-se dentro do intervalo de confiança
obtido experimentalmente.

Os resultados são, portanto, compatíveis com a previsão
teórica sob os critérios de seleção adotados.

A sensibilidade da estimativa ao tratamento das reduções
adicionais evidencia a importância da identificação adequada
dos ciclos de congestionamento.

O número reduzido de repetições, a sincronização parcial
das perdas, a discretização das janelas e a sensibilidade
aos critérios de seleção constituem limitações da análise.

## Reprodução dos resultados

### Reprodução dos experimentos

A automatização da coleta experimental foi implementada em
[run_p4.sh](../run_p4.sh), adaptado do script fornecido [ig_starter/run_p4.sh](../ig_starter/run_p4.sh).

Para verificar as condições do ambiente sem iniciar os
experimentos, execute, na raiz do repositório,

```bash
sudo ./run_p4.sh --verificar
```

Para realizar uma nova série de cinco repetições, execute

```bash
sudo ./run_p4.sh
```

Cada repetição possui duração nominal de 165 segundos,
considerando os 15 segundos de defasagem entre os fluxos
e os 150 segundos de duração após a entrada do segundo fluxo.

O script automatiza as seguintes etapas:

- Verificação das dependências e do ambiente experimental.
- Verificação da disponibilidade do TCP Reno e do Open vSwitch.
- Registro das condições do relógio e do tempo de atividade.
- Controle de execuções simultâneas.
- Monitoramento da utilização da CPU com mpstat.
- Execução da topologia haltere no Mininet.
- Verificação dos arquivos produzidos.
- Complementação dos metadados experimentais.
- Validação da continuidade temporal e das vazões.
- Devolução das permissões dos arquivos ao usuário.

Cada execução cria um diretório exclusivo em
`dados/p4/reproducao/`, preservando os dados experimentais
originais utilizados na elaboração deste relatório.

Durante o desenvolvimento, realizamos uma série independente
de cinco repetições para validar a automatização completa.
Todas foram concluídas com sucesso e produziram os arquivos
esperados.

### Reprodução das análises e dos gráficos

A análise foi implementada em Python 3, utilizando NumPy,
pandas, Matplotlib e SciPy, além das funções disponibilizadas
em `ig_starter/ig_metrics.py`.

A partir da raiz do repositório, execute

```bash
python3 -m analises.analisar_p4
```

O comando reproduz as análises das questões 4.1 a 4.4
a partir dos dados experimentais armazenados no repositório.

A execução compreende:

- Leitura e alinhamento temporal das janelas.
- Geração dos gráficos de congestionamento.
- Geração dos diagramas de Chiu–Jain.
- Cálculo da decomposição pitagórica.
- Detecção e agrupamento das reduções de janela.
- Verificação da continuidade temporal.
- Verificação da utilização da CPU e da vazão útil.
- Classificação dos ciclos das cinco repetições.
- Cálculo das razões de injustiça e do intervalo de confiança.
- Exportação das tabelas de resultados.

Para executar separadamente a análise das cinco repetições
da questão 4.4, utilize

```bash
python3 -m analises.ciclos_p4
```

Os resultados são armazenados nos seguintes arquivos.

| Arquivo | Conteúdo |
|---|---|
| [eventos-rep4.csv](../resultados/p4/lcarlos/eventos-rep4.csv) | Eventos de congestionamento da repetição selecionada |
| [ciclos_p4.csv](../resultados/p4/lcarlos/ciclos_p4.csv) | Classificação dos 193 ciclos candidatos |
| [resumo_p4.csv](../resultados/p4/lcarlos/resumo_p4.csv) | Resultados consolidados das cinco repetições |
| [sensibilidade_repeticoes.csv](../resultados/p4/lcarlos/sensibilidade_repeticoes.csv) | Resultados individuais das cinco repetições em cada cenário |
| [sensibilidade_resumo.csv](../resultados/p4/lcarlos/sensibilidade_resumo.csv) | Médias, desvios e intervalos de confiança dos cenários investigados |

A reprodução das análises e dos gráficos utiliza os dados
brutos existentes e dispensa uma nova execução do Mininet.

Os resultados apresentados nesta seção correspondem às
medições realizadas por lcarlos no WSL2. A comparação entre
os ambientes experimentais dos integrantes será realizada
na consolidação do trabalho do grupo.

Para reproduzir a análise de sensibilidade dos critérios
de seleção dos ciclos, execute

```bash
python3 -m analises.ciclos_p4 --sensibilidade
```
