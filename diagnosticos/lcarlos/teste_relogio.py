import time

duracao = 75
intervalo = 0.01

inicio = time.monotonic()

anterior_sistema = time.time()
anterior_monotonico = time.monotonic()

eventos = 0
maior_sistema = 0
maior_monotonico = 0

print("Iniciando teste de temporização...")

while time.monotonic() - inicio < duracao:

    time.sleep(intervalo)

    atual_sistema = time.time()
    atual_monotonico = time.monotonic()

    delta_sistema = atual_sistema - anterior_sistema
    delta_monotonico = atual_monotonico - anterior_monotonico

    maior_sistema = max(maior_sistema, delta_sistema)
    maior_monotonico = max(maior_monotonico, delta_monotonico)

    if (
        abs(delta_sistema) > 0.1
        or delta_monotonico > 0.1
        or abs(delta_sistema - delta_monotonico) > 0.1
    ):
        eventos += 1

        print(f"\nEvento {eventos}")
        print(f"Tempo: {atual_monotonico - inicio:.4f} s")
        print(f"Relógio do sistema: {delta_sistema:.4f} s")
        print(f"Relógio monotônico: {delta_monotonico:.4f} s")
        print(f"Diferença: {delta_sistema - delta_monotonico:.4f} s")

    anterior_sistema = atual_sistema
    anterior_monotonico = atual_monotonico

print("\nTeste finalizado.")
print(f"Eventos registrados: {eventos}")
print(f"Maior intervalo do sistema: {maior_sistema:.4f} s")
print(f"Maior intervalo monotônico: {maior_monotonico:.4f} s")