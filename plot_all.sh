#!/usr/bin/env bash
# Regenera as figuras WSL2 e UML a partir dos dados originais, sem Mininet.
# ./plot_all.sh --verificar
# ./plot_all.sh                      # saída em uma nova pasta temporária
# ./plot_all.sh --saida ~/figuras-redes  # pasta nova, escolhida pelo usuário
set -euo pipefail
cd -- "$(dirname -- "$0")"
export MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
exec /usr/bin/python3 -u - "$@" <<'PY'
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser(prog="./plot_all.sh",
    description="Regenera os gráficos das Partes 2, 4 e 5 sem executar o Mininet.")
parser.add_argument("--verificar", action="store_true", help="conferir dependências e arquivos")
parser.add_argument("--saida", type=Path, help="diretório novo, relativo à raiz do projeto ou absoluto")
args = parser.parse_args()

def erro(mensagem):
    raise SystemExit(f"Erro: {mensagem}")

if args.saida and (args.saida.exists() or args.saida.is_symlink()):
    erro(f"{args.saida} já existe. Escolha uma pasta nova para preservar os arquivos.")

try:
    import numpy
    import pandas
    import scipy.stats
    import matplotlib
    from PIL import Image
except ImportError as e:
    erro(f"dependência indisponível em {sys.executable}: {e}")

p2 = Path("dados/p2/lcarlos")
p4 = Path("dados/p4/lcarlos/reno-n2-B100")
p5 = Path("dados/p5/lcarlos/reno-n1-B2000-ZW27xaxx")
codigos = [Path(nome) for nome in (
    "ig_starter/plot_cwnd.py", "ig_starter/ig_metrics.py",
    "analises/analisar_p4.py", "analises/ciclos_p4.py", "analises/analisar_p5.py"
)]
# As análises de ciclos e de escala também leem os registros de CPU e iperf3.
rodadas = {}
individuais = {}
basicos = ("metadata.json", "flow1.csv", "queue.csv")
for q, quantidade in [(100, 4), (20, 2)]:
    for rep in range(1, quantidade + 1):
        pasta = p2 / f"q{q}/rep{rep}"
        rodadas[pasta] = basicos + ("ping.txt",)
        individuais[pasta] = f"p2/lcarlos/p2-q{q}-rep{rep}.png"

for rep in range(1, 7):
    pasta = p4 / f"rep{rep}"
    rodadas[pasta] = basicos + ("flow2.csv",)
    if rep >= 2:
        rodadas[pasta] += ("cpu.txt", "iperf_flow1.json", "iperf_flow2.json")
    individuais[pasta] = f"p4/lcarlos/p4-cwnd-reno-n2-B100-rep{rep}.png"

for perda in ("2e-4", "1e-3", "5e-3", "2e-2"):
    for rep in range(1, 6):
        pasta = p5 / f"reno-p{perda}/rep{rep}"
        rodadas[pasta] = basicos + ("cpu.txt", "iperf_flow1.json")
individuais[p5 / "reno-p2e-4/rep1"] = "p5/lcarlos/p5-cwnd-reno-p2e-4-rep1.png"

# As duas figuras principais da Parte 2 são as próprias repetições selecionadas.
selecionados = {"p2/p2-q100.png": p2 / "q100/rep4", "p2/p2-q20.png": p2 / "q20/rep2"}
esperados = set(individuais.values()) | set(selecionados) | {
    "p4/p4-cwnd-reno-n2-B100.png", "p4/p4-cwnd-reno-n2-B100-ampliado.png",
    "p4/p4-chiu-jain-reno-n2-B100.png", "p4/p4-chiu-jain-primeiros-ciclos.png",
    "p4/p4-decomp-reno-n2-B100.png", "p5/p5-scaling.png"
}
entradas = codigos + [pasta / nome for pasta, nomes in rodadas.items() for nome in nomes]
faltando = [str(p) for p in entradas if not p.is_file() or not p.stat().st_size]
if faltando:
    erro("arquivos ausentes ou vazios:\n" + "\n".join(faltando))
for caminho in codigos:
    compile(caminho.read_bytes(), str(caminho), "exec")
print(f"[OK] WSL2: dependências, sintaxe e arquivos de {len(rodadas)} rodadas conferidos.")
print(f"Figuras WSL2 previstas: {len(esperados)} (Parte 2: 8, Parte 4: 11, Parte 5: 2)")
from analises import reproduzir_uml
arquivos_uml = reproduzir_uml.verificar()
if args.verificar:
    sys.exit(0)

if args.saida:
    saida = args.saida.absolute()
    saida.mkdir(parents=True, exist_ok=False)
else:
    saida = Path(tempfile.mkdtemp(prefix="redes-graficos-"))
print(f"Saída: {saida}")
log = saida / "execucao.log"

# As análises usam caminhos relativos fixos. Trabalhamos com cópias das entradas,
# sem copiar gráficos ou CSVs consolidados de execuções anteriores.
with tempfile.TemporaryDirectory(dir=saida) as tmp:
    trabalho = Path(tmp)
    os.environ["MPLCONFIGDIR"] = str(trabalho / ".matplotlib")
    for original in entradas:
        destino = trabalho / original
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, destino)
    graficos = trabalho / "graficos"
    for nome in esperados:
        (graficos / nome).parent.mkdir(parents=True, exist_ok=True)
    for parte in ("p4", "p5"):
        (trabalho / "resultados" / parte / "lcarlos").mkdir(parents=True)

    def executar(*comando):
        with log.open("a", encoding="utf-8") as registro:
            print("python3", *comando, file=registro, flush=True)
            proc = subprocess.run([sys.executable, *comando], cwd=trabalho,
                                  stdout=registro, stderr=subprocess.STDOUT)
        if proc.returncode:
            print("\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:]))
            erro(f"falha na geração. Consulte {log}")

    for pasta, nome in individuais.items():
        print(f"Gerando {nome}")
        executar("ig_starter/plot_cwnd.py", str(pasta), "-o", f"graficos/{nome}")
    for nome, pasta in selecionados.items():
        shutil.copyfile(graficos / individuais[pasta], graficos / nome)
    for modulo in ("analises.analisar_p4", "analises.analisar_p5"):
        print(f"Executando {modulo}")
        executar("-m", modulo)

    gerados = {p.relative_to(graficos).as_posix() for p in graficos.rglob("*.png")}
    if gerados != esperados:
        erro(f"faltam {sorted(esperados-gerados)}. Extras: {sorted(gerados-esperados)}")

    # A comparação ignora diferenças de compressão e metadados do PNG.
    def pixels(arquivo):
        with Image.open(arquivo) as img:
            if img.format != "PNG":
                erro(f"formato inesperado em {arquivo}")
            return img.size, img.convert("RGBA").tobytes()

    iguais = 0
    diferentes = []
    ausentes = []
    for nome in sorted(esperados):
        novo = pixels(graficos / nome)
        original = Path("graficos") / nome
        if not original.is_file():
            ausentes.append(nome)
        elif novo == pixels(original):
            iguais += 1
        else:
            diferentes.append(nome)
    graficos.rename(saida / "graficos")

print(f"[OK] {len(esperados)} PNGs gerados e lidos em {saida / 'graficos'}")
print(f"Idênticos em pixels: {iguais} | Diferentes: {len(diferentes)} | Sem referência: {len(ausentes)}")
for nome in diferentes:
    print(f"Revisar diferença visual: {nome}")
for nome in ausentes:
    print(f"Sem PNG original para comparação: {nome}")
reproduzir_uml.reproduzir(saida, arquivos_uml, log)
print(f"Registro da execução: {log}")
PY
