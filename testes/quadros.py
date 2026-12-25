"""Desenha quadros de um vídeo 3D pronto, para olhar e medir. Uso: python testes/quadros.py PASTA_DO_VIDEO SAIDA.jpg T1 T2 ... (VULTO_SEM_PLACA=1 usa o processador)"""
import json
import os
import sys
import time
from pathlib import Path

p = Path(sys.argv[1])
d = json.loads((p / "cenas.json").read_text(encoding="utf-8-sig"))
os.environ["SHORTS_FORMATO"] = d.get("formato") or "short"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))
import cenas
import placa
from PIL import Image

f = cenas.Filme(d, json.loads((p / "saida" / "sincronia.json").read_text(encoding="utf-8")))
f.quadro(0)
tt, fora = [float(x) for x in sys.argv[3:]], []
t0 = time.time()
for t in tt:
    fora.append(f.quadro(min(t, f.dur - .05)))
print(getattr(placa.abrir(), "nome", "processador"), "| por quadro:", round((time.time() - t0) / len(tt), 3), "s")
t0 = time.time()
for i in range(10):
    f.quadro(tt[0] + i / 30)
print("seguidos:", round((time.time() - t0) / 10, 3), "s")
w = fora[0].width * 640 // fora[0].height if fora[0].height > fora[0].width else 960
fora = [x.resize((w, w * x.height // x.width), Image.LANCZOS) for x in fora]
s = Image.new("RGB", (w * len(fora), fora[0].height))
for i, x in enumerate(fora):
    s.paste(x, (i * w, 0))
s.save(sys.argv[2], quality=92)
