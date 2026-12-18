import numpy as np

from ig_starter import ig_metrics as ig


def questao_31():

    # Parâmetros do enunciado
    c = 10
    mu = np.array([1, 1])

    # Alocações antes e depois da redução multiplicativa
    x = np.array([8, 2])
    y = np.array([4, 1])

    # Alocação ótima
    x_estrela = ig.optimum(mu, c)

    print("Questão 3.1")
    print(f"Capacidade: {c}")
    print(f"Alocação ótima: {x_estrela}")

    for vetor in [x, y]:

        # Médias aritmética e geométrica
        AM = np.mean(vetor)
        GM = np.prod(vetor) ** (1 / len(vetor))

        # Métricas fornecidas pelo professor
        rho = ig.projected_utilization(vetor, mu, c)

        U = ig.unfairness(vetor, mu)

        I = ig.inefficiency(vetor, mu, c)

        D_IS = ig.itakura_saito(vetor, x_estrela)

        # Verificação da identidade pitagórica
        erro = abs(D_IS - (U + I))

        print("\n----------------------------")
        print(f"Alocação: {vetor}")
        print(f"AM = {AM:.6f}")
        print(f"GM = {GM:.6f}")
        print(f"rho = {rho:.6f}")
        print(f"U = {U:.6f}")
        print(f"I = {I:.6f}")
        print(f"D_IS = {D_IS:.6f}")
        print(f"U + I = {U + I:.6f}")
        print(f"Erro absoluto = {erro:.6e}")

    # Verificação da invariância por escala
    print("\nInvariância por escala")

    for fator in [0.25, 0.5, 1, 2, 5, 10]:

        U = ig.unfairness(fator * x, mu)

        print(f"lambda = {fator:5} | U = {U:.6f}")

def questao_32():

    mu = np.array([1, 1])
    beta = 0.5

    valores_u = [0.2, 0.1, 0.05]

    print("\nQuestão 3.2")

    for u in valores_u:

        # Alocação do ciclo atual
        x = np.array([1 + u, 1 - u])

        # Injustiça calculada pelo código do professor
        U = ig.unfairness(x, mu)

        # Expressão analítica
        U_exato = -np.log(1 - u**2)

        # Aproximação pela série de Taylor
        U_aprox = u**2

        # Desvio no ciclo seguinte
        u_prox = beta * u

        x_prox = np.array([1 + u_prox, 1 - u_prox])

        U_prox = ig.unfairness(x_prox, mu)

        # Razão entre ciclos consecutivos
        razao = U_prox / U

        print("\n----------------------------")
        print(f"u = {u}")
        print(f"Alocação = {x}")
        print(f"U computacional = {U:.8f}")
        print(f"U analítico = {U_exato:.8f}")
        print(f"u² = {U_aprox:.8f}")
        print(f"U/u² = {U/U_aprox:.8f}")
        print(f"U seguinte = {U_prox:.8f}")
        print(f"Razão entre ciclos = {razao:.8f}")
        print(f"Beta² = {beta**2:.8f}")

if __name__ == "__main__":
    questao_31()
    questao_32()