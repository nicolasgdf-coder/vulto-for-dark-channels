# -*- coding: utf-8 -*-
"""Motor 3D: monta as malhas e a cena. Quem desenha é a placa de vídeo (placa.py) ou, sem ela, o processador (processador.py)."""
import math, os, sys
import numpy as np
import placa

LONGO = os.environ.get('SHORTS_FORMATO') == 'longo'      # definido pelo shorts.py
LARG, ALT = (1920, 1080) if LONGO else (1080, 1920)
OPACO, MADEIRA, BRILHO, LUZ, ESCAMA, NADADEIRA, AREIA, PAREDE, PLANTA, PELE, TECIDO, PEDRA = range(12)      # materiais
VIDRO, SUPERFICIE = 1, 2      # transparentes com reflexo
_L = np.array([-.42, .78, .62], np.float32); LUZ_DIR = _L / np.linalg.norm(_L)
_lr = np.cross(np.array([0, 1, 0], np.float32), LUZ_DIR); _lr /= np.linalg.norm(_lr)
LUZ_R = np.stack([_lr, np.cross(LUZ_DIR, _lr), LUZ_DIR]).astype(np.float32)
LUZ_CENTRO = np.array([0, 1.1, -1.9], np.float32)
SOMBRA_ALC = 3.0


# ------------------------------------------------------------------ malhas
def _suave(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], n)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    return vn[F].astype(np.float32)

def malha(V, F, suave=True):
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int64)
    if suave: return V, F, _suave(V, F)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return V, F, np.repeat(n[:, None], 3, 1).astype(np.float32)

def grade(P, U=None):
    """Superfície a partir de uma grade de pontos (a, b, 3). U (a, b, 2) diz onde cada ponto fica no desenho da pele."""
    P = np.asarray(P, np.float32); a, b = P.shape[:2]
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); q = (i * b + j).ravel()
    F = np.concatenate([np.stack([q, q + b, q + 1], 1), np.stack([q + 1, q + b, q + b + 1], 1)])
    return malha(P.reshape(-1, 3), F) + (() if U is None else (np.asarray(U, np.float32).reshape(-1, 2)[F],))

def esfera(u=26, v=16, quad=1.0):
    """quad<1 deixa a esfera com cara de caixa arredondada."""
    th = np.linspace(0, math.pi, v); ph = np.linspace(0, 2 * math.pi, u + 1)
    s = lambda x: np.sign(x) * np.abs(x) ** quad
    P = np.stack([s(np.sin(th))[:, None] * s(np.cos(ph)), np.repeat(s(np.cos(th))[:, None], u + 1, 1), s(np.sin(th))[:, None] * s(np.sin(ph))], -1)
    V, F = grade(P)[:2]; n = np.sign(V) * np.abs(V) ** ((2 - quad) / quad); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return V, F, n[F].astype(np.float32)

def tubo(pts, raio, lados=10, tampa=True):
    """Tubo ao longo de pontos. raio pode ser número ou lista."""
    pts = np.asarray(pts, np.float32); n = len(pts); r = np.broadcast_to(np.asarray(raio, np.float32), (n,)).copy()
    if tampa:
        a, b = pts[0] - pts[1], pts[-1] - pts[-2]; a /= np.linalg.norm(a) + 1e-9; b /= np.linalg.norm(b) + 1e-9
        ini = [pts[0] + a * r[0] * k for k in (1, .87, .5)]; fim = [pts[-1] + b * r[-1] * k for k in (.5, .87, 1)]
        pts = np.concatenate([ini, pts, fim]); r = np.concatenate([[1e-4, r[0] * .5, r[0] * .87], r, [r[-1] * .87, r[-1] * .5, 1e-4]])
    d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    ref = np.array([0, 0, 1.0]) if abs(d[:, 2]).mean() < .8 else np.array([0, 1.0, 0])
    a = np.cross(d, ref); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; b = np.cross(d, a)
    ph = np.linspace(0, 2 * math.pi, lados + 1)
    P = pts[:, None] + r[:, None, None] * (np.cos(ph)[None, :, None] * a[:, None] + np.sin(ph)[None, :, None] * b[:, None])
    return grade(P)

def torno(perfil, lados=24):
    """Gira um perfil [(raio, y), ...] em volta do eixo Y."""
    p = np.asarray(perfil, np.float32); ph = np.linspace(0, 2 * math.pi, lados + 1)
    return grade(np.stack([p[:, :1] * np.cos(ph), np.repeat(p[:, 1:], lados + 1, 1), p[:, :1] * np.sin(ph)], -1))

def _caixa():
    V = [[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]; F = []
    for a, b, c, d in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]: F += [[a, b, c], [a, c, d]]
    return malha(V, F, False)

CAIXA = _caixa(); ESF = esfera(); ESFP = esfera(10, 7); CUBR = esfera(24, 18, .35)
CIL = torno([(0, .5), (.98, .5), (1, .48), (1, -.48), (.98, -.5), (0, -.5)])

def rot(rx=0, ry=0, rz=0):
    a, b, c = (math.radians(v) for v in (rx, ry, rz)); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    X = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]); Y = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]); Z = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return (Y @ X @ Z).astype(np.float32)


class Cena:
    def __init__(s, base=None): s.op = list(base.op) if base else []; s.tr = list(base.tr) if base else []; s.agua = []; s.t = 0.0
    def grupo(s, pos=(0, 0, 0), giro=(0, 0, 0)): return rot(*giro), np.array(pos, np.float32)
    def add(s, m, pos=(0, 0, 0), giro=(0, 0, 0), esc=(1, 1, 1), cor=(200, 200, 200), alfa=1.0, mat=OPACO, vidro=False, pai=None, so_cpu=False):
        V, F, N = m[:3]; e = np.broadcast_to(np.array(esc, np.float32), (3,)); p = np.array(pos, np.float32); k = len(F)
        if giro == (0, 0, 0): v = V * e + p; n = N / e
        else: R = rot(*giro); v = (V * e) @ R.T + p; n = (N / e) @ R.T
        if pai is not None: v = v @ pai[0].T + pai[1]; n = n @ pai[0].T
        t = (v[F].astype(np.float32), n.astype(np.float32), np.broadcast_to(np.array(cor, np.float32), (k, 3)))
        if alfa >= 1: s.op.append(t + (np.full(k, mat, np.uint8), m[3] if len(m) > 3 else 0))
        else: s.tr.append(t + (np.full(k, alfa, np.float32), np.full(k, vidro, np.uint8)) + ((0, 0) if so_cpu else ()))
    def fechar(s, nome):
        """Junta tudo num bloco só, com nome: o bloco vai para a placa uma vez e serve para todos os quadros."""
        if s.op: s.op = [tuple(np.concatenate([o[i] for o in s.op]) for i in range(4)) + (np.concatenate([np.broadcast_to(np.asarray(o[4], np.float32), (len(o[0]), 3, 2)) for o in s.op]), nome)]
        return s


class Camera:
    def __init__(s, olho, alvo, fov=40, inclina=0):
        s.olho = np.array(olho, np.float32); f = np.array(alvo, np.float32) - s.olho; f /= np.linalg.norm(f)
        r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
        if inclina: c, k = math.cos(math.radians(inclina)), math.sin(math.radians(inclina)); r, u = r * c + u * k, u * c - r * k
        s.R = np.stack([r, u, -f]).astype(np.float32); s.fy = 1 / math.tan(math.radians(fov / 2)); s.fx = s.fy * ALT / LARG
    def ver(s, P): return (P - s.olho) @ s.R.T


def renderizar(cena, cam, escala=1.0, fundo=(214, 200, 176)):
    """escala=1 dá 1080x1920 com bordas suavizadas; escala menor é para a prévia. Desenha na placa de vídeo; sem ela, no processador."""
    w, h = int(LARG * escala) // 2 * 2, int(ALT * escala) // 2 * 2; luz = (LUZ_R, LUZ_CENTRO, SOMBRA_ALC); p = placa.abrir()
    if p:
        try: return p.renderizar(cena, cam, w, h, fundo, luz)
        except Exception as e: print('A placa de vídeo falhou, sigo no processador:', e, file=sys.stderr); placa.desistir()
    import processador
    return processador.renderizar(cena, cam, w, h, fundo, luz)
