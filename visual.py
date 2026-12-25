"""Desenha os vídeos dos estilos que não são o 3D de aquário. Roda com o Python da skill, que tem voz, numpy e pillow.
Uso: python visual.py PASTA_DOS_SCRIPTS COMANDO PASTA [...]
  dividir | voz | folha ARQ.json SAIDA.jpg | validar ARQUIVO | previa | video | capa TEXTO"""
import json
import math
import multiprocessing as mp
import os
import re
import shutil
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, sys.argv[1])
P = Path(sys.argv[3]) if len(sys.argv) > 3 else None
_d = json.loads((P / "planos.json").read_text(encoding="utf-8")) if P and (P / "planos.json").exists() else {}
LONGO = _d.get("formato") == "longo"
os.environ["SHORTS_FORMATO"] = "longo" if LONGO else "short"
import audio  # noqa: E402
import cenas as base  # noqa: E402
import placa  # noqa: E402
from cartao import Cartao  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps  # noqa: E402

norm, palavras = base.norm, base.palavras
W, H = (1920, 1080) if LONGO else (1080, 1920)
BRANCO, PRETO, AMARELO = (255, 255, 255), (0, 0, 0), (255, 214, 10)
WIN = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
# cada estilo tem letra, cores, luz e ritmo próprios
JEITO = {
    "realista": {"fps": 30, "luz": .80, "vinheta": .55, "tinta": (.93, 1.0, 1.02), "realce": (92, 230, 190), "letra": "bahnschrift.ttf", "musica": "tensa", "zoom": .08},
    "avatar": {"fps": 30, "luz": 1.0, "vinheta": .10, "tinta": (1, 1, 1), "realce": (255, 226, 60), "letra": None, "musica": "leve", "zoom": .06},
    "cinema": {"fps": 30, "luz": .97, "vinheta": .42, "tinta": (1.03, 1.0, .95), "realce": (255, 196, 92), "letra": "georgiab.ttf", "musica": "cinema", "zoom": .14, "funde": .35},
    "colagem": {"fps": 30, "luz": 1, "vinheta": 0, "tinta": (1, 1, 1), "realce": (226, 48, 52), "letra": "ariblk.ttf", "musica": "leve", "zoom": 0},
    "massinha": {"fps": 30, "luz": 1.02, "vinheta": .12, "tinta": (1.02, 1, .98), "realce": (255, 150, 60), "letra": None, "musica": "leve", "zoom": .07, "passo": 10},
    "desenho": {"fps": 30, "luz": 1, "vinheta": 0, "tinta": (1, 1, 1), "realce": (214, 40, 40), "letra": "segoeprb.ttf", "musica": "leve", "zoom": 0},
    "livre": {"fps": 30, "luz": 1, "vinheta": .18, "tinta": (1, 1, 1), "realce": AMARELO, "letra": None, "musica": "leve", "zoom": .10}}
PAPEIS = [(243, 201, 105), (142, 197, 196), (238, 150, 122), (196, 208, 140), (222, 205, 180), (170, 176, 214)]


@lru_cache(maxsize=400)
def fonte(nome, n):
    for a in ((WIN / nome) if nome else None, Path(base.FONTE)):
        if a and a.exists():
            f = ImageFont.truetype(str(a), max(10, int(n)))
            if a.name.lower() == "bahnschrift.ttf":
                try:
                    f.set_variation_by_name("Bold")
                except (OSError, ValueError):
                    pass
            return f


def suave(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def salta(k, d=.28):
    """Entra passando um pouco do tamanho e volta."""
    if k <= 0:
        return 0
    x = min(1, k / d) - 1
    return 1 + 2.2 * x ** 3 + 1.2 * x * x


def quebrar(txt, letra, n, largura):
    f, ls = fonte(letra, n), [""]
    for w in txt.split():
        t = (ls[-1] + " " + w).strip()
        if f.getlength(t) <= largura or not ls[-1]:
            ls[-1] = t
        else:
            ls.append(w)
    return ls


def caber(txt, letra, n, largura, linhas=2, minimo=26):
    while n > minimo and (len(quebrar(txt, letra, n, largura)) > linhas or max(fonte(letra, n).getlength(x) for x in quebrar(txt, letra, n, largura)) > largura):
        n -= 2
    return n, quebrar(txt, letra, n, largura)


# ---------- imagens ----------
@lru_cache(maxsize=12)
def cobrir(arq, w, h, folga=1.0):
    im = ImageOps.exif_transpose(Image.open(arq)).convert("RGB")
    return ImageOps.fit(im, (int(w * folga), int(h * folga)), Image.LANCZOS, centering=(.5, .45))


@lru_cache(maxsize=8)
def fundo_borrado(arq):
    im = cobrir(arq, W // 6, H // 6).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BICUBIC)
    return ImageEnhance.Brightness(im).enhance(.34)


@lru_cache(maxsize=8)
def recorte(arq, lado):
    """Tira o fundo branco e põe a borda de adesivo."""
    im = ImageOps.exif_transpose(Image.open(arq)).convert("RGB")
    im.thumbnail((lado, lado), Image.LANCZOS)
    p = Image.new("RGB", (im.width + 4, im.height + 4), BRANCO)
    p.paste(im, (2, 2))
    marca = p.copy()
    ImageDraw.floodfill(marca, (0, 0), (255, 0, 255), thresh=46)
    m = np.asarray(marca)
    fora = (m[..., 0] == 255) & (m[..., 1] == 0) & (m[..., 2] == 255)
    if not .08 < fora.mean() < .93:  # o fundo não saiu branco: vira uma foto com moldura
        return ImageOps.expand(im, 16, BRANCO).convert("RGBA")
    a = Image.fromarray(np.where(fora, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
    B = 14
    G = (p.width + B * 4, p.height + B * 4)
    A = Image.new("L", G, 0)
    A.paste(a, (B * 2, B * 2))
    borda = A.filter(ImageFilter.GaussianBlur(B * .7)).point(lambda v: 255 if v > 14 else 0).filter(ImageFilter.GaussianBlur(1.2))
    s = Image.new("RGBA", G, (255, 255, 255, 0))
    s.paste(Image.new("RGB", G, (252, 250, 244)), (0, 0), borda)
    c = Image.new("RGB", G, BRANCO)
    c.paste(p, (B * 2, B * 2))
    s.paste(c, (0, 0), A.filter(ImageFilter.GaussianBlur(.8)))
    s.putalpha(borda)
    return s.crop(borda.getbbox())


@lru_cache(maxsize=8)
def papel(cor, semente=0):
    r = np.random.default_rng(semente)
    n = r.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = np.asarray(Image.fromarray(r.normal(0, 1, (H // 40, W // 40)).astype(np.float32)).resize((W, H), Image.BICUBIC))
    f = np.asarray(Image.fromarray(n).resize((W, H), Image.BILINEAR))
    x = np.array(cor, np.float32) * (1 + .030 * f + .022 * g)[..., None]
    return Image.fromarray(np.clip(x, 0, 255).astype(np.uint8))


@lru_cache(maxsize=4)
def _luz(luz, vinheta, tinta):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((x / W - .5) ** 2 + (y / H - .5) ** 2) * 2
    m = luz * (1 - vinheta * np.clip(d, 0, 1) ** 1.1)
    return (np.clip(m[..., None] * np.array(tinta, np.float32), 0, 1.6) * 256).astype(np.uint16)


def iluminar(im, j):
    if j["luz"] == 1 and not j["vinheta"]:
        return im
    g = placa.abrir()
    if g:
        return g.foto("viva", im, W, H, (1, 0, 1, 0), luz=j["luz"], vinheta=j["vinheta"], tinta=j["tinta"])
    x = np.asarray(im).astype(np.uint16)
    y = (x.astype(np.uint32) * _luz(j["luz"], j["vinheta"], j["tinta"])) >> 8
    return Image.fromarray(np.minimum(y, 255).astype(np.uint8))


def camera(im, k, jeito, zoom):
    """Movimento contínuo sobre uma foto que tem sobra nas bordas: devolve zoom e começo em x e em y."""
    s = im.width / W
    z = {"entra": s - (s - 1) * .15 - zoom * suave(k) * .9, "sai": s - (s - 1) * .15 - zoom * (1 - suave(k)) * .9}.get(jeito, s - zoom * .55)
    z = max(1, z)
    fx, fy = im.width - W * z, im.height - H * z
    ox, oy = fx / 2, fy / 2
    if jeito in ("direita", "esquerda"):
        q = k if jeito == "direita" else 1 - k
        ox = fx * (.08 + .84 * q)
    return z, ox, z, oy


def filmar(chave, foto, m, j, gira=(0, 0)):
    """A foto já com câmera e luz: na placa de vídeo de uma vez só ou, sem ela, no processador."""
    g = placa.abrir()
    if g:
        return g.foto(chave, foto, W, H, m, gira, j["luz"], j["vinheta"], j["tinta"])
    return iluminar(foto.transform((W, H), Image.AFFINE, (m[0], gira[0], m[1], gira[1], m[2], m[3]), Image.BICUBIC), j)


def colar(im, c, x, y, escala=1, giro=0, alfa=1, sombra=0):
    """Cola a imagem c centrada em x, y."""
    if escala <= .02:
        return
    if escala != 1 or giro:
        c = c.resize((max(1, int(c.width * escala)), max(1, int(c.height * escala))), Image.BILINEAR)
        if giro:
            c = c.rotate(giro, expand=True, resample=Image.BICUBIC)
    a = c.getchannel("A")
    if alfa < 1:
        a = a.point(lambda v: int(v * alfa))
    px, py = int(x - c.width / 2), int(y - c.height / 2)
    if sombra:
        im.paste((40, 30, 24), (px + sombra, py + int(sombra * 1.5)), a.filter(ImageFilter.GaussianBlur(sombra * .8)).point(lambda v: int(v * .42)))
    im.paste(c.convert("RGB"), (px, py), a)


# ---------- a pessoa do avatar ----------
VOGAIS = {"a": "a", "e": "e", "i": "e", "o": "o", "u": "o"}


class Avatar:
    """Troca a boca e os olhos por poses da mesma pessoa, na hora de cada sílaba."""
    def __init__(self, pasta, filme):
        self.f = filme
        self.info = json.loads((pasta / "avatar.json").read_text(encoding="utf-8"))
        self.poses = {n: Image.open(pasta / f"{n}.jpg").convert("RGB") for n in ("neutra", "a", "e", "o", "pisca")}
        self.marcas = []
        for w in filme.pal:
            vs = [VOGAIS[c] for c in re.sub("[^aeiou]", "", re.sub(r"(?<=[aeiou])[iu]", "", norm(w["p"])))] or ["e"]
            passo = (w["e"] - w["s"]) / len(vs)
            self.marcas += [(w["s"] + passo * k, w["s"] + passo * (k + 1), v) for k, v in enumerate(vs)]
        x, sr = audio.ler(filme.pasta / "saida/voz.wav")
        h = sr // 60
        x = x[:len(x) // h * h].reshape(-1, h)
        self.vol = np.convolve(np.sqrt((x ** 2).mean(1)), np.ones(3) / 3, "same")
        self.vol /= np.percentile(self.vol, 92) + 1e-6

    def boca(self, T):
        v = self.vol[min(len(self.vol) - 1, int(T * 60))]
        for a, b, m in self.marcas:
            if a <= T < b:
                return m, min(1, v * 1.35) * min(1, .45 + math.sin(math.pi * (T - a) / max(.05, b - a)))
        return "e", min(.6, v * .5)

    def quadro(self, T):
        b, abre = self.boca(T)
        im = self.poses["neutra"].copy()
        abre = (abre - .22) / .16  # troca firme: meio-termo entre duas bocas vira fantasma
        if abre > 0:
            x0, y0, x1, y1 = self.info["boca"]
            self._remendo(im, self.poses[b], (x0, y0, x1, y1), min(1, abre))
        p = (T * .37 + .13 * math.sin(T * 1.7)) % 1.25
        if p < .045:
            self._remendo(im, self.poses["pisca"], self.info["olhos"], 1)
        return im

    @staticmethod
    def _remendo(im, pose, cx, forca):
        x0, y0, x1, y1 = map(int, cx)
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        r = min(m.size) // 5
        ImageDraw.Draw(m).ellipse([r * .5, r * .5, m.width - r * .5, m.height - r * .5], fill=int(255 * min(1, max(0, forca))))
        im.paste(pose.crop((x0, y0, x1, y1)), (x0, y0), m.filter(ImageFilter.GaussianBlur(r * .45)))


# ---------- o filme ----------
class Filme:
    def __init__(self, pasta, d=None):
        self.pasta, self.d = pasta, d or json.loads((pasta / "planos.json").read_text(encoding="utf-8"))
        self.estilo = self.d["estilo"]
        self.j = JEITO[self.estilo]
        l = json.loads((pasta / "saida/sincronia.json").read_text(encoding="utf-8"))
        self.pal, self.dur = l["palavras"], l["duracao"]
        self.ini, n = [], 0
        for c in self.d["cenas"]:
            self.ini.append(0.0 if not n else max(0, self.pal[n]["s"] - .05))
            n += len(palavras(c["fala"]))
        self.fim = self.ini[1:] + [self.dur]
        self.realces = set()
        n = 0
        for c in self.d["cenas"]:
            q = {norm(str(x)) for x in c.get("destaque") or []}
            for k in range(len(palavras(c["fala"]))):
                if norm(self.pal[n + k]["p"]) in q:
                    self.realces.add(n + k)
            n += len(palavras(c["fala"]))
        self.grupos = self._grupos()
        self._av = None

    @property
    def avatar(self):
        if self._av is None:
            self._av = Avatar(self.pasta / "avatar", self)
        return self._av

    def _grupos(self):
        """Pedaços da legenda: curtos no Short, um pouco maiores no longo."""
        mx, letras = (7, 38) if LONGO else (3, 17)
        cortes = {next((j for j, w in enumerate(self.pal) if w["s"] - .05 >= a - 1e-6), 0) for a in self.ini}
        r, g = [], []
        for j, w in enumerate(self.pal):
            if g and (j in cortes or len(g) >= mx or sum(len(self.pal[q]["p"]) + 1 for q in g) + len(w["p"]) > letras):
                r.append(g)
                g = []
            g.append(j)
            if w["p"][-1] in ".!?:;":
                r.append(g)
                g = []
        return r + ([g] if g else [])

    def quando(self, i, palavra, padrao):
        for w in self.pal:
            if self.ini[i] <= w["s"] < self.fim[i] and norm(w["p"]).startswith(palavra):
                return w["s"] - self.ini[i]
        return padrao

    # ----- fundo de cada tipo de cena -----
    def imagem(self, i, t, D, take=None):
        c, j = self.d["cenas"][i], self.j
        k, pronta = t / max(D, .1), False
        arq = str(self.pasta / c["midia"]) if c.get("midia") else None
        if self.estilo == "colagem":
            return self.colagem(c, i, t, arq)
        if self.estilo == "desenho":
            return self.desenho(c, t, D, arq)
        if c["tipo"] == "avatar":
            im = self.avatar.quadro(self.ini[i] + t)
            T = self.ini[i] + t
            z = im.width / W / (1.10 + (.10 if i % 2 else 0) + .02 * suave(k))
            ox = (im.width - W * z) / 2 + 5 * math.sin(T * 1.1)
            oy = (im.height - H * z) * .32 + 6 * math.sin(T * 1.9)
            g = .010 * math.sin(T * .8)
            return filmar("viva", im, (z, ox - g * z * H / 2, z, oy + g * z * W / 2), j, (g * z, -g * z))
        if c["tipo"] in ("comparar", "numero", "lista"):
            im = fundo_borrado(arq).copy() if arq and arq.endswith(".jpg") else self._liso()
        elif take is not None:
            im = take
        elif arq:
            tq = math.floor(t * j["passo"]) / j["passo"] if j.get("passo") else t
            foto, pronta = cobrir(arq, W, H, 1 + j["zoom"] * 1.25), True
            m = camera(foto, tq / max(D, .1), c.get("camera") or ("entra", "direita", "sai", "esquerda")[i % 4], j["zoom"])
            if j.get("passo"):  # a massinha treme um pouco a cada pose
                q = int(t * j["passo"])
                m = (m[0], m[1] + (q * 7) % 3 - 1, m[2], m[3] + (q * 5) % 3 - 1)
            im = filmar(arq, foto, m, j)
        else:
            im = self._liso()
        if not pronta:
            im = iluminar(im, j)
        if self.estilo == "cinema":
            self.poeira(im, self.ini[i] + t)
        if self.estilo == "avatar" and c["tipo"] == "take":  # a pessoa continua no canto
            self.janelinha(im, self.ini[i] + t, t)
        return im

    @staticmethod
    @lru_cache(maxsize=1)
    def _base_lisa():
        y = np.linspace(0, 1, H)[:, None, None]
        return Image.fromarray(np.broadcast_to(np.array([10, 26, 30]) * (1.25 - .8 * y), (H, W, 3)).astype(np.uint8).copy())

    def _liso(self):
        return self._base_lisa().copy()

    def poeira(self, im, T):
        d = ImageDraw.Draw(im, "RGBA")
        for q in range(26):
            x = (q * 397 + T * (9 + q % 5 * 5)) % W
            y = (q * 211 - T * (14 + q % 4 * 7)) % H
            r = 2 + q % 4
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 232, 190, int(38 + 34 * math.sin(T * 1.3 + q))))

    def janelinha(self, im, T, t):
        L = 330 if LONGO else 380
        a = self.avatar.quadro(T)
        o, b = self.avatar.info["olhos"], self.avatar.info["boca"]
        cx, cy = (o[0] + o[2] + b[0] + b[2]) / 4, o[1] + (b[3] - o[1]) * .08
        m = min((b[3] - o[1]) * .94, cx, a.width - cx, cy, a.height - cy)
        a = a.crop((int(cx - m), int(cy - m), int(cx + m), int(cy + m))).resize((L, L), Image.BILINEAR)
        mk = Image.new("L", (L * 2, L * 2), 0)
        ImageDraw.Draw(mk).ellipse([4, 4, L * 2 - 4, L * 2 - 4], fill=255)
        c = Image.new("RGBA", (L + 20, L + 20), (0, 0, 0, 0))
        ImageDraw.Draw(c).ellipse([0, 0, L + 19, L + 19], fill=(*BRANCO, 255))
        c.paste(a, (10, 10), mk.resize((L, L), Image.LANCZOS))
        colar(im, c, W - L * .66 if LONGO else L * .66, H - L * .72 if LONGO else 1640, max(.03, salta(t + .06, .22)), sombra=10)

    def colagem(self, c, i, t, arq):
        q = int(t * 12) / 12  # doze poses por segundo
        im = papel(PAPEIS[i % len(PAPEIS)], i % 3).copy()
        d = ImageDraw.Draw(im)
        cor2 = PAPEIS[(i + 2) % len(PAPEIS)]
        CX, CY = (W * .5, H * .43) if LONGO else (W / 2, H * .425)
        R = (H * .40 if LONGO else W * .43) * min(1, .55 + salta(q + .08, .25) * .45)
        pts = [(CX + R * (1 + .06 * math.sin(a * 5 + i)) * math.cos(a), CY + R * (1 + .06 * math.cos(a * 4 + i)) * math.sin(a)) for a in (n * math.tau / 44 for n in range(44))]
        d.polygon([(x + 9, y + 13) for x, y in pts], fill=tuple(int(v * .72) for v in PAPEIS[i % len(PAPEIS)]))
        d.polygon(pts, fill=cor2)
        if arq and c["tipo"] not in ("numero", "comparar", "lista"):
            r = recorte(arq, 720 if LONGO else 900)
            treme = (int(q * 12) * 37 + i * 13) % 5 - 2
            colar(im, r, CX, CY - (1 - min(1, q / .18)) * 260, max(.05, salta(q + .06, .24)), treme * .9 + (-4 if i % 2 else 4), sombra=16)
        return im

    def desenho(self, c, t, D, arq):
        im = papel((250, 249, 245), 1).copy()
        if not arq or c["tipo"] in ("numero", "comparar", "lista"):
            return im
        lado = (int(H * .74), int(H * .74)) if LONGO else (int(W * .94), int(W * .95))
        x0, y0 = (W - lado[0]) // 2, int(H * .06) if LONGO else 320
        des = tinta(arq, lado)
        k = min(1, t / max(.6, min(1.5, D * .55)))
        if k < 1:
            r = _risco(lado)
            m = Image.fromarray(((r < k * 1.12) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
            des = Image.composite(des, Image.new("L", lado, 255), m)
        im.paste(ImageChops.multiply(im.crop((x0, y0, x0 + lado[0], y0 + lado[1])), _colorir(arq, lado, des)), (x0, y0))
        if k < 1:  # a caneta anda na frente do traço
            px, py = _ponta(k, lado)
            _caneta(im, x0 + px, y0 + py)
        return im

    # ----- textos por cima -----
    def textos(self, im, i, t, D, legenda=True):
        c, j, e = self.d["cenas"][i], self.j, self.estilo
        d = ImageDraw.Draw(im)
        if c["tipo"] == "comparar":
            self.comparar(im, c, t)
        elif c["tipo"] == "numero":
            self.numero(im, c, t)
        elif c["tipo"] == "lista":
            self.lista(im, c, t)
        elif c.get("texto") and not c.get("comente"):
            self.etiqueta(im, c["texto"], t - .12)
        if c.get("capitulo") and t < 2.8:
            self.capitulo(im, c["capitulo"], t)
        if c.get("inscreva"):
            self.inscreva(im, t - self.quando(i, "inscrev", .1))
        if c.get("comente"):
            k = t - self.quando(i, "coment", .1)
            if k > 0:
                self.bloco(im, ["COMENTE", "“" + self.d["palavra_comentario"].upper() + "”"], k)
        if legenda:
            self.legenda(d, self.ini[i] + t)

    def cor_texto(self):
        return (28, 26, 30) if self.estilo in ("colagem", "desenho") else BRANCO

    def etiqueta(self, im, txt, k):
        if k <= 0:
            return
        j, e = self.j, self.estilo
        y = 96 if LONGO else 236
        if e == "realista":
            n, ls = caber(txt.upper(), j["letra"], 46 if LONGO else 52, 760 if LONGO else 820, 1)
            f = fonte(j["letra"], n)
            w = f.getlength(ls[0]) + 74
            x0, a = (90 if LONGO else W / 2 - w / 2), suave(k / .25)
            c = Image.new("RGBA", (int(w), n + 44), (0, 0, 0, 0))
            d = ImageDraw.Draw(c)
            d.rounded_rectangle([0, 0, w - 1, n + 43], 16, fill=(8, 18, 22, 222), outline=(*j["realce"], 150), width=2)
            d.rectangle([20, 18, 26, n + 26], fill=(*j["realce"], 255))
            d.text((44, (n + 44) / 2), ls[0], font=f, fill=BRANCO, anchor="lm")
            colar(im, c, x0 + w / 2 - (1 - a) * 40, y, alfa=a)
            return
        if e == "cinema":
            n, ls = caber(txt, j["letra"], 84, W * .8, 2)
            a = suave(k / .6)
            c = Image.new("RGBA", (W, int(n * 1.3 * len(ls)) + 40), (0, 0, 0, 0))
            for q, x in enumerate(ls):
                ImageDraw.Draw(c).text((W / 2, 20 + n * .65 + q * n * 1.25), x, font=fonte(j["letra"], n), fill=(255, 244, 222, 255), anchor="mm", stroke_width=3, stroke_fill=(20, 12, 6, 200))
            colar(im, c, W / 2, y + 20, alfa=a)
            return
        if e == "desenho":
            n, ls = caber(txt, j["letra"], 84, W * .86, 2)
            d = ImageDraw.Draw(im)
            y = H * .82 if LONGO else 215
            for q, x in enumerate(ls):
                mostra = x[:max(0, int(len(x) * min(1, k / .5)))]
                w = fonte(j["letra"], n).getlength(x)
                X = 80 if LONGO else W / 2 - w / 2
                d.text((X, (190 if LONGO else y) + q * n * 1.2), mostra, font=fonte(j["letra"], n), fill=j["realce"], anchor="lm")
            return
        self.bloco(im, [txt.upper()], k)

    def bloco(self, im, linhas, k):
        """Texto forte no alto: fita de papel na colagem, letra com contorno nos outros."""
        j, e = self.j, self.estilo
        y = 130 if LONGO else 250
        for q, txt in enumerate(linhas):
            z = max(0, salta(k - q * .12))
            if z <= .05:
                continue
            n, ls = caber(txt, j["letra"], 92 if q or len(linhas) == 1 else 66, W * (.5 if LONGO else .84), 2)
            for x in ls:
                f = fonte(j["letra"], n)
                w = f.getlength(x)
                if e == "colagem":
                    c = Image.new("RGBA", (int(w + 70), n + 50), (0, 0, 0, 0))
                    p = [(4, 8), (w + 60, 2), (w + 67, n + 38), (12, n + 46)]
                    ImageDraw.Draw(c).polygon(p, fill=((*j["realce"], 255) if q or len(linhas) == 1 else (30, 28, 34, 255)))
                    ImageDraw.Draw(c).text((w / 2 + 35, n / 2 + 22), x, font=f, fill=BRANCO, anchor="mm")
                    colar(im, c, W / 2, y, z, 2 if q % 2 else -2, sombra=8)
                    y += n + 60
                else:
                    c = Image.new("RGBA", (int(w + 60), int(n * 1.5)), (0, 0, 0, 0))
                    ImageDraw.Draw(c).text((c.width / 2, c.height / 2), x, font=f, fill=(*(j["realce"] if q or len(linhas) == 1 else BRANCO), 255), anchor="mm", stroke_width=max(6, n // 11), stroke_fill=(*(BRANCO if e == "desenho" else PRETO), 255))
                    colar(im, c, W / 2, y, z)
                    y += n * 1.15

    def capitulo(self, im, txt, t):
        a = suave(t / .3) * (1 - suave((t - 2.4) / .35))
        if a < .03:
            return
        n, ls = caber(txt.upper(), self.j["letra"], 78, W * .78, 2)
        f = fonte(self.j["letra"], n)
        w, h = max(f.getlength(x) for x in ls) + 130, n * 1.22 * len(ls) + 70
        c = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        claro = self.estilo in ("colagem", "desenho")
        d.rounded_rectangle([0, 0, w - 1, h - 1], 6 if claro else 24, fill=(252, 250, 244, 255) if claro else (8, 16, 22, 232))
        d.rectangle([0, 0, 14, h], fill=(*self.j["realce"], 255))
        for q, x in enumerate(ls):
            d.text((w / 2, 35 + n * .61 + q * n * 1.22), x, font=f, fill=self.cor_texto(), anchor="mm")
        colar(im, c, W / 2 + (1 - a) * 60, H * .5, alfa=a, sombra=12)

    def inscreva(self, im, k):
        if k <= 0:
            return
        f = fonte(None, 52)
        c = Image.new("RGBA", (560, 118), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        clicou = k > .75
        d.rounded_rectangle([0, 0, 559, 117], 59, fill=(70, 74, 82, 255) if clicou else (228, 24, 36, 255), outline=BRANCO, width=6)
        d.text((280, 58), "INSCRITO ✓" if False else ("INSCRITO" if clicou else "INSCREVA-SE"), font=f, fill=BRANCO, anchor="mm")
        colar(im, c, W * .5, 800 if LONGO else 1560 if self.estilo in ("colagem", "desenho") else 1510 if self.estilo == "avatar" else 1425, max(.02, salta(k)) * (.93 if .66 < k < .8 else 1), sombra=8)

    def cartao(self, w, h, cor=None):
        c = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
        claro = self.estilo in ("colagem", "desenho", "massinha")
        ImageDraw.Draw(c).rounded_rectangle([0, 0, w - 1, h - 1], 28, fill=(253, 251, 246, 255) if claro else (10, 22, 28, 226), outline=(*(cor or self.j["realce"]), 255), width=4)
        return c, (28, 26, 30) if claro else BRANCO

    def comparar(self, im, c, t):
        its = (c.get("itens") or [])[:2]
        lw, lh = (760, 330) if LONGO else (900, 340)
        for q, it in enumerate(its):
            k = t - .1 - q * .45
            if k <= 0:
                continue
            cor = (232, 74, 74) if q == 0 else (62, 200, 130)
            cd, tx = self.cartao(lw, lh, cor)
            d = ImageDraw.Draw(cd)
            n, ls = caber(str(it.get("nome", "")).upper(), self.j["letra"], 60, lw - 90, 1)
            d.text((46, 78), ls[0], font=fonte(self.j["letra"], n), fill=tx, anchor="lm")
            n, ls = caber(str(it.get("valor", "")), self.j["letra"], 72, lw - 90, 2)
            for r, x in enumerate(ls):
                d.text((46, 178 + r * n * 1.12), x, font=fonte(self.j["letra"], n), fill=cor, anchor="lm")
            x, y = ((W * .27, W * .73)[q], H * .42) if LONGO else (W / 2, (560, 940)[q])
            colar(im, cd, x, y + (1 - suave(k / .3)) * 60, alfa=suave(k / .22), sombra=10)

    def numero(self, im, c, t):
        z = max(0, salta(t - .05, .34))
        if z <= .05:
            return
        n, ls = caber(str(c.get("texto") or ""), self.j["letra"], 300, W * .86, 1)
        c1 = Image.new("RGBA", (W, int(n * 1.5)), (0, 0, 0, 0))
        ImageDraw.Draw(c1).text((W / 2, n * .75), ls[0], font=fonte(self.j["letra"], n), fill=(*self.j["realce"], 255), anchor="mm", stroke_width=0 if self.estilo in ("colagem", "desenho") else 8, stroke_fill=(*PRETO, 255))
        colar(im, c1, W / 2, H * .38, z)
        ap = str((c.get("itens") or [{}])[0].get("nome", ""))
        if ap and t > .35:
            n, ls = caber(ap, self.j["letra"], 66, W * .8, 2)
            for q, x in enumerate(ls):
                ImageDraw.Draw(im).text((W / 2, H * .38 + 190 + q * n * 1.2), x, font=fonte(self.j["letra"], n), fill=self.cor_texto(), anchor="mm")

    def lista(self, im, c, t):
        its = [str(x.get("nome", "")) for x in (c.get("itens") or [])[:4]]
        w = 1100 if LONGO else 920
        y = H * .42 - len(its) * 74
        for q, x in enumerate(its):
            k = t - .1 - q * .4
            if k > 0:
                cd, tx = self.cartao(w, 122)
                d = ImageDraw.Draw(cd)
                d.ellipse([26, 26, 96, 96], fill=self.j["realce"])
                d.text((61, 60), str(q + 1), font=fonte(None, 44), fill=(20, 24, 30), anchor="mm")
                n, ls = caber(x, self.j["letra"], 52, w - 160, 1)
                d.text((124, 60), ls[0], font=fonte(self.j["letra"], n), fill=tx, anchor="lm")
                colar(im, cd, W / 2 + (1 - suave(k / .28)) * 120, y + q * 148 + 60, alfa=suave(k / .22), sombra=8)

    def legenda(self, d, T):
        j, e = self.j, self.estilo
        for q, g in enumerate(self.grupos):
            f = self.pal[self.grupos[q + 1][0]]["s"] if q + 1 < len(self.grupos) else self.dur
            if not self.pal[g[0]]["s"] <= T < min(f, self.pal[g[-1]]["e"] + .4):
                continue
            ps = [self.pal[k]["p"].strip(';:"“”()') for k in g]
            if e in ("avatar", "massinha", "livre", "colagem") and not LONGO:
                ps = [p.upper() for p in ps]
            n = {"realista": 62, "cinema": 66, "desenho": 66}.get(e, 78) if not LONGO else 58
            F = fonte(j["letra"], n)
            while sum(F.getlength(p) for p in ps) + F.getlength(" ") * (len(ps) - 1) > W * .86 and n > 30:
                n -= 3
                F = fonte(j["letra"], n)
            esp = F.getlength(" ")
            L = sum(F.getlength(p) for p in ps) + esp * (len(ps) - 1)
            x, y = W / 2 - L / 2, 972 if LONGO else 1400 if e in ("colagem", "desenho") else 1350 if e == "avatar" else 1230
            at = max([k for k in g if self.pal[k]["s"] <= T] or [g[0]])
            claro = e in ("colagem", "desenho")
            for k, p in zip(g, ps):
                w = F.getlength(p)
                fala = k == at and e not in ("realista", "cinema")
                if fala and e == "avatar":  # caixinha atrás da palavra falada
                    d.rounded_rectangle([x - 14, y - n * .66, x + w + 14, y + n * .66], 16, fill=(230, 40, 90))
                cor = j["realce"] if (k in self.realces or (fala and e != "avatar")) else ((28, 26, 30) if claro else BRANCO)
                d.text((x, y), p, font=F, fill=cor, anchor="lm", stroke_width=0 if fala and e == "avatar" else 9 if claro else max(5, n // 10), stroke_fill=(252, 250, 244) if claro else PRETO)
                x += w + esp
            return

    def quadro(self, i, t, take=None, legenda=True):
        D = self.fim[i] - self.ini[i]
        im = self.imagem(i, t, D, take)
        z = self.j.get("funde")
        if z and i and t < z and self.d["cenas"][i - 1].get("midia", "").endswith(".jpg") and self.d["cenas"][i]["tipo"] in ("take", "ia"):
            antes = self.imagem(i - 1, self.fim[i - 1] - self.ini[i - 1], self.fim[i - 1] - self.ini[i - 1])
            im = Image.blend(antes, im, suave(t / z))
        self.textos(im, i, t, D, legenda)
        return im


@lru_cache(maxsize=6)
def tinta(arq, lado):
    im = ImageOps.pad(ImageOps.exif_transpose(Image.open(arq)).convert("L"), lado, Image.LANCZOS, color=255)
    return im.point(lambda v: max(0, min(255, int((v - 40) * 1.28))))


def _colorir(arq, lado, des):
    im = _cor(arq, lado)
    return Image.composite(im, Image.new("RGB", lado, BRANCO), des.point(lambda v: 255 - v if v > 200 else 255))


@lru_cache(maxsize=6)
def _cor(arq, lado):
    im = ImageOps.pad(ImageOps.exif_transpose(Image.open(arq)).convert("RGB"), lado, Image.LANCZOS, color=BRANCO)
    return im.point(lambda v: max(0, min(255, int((v - 24) * 1.18))))


FAIXAS = 7


@lru_cache(maxsize=2)
def _risco(lado):
    """Ordem em que o traço aparece: em vai e vem, de cima para baixo."""
    y, x = np.mgrid[0:lado[1], 0:lado[0]].astype(np.float32)
    x, y = x / lado[0], y / lado[1]
    v = (y + .10 * x) / 1.1 * FAIXAS
    f = np.floor(v)
    q = np.where(f % 2 == 0, x, 1 - x)
    return (f + q) / FAIXAS


def _ponta(k, lado):
    v = min(.999, k * 1.12) * FAIXAS
    f = math.floor(v)
    x = v - f if f % 2 == 0 else 1 - (v - f)
    return x * lado[0], min(1, ((f + .5) * 1.1 / FAIXAS - .10 * x)) * lado[1]


def _caneta(im, x, y):
    d = ImageDraw.Draw(im)
    d.line([(x + 22, y - 34), (x + 170, y - 262)], fill=(34, 34, 40), width=46)
    d.line([(x + 128, y - 198), (x + 170, y - 262)], fill=(214, 40, 40), width=46)
    d.polygon([(x, y), (x + 40, y - 22), (x + 4, y - 46)], fill=(60, 60, 66))


# ---------- som ----------
def trilha(dur, tipo, semente=1):
    """Música feita na hora, sem direito de ninguém."""
    if tipo == "leve":
        return audio.musica(dur, semente)
    sr, n = audio.SR, int(dur * audio.SR)
    x = np.arange(n) / sr
    o = np.zeros(n)
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    ac, passo = ([(45, 52, 57, 60), (41, 48, 53, 57), (43, 50, 55, 58), (40, 47, 52, 55)], 6.0) if tipo == "tensa" else ([(48, 55, 60, 64), (45, 52, 57, 60), (41, 48, 57, 60), (43, 50, 59, 62)], 7.0)
    for b in range(int(dur / passo) + 1):
        a, z = int(b * passo * sr), min(n, int((b + 1.25) * passo * sr))
        if a >= n:
            break
        u = x[a:z] - x[a]
        e = np.minimum(1, u / 1.6) * np.clip((passo * 1.25 - u) / 1.6, 0, 1)
        for q, m in enumerate(ac[b % 4]):
            o[a:z] += e * (.5 if q else .8) * (np.sin(2 * np.pi * f(m) * u) + .5 * np.sin(2 * np.pi * f(m) * 1.004 * u) + .16 * np.sin(2 * np.pi * f(m + 12) * u) * (1 + np.sin(u * .9 + q)))
    bate = .75 if tipo == "tensa" else 1.75
    for b in range(int(dur / bate)):
        a = int(b * bate * sr)
        u = np.arange(min(n - a, int(.5 * sr))) / sr
        m = f(33 if tipo == "tensa" else ac[int(b * bate / passo) % 4][b % 4] + 24)
        o[a:a + len(u)] += (1.5 if tipo == "tensa" else .5) * np.sin(2 * np.pi * m * u) * np.exp(-u * (9 if tipo == "tensa" else 4)) * np.minimum(1, u * 300)
    o /= np.abs(o).max() + 1e-9
    k = min(n, int(1.5 * sr))
    o[-k:] *= np.linspace(1, 0, k)
    return o


def mixar(f, sai):
    sr = audio.SR
    v, _ = audio.ler(f.pasta / "saida/voz.wav")
    n = int(f.dur * sr)
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    fx = np.zeros(n)

    def em(t, y):
        a = max(0, int(t * sr))
        k = min(len(y), n - a)
        if k > 0:
            fx[a:a + k] += y[:k]
    forte = f.estilo in ("colagem", "avatar", "livre")
    for i, c in enumerate(f.d["cenas"]):
        a = f.ini[i]
        if i:
            em(a - .12, audio.sopro(v=.03 if LONGO else .06 if forte else .035, seed=i))
        if f.estilo == "colagem":
            em(a + .1, audio.varre(.10, 260, 120, .16, 22))
        if f.estilo == "desenho" and c.get("midia"):
            for q in range(6):
                em(a + q * .2, audio.sopro(.16, .035, i * 9 + q))
        if c.get("capitulo"):
            em(a, audio.SONS["capitulo"]() * .7)
        if c["tipo"] in ("comparar", "lista"):
            for q in range(len(c.get("itens") or [])):
                em(a + .1 + q * .42, audio.SONS["placa"]() * .7)
        elif c["tipo"] == "numero":
            em(a + .05, audio.SONS["letreiro"]() * .6)
        elif c.get("texto"):
            em(a + .12, audio.SONS["placa"]() * .5)
        if c.get("inscreva"):
            em(a + f.quando(i, "inscrev", .1) + .7, audio.SONS["inscreva"]())
        if c.get("comente"):
            em(a + f.quando(i, "coment", .1), audio.SONS["comente"]())
    h = sr // 20
    q = np.sqrt((np.pad(v, (0, -n % h)).reshape(-1, h) ** 2).mean(1))
    e = np.interp(np.arange(n), np.arange(len(q)) * h, np.convolve(q, np.ones(5) / 5, "same"))
    vol = {"leve": .13, "tensa": .20, "cinema": .20}[f.j["musica"]]
    x = v + fx + trilha(f.dur, f.j["musica"]) * vol * (1 - .5 * np.clip(e / .08, 0, 1))
    p = np.abs(x).max()
    audio.gravar(sai, np.tanh(x) * .97 if p > 1 else x)


# ---------- comandos ----------
def dividir(p):
    """Parte o roteiro em cenas do tamanho certo para cada formato."""
    import diretor
    d = json.loads((p / "planos.json").read_text(encoding="utf-8"))
    lo, hi = (8, 17) if LONGO else (4, 10)
    cs, cap = [], None
    for linha in (p / "roteiro.txt").read_text(encoding="utf-8").splitlines():
        if linha.startswith("#"):
            cap = linha.lstrip("# ").strip()
            continue
        for fr in re.findall(r"[^.!?…]+[.!?…]*[\"”)]*", linha.strip()):
            for x in diretor.dividir(fr.strip(), lo, hi):
                if not palavras(x):
                    continue
                if cs and not cap and (len(palavras(x)) < 3 or len(palavras(cs[-1]["fala"])) < 3):
                    cs[-1]["fala"] += " " + x
                    continue
                cs.append({"fala": x, "tipo": "take", **({"capitulo": cap[:34]} if cap else {})})
                cap = None
    d["cenas"] = cs
    (p / "planos.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(cs))


def voz(p):
    import sincronia
    import voz as gerador
    d = json.loads((p / "planos.json").read_text(encoding="utf-8"))
    (p / "saida").mkdir(exist_ok=True)
    x, lim = gerador.gerar(d, p)
    v = p / "saida/voz.wav"
    audio.gravar(v, x)
    x, sr = audio.ler(v)
    l = sincronia.por_frases(d, x, sr, lim)
    (p / "saida/sincronia.json").write_text(json.dumps(l, ensure_ascii=False), encoding="utf-8")
    f = Filme(p, d)
    print(json.dumps([round(b - a, 2) for a, b in zip(f.ini, f.fim)]))


def validar(arqs):
    """Só passa imagem que abre inteira. Regrava em JPG limpo, sem dados escondidos."""
    for a in map(Path, arqs):
        try:
            if a.suffix == ".mp4":
                r = subprocess.run([audio.ffmpeg(), "-hide_banner", "-i", str(a), "-frames:v", "1", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
                ok = r.returncode == 0 and "Video:" in r.stderr
            else:
                Image.MAX_IMAGE_PIXELS = 120_000_000
                im = ImageOps.exif_transpose(Image.open(a)).convert("RGB")
                im.thumbnail((2600, 2600), Image.LANCZOS)
                im.save(a, "JPEG", quality=93)
                ok = min(im.size) >= 300
        except Exception:
            ok = False
        print("ok" if ok else "ruim", a.name, flush=True)


def esboco(arqs):
    """Transforma uma foto real em desenho a lápis."""
    for a in arqs:
        im = ImageOps.exif_transpose(Image.open(a)).convert("RGB")
        im.thumbnail((1400, 1400), Image.LANCZOS)
        g = np.asarray(ImageOps.autocontrast(im.convert("L").filter(ImageFilter.MedianFilter(5)), cutoff=1)).astype(np.float32)
        b = np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.GaussianBlur(11))).astype(np.float32)
        traco = np.clip(g * 255 / (b + 1), 0, 255)
        traco = np.clip(255 - (255 - traco) * 2.6, 0, 255) * (.80 + .20 * np.clip(g / 150, 0, 1))
        cor = np.asarray(im.filter(ImageFilter.GaussianBlur(7))).astype(np.float32)
        x = traco[..., None] / 255 * (255 * .72 + cor * .28)
        y, z = np.mgrid[-1:1:im.height * 1j, -1:1:im.width * 1j]
        some = np.clip((1.02 - np.maximum(np.abs(y), np.abs(z))) / .16, 0, 1)[..., None]
        Image.fromarray((x * some + 255 * (1 - some)).astype(np.uint8)).save(a, "JPEG", quality=92)


def folha(lista, saida):
    """Folha com os candidatos de cada cena, para o Claude escolher."""
    d = json.loads(Path(lista).read_text(encoding="utf-8"))
    L, A = 300, 500 if len(d) <= 2 else 200
    S = Image.new("RGB", (L * 4 + 70, (A + 8) * len(d)), (24, 24, 28))
    r = ImageDraw.Draw(S)
    for y, (n, arqs) in enumerate(d):
        r.text((35, y * (A + 8) + A / 2), str(n), font=fonte(None, 34), fill=BRANCO, anchor="mm")
        for x, a in enumerate(arqs[:4]):
            try:
                S.paste(ImageOps.contain(Image.open(a).convert("RGB"), (L - 6, A)), (70 + x * L, y * (A + 8)))
            except Exception:
                continue
            r.rectangle([70 + x * L, y * (A + 8), 104 + x * L, y * (A + 8) + 38], fill=PRETO)
            r.text((87 + x * L, y * (A + 8) + 19), "ABCD"[x], font=fonte(None, 26), fill=AMARELO, anchor="mm")
    S.save(saida, quality=84)


def _take(arq, D, fps):
    p = subprocess.Popen([audio.ffmpeg(), "-loglevel", "error", "-stream_loop", "-1", "-i", str(arq), "-t", f"{D + .5:.2f}", "-an", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H},fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    ult = None
    try:
        while True:
            b = p.stdout.read(W * H * 3)
            if len(b) == W * H * 3:
                ult = Image.frombytes("RGB", (W, H), b)
            if ult is None:
                raise SystemExit(f"Não consegui ler o take {Path(arq).name}.")
            yield ult
    finally:
        p.kill()


def _cena(a):
    pasta, i, n0, n1, fps, arq = a
    f = Filme(Path(pasta))
    c, cartao = f.d["cenas"][i], Cartao(pasta)
    tk = _take(f.pasta / c["midia"], f.fim[i] - f.ini[i], fps) if c.get("midia", "").endswith(".mp4") and c["tipo"] == "take" else None
    p = subprocess.Popen([audio.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", arq], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(cartao.por(f.quadro(i, max(0, n / fps - f.ini[i]), next(tk) if tk else None), n / fps).tobytes())
    if tk:
        tk.close()
    p.stdin.close()
    if p.wait():
        raise SystemExit("O ffmpeg não conseguiu gravar uma cena.")
    return n1 - n0


def video(p):
    f = Filme(p)
    fps, s, t0 = 24 if LONGO else f.j["fps"], p / "saida", time.time()
    tmp = s / "partes"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    N = math.ceil(f.dur * fps)
    ini = [0] + [min(N, round(a * fps)) for a in f.ini[1:]] + [N]
    tar = [(str(p), i, ini[i], ini[i + 1], fps, str(tmp / f"{i:04d}.mp4")) for i in range(len(f.ini)) if ini[i + 1] > ini[i]]
    feito, q = 0, max(1, min(5, (os.cpu_count() or 2) - 3))
    with mp.get_context("spawn").Pool(q, maxtasksperchild=12) as pool:
        for n in pool.imap_unordered(_cena, tar):
            feito += n
            print(f"  {feito * 100 // N:3d}%", flush=True)
    (tmp / "lista.txt").write_text("".join(f"file '{Path(a[-1]).name}'\n" for a in tar))
    mixar(f, s / "mix.wav")
    audio.rodar("-f", "concat", "-safe", "0", "-i", tmp / "lista.txt", "-i", s / "mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "volume=5.5dB,alimiter=limit=0.82:level=0:attack=4:release=60,aresample=44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", s / "video.mp4")
    shutil.rmtree(tmp, ignore_errors=True)
    caps = [(f.ini[i], c["capitulo"]) for i, c in enumerate(f.d["cenas"]) if c.get("capitulo")]
    if caps:
        caps = ([(0, "Começo")] if caps[0][0] > 0 else []) + caps
        print("Capítulos para a descrição do YouTube:\n" + "\n".join(f"{int(t) // 60}:{int(t) % 60:02d} {n}" for t, n in caps))
    print(f"Vídeo pronto em {time.time() - t0:.0f} s")


def previa(p):
    f = Filme(p)
    n, col = min(30, len(f.ini)), 5 if LONGO else 6
    w, h = (384, 216) if LONGO else (270, 480)
    S = Image.new("RGB", (w * col, (h + 26) * -(-n // col)), (20, 20, 24))
    d = ImageDraw.Draw(S)
    for i in range(n):
        D = f.fim[i] - f.ini[i]
        c = f.d["cenas"][i]
        tk = next(_take(f.pasta / c["midia"], 1, 10)) if c.get("midia", "").endswith(".mp4") and c["tipo"] == "take" else None
        x, y = i % col * w, i // col * (h + 26)
        S.paste(f.quadro(i, D * .8, tk).resize((w, h)), (x, y + 26))
        d.text((x + 6, y + 3), f"cena {i + 1}", font=fonte(None, 16), fill=BRANCO)
    S.save(p / "saida/previa.jpg", quality=88)


def capa(p, texto):
    """Thumbnail: a imagem feita para ela, escurecida no alto, com letra grande em duas cores."""
    d = json.loads((p / "planos.json").read_text(encoding="utf-8"))
    j, e = JEITO[d["estilo"]], d["estilo"]
    arq = p / "midia/capa.jpg"
    if not arq.exists():
        arq = p / next(c["midia"] for c in d["cenas"] if c.get("midia", "").endswith(".jpg"))
    claro = e in ("colagem", "desenho")
    if claro:
        im = papel(PAPEIS[0] if e == "colagem" else (250, 249, 245), 1).copy()
        if e == "colagem":
            colar(im, recorte(str(arq), int(min(W, H) * .78)), W / 2, H * .63, 1, -4, sombra=20)
        else:
            lado = (int(min(W, H * 1.3) * .9), int(min(H * .68, W * 1.1)))
            x0, y0 = (W - lado[0]) // 2, int(H * .97 - lado[1]) if LONGO else int(H * .32)
            im.paste(ImageChops.multiply(im.crop((x0, y0, x0 + lado[0], y0 + lado[1])), _colorir(str(arq), lado, tinta(str(arq), lado))), (x0, y0))
    else:
        im = ImageEnhance.Contrast(ImageEnhance.Color(cobrir(str(arq), W, H)).enhance(1.15)).enhance(1.08)
        x = np.asarray(im).astype(np.float32)
        y = np.linspace(0, 1, H)[:, None, None]
        im = Image.fromarray(np.clip(x * (1 - .72 * np.clip(1 - y / (.46 if LONGO else .42), 0, 1) ** .8), 0, 255).astype(np.uint8))
    letra = {"colagem": "ariblk.ttf", "desenho": "segoeprb.ttf", "cinema": "georgiab.ttf"}.get(e, "impact.ttf")
    n, ls = caber(texto.upper(), letra, 210 if LONGO else 230, W * .90, 2 if LONGO else 3)
    dr, y = ImageDraw.Draw(im), (n * .72 if LONGO else 250)
    for q, x in enumerate(ls):
        cor = (AMARELO if not claro else (214, 40, 40)) if q == len(ls) - 1 else BRANCO if not claro else (28, 26, 30)
        ps, F = x.split(), fonte(letra, n)
        if len(ls) == 1 and len(ps) > 1:  # uma linha só: a última palavra ganha a cor
            L = F.getlength(x)
            X = W / 2 - L / 2
            a = " ".join(ps[:-1]) + " "
            for tx, co in ((a, BRANCO if not claro else (28, 26, 30)), (ps[-1], cor)):
                dr.text((X, y), tx, font=F, fill=co, anchor="lm", stroke_width=n // 16, stroke_fill=PRETO if not claro else (252, 250, 244))
                X += F.getlength(tx)
        else:
            dr.text((W / 2, y + q * n * 1.06), x, font=F, fill=cor, anchor="mm", stroke_width=n // 16, stroke_fill=PRETO if not claro else (252, 250, 244))
    im.save(p / "saida/capa.jpg", quality=92)


if __name__ == "__main__":
    mp.freeze_support()
    c = sys.argv[2]
    if c == "folha":
        folha(sys.argv[4], sys.argv[5])
    elif c == "validar":
        validar(sys.argv[4:])
    elif c == "esboco":
        esboco(sys.argv[4:])
    elif c == "capa":
        capa(P, sys.argv[4])
    else:
        {"dividir": dividir, "voz": voz, "previa": previa, "video": video}[c](P)
