# Parte 4 — Medindo a decomposição pitagórica

[Repositório do grupo](https://github.com/lcarlosazeredo/trabalho-final-redes-2026-2/tree/parte4/lcarlos) · Coletas de lcarlos no WSL2 · Resultados preliminares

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

Preservamos as [seis rodadas](../dados/p4/lcarlos/reno-n2-B100/). A rep1 foi mantida como piloto e excluída da inferência porque não conseguimos verificar a utilização da CPU durante o tráfego. Nas demais, o maior uso registrado em um núcleo foi de 62,63%. A resolução de um segundo do mpstat limita a detecção de picos mais breves.

Calculamos a vazão útil agregada pela variação dos bytes reconhecidos nos dois fluxos entre 16 e 165 s, evitando incluir os 15 segundos de uso exclusivo do enlace pelo primeiro fluxo. A vazão variou de 9,1611 a 9,5056 Mb/s. Escolhemos a rep4 para ilustrar as questões 4.1 a 4.3 por apresentar períodos de grande proximidade entre as janelas. A questão 4.4 inclui as cinco repetições monitoradas.

## 4.1 — Evolução das janelas e eventos de perda

![Janelas de congestionamento dos dois fluxos e instantes de descarte na rep4](../graficos/p4/p4-cwnd-reno-n2-B100.png)

O primeiro fluxo passou pelo crescimento inicial do *slow start* e apresentou o padrão de dente de serra do Reno. Na primeira amostra comum, em 15,59 s, as janelas eram de 121 e 10 pacotes. À medida que o segundo fluxo cresceu, as janelas se aproximaram. Entre cerca de 67 e 100 s, as curvas aparecem frequentemente sobrepostas.

As marcas vermelhas indicam aumentos do contador de descartes da fila. O contador acumulou **326 pacotes descartados em 139 amostras com novos descartes**. Um episódio de congestionamento pode envolver vários pacotes. Além disso, o emissor leva algum tempo para reagir à perda. Por isso, contamos as reduções de janela separadamente na questão 4.3.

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

## 4.4 — Razão da injustiça entre ciclos

**Previsão.** Perto da reta justa, a injustiça varia aproximadamente com o quadrado do desvio. Se o desvio encolhe por um fator $\beta=1/2$ a cada ciclo, esperamos $U_{m+1}/U_m\approx0{,}25$.

**Exemplo medido.** Na rep4, antes dos eventos 2 e 3, a razão foi $0{,}043312/0{,}171566\approx0{,}25245$.

Comparamos eventos consecutivos sem saltar os intermediários. Usamos a primeira redução de cada fluxo como referência aproximada para a saída do *slow start*. Exigimos uma redução de cada fluxo no evento inicial do ciclo. O evento seguinte fornece a medição anterior à nova redução. Para afastar o efeito da janela inteira, adotamos nas duas extremidades uma margem de dez vezes o piso de ruído estimado em $1/(x_1+x_2)^2$.

Ao inspecionar os dados, identificamos casos em que a janela atingiu o limiar e sofreu nova redução antes de voltar a crescer. Na rep6, o limiar do segundo fluxo passou por 31 e 15 pacotes e o detector juntou as duas quedas. Isso produziu uma razão de 18,09. Na análise exploratória, acrescentamos um filtro para identificar esse padrão nas cinco rodadas. A média das médias antes desse ajuste era 0,53445. A sensibilidade ao tratamento dessas quedas é uma limitação do resultado.

Dos 193 pares de eventos, excluímos, na ordem de aplicação dos critérios, 5 iniciais, 64 sem uma redução de cada fluxo no início, 2 com queda adicional e 45 próximos do piso de ruído. O teste de lacunas de amostragem acima de 100 ms não excluiu pares adicionais.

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

A previsão de 0,25 é compatível com o intervalo. O intervalo descreve a variação entre as cinco médias sob os critérios escolhidos. Ao variar a tolerância de agrupamento para 200 e 300 ms, as estimativas foram 0,28095 e 0,28046. Reduzindo a margem do piso de dez para quatro vezes, a média ficou em 0,27486.

## Reprodução e próximos passos

A partir da raiz do repositório, o comando `python3 -m analises.analisar_p4` gera os gráficos da rep4 e a tabela de eventos. A versão preliminar usa as cinco médias já calculadas para conferir o intervalo. O cálculo completo a partir dos CSVs está no arquivo complementar `ciclos_p4.py`, a integrar em `analises/` e executar com `python3 -m analises.ciclos_p4`.

A dupla optou por executar os experimentos separadamente e depois comparar as medições. Esta análise se refere ao WSL2. A comparação conjunta deverá considerar diferenças de ambiente e de coleta antes de atribuir divergências a uma causa específica.
