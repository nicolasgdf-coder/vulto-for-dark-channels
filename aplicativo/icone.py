"""Desenha o ícone do Vulto. Roda com um Python que tenha o Pillow: python icone.py saida.ico"""
import sys
from PIL import Image, ImageDraw

im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle((32, 32, 992, 992), 220, fill="#141B3A", outline="#263059", width=20)
d.polygon([(32 * x + 0, 32 * y - 8) for x, y in ((5.2, 7), (11.6, 7), (16, 19.4), (20.4, 7), (26.8, 7), (18.9, 26.5), (13.1, 26.5))], fill="#6C63FF")
im.resize((256, 256), Image.LANCZOS).save(sys.argv[1], sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
im.resize((256, 256), Image.LANCZOS).save(sys.argv[1][:-3] + "png")
