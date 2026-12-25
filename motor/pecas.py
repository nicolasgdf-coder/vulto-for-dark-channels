# -*- coding: utf-8 -*-
"""Peças 3D: cenário, aquários, peixes, apresentador e objetos. Medidas em metros."""
import math
from functools import lru_cache
import numpy as np
from motor3d import *

TOPO, FUNDO_Z = .93, -2.25            # tampo do armário e profundidade onde fica o aquário
AGUA = {'limpa': ((88, 188, 232), .34), 'turva': ((225, 228, 215), .50), 'suja': ((160, 150, 85), .46),
        'verde': ((95, 170, 60), .48), 'quente': ((250, 185, 130), .26), 'fria': ((120, 165, 240), .34)}
PRETO, BRANCO = (24, 26, 32), (250, 250, 248)
mix = lambda a, b, k: a + (b - a) * k
mixc = lambda a, b, k: tuple(mix(x, y, k) for x, y in zip(a, b))
def suave(k): k = min(max(k, 0), 1); return k * k * (3 - 2 * k)
sen = math.sin

# ------------------------------------------------------------------ cenário
@lru_cache(maxsize=4)
def base(tipo='sala'):
    c = Cena(); gx = np.linspace(-5, 5, 21)
    chao = grade(np.stack(np.meshgrid(gx, [0], np.linspace(-3, 6, 25), indexing='ij'), -1)[:, 0])
    c.add(chao, cor=(186, 124, 72), mat=MADEIRA)
    for i in range(22): c.add(CAIXA, (-5 + i * .46, .001, -1), esc=(.012, .004, 4), cor=(120, 76, 44))
    par = grade(np.stack(np.meshgrid(gx, np.linspace(0, 5, 11), [-3], indexing='ij'), -1)[:, :, 0])
    c.add(par, cor=(222, 208, 182), mat=PAREDE); c.add(CAIXA, (0, .08, -2.98), esc=(10, .16, .05), cor=(240, 234, 222))
    c.add(CAIXA, (0, .45, -2.45), esc=(2.7, .86, .82), cor=(140, 66, 30), mat=MADEIRA)
    c.add(CAIXA, (0, .905, -2.44), esc=(2.8, .05, .92), cor=(98, 46, 24), mat=MADEIRA)
    for x in (-1, 0, 1):
        c.add(CAIXA, (x * .9, .45, -2.03), esc=(.82, .7, .03), cor=(162, 78, 36), mat=MADEIRA)
        c.add(CAIXA, (x * .9, .45, -2.012), esc=(.66, .54, .015), cor=(148, 70, 32), mat=MADEIRA)
        c.add(CUBR, (x * .9 + .34, .5, -1.99), esc=(.014, .07, .016), cor=(235, 225, 200), mat=BRILHO)
    if tipo == 'loja':
        for y in (1.42, 1.93): c.add(CAIXA, (0, y, -2.7), esc=(2.8, .04, .5), cor=(120, 60, 30), mat=MADEIRA)
    else:
        c.add(CAIXA, (-.75, 2.35, -2.97), esc=(.62, .5, .05), cor=(30, 24, 22), mat=BRILHO)
        c.add(CAIXA, (-.75, 2.35, -2.95), esc=(.52, .4, .04), cor=(70, 150, 170))
        c.add(ESF, (-.72, 2.35, -2.92), esc=(.11, .07, .02), cor=(255, 150, 60)); c.add(LEQUE(150, 210, 1), (-.8, 2.35, -2.92), esc=.13, cor=(255, 180, 90))
        c.add(CAIXA, (.95, 2.3, -2.8), esc=(.7, .035, .28), cor=(120, 60, 30), mat=MADEIRA)
        for i, (h, k) in enumerate([(.26, (200, 70, 60)), (.3, (60, 120, 170)), (.24, (235, 180, 70)), (.28, (90, 150, 100))]):
            c.add(CAIXA, (.72 + i * .062, 2.32 + h / 2, -2.8), esc=(.052, h, .2), cor=k)
        c.add(torno([(0, 0), (.07, 0), (.09, .13), (.075, .13), (0, .11)]), (1.17, 2.32, -2.8), cor=(230, 225, 215))
        for a in range(7): c.add(tubo([(0, 0, 0), (.05 * sen(a * 2.4), .12, .05 * math.cos(a * 2.4)), (.13 * sen(a * 2.4), .17, .13 * math.cos(a * 2.4))], [.012, .02, .004], 6), (1.17, 2.43, -2.8), cor=(80, 150, 80), mat=PLANTA)
    return c.fechar(('sala', tipo))

# ------------------------------------------------------------------ peixes
@lru_cache(maxsize=256)
def LEQUE(a0, a1, onda=1, fase=0, corte=0):
    """Nadadeira em leque, raio 1, no plano XY, com ondulação."""
    A = np.radians(np.linspace(a0, a1, 19)); r = np.linspace(0, 1, 8); f = fase * 2 * math.pi / 16
    R = r[None] * (1 + .05 * np.sin(np.arange(19) * 1.9))[:, None] * (1 - corte * np.exp(-((np.linspace(-1, 1, 19)) / .35) ** 2))[:, None]
    z = .10 * onda * r[None] ** 1.5 * np.sin(np.linspace(0, 7, 19)[:, None] + f + r[None] * 2)
    return grade(np.stack([R * np.cos(A)[:, None], R * np.sin(A)[:, None], z], -1), np.stack(np.broadcast_arrays(r[None], np.linspace(0, 1, 19)[:, None]), -1))

@lru_cache(maxsize=16)
def corpo(afina=.45):
    x = -np.cos(np.linspace(0, math.pi, 30)); p = np.sqrt(np.clip(1 - np.abs(x) ** 2.2, 0, 1)); p = p * (1 - afina * np.clip(-x, 0, 1) ** 1.2)
    ph = np.linspace(0, 2 * math.pi, 31)
    return grade(np.stack([np.repeat(x[:, None], 31, 1), p[:, None] * np.sin(ph), p[:, None] * np.cos(ph)], -1), np.stack(np.broadcast_arrays(x[:, None], ph[None] / (2 * math.pi)), -1))

#           corpo(rgb)      nadadeira       altura larg  afina cauda(raio,abre) dorsal ventral
ESPECIES = {
 'kinguio':  ((255, 122, 24), (255, 176, 74), .30, .22, .45, (.62, 58), .30, .26),
 'betta':    ((38, 92, 225), (222, 40, 120), .17, .12, .30, (.70, 70), .44, .46),
 'betta_vermelho': ((205, 24, 40), (250, 60, 70), .17, .12, .30, (.70, 70), .44, .46),
 'betta_femea': ((226, 160, 140), (245, 200, 180), .17, .12, .30, (.36, 46), .18, .2),
 'neon':     ((50, 170, 240), (225, 70, 70), .15, .10, .50, (.32, 34), .16, .14),
 'guppy':    ((240, 205, 90), (255, 110, 50), .14, .11, .55, (.70, 50), .24, .12),
 'corydora': ((205, 170, 130), (160, 125, 95), .20, .17, .60, (.32, 36), .28, .12),
 'acara':    ((225, 225, 230), (60, 62, 75), .42, .10, .45, (.36, 30), .74, .72),
 'peixe':    ((235, 90, 150), (255, 190, 90), .24, .16, .45, (.45, 44), .28, .2)}
BICHOS = list(ESPECIES) + ['caramujo', 'camarao']

def olhos(c, g, x, y, z, r, humor='feliz', cor=(240, 120, 40)):
    for s in (-1, 1):
        c.add(ESF, (x, y, s * z), esc=r, cor=BRANCO, mat=BRILHO, pai=g)
        c.add(ESFP, (x + r * .42, y, s * (z + r * .62)), esc=(r * .5, r * .56, r * .5), cor=(16, 16, 24), mat=BRILHO, pai=g)
        c.add(ESFP, (x + r * .62, y + r * .28, s * (z + r * 1.02)), esc=r * .17, cor=(255, 255, 255), mat=LUZ, pai=g)
        if humor in ('triste', 'bravo'):
            k = -28 if humor == 'triste' else 26
            c.add(CUBR, (x + r * .1, y + r * (.98 if humor == 'triste' else .8), s * (z + r * .55)), (0, 0, k * -1), (r * .95, r * .22, r * .5), mixc(cor, (0, 0, 0), .35), pai=g)

def peixe(c, tipo, pos, t, L=.3, giro=0, inclina=0, tomba=0, humor='feliz', inflado=1.0, desbota=0.0, fase=0.0):
    if tipo == 'caramujo': return caramujo(c, pos, t, L, giro)
    if tipo == 'camarao': return camarao(c, pos, t, L, giro)
    cc, cn, h, w, af, (cr, ca), do, ve = ESPECIES[tipo]
    cc, cn = mixc(cc, (175, 168, 145), desbota), mixc(cn, (190, 185, 165), desbota)
    vel = 3 if humor == 'triste' else 8; g = c.grupo(pos, (tomba, giro, inclina)); f = int((t * vel / 6.283 + fase) * 16) % 16; sw = sen(t * vel + fase) * 16
    c.add(corpo(af), esc=(L * .5, L * h * inflado, L * w * inflado), cor=cc, mat=ESCAMA, pai=g)
    if tipo != 'acara': c.add(ESF, (L * .06, -L * h * .32 * inflado, 0), esc=(L * .34, L * h * .70 * inflado, L * w * .86 * inflado), cor=mixc(cc, (255, 240, 215), .55), pai=g)
    q = c.grupo((-L * .42, 0, 0), (0, sw, 0)); q = (g[0] @ q[0], q[1] @ g[0].T + g[1])
    c.add(LEQUE(180 - ca, 180 + ca, 1, f, .25 if ca < 60 else 0), esc=L * cr, cor=cn, mat=NADADEIRA, pai=q)
    c.add(LEQUE(180 - ca * .7, 180 + ca * .7, 1, f), (0, 0, L * .012), esc=L * cr * .55, cor=mixc(cn, cc, .5), mat=NADADEIRA, pai=q)
    c.add(LEQUE(62, 152, .7, f), (L * .06, L * h * .5 * inflado, 0), esc=(L * do, L * do, L * .5), cor=cn, mat=NADADEIRA, pai=g)
    c.add(LEQUE(208, 292, .7, f), (-L * .02, -L * h * .5 * inflado, 0), esc=(L * ve, L * ve, L * .5), cor=cn, mat=NADADEIRA, pai=g)
    for s in (-1, 1): c.add(LEQUE(150, 235, .4, f), (L * .16, -L * h * .25, s * L * w * .92), (0, s * (28 + sen(t * vel * 1.3) * 16), 0), L * .2, mixc(cn, BRANCO, .15), mat=NADADEIRA, pai=g)
    if tipo == 'neon': c.add(corpo(af), (0, -L * h * .18, 0), esc=(L * .47, L * h * .5, L * w * 1.03), cor=(225, 45, 50), mat=BRILHO, pai=g)
    if tipo == 'acara':
        for x in (-.18, .1, .3): c.add(CIL, (L * x, 0, 0), (0, 0, 90), (L * h * (1 - abs(x) * 1.15), L * .05, L * w * 1.04), (45, 46, 58), pai=g)
    if tipo == 'corydora':
        for s in (-1, 1): c.add(tubo([(.46, -.06, s * .05), (.54, -.14, s * .09)], [.012, .004], 6), esc=L, cor=cn, pai=g)
    r = L * (.075 if h < .19 else .09); olhos(c, g, L * .29, L * h * .28, L * w * .66, r, humor, cc)
    if humor == 'bocao': c.add(ESFP, (L * .49, -L * .02, 0), esc=(L * .03, L * .055, L * .05), cor=(90, 20, 30), pai=g)
    else:
        k = 1 if humor == 'feliz' else -1
        for s in (-1, 1): c.add(tubo([(L * .475, -L * .05, s * L * .012), (L * .44, -L * (.05 + .035 * (k < 0) - .015 * (k > 0)), s * L * w * .42), (L * .40, -L * (.045 + .045 * (k < 0) - .02 * (k > 0)), s * L * w * .62)], L * .011, 6), cor=(110, 30, 30), pai=g)

def caramujo(c, pos, t, L=.2, giro=0):
    g = c.grupo(pos, (0, giro, 0))
    c.add(ESF, (0, -L * .22, 0), esc=(L * .55, L * .13, L * .2), cor=(222, 200, 130), pai=g)
    a = np.linspace(0, 13, 46); r = np.linspace(.27, .02, 46)
    c.add(tubo(np.stack([np.cos(a) * r - .08, np.sin(a) * r + .08, np.zeros(46)], 1), np.linspace(.15, .03, 46), 10), esc=L, cor=(190, 105, 50), mat=BRILHO, pai=g)
    for s in (-1, 1):
        c.add(tubo([(.4, -.2, s * .07), (.5, .1 + .02 * sen(t * 3 + s), s * .1)], .025, 6), esc=L, cor=(222, 200, 130), pai=g)
        c.add(ESFP, (L * .5, L * (.14 + .02 * sen(t * 3 + s)), s * L * .1), esc=L * .06, cor=BRANCO, mat=BRILHO, pai=g); c.add(ESFP, (L * .54, L * (.14 + .02 * sen(t * 3 + s)), s * L * .12), esc=L * .032, cor=(16, 16, 24), pai=g)

def camarao(c, pos, t, L=.2, giro=0):
    g = c.grupo(pos, (0, giro, 0)); cor = (240, 90, 70)
    for i in range(7):
        k = i / 6; c.add(ESF, (L * (.3 - .72 * k), L * (.08 * sen(k * 3.1) - .10 * k * k), 0), esc=(L * .11, L * (.13 - .07 * k), L * (.10 - .05 * k)), cor=mixc(cor, BRANCO, .18 * (i % 2)), mat=BRILHO, pai=g)
    c.add(LEQUE(150, 215, .3), (-L * .44, -L * .1, 0), (60, 0, 0), L * .16, cor, pai=g)
    for s in (-1, 1):
        for i in range(4): c.add(tubo([(.2 - i * .12, -.05, s * .05), (.22 - i * .12 + .03 * sen(t * 9 + i), -.2, s * .1)], .011, 5), esc=L, cor=cor, pai=g)
        c.add(tubo([(.36, .04, s * .03), (.55, .22, s * .08), (.5 + .04 * sen(t * 4), .42, s * .14)], .008, 5), esc=L, cor=cor, pai=g)
    olhos(c, g, L * .36, L * .1, L * .07, L * .045)

# ------------------------------------------------------------------ aquários
@lru_cache(maxsize=16)
def _aq(w, h, d, filtro, plantas, tampa, cx):
    c = Cena(); x1 = w / 2
    P = np.stack(np.meshgrid(np.linspace(-1, 1, 41), [0], np.linspace(-1, 1, 17), indexing='ij'), -1)[:, 0]; rs = np.random.RandomState(4)
    P[..., 0] *= x1 - .015; P[..., 2] *= d / 2 - .015; P[..., 1] = .075 + .018 * np.sin(P[..., 0] * 7) + rs.rand(*P.shape[:2]) * .008
    c.add(grade(P), cor=(232, 204, 150), mat=AREIA); c.add(CAIXA, (0, .035, 0), esc=(w - .03, .07, d - .03), cor=(222, 192, 138), mat=AREIA)
    for i in range(int(w * 14)):
        r = rs.uniform(.014, .034); c.add(ESFP, (rs.uniform(-.92, .92) * x1, .08, rs.uniform(-.4, .42) * d), (0, rs.uniform(0, 90), 0), (r * 1.3, r * .8, r), [(150, 146, 142), (196, 170, 136), (112, 106, 104)][i % 3], mat=PEDRA)
    if plantas:
        for (x, a, b) in [(-.40, .55, .22), (.33, .34, .13)]:
            c.add(ESF, (x * w, .08, -d * .16), esc=(a * .22, b * .7, .09), cor=(128, 122, 120), mat=PEDRA); c.add(ESF, (x * w + .07, .07, -d * .05), esc=(a * .15, b * .4, .07), cor=(150, 142, 136), mat=PEDRA)
    for x in (-1, 1):
        for z in (-1, 1): c.add(CAIXA, (x * x1, h / 2, z * d / 2), esc=(.012, h, .012), cor=(60, 70, 78), mat=BRILHO)
    for y in (0.01, h):
        for z in (-1, 1): c.add(CAIXA, (0, y, z * d / 2), esc=(w + .03, .028, .028), cor=PRETO, mat=BRILHO)
        for x in (-1, 1): c.add(CAIXA, (x * x1, y, 0), esc=(.028, .028, d), cor=PRETO, mat=BRILHO)
    if tampa: c.add(CAIXA, (0, h + .03, 0), esc=(w + .04, .035, d + .04), cor=(44, 48, 58), mat=BRILHO); c.add(CAIXA, (0, h + .008, .02), esc=(w * .7, .012, .06), cor=(255, 250, 225), mat=LUZ)
    if filtro:
        fx = x1 - .22
        c.add(CUBR, (fx, h + .05, -d / 2 - .02), esc=(.13, .15, .075), cor=(34, 36, 44), mat=BRILHO); c.add(CUBR, (fx, h + .06, -d / 2 + .05), esc=(.085, .085, .02), cor=(240, 196, 60))
        c.add(tubo([(fx + .05, h, -d / 2 + .07), (fx + .05, .2, -d / 2 + .07)], .018), cor=(52, 54, 62), mat=BRILHO); c.add(CUBR, (fx + .05, .2, -d / 2 + .07), esc=(.028, .055, .028), cor=(70, 74, 84))
    o = np.array([cx, TOPO, FUNDO_Z], np.float32); c.op = [(x[0] + o,) + x[1:] for x in c.op]
    return c.fechar(('aquario', w, h, d, filtro, plantas, tampa, cx))

def aquario(c, t, cx=0, w=1.25, h=.62, d=.5, nivel=.88, agua='limpa', agua2=None, k=0, filtro=True, plantas=True, tampa=False, fluxo=False):
    """Monta o aquário e devolve a altura da superfície da água."""
    o = np.array([cx, TOPO, FUNDO_Z], np.float32); c.op += _aq(w, h, d, filtro, plantas, tampa, cx).op
    if plantas:
        for i, (x, a) in enumerate([(-.43, .36), (-.38, .28), (-.33, .33), (.40, .30), (.44, .22), (-.05, .15)]):
            for j in range(3):
                ph = i + j * 2.1; y = np.linspace(0, 1, 7); s = .035 * np.sin(y * 3 + t * 1.7 + ph) * y
                c.add(tubo(np.stack([x * w + s + (j - 1) * .035 * y + (j - 1) * .012, .07 + y * a * (1 - .15 * j), -d * .22 + .03 * j + s * .4], 1), [.006, .014, .018, .018, .015, .010, .003], 6), tuple(o), esc=1, cor=[(46, 150, 78), (92, 178, 74), (32, 122, 84)][i % 3], mat=PLANTA)
    top = .07 + (h - .08) * nivel; cor, al = AGUA[agua]
    if agua2: c2, a2 = AGUA[agua2]; cor, al = mixc(cor, c2, k), mix(al, a2, k)
    x, z = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(-1, 1, 7), indexing='ij'); X = x * (w / 2 - .015); Z = z * (d / 2 - .015)
    c.add(grade(np.stack([X, top + .005 * np.sin(X * 11 + t * 3) * np.cos(Z * 14 + t * 2), Z], -1)), tuple(o), cor=mixc(cor, BRANCO, .45), alfa=min(.6, al + .16), vidro=SUPERFICIE)
    c.add(CAIXA, (cx, TOPO + (top + .07) / 2, FUNDO_Z), esc=(w - .03, top - .07, d - .03), cor=cor, alfa=al * .72, so_cpu=True)
    c.agua.append(((cx, TOPO + (top + .07) / 2, FUNDO_Z), (w / 2 - .015, (top - .07) / 2, d / 2 - .015), cor, al * .62)); c.t = t
    c.add(CAIXA, (cx, TOPO + h / 2, FUNDO_Z), esc=(w, h, d), cor=(235, 248, 255), alfa=.045, vidro=VIDRO)
    for a, b, e in [(-.36, .10, .04), (-.27, .03, .02)]: c.add(malha([[a * w, .16, 0], [a * w + b * .6, .16, 0], [a * w + b * .6 + .16, h - .06, 0], [a * w + .16, h - .06, 0]], [[0, 1, 2], [0, 2, 3]], False), (cx, TOPO, FUNDO_Z + d / 2 + .003), cor=BRANCO, alfa=.16)
    if fluxo and filtro:
        fx = cx + w / 2 - .22
        for i in range(9):
            q = (t * 2.2 + i / 9) % 1; c.add(ESFP, (fx + .03 * sen(i * 5), TOPO + h - q * (h - top), FUNDO_Z - d / 2 + .1 + q * .05), esc=(.018, .032, .014), cor=(225, 244, 255), alfa=.75)
        for i in range(3):
            q = (t * 1.1 + i / 3) % 1; a = np.linspace(0, 6.283, 28); r = .04 + q * .22
            c.add(tubo(np.stack([np.cos(a) * r, 0 * a, np.sin(a) * r * .5], 1), .007, 5, False), (fx, TOPO + top + .01, FUNDO_Z - d / 2 + .16), cor=BRANCO, alfa=.55 * (1 - q))
    return TOPO + top

def _vaso(c, cx, perfil, r, nivel, agua, agua2, k, t, z=FUNDO_Z, y0=TOPO):
    p = np.array(perfil, np.float32); top = p[-1, 1] * nivel; cor, al = AGUA[agua]
    if agua2: c2, a2 = AGUA[agua2]; cor, al = mixc(cor, c2, k), mix(al, a2, k)
    ys = np.linspace(.03, top, 12); rs = np.interp(ys, p[1:, 1], p[1:, 0]) * .965
    c.add(torno([(0, .03)] + list(zip(rs, ys)), 26), (cx, y0, z), cor=cor, alfa=al * .75); c.add(torno([(0, top), (rs[-1], top)], 26), (cx, y0, z), cor=mixc(cor, BRANCO, .45), alfa=min(.6, al + .16), vidro=SUPERFICIE); c.t = t
    c.add(torno(p, 48), (cx, y0, z), cor=(240, 250, 255), alfa=.10, vidro=True)
    a = np.linspace(0, 6.283, 34); c.add(tubo(np.stack([np.cos(a) * p[-1, 0], 0 * a + p[-1, 1], np.sin(a) * p[-1, 0]], 1), r * .035, 7, False), (cx, y0, z), cor=(238, 246, 250), alfa=.6)
    return y0 + top

def bola(c, t, cx=0, r=.31, nivel=.80, agua='limpa', agua2=None, k=0):
    a = np.linspace(-1.25, .88, 18); p = [(0, .0)] + [(math.cos(x) * r, (math.sin(x) + math.sin(1.25)) * r) for x in a]; p.append((p[-1][0] * 1.12, p[-1][1] + .02))
    for i in range(16): c.add(ESFP, (cx + .13 * sen(i * 2.4) * (i / 16) ** .5, TOPO + .035, FUNDO_Z + .13 * math.cos(i * 2.4) * (i / 16) ** .5), esc=(.024, .017, .022), cor=[(80, 160, 220), (240, 120, 150), (245, 210, 90)][i % 3])
    return _vaso(c, cx, p, r, nivel, agua, agua2, k, t)

def copo(c, t, cx=0, r=.19, h=.40, nivel=.78, agua='limpa', agua2=None, k=0, z=FUNDO_Z, y0=TOPO):
    return _vaso(c, cx, [(0, 0), (r * .8, 0), (r * .84, .02), (r, h)], r, nivel, agua, agua2, k, t, z, y0)

# ------------------------------------------------------------------ apresentador (personagem original)
def apresentador(c, t, pos=(0, 0, 0), pose='parado', giro=0, humor='feliz', fala=True):
    g = c.grupo((pos[0], pos[1] + .008 * sen(t * 4), pos[2]), (0, giro + 2 * sen(t * 1.7), 0)); pele, blusa, calca, bone = (236, 176, 132), (244, 122, 42), (34, 58, 110), (24, 146, 150)
    A = lambda m, p=(0, 0, 0), q=(0, 0, 0), e=1, cor=pele, mat=None: c.add(m, p, q, e, cor, mat=mat if mat is not None else PELE if cor == pele else TECIDO if cor in (blusa, calca, bone) else OPACO, pai=g)
    for s in (-1, 1): A(tubo([(s * .12, .82, 0), (s * .13, .45, .02), (s * .13, .10, 0)], [.115, .095, .08], 14), cor=calca); A(ESF, (s * .135, .06, .05), e=(.085, .06, .15), cor=BRANCO, mat=BRILHO)
    A(torno([(0, .74), (.20, .75), (.245, .85), (.25, 1.05), (.235, 1.25), (.17, 1.37), (.09, 1.42), (0, 1.43)], 26), e=(1, 1, .74), cor=blusa)
    A(CUBR, (0, .93, .165), e=(.13, .075, .03), cor=mixc(blusa, (0, 0, 0), .14)); A(ESF, (0, 1.17, .165), e=(.062, .042, .02), cor=BRANCO); A(LEQUE(150, 210, 0), (-.045, 1.17, .18), e=.05, cor=BRANCO)
    m = sen(t * 9)
    P = {'parado': ((.40, .98, .10), (.42, .80, .16)), 'acenar': ((.46, 1.32, .08), (.42 + .10 * m, 1.66, .10)), 'apontar': ((.44, 1.18, .12), (.70, 1.32, .20)), 'duvida': ((.42, 1.08, .12), (.56, 1.30, .22)),
         'comemorar': ((.42, 1.50, .05), (.36, 1.80 + .04 * m, .06)), 'pensar': ((.36, 1.02, .22), (.12, 1.36, .30)), 'negar': ((.40, 1.10, .20), (.20 + .09 * m, 1.34, .36)), 'explicar': ((.40, 1.02, .20), (.46, 1.18 + .04 * m, .38))}
    e, h = P[pose]; R = ((.40, .98, .10), (.42, .80, .16))
    for s in (-1, 1):
        a, b = (e, h) if s == (-1 if pose == 'apontar' else 1) or pose in ('duvida', 'comemorar', 'explicar') else R
        a = (s * a[0], a[1], a[2]); b = (s * b[0], b[1], b[2]); q = np.linspace(0, 1, 9)[:, None]; o = np.array((s * .215, 1.30, 0)); a, b = np.array(a), np.array(b)
        A(tubo((1 - q) ** 2 * o + 2 * q * (1 - q) * (a * 1.08 - (o + b) * .04) + q * q * b, np.linspace(.082, .062, 9), 12), cor=blusa)
        A(ESF, tuple(b + (b - a) * .16), e=(.062, .068, .058)); d = (b - a) / (np.linalg.norm(b - a) + 1e-6)
        if pose in ('apontar', 'negar') and s == (-1 if pose == 'apontar' else 1): A(tubo([b + d * .05, b + d * .17], .021, 8))
    A(tubo([(0, 1.38, 0), (0, 1.50, 0)], .07)); y = 1.66
    A(ESF, (0, y, 0), e=(.205, .225, .20))
    for s in (-1, 1):
        A(ESFP, (s * .20, y - .01, 0), e=(.035, .055, .04)); bl = .12 if t % 2.7 < .1 else 1
        A(ESF, (s * .075, y + .03, .172), e=(.047, .058 * bl, .035), cor=BRANCO, mat=BRILHO); A(ESFP, (s * .072, y + .028, .202), e=(.026, .034 * bl, .014), cor=(30, 22, 20), mat=BRILHO); A(ESFP, (s * .072 + .01, y + .042, .215), e=.008 * bl, cor=BRANCO, mat=LUZ)
        k = {'triste': -1, 'surpreso': .3, 'bravo': 1}.get(humor, 0); z = .02 if humor in ('surpreso', 'feliz') else 0
        A(tubo([(s * .04, y + .105 + z - .018 * k, .185), (s * .115, y + .108 + z + .012 * k, .165)], .011, 6), cor=(70, 42, 26))
    A(ESFP, (0, y - .025, .205), e=(.026, .024, .026), cor=mixc(pele, (220, 110, 80), .35)); ab = (.35 + .65 * abs(sen(t * 11))) if fala else .3
    if humor == 'surpreso': A(ESFP, (0, y - .105, .178), e=(.034, .045, .02), cor=(110, 30, 34))
    elif humor in ('triste', 'bravo'): x = np.linspace(-1, 1, 9); A(tubo(np.stack([x * .06, y - .10 - .025 * x * x, .19 - .02 * x * x], 1), .010, 6), cor=(120, 40, 40))
    else:
        A(ESF, (0, y - .098, .168), e=(.066, .014 + .030 * ab, .028), cor=(120, 28, 36)); A(CUBR, (0, y - .086 + .012 * ab, .19), e=(.044, .008, .008), cor=BRANCO)
    A(torno([(.20, 1.745), (.218, 1.76), (.214, 1.83), (.17, 1.89), (.09, 1.925), (0, 1.93)], 24), e=(1.02, 1, 1.02), cor=bone); A(ESF, (0, 1.765, .20), (8, 0, 0), (.15, .016, .13), mixc(bone, (0, 0, 0), .15)); A(ESFP, (0, 1.93, 0), e=.02, cor=BRANCO)
    for s in (-1, 1): A(ESFP, (s * .185, 1.72, -.01), e=(.035, .06, .10), cor=(70, 42, 26))

# ------------------------------------------------------------------ objetos (cx, cy = foco; sup = superfície da água)
def bolhas(c, t, cx, y0, y1, z, n=9, esp=.4, seed=1):
    rs = np.random.RandomState(seed)
    for i in range(n):
        k = (t * rs.uniform(.35, .6) + rs.rand()) % 1; r = rs.uniform(.009, .02); c.add(ESFP, (cx + rs.uniform(-.5, .5) * esp + .015 * sen(t * 4 + i), mix(y0, y1, k), z + rs.uniform(-.1, .15)), esc=r, cor=(238, 250, 255), alfa=.30, vidro=True)
def cair(c, t, cx, y0, y1, z, cor, n=14, esp=.6, seed=2, r=.016, vel=.4):
    rs = np.random.RandomState(seed)
    for i in range(n):
        k = (t * vel * rs.uniform(.7, 1.2) + rs.rand()) % 1; c.add(ESFP, (cx + rs.uniform(-.5, .5) * esp + .02 * sen(t * 3 + i), mix(y0, y1, k), z + rs.uniform(-.12, .16)), (i * 40, t * 90, 0), (r * 1.2, r * .55, r), cor)
def ninho(c, t, cx, sup, z, n=40, solta=0.0):
    rs = np.random.RandomState(3)
    for i in range(n):
        a, q = rs.rand() * 6.283, rs.rand() ** .5; r = rs.uniform(.014, .027); d = 1 + solta * 2.5
        c.add(ESF if r > .021 else ESFP, (cx + math.cos(a) * q * .19 * d, sup + r * .55 + .018 * (1 - q) + .003 * sen(t * 2 + i) + solta * .08 * rs.rand(), z + sen(a) * q * .10 * d), esc=r, cor=(242, 250, 255), alfa=.55, vidro=True)
def ovos(c, t, cx, y, z, n=14):
    rs = np.random.RandomState(8)
    for i in range(n): c.add(ESFP, (cx + rs.normal(0, .06), y - rs.rand() * .03, z + rs.normal(0, .03)), esc=.012, cor=(255, 238, 180), mat=BRILHO)
def coracao():
    a = np.linspace(0, 6.283, 28); x = 16 * np.sin(a) ** 3 / 17; y = (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 17; r = np.linspace(0, 1, 6)
    return grade(np.stack([r[:, None] * x, r[:, None] * y, .35 * np.sqrt(np.clip(1 - r[:, None] ** 2, 0, 1)) * np.ones(28)], -1))
_COR = coracao()
def coracoes(c, t, cx, cy, z, n=5):
    for i in range(n): k = (t * .5 + i / n) % 1; c.add(_COR, (cx + .22 * sen(i * 2.3 + t), cy + k * .4, z), (0, 20 * sen(t * 3 + i), 0), .045 * min(1, 4 * k, 4 * (1 - k)) + .001, (238, 44, 88), mat=LUZ)
def bacteria(c, pos, t, r=.045, fase=0, ruim=False):
    y = pos[1] + .012 * sen(t * 5 + fase); g = c.grupo((pos[0], y, pos[2]), (0, 0, 8 * sen(t * 4 + fase))); cor = (120, 205, 85) if not ruim else (190, 80, 170)
    c.add(ESF, esc=(r * 1.15, r, r), cor=cor, mat=BRILHO, pai=g)
    for a in range(8): v = a * .785; c.add(tubo([(math.cos(v) * r, sen(v) * r * .9, 0), (math.cos(v) * r * 1.42, sen(v) * r * 1.3, 0)], r * .10, 5), cor=cor, pai=g)
    for s in (-1, 1): c.add(ESFP, (s * r * .4, r * .22, r * .84), esc=r * .27, cor=BRANCO, mat=BRILHO, pai=g); c.add(ESFP, (s * r * .4, r * .22, r * 1.07), esc=r * .13, cor=(20, 20, 26), pai=g)
    x = np.linspace(-1, 1, 7); k = -1 if ruim else 1; c.add(tubo(np.stack([x * r * .35, -r * .25 + k * r * .16 * x * x - k * r * .08, 0 * x + r * .97], 1), r * .055, 5), cor=(40, 60, 30), pai=g)
def termometro(c, t, x, y, z, k=.7, h=.42):
    c.add(CUBR, (x, y, z), esc=(.05, h / 2 + .04, .018), cor=BRANCO, mat=BRILHO); c.add(tubo([(x, y - h / 2 + .03, z + .018), (x, y - h / 2 + .03 + k * h * .85, z + .018)], .014), cor=(225, 40, 45), mat=LUZ); c.add(ESFP, (x, y - h / 2 + .03, z + .018), esc=.027, cor=(225, 40, 45), mat=LUZ)
    for i in range(6): c.add(CAIXA, (x + .028, y - h / 2 + .09 + i * h * .14, z + .02), esc=(.018, .005, .004), cor=(60, 60, 70))
def aquecedor(c, t, x, y, z): c.add(tubo([(x, y - .16, z), (x, y + .16, z)], .024), cor=(255, 120 + int(40 * sen(t * 5)), 50), mat=LUZ); c.add(CUBR, (x, y + .2, z), esc=(.03, .05, .03), cor=PRETO, mat=BRILHO)
def regua(c, t, x, y, z, h=.5):
    c.add(CAIXA, (x, y + h / 2, z), esc=(.075, h, .012), cor=(255, 205, 50), mat=BRILHO)
    for i in range(21): g = i % 5 == 0; c.add(CAIXA, (x + (.022 if g else .028), y + .02 + i * (h - .04) / 20, z + .008), esc=(.034 if g else .02, .005, .004), cor=(40, 36, 30), mat=LUZ)
def relogio(c, t, x, y, z, r=.15):
    c.add(CIL, (x, y, z), (90, 0, 0), (r * 1.12, .04, r * 1.12), (220, 50, 50), mat=BRILHO); c.add(CIL, (x, y, z + .012), (90, 0, 0), (r, .04, r), BRANCO)
    for i in range(12): a = i * .5236; c.add(ESFP, (x + r * .84 * sen(a), y + r * .84 * math.cos(a), z + .034), esc=.009, cor=(40, 40, 50))
    for v, l, w in ((3.2, .74, .010), (.35, .5, .014)): a = t * v; c.add(tubo([(x, y, z + .04), (x + r * l * sen(a), y + r * l * math.cos(a), z + .04)], w, 6), cor=(30, 32, 44))
def calendario(c, t, x, y, z, s=.2):
    c.add(CUBR, (x, y, z), esc=(s, s * .95, .02), cor=BRANCO); c.add(CUBR, (x, y + s * .76, z + .008), esc=(s, s * .24, .02), cor=(220, 50, 50), mat=BRILHO)
    for i in range(12):
        px, py = x + (i % 4 - 1.5) * s * .44, y + s * .32 - (i // 4) * s * .42; f = t * 7 > i
        c.add(CUBR, (px, py, z + .022), esc=(s * .16, s * .15, .006), cor=(90, 190, 110) if f else (222, 222, 226))
def teste(c, t, x, y, z, k=1.0, ruim=True):
    cor = mixc((250, 225, 80), (50, 150, 70) if ruim else (252, 228, 90), suave(t * 1.4) * k)
    c.add(tubo([(x, y - .17, z), (x, y + .03, z)], .046, 14), cor=cor, mat=BRILHO); c.add(tubo([(x, y - .19, z), (x, y + .20, z)], .056, 16), cor=(240, 250, 255), alfa=.16, vidro=True); c.add(CIL, (x, y + .21, z), esc=(.06, .05, .06), cor=(230, 60, 60), mat=BRILHO)
def moedas(c, t, x, y, z, n=9):
    for i in range(n): k = min(1, max(0, t * 5 - i * .5)); c.add(CIL, (x + .015 * sen(i * 3), y + i * .024 + (1 - suave(k)) * .5, z), (3 * sen(i), 0, 0), (.085 * (k > 0) + 1e-4, .021, .085 * (k > 0) + 1e-4), (250, 196, 50) if i % 2 else (236, 176, 36), mat=BRILHO)
def balde(c, t, x, sup, z):
    g = c.grupo((x - .26, sup + .46, z + .05), (0, 0, -52)); c.add(torno([(0, -.12), (.10, -.12), (.14, .13), (.125, .13), (.09, -.10), (0, -.10)]), cor=(70, 130, 225), mat=BRILHO, pai=g)
    for i in range(16): k = (t * 2 + i / 16) % 1; c.add(ESFP, (x - .10 + .10 * k, sup + .40 - .40 * k * k, z + .05 + .02 * sen(i * 7)), esc=(.026, .04, .026), cor=(150, 214, 245), alfa=.75)
