"""Roda com o Python do molde: desenha a thumbnail do zero, com a primeira cena sem legenda e um texto grande.
Uso: python capa.py PASTA_DOS_SCRIPTS PASTA_DO_VIDEO TEXTO FORMATO"""
import json
import os
import sys
from pathlib import Path

LONGO = sys.argv[4:] == ["longo"]
os.environ["SHORTS_FORMATO"] = "longo" if LONGO else "short"
sys.path.insert(0, sys.argv[1])
import cenas  # noqa: E402
from PIL import ImageDraw  # noqa: E402

p, texto = Path(sys.argv[2]), sys.argv[3].upper()
d = cenas.carregar(p)
for k in ("placas", "titulo", "letreiro", "comente", "inscreva", "capitulo"):
    d["cenas"][0].pop(k, None)
f = cenas.Filme(d, json.loads((p / "saida/sincronia.json").read_text(encoding="utf-8")))
im = f.quadro(f.fim[0] * .5, 1.0, legenda=False)
dr, W = ImageDraw.Draw(im), im.size[0]
tam = 190
while True:  # maior letra que cabe em até 3 linhas
    F, linhas = cenas.fonte(tam), [""]
    for w in texto.split():
        t = (linhas[-1] + " " + w).strip()
        if F.getlength(t) <= W * .86 or not linhas[-1]:
            linhas[-1] = t
        else:
            linhas.append(w)
    if tam <= 70 or (len(linhas) <= (2 if LONGO else 3) and max(map(F.getlength, linhas)) <= W * .88):
        break
    tam -= 8
for i, x in enumerate(linhas):
    dr.text((W / 2, (tam * .75 if LONGO else 300) + i * tam * 1.08), x, font=F, fill=(255, 214, 10) if i == len(linhas) - 1 else (255, 255, 255), anchor="mm", stroke_width=max(8, tam // 12), stroke_fill=(0, 0, 0))
im.convert("RGB").save(p / "saida/capa.jpg", quality=92)
