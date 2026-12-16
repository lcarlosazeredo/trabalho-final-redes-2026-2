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

## 2.2. Relação entre o RTT e a ocupação da fila

## 2.3. Janela de congestionamento e comportamento AIMD

## 2.4. Bufferbloat e dimensionamento do buffer

## Considerações experimentais