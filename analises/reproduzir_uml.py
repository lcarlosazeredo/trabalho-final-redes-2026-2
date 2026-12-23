"""Reprodução das rodadas originais do UML e das comparações, sem Mininet."""
from pathlib import Path
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pandas as pd
from PIL import Image


UML = Path("uml/ig_starter")
TABELAS = Path("resultados/comparacao")
FIGURAS = ("ap-p2-serra-ambientes.png", "p4-razoes-reno-n2-B100.png")
CODIGO = ("plot_all.sh", "ig_metrics.py", "estatistica.py", "parte3.py",
          "plot_cwnd.py", "analise_p2.py", "analise_p4.py", "analise_p5.py",
          "analise_sync.py", "simula_aimd.py", "compara_ambientes.py",
          "figuras_apresentacao.py")


def verificar():
    for nome in CODIGO:
        fonte = UML / nome
        if nome.endswith(".py"):
            compile(fonte.read_bytes(), str(fonte), "exec")
        else:
            subprocess.run(["bash", "-n", str(fonte)], check=True)
    arquivos = []
    with (TABELAS / "inventario_uml.csv").open(encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            pasta = Path(linha["rodada"])
            if pasta.is_absolute() or ".." in pasta.parts or pasta.parts[:1] != ("dados",):
                raise ValueError(f"Caminho inválido no inventário: {pasta}")
            partes = pasta.parts[1]
            nomes = ["metadata.json", "flow1.csv", "iperf_flow1.json"]
            if partes in ("p2", "p4"):
                nomes.append("queue.csv")
            if partes == "p2":
                nomes.append("ping.txt")
            if partes == "p4":
                nomes.extend(["flow2.csv", "iperf_flow2.json"])
            metadados = json.loads((UML / pasta / "metadata.json").read_text())
            if metadados["args"]["out"] != str(pasta):
                raise ValueError(f"Diretório diferente do registrado em {pasta}")
            for nome in nomes:
                caminho = UML / pasta / nome
                if not caminho.is_file() or caminho.stat().st_size == 0:
                    raise ValueError(f"Arquivo ausente ou vazio: {caminho}")
                arquivos.append(caminho)
    if len({p.parent for p in arquivos}) != 23 or len(arquivos) != 96:
        raise ValueError("Esperadas 23 rodadas e 96 arquivos UML.")
    somas = (TABELAS / "sha256_uml.txt").read_text().splitlines()
    if {Path(linha.split("  ", 1)[1]) for linha in somas} != set(arquivos):
        raise ValueError("A lista de hashes difere do inventário UML.")
    for linha in somas:
        soma, nome = linha.split("  ", 1)
        if Path(nome) not in arquivos or hashlib.sha256(Path(nome).read_bytes()).hexdigest() != soma:
            raise ValueError(f"Conteúdo diferente do pacote original: {nome}")
    print("[OK] UML: 23 rodadas Reno, 96 arquivos de medição.")
    return arquivos


def comparar_tabelas(pasta):
    # O checkpoint contém também configurações extras. Selecione só as do PDF.
    referencias = sorted((TABELAS / "reno").glob("*.csv"))
    if len(referencias) != 12:
        raise ValueError("Faltam tabelas de referência das duas plataformas.")
    for ref in referencias:
        a, b = pd.read_csv(ref), pd.read_csv(pasta / ref.name)
        pd.testing.assert_frame_equal(a, b, check_dtype=False, rtol=1e-9, atol=1e-12,
                                      obj=ref.name)
    print("[OK] 12 tabelas Reno conferidas, incluindo as comparações com o WSL2.")


def reproduzir(saida, arquivos, log):
    # Os programas da versão UML usam caminhos relativos e gravam tabelas.
    # Só o código e os dados selecionados são levados para a pasta de trabalho.
    with tempfile.TemporaryDirectory(dir=saida) as tmp:
        base = Path(tmp)
        alvo = base / UML
        for origem in [UML / f for f in CODIGO] + arquivos:
            destino = base / origem
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origem, destino)
        env = dict(os.environ, PY=sys.executable,
                   WSL2=str(Path("dados/p2/lcarlos").resolve()),
                   MPLCONFIGDIR=str(base / "mpl"), MPLBACKEND="Agg")
        cruzado = base / "comparacao"
        cruzado.mkdir()
        print("Regenerando as figuras UML e as comparações entre ambientes...")
        with log.open("a", encoding="utf-8") as f:
            for cwd, cmd in [
                (alvo, ["bash", "plot_all.sh"]),
                (cruzado, [sys.executable, str(alvo / "analise_p4.py"),
                           "--dados", str(Path("dados/p4/lcarlos").resolve()),
                           "--config", "reno-n2-B100"]),
            ]:
                print(*cmd, file=f, flush=True)
                proc = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
                if proc.returncode:
                    raise SystemExit(f"Falha na análise UML. Consulte {log}.")
        tabelas = alvo / "resultados"
        shutil.copyfile(cruzado / "resultados/p4_resumo.csv", tabelas / "p4_resumo_wsl2.csv")
        pasta = saida / "uml"
        pasta.mkdir()
        tabelas.rename(pasta / "resultados")
        (alvo / "figuras").rename(pasta / "figuras")
    comparar_tabelas(pasta / "resultados")
    dest = saida / "graficos/uml"
    dest.mkdir()
    for nome in FIGURAS:
        gerado = pasta / "figuras" / nome
        shutil.copyfile(gerado, dest / nome)
        with Image.open(gerado) as img, Image.open(Path("graficos/uml") / nome) as ref:
            igual = img.size == ref.size and img.convert("RGBA").tobytes() == ref.convert("RGBA").tobytes()
        estado = "idêntica em pixels" if igual else "pixels diferentes, conferir renderização"
        print(f"UML: {nome} — {estado}")
    print(f"[OK] Figuras 3 e 7 em {dest}")
