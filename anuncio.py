"""Roda com o Python do molde: desenha o cartão do produto que aparece no vídeo.
Uso: python anuncio.py PASTA_DOS_SCRIPTS PASTA_DO_VIDEO FORMATO NOME TEXTO_DO_LINK"""
import os
import sys
from pathlib import Path

LONGO = sys.argv[3] == "longo"
os.environ["SHORTS_FORMATO"] = "longo" if LONGO else "short"
sys.path.insert(0, sys.argv[1])
import cenas  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageOps  # noqa: E402

p, nome, link = Path(sys.argv[2]), sys.argv[4].upper(), sys.argv[5]
MAXW, MAXH, BORDA = (720, 520, 26) if LONGO else (780, 560, 30)


def quebrar(txt, n, largura):
    F, linhas = cenas.fonte(n), [""]
    for w in txt.split():
        t = (linhas[-1] + " " + w).strip()
        if F.getlength(t) <= largura or not linhas[-1]:
            linhas[-1] = t
        else:
            linhas.append(w)
    return linhas


foto = p / "anuncio.jpg"
if foto.exists():
    im = ImageOps.contain(Image.open(foto).convert("RGB"), (MAXW, MAXH), Image.LANCZOS)
else:
    im = None
W = max(600, im.width if im else 0) + BORDA * 2
n = 54
while n > 26 and (len(quebrar(nome, n, W - BORDA * 2)) > 2 or max(map(cenas.fonte(n).getlength, quebrar(nome, n, W - BORDA * 2))) > W - BORDA * 2):
    n -= 2
linhas = quebrar(nome, n, W - BORDA * 2)
Y = BORDA + (im.height + 22 if im else 10)
H = int(Y + len(linhas) * n * 1.15 + (108 if link else 0) + BORDA)
S = 30  # espaço da sombra
c = Image.new("RGBA", (W + S * 2, H + S * 2), (0, 0, 0, 0))
ImageDraw.Draw(c).rounded_rectangle([S, S + 10, S + W, S + H + 10], 40, fill=(0, 0, 0, 150))
c = c.filter(ImageFilter.GaussianBlur(12))
d = ImageDraw.Draw(c)
d.rounded_rectangle([S, S, S + W, S + H], 40, fill=(255, 255, 255, 255))
if im:
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 20, fill=255)
    c.paste(im, (S + (W - im.width) // 2, S + BORDA), m)
for k, x in enumerate(linhas):
    d.text((S + W / 2, S + Y + (k + .5) * n * 1.15), x, font=cenas.fonte(n), fill=(20, 24, 40), anchor="mm")
if link:
    y = S + Y + len(linhas) * n * 1.15 + 18
    f = cenas.fonte(cenas.caber(link, 44, W - BORDA * 2 - 60))
    w = f.getlength(link) + 70
    d.rounded_rectangle([S + W / 2 - w / 2, y, S + W / 2 + w / 2, y + 82], 41, fill=(228, 24, 36))
    d.text((S + W / 2, y + 41), link, font=f, fill=(255, 255, 255), anchor="mm")
c.save(p / "saida/anuncio.png")
