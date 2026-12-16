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

## Parte 3 — Aquecimento teórico e computacional

## Parte 4 — Medindo a decomposição pitagórica

## Parte 5 — Leis de escala janela × perda