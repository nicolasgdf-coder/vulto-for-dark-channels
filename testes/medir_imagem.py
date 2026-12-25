"""Mede cada parte do gerador de imagens (abrir, entender o texto, desenhar, revelar). Uso: python testes/medir_imagem.py PASTA [opções extras do gerador]"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import imagem
import producao

sai = Path(sys.argv[1])
sai.mkdir(parents=True, exist_ok=True)
t0 = time.time()
linhas = []


def ver(x):
    linhas.append(f"{time.time() - t0:6.1f}  {x.rstrip()[:190]}")


args = [imagem.PROG, *(x for k, v in imagem.PESOS.items() for x in (k, v)), "-p", "handmade plasticine claymation scene, a cute orange goldfish in a glass tank, soft studio light", "--cfg-scale", "1.0", "--steps", "4",
        "-W", 576, "-H", 1024, "--seed", 5, "-o", sai / "m.png", "-v", *(sys.argv[2:] or ["--offload-to-cpu"])]
try:
    producao.rodar(args, ao_linha=ver, limite=600)
finally:
    print("total", round(time.time() - t0, 1))
    print("\n".join(x for x in linhas if re.search(r"complet|taking|took|load|sampling|decod|condition|total|error|VRAM|buffer|Vulkan|flash|fall|direct|tiling|segment", x, re.I))[:9000])
