# -*- coding: utf-8 -*-
"""Desenha as cenas só com o processador. É o plano B, para computador sem placa de vídeo que sirva."""
import math

import numpy as np
from numba import njit
from PIL import Image

SOMBRA_N = 1400
IGUAL = np.array([0, 1, 2, 3, 2, 0, 0, 0, 0, 0, 0, 0], np.uint8)    # materiais novos -> os que este desenhista conhece


@njit(cache=True, fastmath=True, inline='always')
def _faixa(x0, y0, x1, y1, x2, y2, inv, py, ax, bx):
    """Trecho da linha que fica dentro do triângulo (evita testar pixel por pixel)."""
    lo, hi = float(ax), float(bx)
    for a, b in ((( x1 * (y2 - py) - (y1 - py) * x2) * inv, (y1 - y2) * inv), ((x2 * (y0 - py) - (y2 - py) * x0) * inv, (y2 - y0) * inv), ((x0 * (y1 - py) - (y0 - py) * x1) * inv, (y0 - y1) * inv)):
        if b > 1e-9: lo = max(lo, -a / b - 1.5)
        elif b < -1e-9: hi = min(hi, -a / b + 1.5)
        elif a < -1e-6: return 1, 0
    return int(lo), int(hi)


@njit(cache=True, fastmath=True)
def _opaco(T, N, C, M, zb, gn, gc, gm):
    H, W = zb.shape
    for t in range(T.shape[0]):
        x0, y0, z0 = T[t, 0]; x1, y1, z1 = T[t, 1]; x2, y2, z2 = T[t, 2]
        ar = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if abs(ar) < 1e-6: continue
        ax = max(int(min(x0, x1, x2)), 0); bx = min(int(max(x0, x1, x2)) + 1, W - 1)
        ay = max(int(min(y0, y1, y2)), 0); by = min(int(max(y0, y1, y2)) + 1, H - 1)
        inv = 1.0 / ar
        for y in range(ay, by + 1):
            py = y + .5
            lo, hi = _faixa(x0, y0, x1, y1, x2, y2, inv, py, ax, bx)
            for x in range(lo, hi + 1):
                px = x + .5
                w0 = ((x1 - px) * (y2 - py) - (y1 - py) * (x2 - px)) * inv
                w1 = ((x2 - px) * (y0 - py) - (y2 - py) * (x0 - px)) * inv
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z <= zb[y, x]: continue
                zb[y, x] = z; gm[y, x] = M[t]
                for k in range(3):
                    gn[y, x, k] = w0 * N[t, 0, k] + w1 * N[t, 1, k] + w2 * N[t, 2, k]
                    gc[y, x, k] = C[t, k]


@njit(cache=True, fastmath=True)
def _mapa_sombra(T, sm):
    n = sm.shape[0]
    for t in range(T.shape[0]):
        x0, y0, z0 = T[t, 0]; x1, y1, z1 = T[t, 1]; x2, y2, z2 = T[t, 2]
        ar = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if abs(ar) < 1e-6: continue
        ax = max(int(min(x0, x1, x2)), 0); bx = min(int(max(x0, x1, x2)) + 1, n - 1)
        ay = max(int(min(y0, y1, y2)), 0); by = min(int(max(y0, y1, y2)) + 1, n - 1)
        inv = 1.0 / ar
        for y in range(ay, by + 1):
            lo, hi = _faixa(x0, y0, x1, y1, x2, y2, inv, float(y), ax, bx)
            for x in range(lo, hi + 1):
                w0 = ((x1 - x) * (y2 - y) - (y1 - y) * (x2 - x)) * inv
                w1 = ((x2 - x) * (y0 - y) - (y2 - y) * (x0 - x)) * inv
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z > sm[y, x]: sm[y, x] = z


@njit(cache=True, fastmath=True)
def _sombrear(img, zb, gn, gc, gm, sm, eye, R, fx, fy, LR, LC, alc):
    H, W = zb.shape; n = sm.shape[0]; esc = n / (2 * alc)
    for y in range(H):
        for x in range(W):
            if zb[y, x] <= 0: continue
            d = 1.0 / zb[y, x]
            vx = ((x + .5) / W * 2 - 1) * d / fx; vy = (1 - (y + .5) / H * 2) * d / fy; vz = -d
            m = gm[y, x]
            r, g, b = gc[y, x, 0], gc[y, x, 1], gc[y, x, 2]
            if m == 3:
                img[y, x, 0] = r; img[y, x, 1] = g; img[y, x, 2] = b; continue
            rx = R[0, 0] * vx + R[1, 0] * vy + R[2, 0] * vz
            ry = R[0, 1] * vx + R[1, 1] * vy + R[2, 1] * vz
            rz = R[0, 2] * vx + R[1, 2] * vy + R[2, 2] * vz
            px, py, pz = rx + eye[0], ry + eye[1], rz + eye[2]
            nx, ny, nz = gn[y, x, 0], gn[y, x, 1], gn[y, x, 2]
            l = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx /= l; ny /= l; nz /= l
            if nx * rx + ny * ry + nz * rz > 0: nx = -nx; ny = -ny; nz = -nz
            lam = nx * LR[2, 0] + ny * LR[2, 1] + nz * LR[2, 2]
            qx, qy, qz = px - LC[0] + nx * .022, py - LC[1] + ny * .022, pz - LC[2] + nz * .022
            lx = LR[0, 0] * qx + LR[0, 1] * qy + LR[0, 2] * qz
            ly = LR[1, 0] * qx + LR[1, 1] * qy + LR[1, 2] * qz
            lz = LR[2, 0] * qx + LR[2, 1] * qy + LR[2, 2] * qz
            som = 1.0
            if lam > 0:
                sx = (lx + alc) * esc; sy = (ly + alc) * esc; s = 0.0; lim = lz + .03 + .05 * (1 - lam)
                for j in (-4, 4):                      # 4 cantos: se todos concordam, não precisa olhar o resto
                    for i in (-4, 4):
                        u = int(sx + i); v = int(sy + j)
                        if u < 0 or v < 0 or u >= n or v >= n or sm[v, u] < lim: s += 1
                if s == 4: som = 1.0
                elif s == 0: som = 0.0
                else:
                    s = 0.0
                    for j in range(-2, 3):
                        for i in range(-2, 3):
                            u = int(sx + i * 2.0); v = int(sy + j * 2.0)
                            if u < 0 or v < 0 or u >= n or v >= n or sm[v, u] < lim: s += 1
                    som = s / 25.0
            else: lam = 0.0
            foco = max(0.0, 1 - max(0.0, math.sqrt(lx * lx + ly * ly) - 1.0) / 2.4)
            foco = .55 + .45 * foco * foco * (3 - 2 * foco)
            if m == 1:
                v = math.sin(px * 3 + math.sin(pz * 9 + py * 17) * 1.3 + py * 55 + pz * 38)
                v = 1 + .05 * v; r *= v; g *= v; b *= v
            luz = .52 + .13 * ny + .70 * lam * som * foco
            esp = 0.0
            if m == 2 or m == 1:
                dv = math.sqrt(rx * rx + ry * ry + rz * rz)
                hx, hy, hz = LR[2, 0] - rx / dv, LR[2, 1] - ry / dv, LR[2, 2] - rz / dv
                hl = math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-9
                e = max(0.0, (nx * hx + ny * hy + nz * hz) / hl)
                esp = (90 * e ** 45 if m == 2 else 22 * e ** 18) * som
            img[y, x, 0] = min(255.0, r * luz * 1.03 + esp)
            img[y, x, 1] = min(255.0, g * luz + esp)
            img[y, x, 2] = min(255.0, b * luz * .97 + esp)


@njit(cache=True, fastmath=True)
def _transp(T, Vv, N, C, A, F, zb, img):
    """Vv: posição na câmera por vértice. F=1 liga o efeito de vidro (borda mais visível)."""
    H, W = zb.shape
    for t in range(T.shape[0]):
        x0, y0, z0 = T[t, 0]; x1, y1, z1 = T[t, 1]; x2, y2, z2 = T[t, 2]
        ar = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if abs(ar) < 1e-6: continue
        ax = max(int(min(x0, x1, x2)), 0); bx = min(int(max(x0, x1, x2)) + 1, W - 1)
        ay = max(int(min(y0, y1, y2)), 0); by = min(int(max(y0, y1, y2)) + 1, H - 1)
        inv = 1.0 / ar
        for y in range(ay, by + 1):
            py = y + .5
            lo, hi = _faixa(x0, y0, x1, y1, x2, y2, inv, py, ax, bx)
            for x in range(lo, hi + 1):
                px = x + .5
                w0 = ((x1 - px) * (y2 - py) - (y1 - py) * (x2 - px)) * inv
                w1 = ((x2 - px) * (y0 - py) - (y2 - py) * (x0 - px)) * inv
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 <= 0: continue
                if w0 * z0 + w1 * z1 + w2 * z2 <= zb[y, x]: continue
                a = A[t]
                if F[t]:
                    s = 0.0; ln = 1e-9; lv = 1e-9
                    for k in range(3):
                        nn = w0 * N[t, 0, k] + w1 * N[t, 1, k] + w2 * N[t, 2, k]
                        vv = w0 * Vv[t, 0, k] + w1 * Vv[t, 1, k] + w2 * Vv[t, 2, k]
                        s += nn * vv; ln += nn * nn; lv += vv * vv
                    f = 1 - abs(s) / math.sqrt(ln * lv); a = min(.85, a * (.5 + 5 * f * f * f))
                for k in range(3): img[y, x, k] = img[y, x, k] * (1 - a) + C[t, k] * a


def renderizar(cena, cam, lw, lh, fundo, luz):
    LUZ_R, LUZ_CENTRO, SOMBRA_ALC = luz; W, H = lw * 4 // 3, lh * 4 // 3
    T, N, C, M = (np.concatenate([o[i] for o in cena.op]) for i in range(4)); M = IGUAL[M]
    L = (T - LUZ_CENTRO) @ LUZ_R.T; e = SOMBRA_N / (2 * SOMBRA_ALC)
    S = np.stack([(L[..., 0] + SOMBRA_ALC) * e, (L[..., 1] + SOMBRA_ALC) * e, L[..., 2]], -1).astype(np.float32)
    sm = np.full((SOMBRA_N, SOMBRA_N), -99, np.float32); _mapa_sombra(S, sm)
    def tela(T):
        v = cam.ver(T).astype(np.float32); ok = (v[..., 2] < -.05).all(1); v = v[ok]; z = -v[..., 2]
        return v, ok, np.stack([(v[..., 0] / z * cam.fx + 1) * .5 * W, (1 - v[..., 1] / z * cam.fy) * .5 * H, 1 / z], -1).astype(np.float32)
    zb = np.zeros((H, W), np.float32); gn = np.zeros((H, W, 3), np.float32); gc = np.zeros((H, W, 3), np.float32); gm = np.zeros((H, W), np.uint8)
    _, ok, P = tela(T); _opaco(P, N[ok], C[ok], M[ok], zb, gn, gc, gm)
    img = np.empty((H, W, 3), np.float32); img[:] = fundo
    _sombrear(img, zb, gn, gc, gm, sm, cam.olho, cam.R, np.float32(cam.fx), np.float32(cam.fy), LUZ_R, LUZ_CENTRO, SOMBRA_ALC)
    if cena.tr:
        T, N, C, A, F = (np.concatenate([o[i] for o in cena.tr]) for i in range(5)); F = (F == 1).astype(np.uint8); v, ok, P = tela(T)
        o = np.argsort(v[..., 2].mean(1), kind='stable')
        _transp(P[o], v[o], (N[ok] @ cam.R.T)[o].astype(np.float32), C[ok][o], A[ok][o], F[ok][o], zb, img)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((lw, lh), Image.BICUBIC)
