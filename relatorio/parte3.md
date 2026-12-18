# Parte 3 — Aquecimento teórico e computacional

## 3.1. Injustiça, ineficiência e invariância por escala

Considerando dois fluxos com RTTs iguais, adotamos:

$$
\mu=(1,1), \qquad c=10
$$

A alocação ótima é dada por:

$$
x^\star=\frac{c\mu}{\sum_{r=1}^{n}\mu_r}=(5,5)
$$

Para essa configuração, as métricas de injustiça e
ineficiência são definidas por:

$$
U(x)=n\log\left(\frac{AM(x)}{GM(x)}\right)
$$

$$
I(x)=n(\rho-\log\rho-1)
$$

em que:

$$
\rho=\frac{x_1+x_2}{c}
$$

Utilizamos o logaritmo natural em todos os cálculos.

### Alocação inicial

Para $x=(8,2)$:

$$
AM(x)=\frac{8+2}{2}=5
$$

$$
GM(x)=\sqrt{8\cdot2}=4
$$

Consequentemente:

$$
U(x)=2\log\left(\frac{5}{4}\right)
\approx0{,}446287
$$

Como a capacidade está completamente utilizada:

$$
\rho=\frac{8+2}{10}=1
$$

$$
I(x)=2(1-\log1-1)=0
$$

Pela decomposição pitagórica:

$$
D_{IS}(x\parallel x^\star)=U(x)+I(x)
\approx0{,}446287
$$

### Após uma redução multiplicativa sincronizada

Aplicando o fator de redução do TCP Reno, $\beta=1/2$,
obtemos $x'=(4,1)$.

$$
AM(x')=2{,}5
$$

$$
GM(x')=2
$$

Assim:

$$
U(x')=2\log\left(\frac{2{,}5}{2}\right)
\approx0{,}446287
$$

A utilização passa a ser:

$$
\rho=\frac{4+1}{10}=0{,}5
$$

Portanto:

$$
I(x')=2(0{,}5-\log0{,}5-1)
\approx0{,}386294
$$

$$
D_{IS}(x'\parallel x^\star)
\approx0{,}832581
$$

### Verificação computacional

Utilizamos as funções disponíveis em `ig_starter/ig_metrics.py`,
por meio do script `analises/analisar_p3.py`.

| Grandeza | (8,2) | (4,1) |
|---|---:|---:|
| Média aritmética | 5 | 2,5 |
| Média geométrica | 4 | 2 |
| Utilização | 1 | 0,5 |
| Injustiça | 0,446287 | 0,446287 |
| Ineficiência | 0 | 0,386294 |
| Divergência de Itakura-Saito | 0,446287 | 0,832581 |

A divergência de Itakura-Saito foi calculada diretamente
pela função `itakura_saito()` e comparada com a soma das
métricas de injustiça e ineficiência.

O maior erro absoluto observado foi:

$$
|D_{IS}-(U+I)|\approx4{,}44\cdot10^{-16}
$$

Esse resultado é compatível com a precisão numérica das
operações em ponto flutuante.

### Demonstração da invariância por escala

Seja $\lambda>0$ e $z_r=x_r/\mu_r$.

Pela homogeneidade das médias aritmética e geométrica:

$$
AM(\lambda z)=\lambda AM(z)
$$

$$
GM(\lambda z)=\lambda GM(z)
$$

Logo:

$$
U(\lambda x)
=n\log\left(\frac{\lambda AM(z)}{\lambda GM(z)}\right)
$$

Cancelando o fator de escala:

$$
U(\lambda x)
=n\log\left(\frac{AM(z)}{GM(z)}\right)
=U(x)
$$

A propriedade também foi verificada computacionalmente para
os fatores de escala 0,25, 0,5, 1, 2, 5 e 10, obtendo-se
o mesmo valor de injustiça em todos os casos.

Concluímos que uma perda sincronizada, na qual todos os
fluxos reduzem suas janelas pelo mesmo fator, preserva a
injustiça, pois mantém as proporções entre as alocações.

## 3.2. Contração da injustiça entre ciclos

Considerando dois fluxos e a alocação:

$$
x=(1+u,1-u), \qquad |u|<1
$$

Temos:

$$
AM(x)=1
$$

$$
GM(x)=\sqrt{(1+u)(1-u)}=\sqrt{1-u^2}
$$

Substituindo na expressão da injustiça:

$$
U(u)=2\log\left(\frac{1}{\sqrt{1-u^2}}\right)
$$

Portanto:

$$
U(u)=-\log(1-u^2)
$$

### Comparação com a aproximação quadrática

Pela expansão em série de Taylor em torno de zero:

$$
-\log(1-u^2)
=u^2+\frac{u^4}{2}+\frac{u^6}{3}+\cdots
$$

Assim:

$$
U(u)=u^2+O(u^4)
$$

Para valores suficientemente pequenos de u:

$$
U(u)\approx u^2
$$

Os resultados analíticos e computacionais foram:

| u | U(u) | u² | U(u)/u² |
|---:|---:|---:|---:|
| 0,20 | 0,04082199 | 0,04000000 | 1,020550 |
| 0,10 | 0,01005034 | 0,01000000 | 1,005034 |
| 0,05 | 0,00250313 | 0,00250000 | 1,001252 |

Observamos que a razão entre a injustiça e o quadrado do
desvio se aproxima de 1 conforme u se aproxima de zero.

### Fator de contração da injustiça

Supondo que, entre ciclos consecutivos, o desvio seja
reduzido por um fator $\beta$:

$$
u_{m+1}=\beta u_m
$$

Pela aproximação quadrática:

$$
U_{m+1}\approx(\beta u_m)^2
$$

$$
U_{m+1}\approx\beta^2 U_m
$$

Consequentemente, para o TCP Reno:

$$
\frac{U_{m+1}}{U_m}\approx\beta^2
=\left(\frac12\right)^2=0{,}25
$$

A verificação computacional forneceu os seguintes valores:

| u | U(u) | U(βu) | U(βu)/U(u) |
|---:|---:|---:|---:|
| 0,20 | 0,04082199 | 0,01005034 | 0,246199 |
| 0,10 | 0,01005034 | 0,00250313 | 0,249059 |
| 0,05 | 0,00250313 | 0,00062520 | 0,249765 |

Os resultados evidenciam a convergência da razão entre
ciclos para 0,25.

A redução multiplicativa sincronizada preserva a injustiça
no instante da perda, conforme demonstrado na questão 3.1.
Durante o aumento aditivo subsequente, os fluxos recebem
incrementos absolutos iguais, reduzindo a desigualdade
relativa entre suas janelas.

Dessa forma, comparando instantes imediatamente anteriores
a perdas consecutivas, espera-se uma contração da injustiça
por um fator próximo de 0,25, nas condições previstas pelo
modelo e nas proximidades da alocação justa.

Essa previsão será investigada experimentalmente na Parte 4.

## Reprodução dos resultados

Na raiz do repositório, execute:

    python3 -m analises.analisar_p3

O script utiliza as funções fornecidas em
`ig_starter/ig_metrics.py` para verificar numericamente
os resultados desenvolvidos nesta seção.