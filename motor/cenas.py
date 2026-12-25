# -*- coding: utf-8 -*-
"""Lê o cenas.json, confere os erros e desenha cada quadro (cena 3D + letreiros + legenda)."""
import json, math, os, re, unicodedata
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from pecas import *

FONTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'letras', 'Montserrat-ExtraBold.ttf')
CENARIOS = ['aquario', 'aquario_grande', 'bola', 'copo', 'comparar', 'sala', 'loja']
CAMERAS = ['perto', 'media', 'aberta', 'superficie', 'fundo', 'filtro']
MOVIMENTOS = ['aproxima', 'afasta', 'esquerda', 'direita', 'parada']
ACOES = ['nadar', 'parado', 'superficie', 'fundo', 'crescer', 'comer', 'fugir', 'doente', 'inchar', 'pular']
TAMANHOS = {'mini': .15, 'pequeno': .21, 'medio': .32, 'grande': .43}
HUMORES = ['feliz', 'triste', 'bravo', 'bocao']
POSES = ['parado', 'acenar', 'apontar', 'duvida', 'comemorar', 'pensar', 'negar', 'explicar']
CARAS = ['feliz', 'triste', 'bravo', 'surpreso']
ELEMENTOS = ['bolhas', 'racao', 'sujeira', 'coco', 'bacterias_boas', 'bacterias_ruins', 'ninho', 'ninho_desmancha', 'ovos', 'coracoes', 'termometro_quente', 'termometro_frio',
             'aquecedor', 'regua', 'relogio', 'calendario', 'teste_ruim', 'teste_bom', 'moedas', 'balde', 'filtro_forte', 'sem_filtro', 'sem_plantas', 'tampa']
CORES = {'vermelho': (226, 48, 52), 'verde': (38, 170, 84), 'azul': (32, 124, 240), 'roxo': (140, 80, 210), 'laranja': (245, 130, 30)}
CAMPOS = {'fala': None, 'cenario': CENARIOS, 'camera': CAMERAS, 'movimento': MOVIMENTOS, 'agua': list(AGUA), 'agua_vira': list(AGUA), 'peixes': None, 'apresentador': POSES, 'cara': CARAS, 'elementos': None,
          'placas': None, 'titulo': None, 'letreiro': None, 'destaque': None, 'inscreva': None, 'comente': None, 'inicio': None, 'capitulo': None}
AMARELO, NEGRO = (255, 214, 10), (0, 0, 0)

def norm(s): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
def palavras(s): return [p for p in s.split() if norm(p)]

def carregar(pasta):
    arq = os.path.join(pasta, 'cenas.json')
    if not os.path.exists(arq): raise SystemExit(f'Não achei o arquivo {arq}.')
    try: d = json.load(open(arq, encoding='utf-8-sig'))
    except json.JSONDecodeError as e: raise SystemExit(f'O cenas.json tem um erro de escrita na linha {e.lineno}, coluna {e.colno}: {e.msg}. Confira vírgulas e aspas.')
    er = validar(d, pasta)
    if er: raise SystemExit('O cenas.json tem ' + str(len(er)) + ' erro(s):\n- ' + '\n- '.join(er))
    return d

def validar(d, pasta=None):
    er = []; cs = d.get('cenas') if isinstance(d, dict) else None
    if not isinstance(cs, list) or not cs: return ['falta a lista "cenas"']
    def op(n, campo, v, lista):
        if not isinstance(v, str) or v not in lista: er.append(f'cena {n}: "{campo}" não aceita {v!r}. Use um destes: ' + ', '.join(lista))
    def quando(n, x, c, campo):
        if x.get('quando') and norm(str(x['quando'])) not in [norm(p) for p in palavras(c.get('fala', ''))]: er.append(f'cena {n}: "quando" em {campo} é {x["quando"]!r}, mas essa palavra não está na fala')
    if d.get('formato', 'short') not in ('short', 'longo'): er.append('"formato" precisa ser "short" (vertical) ou "longo" (horizontal)')
    for n, c in enumerate(cs, 1):
        if not isinstance(c, dict): er.append(f'cena {n}: precisa estar entre chaves {{ }}'); continue
        if not isinstance(c.get('fala'), str) or not palavras(c['fala']): er.append(f'cena {n}: falta a "fala"'); continue
        for k, v in c.items():
            if k not in CAMPOS: er.append(f'cena {n}: campo desconhecido "{k}". Campos aceitos: ' + ', '.join(CAMPOS))
            elif CAMPOS[k]: op(n, k, v, CAMPOS[k])
        for e in c.get('elementos', []): op(n, 'elementos', e, ELEMENTOS)
        if len(c.get('peixes', [])) > 4: er.append(f'cena {n}: no máximo 4 peixes')
        for p in c.get('peixes', []):
            if not isinstance(p, dict): er.append(f'cena {n}: cada peixe é assim: {{"tipo": "betta", "acao": "nadar"}}'); continue
            for k, v in p.items():
                l = {'tipo': BICHOS, 'acao': ACOES, 'tamanho': list(TAMANHOS), 'humor': HUMORES}.get(k)
                if l: op(n, 'peixes.' + k, v, l)
                else: er.append(f'cena {n}: peixe não tem o campo "{k}". Use tipo, acao, tamanho, humor')
            if 'tipo' not in p: er.append(f'cena {n}: falta o "tipo" do peixe')
        if len(c.get('placas', [])) > 2: er.append(f'cena {n}: no máximo 2 placas')
        for p in c.get('placas', []):
            if not isinstance(p, dict) or not isinstance(p.get('texto'), str): er.append(f'cena {n}: cada placa é assim: {{"texto": "FILTRO", "cor": "verde"}}'); continue
            if len(p['texto']) > 24: er.append(f'cena {n}: placa {p["texto"]!r} tem mais de 24 letras')
            op(n, 'placas.cor', p.get('cor', 'azul'), list(CORES)); quando(n, p, c, 'placas')
        for k, mx in (('letreiro', 16), ('titulo', 34), ('capitulo', 34)):
            v = c.get(k)
            if isinstance(v, dict): quando(n, v, c, k); v = v.get('texto')
            if v is not None and (not isinstance(v, str) or len(v) > mx): er.append(f'cena {n}: "{k}" precisa ser texto com até {mx} letras')
        for w in c.get('destaque', []):
            if norm(str(w)) not in [norm(p) for p in palavras(c['fala'])]: er.append(f'cena {n}: a palavra em destaque {w!r} não está na fala')
        if c.get('comente') and not d.get('palavra_comentario'): er.append(f'cena {n}: usa "comente", mas falta "palavra_comentario" no começo do arquivo')
        if 'inicio' in c and not isinstance(c['inicio'], (int, float)): er.append(f'cena {n}: "inicio" precisa ser um número em segundos')
        if c.get('cenario') in ('sala',) and c.get('camera') in ('perto', 'superficie', 'fundo', 'filtro'): er.append(f'cena {n}: no cenário sala use camera "media" ou "aberta"')
    arq = os.path.join(pasta, 'roteiro.txt') if pasta else ''
    if not er and os.path.exists(arq):
        a = [norm(p) for p in palavras(re.sub(r'(?m)^\s*#.*$', '', open(arq, encoding='utf-8-sig').read()))]; b = [norm(p) for c in cs for p in palavras(c['fala'])]
        for i in range(max(len(a), len(b))):
            x, y = (a[i] if i < len(a) else '(fim)'), (b[i] if i < len(b) else '(fim)')
            if x != y: er.append(f'as falas não batem com o roteiro.txt na palavra {i + 1}: o roteiro tem "{x}" e as cenas têm "{y}"'); break
    return er

# ------------------------------------------------------------------ montagem 3D
Z = FUNDO_Z
def montar(c, i, t, D):
    k = suave(t / max(D, .01)); cen = c.get('cenario', 'aquario'); el = set(c.get('elementos', [])); ag, ag2 = c.get('agua', 'limpa'), c.get('agua_vira')
    s = Cena(base('loja' if cen == 'loja' else 'sala')); cam = c.get('camera') or ('aberta' if c.get('apresentador') or cen in ('comparar', 'loja', 'aquario_grande') else 'media')
    marcas = []; cx, w, esc, y0 = 0, 1.25, 1.0, TOPO; h = .62
    if cen in ('aquario', 'aquario_grande', 'sala'):
        if cen == 'aquario_grande': w, h = 1.75, .74
        sup = aquario(s, t, w=w, h=h, agua=ag, agua2=ag2, k=k, filtro='sem_filtro' not in el, plantas='sem_plantas' not in el, tampa='tampa' in el, fluxo='filtro_forte' in el, nivel=.80 if 'tampa' in el or el & {'ninho', 'ninho_desmancha'} else .88); chao = TOPO + .10
    elif cen == 'bola': sup = bola(s, t, agua=ag, agua2=ag2, k=k); w, esc, chao = .46, .72, TOPO + .10
    elif cen == 'copo': sup = copo(s, t, agua=ag, agua2=ag2, k=k); w, esc, chao = .24, .62, TOPO + .06
    elif cen == 'comparar':
        sb = bola(s, t, cx=-.60, r=.25, agua=ag if ag != 'limpa' else 'suja'); sup = aquario(s, t, cx=.36, w=1.0, h=.62); cx, w, esc, chao = .30, .8, .85, TOPO + .1
        marcas = [((-.60, TOPO + .74, Z), 0), ((.36, TOPO + .86, Z), 1)]
    else:
        sup = copo(s, t, r=.22, h=.44, agua=ag, agua2=ag2, k=k); w, esc, chao = .24, .68, TOPO + .06
        for j in range(8):
            x, y = -.96 + (j % 4) * .64, (1.44, 1.95)[j // 4]; copo(s, t, cx=x, r=.12, h=.26, z=-2.68, y0=y)
            peixe(s, ('betta', 'betta_vermelho')[j % 2], (x + .02, y + .11, -2.68), t, .15, 20 if j % 3 else 160, humor='triste', fase=j * .3)
    ps = c.get('peixes', []); foco_p = None; meio = (sup + chao) / 2 + .02
    if cen == 'comparar' and ps: peixe(s, ps[0]['tipo'], (-.60, TOPO + .20, Z), t, .21, 25, humor='triste', desbota=.35)
    for j, p in enumerate(ps):
        L = TAMANHOS[p.get('tamanho', 'medio')] * esc * (.8 if len(ps) > 2 else 1); ac = p.get('acao', 'nadar'); hu = p.get('humor', 'feliz'); n = len(ps); tp = p['tipo']
        sp = 0 if n == 1 else (j / (n - 1) - .5) * w * .62; x, y, z = cx + sp, meio + (0 if n < 3 else (.09 if j % 2 else -.07)) + .015 * sen(t * 2.4 + j), Z + (.06 if j % 2 else -.02)
        am = max(0, w * .5 - L * .75) * (.55 if n == 1 else .2); lado = 1 if (i + j) % 2 == 0 else -1; g = 18 if lado > 0 else 162; inc = tom = 0; inf = 1; des = 0
        if ac == 'nadar': x += lado * mix(-am, am, k)
        elif ac == 'superficie': y = sup - L * .24; inc = 26
        elif ac == 'fundo': y = chao + L * .30
        elif ac == 'crescer': L *= mix(.45, 1.25, k)
        elif ac == 'comer': y = mix(meio, sup - L * .28, k); inc = 20; hu = 'bocao' if t * 4 % 1 < .5 else hu
        elif ac == 'fugir': x += lado * mix(-am, am * 1.4, suave(t / .5)); hu = 'triste' if hu == 'feliz' else hu
        elif ac == 'doente': tom = mix(8, 38, k); inc = -14; y = mix(meio, chao + L * .32, k); hu = 'triste'; des = .55
        elif ac == 'inchar': inf = mix(1, 1.5, k)
        elif ac == 'pular': y = sup + L * .2 + .20 * sen(min(1, t / max(D, .6)) * 3.14); inc = mix(45, -40, k)
        if tp == 'caramujo': y = chao + L * .27
        peixe(s, tp, (x, y, z), t, L, g + 6 * sen(t * 1.5 + j), inc, tom, hu, inf, des, j * .37)
        if j == 0: foco_p = (x, y, z)
    fz = Z + .29; lat = min(.46 if LONGO and cam != 'perto' else .26 if cam == 'media' else .42 if cam == 'aberta' else .19, w * .45); vz = .06 if cen in ('bola', 'copo', 'loja') else 0
    if 'bolhas' in el: bolhas(s, t, cx + w * .15, chao, sup, Z, 12, w * .5)
    if 'racao' in el: cair(s, t, cx, sup + .02, chao, Z, (226, 104, 40), 20, w * .55)
    if 'sujeira' in el: cair(s, t, cx, sup, chao, Z, (110, 88, 50), 34, w * .85, 7, .011, .12)
    if 'coco' in el: cair(s, t, (foco_p or (cx, 0, 0))[0] - .1, (foco_p or (0, meio, 0))[1] - .05, chao, Z + .08, (96, 60, 34), 7, .10, 5, .015, .5)
    for nm, ruim in (('bacterias_boas', False), ('bacterias_ruins', True)):
        if nm in el:
            m = 6 if w > .6 else 3
            for j in range(m): bacteria(s, (cx + (j / (m - 1) - .5) * w * .72, chao + .08 + .07 * (j % 2) + (.18 if ruim else 0), Z + .14 - vz), t, .05 * min(1, .75 + esc * .3), j, ruim)
    nx = cx + w * .16
    if 'ninho' in el: ninho(s, t, nx, sup, Z + .05)
    if 'ninho_desmancha' in el: ninho(s, t, nx, sup, Z + .05, int(mix(40, 10, k)), k)
    if 'ovos' in el: ovos(s, t, nx, sup - .015, Z + .05)
    if 'coracoes' in el: coracoes(s, t, *(foco_p or (cx, meio, Z))[:2], Z + .20)
    if 'termometro_quente' in el: termometro(s, t, cx + lat, meio + .1, fz, mix(.4, .9, k))
    if 'termometro_frio' in el: termometro(s, t, cx + lat, meio + .1, fz, mix(.5, .12, k))
    if 'aquecedor' in el: aquecedor(s, t, cx - lat, meio, Z + .05)
    if 'regua' in el: regua(s, t, cx + lat, TOPO + .02, fz)
    if 'relogio' in el: relogio(s, t, cx + lat * .9, sup + .10, fz, .115)
    if 'calendario' in el: calendario(s, t, cx - lat * .9, sup + (-.01 if LONGO else .14), fz, .135)
    if 'teste_ruim' in el: teste(s, t, cx - lat * .9, meio, fz)
    if 'teste_bom' in el: teste(s, t, cx - lat * .9, meio, fz, ruim=False)
    if 'moedas' in el: moedas(s, t, cx + (w * .5 + .16 if w < .5 else lat * .7), TOPO + .02, fz - .08)
    if 'balde' in el: balde(s, t, cx - w * .1, sup, Z)
    # câmera
    alvo = np.array((cx if cen != 'comparar' else -.05, meio, Z), np.float32); d = {'perto': 1.75, 'media': 2.45, 'aberta': 3.5}.get(cam, 1.9)
    if cen in ('bola', 'copo'): d = {'perto': 1.45, 'media': 1.8, 'aberta': 2.8}.get(cam, 1.5); alvo[1] = TOPO + .24
    if cen == 'aquario_grande' and cam == 'aberta': d = 4.8
    if cen == 'comparar': d = 4.7; alvo[1] = TOPO + .34
    if cen == 'loja': d = {'aberta': 4.6, 'media': 3.2}.get(cam, 1.9); alvo[1] = {'aberta': 1.5, 'media': 1.3}.get(cam, 1.15)
    if cam == 'perto' and foco_p and cen != 'comparar': alvo[0] = mix(cx, foco_p[0], .8); alvo[1] = mix(meio, foco_p[1], .7)
    if cam == 'superficie': alvo[:] = (nx * .7 + cx * .3, sup - .05, Z)
    if cam == 'fundo': alvo[1] = chao + .08
    if cam == 'filtro': alvo[:] = (cx + w * .5 - .30, sup + .02, Z); d = 2.0
    alt = .55 if cam == 'superficie' else .28; ap = c.get('apresentador')
    if ap:
        if cen == 'sala': apresentador(s, t, (0, 0, -.95), ap, 0, c.get('cara', 'feliz')); alvo[:] = (0, 1.32 if cam == 'aberta' else 1.56, -.95); d = 4.0 if cam == 'aberta' else 2.9; alt = .1
        else: apresentador(s, t, (cx + w * .5 + .14, 0, -1.55), ap, -16, c.get('cara', 'feliz')); alvo[:] = (cx + w * .22, 1.24, -1.9); d = {'perto': 3.3, 'media': 4.0}.get(cam, 4.6); alt = .25
    if LONGO:
        d *= .80 if ap and cen == 'sala' else .74 if ap or cen == 'loja' else .66; alvo[0] -= .10 * 1.294 * d   # assunto à direita, textos à esquerda
    mv = c.get('movimento') or MOVIMENTOS[i % 4]; q = k; d *= {'aproxima': mix(1.10, .97, q), 'afasta': mix(.96, 1.10, q)}.get(mv, 1.02); lx = {'esquerda': mix(.16, -.16, q), 'direita': mix(-.16, .16, q), 'aproxima': .06, 'afasta': -.06}.get(mv, 0) * d
    d *= 1 + .07 * max(0, 1 - t / .16)
    alvo[1] -= d * .364 * (.14 if LONGO else .10)          # deixa o assunto um pouco acima do meio, longe da legenda
    v = np.array((lx, alt * d * .5, d), np.float32); v *= d / np.linalg.norm(v)
    return s, Camera(alvo + v, alvo, 40), marcas

# ------------------------------------------------------------------ letreiros e legenda
@lru_cache(maxsize=256)
def fonte(n): return ImageFont.truetype(FONTE, max(8, int(n)))
def caber(txt, n, mx):
    while fonte(n).getlength(txt) > mx and n > 26: n -= 2
    return n
def salto(k): return 1 + .28 * max(0, 1 - k / .16)

@lru_cache(maxsize=64)
def _explosao(txt, n):
    n = caber(txt, n, 700); f = fonte(n); tw = f.getlength(txt); rx, ry = tw * .66 + 70, n * .85 + 62; L = Image.new('RGBA', (int(rx * 2 + 40), int(ry * 2 + 40)), (0, 0, 0, 0)); d = ImageDraw.Draw(L); X, Y = L.width / 2, L.height / 2
    p = [(X + rx * (1 if a % 2 == 0 else .82) * math.cos(a * math.pi / 13), Y + ry * (1 if a % 2 == 0 else .76) * math.sin(a * math.pi / 13)) for a in range(26)]
    d.polygon([(a + 8, b + 10) for a, b in p], fill=(0, 0, 0, 90)); d.polygon(p, fill=AMARELO); d.line(p + p[:2], fill=NEGRO, width=8, joint='curve'); d.text((X, Y), txt, font=f, fill=(220, 24, 30), anchor='mm', stroke_width=5, stroke_fill=BRANCO)
    return L.rotate(5, expand=True, resample=Image.BICUBIC)

def itens(c, d, tp):
    """Letreiros da cena com o momento de cada um. tp = {palavra normalizada: segundo dentro da cena}."""
    o = [('capitulo', c['capitulo'].upper(), 0, None)] if c.get('capitulo') else []; T = lambda x, p=.08: max(0, tp.get(norm(str(x.get('quando') or '')), p)) if isinstance(x, dict) else p
    if c.get('comente'): o.append(('comente', d['palavra_comentario'].upper(), T({'quando': 'comenta'}), None))
    for k in ('titulo', 'letreiro'):
        if c.get(k): x = c[k]; o.append((k, (x['texto'] if isinstance(x, dict) else x).upper(), T(x), None))
    for j, p in enumerate(c.get('placas', [])): o.append(('placa', p['texto'].upper(), T(p, .12 + j * .4), p.get('cor', 'azul')))
    if c.get('inscreva'): o.append(('inscreva', 'INSCREVA-SE', tp.get('inscreve', .1), None))
    return o

def sobrepor(im, its, t, cam, marcas):
    d = ImageDraw.Draw(im); y = 70 if LONGO else 215; CX = 480 if LONGO else 540; MX = 800 if LONGO else 940
    for tipo, txt, t0, cor in its:
        k = t - t0; s = salto(k); v = k >= 0
        if tipo == 'capitulo':
            if k < 2.6:
                e = suave(k / .3) * (1 - suave((k - 2.3) / .3)); n = caber(txt, 92, 1500 if LONGO else 900); w = fonte(n).getlength(txt) + 150; x0 = LARG / 2 - w / 2 * e; Y = ALT * (.62 if LONGO else .50)
                if e > .05: d.rounded_rectangle([x0, Y - 88, LARG - x0, Y + 88], 30, fill=(16, 24, 44), outline=AMARELO, width=8)
                if e > .9: d.text((LARG / 2, Y), txt, font=fonte(n), fill=BRANCO, anchor='mm')
        elif tipo == 'comente':
            if v:
                d.text((CX, y + 45), 'COMENTE', font=fonte(70 * s), fill=BRANCO, anchor='mm', stroke_width=10, stroke_fill=NEGRO); n = caber('“' + txt + '”', 118, MX); d.text((CX, y + 145), '“' + txt + '”', font=fonte(n * s), fill=AMARELO, anchor='mm', stroke_width=12, stroke_fill=NEGRO)
            y += 235
        elif tipo == 'titulo':
            n = caber(txt, 78, MX)
            if v: d.text((CX, y + 45), txt, font=fonte(n * s), fill=AMARELO, anchor='mm', stroke_width=10, stroke_fill=NEGRO)
            y += 110
        elif tipo == 'letreiro':
            L = _explosao(txt, 104)
            if v: M = L if s < 1.01 else L.resize((int(L.width * s), int(L.height * s)), Image.BILINEAR); im.paste(M, (int(CX - M.width / 2), int(y + L.height / 2 - M.height / 2)), M)
            y += L.height + 14
        elif tipo == 'placa':
            n = caber(txt, 50, 700); f = fonte(n * s); w = f.getlength(txt) + 104; h = 92 * s; x = CX; Y = y + 50
            if v: d.rounded_rectangle([x - w / 2, Y - h / 2, x + w / 2, Y + h / 2], h / 2, fill=BRANCO, outline=CORES[cor], width=7); d.ellipse([x - w / 2 + 28, Y - 12, x - w / 2 + 52, Y + 12], fill=CORES[cor]); d.text((x + 18, Y), txt, font=f, fill=(20, 24, 40), anchor='mm')
            y += 112
        elif v:
            Y = 800 if LONGO else 1420; w, h = 620 * s, 132 * s; d.rounded_rectangle([CX - w / 2, Y - h / 2, CX + w / 2, Y + h / 2], h / 2, fill=(228, 24, 36), outline=BRANCO, width=7); d.text((CX - 40, Y), txt, font=fonte(58 * s), fill=BRANCO, anchor='mm')
            a = .35 * math.sin(k * 26) * max(0, 1 - k / 1.2); X = CX + w / 2 - 76; R = lambda px, py: (X + px * math.cos(a) - py * math.sin(a), Y - 26 + px * math.sin(a) + py * math.cos(a))
            d.polygon([R(*p) for p in [(-28, 42), (-21, 32), (-20, 12), (-12, -2), (0, -6), (12, -2), (20, 12), (21, 32), (28, 42)]], fill=BRANCO); e = R(0, 48); d.ellipse([e[0] - 8, e[1] - 8, e[0] + 8, e[1] + 8], fill=BRANCO)
    for p, bom in marcas:
        q = cam.ver(np.array([p], np.float32))[0]; X = (q[0] / -q[2] * cam.fx + 1) * LARG / 2; Y = (1 - q[1] / -q[2] * cam.fy) * ALT / 2; r = 58 * salto(t - .1)
        d.ellipse([X - r, Y - r, X + r, Y + r], fill=CORES['verde' if bom else 'vermelho'], outline=BRANCO, width=7)
        if bom: d.line([(X - 26, Y + 2), (X - 6, Y + 22), (X + 28, Y - 20)], fill=BRANCO, width=14, joint='curve')
        else: d.line([(X - 22, Y - 22), (X + 22, Y + 22)], fill=BRANCO, width=14); d.line([(X + 22, Y - 22), (X - 22, Y + 22)], fill=BRANCO, width=14)

class Filme:
    def __init__(s, d, linha):
        """linha = {'duracao', 'palavras': [{'p','s','e'}]} vindo da sincronia."""
        s.d, s.pal, s.dur = d, linha['palavras'], linha['duracao']; s.ini = []; s.its = []; s.dest = set(); n = 0; faixa = []
        for c in d['cenas']: m = len(palavras(c['fala'])); faixa.append((n, n + m)); n += m
        for i, (a, b) in enumerate(faixa): s.ini.append(0.0 if i == 0 else max(0, s.pal[a]['s'] - .04))
        for i, (c, (a, b)) in enumerate(zip(d['cenas'], faixa)):
            tp = {}
            for j in range(a, b):
                w = norm(s.pal[j]['p']); tp.setdefault(w, s.pal[j]['s'] - s.ini[i])
                if w in [norm(str(x)) for x in c.get('destaque', [])]: s.dest.add(j)
            s.its.append(itens(c, d, tp))
        s.fim = s.ini[1:] + [s.dur]
    def cena_em(s, T):
        i = 0
        while i + 1 < len(s.ini) and s.ini[i + 1] <= T + 1e-6: i += 1
        return i
    def legenda_longa(s, im, T):
        """Vídeo horizontal: grupos curtos no rodapé, com a palavra falada em amarelo."""
        if not hasattr(s, 'grupos'):
            s.grupos = []; g = []; cortes = {next((j for j, w in enumerate(s.pal) if w['s'] - .04 >= a - 1e-6), 0) for a in s.ini}
            for j, w in enumerate(s.pal):
                if g and (j in cortes or len(g) >= 5 or sum(len(s.pal[q]['p']) for q in g) > 24): s.grupos.append(g); g = []
                g.append(j)
                if w['p'][-1] in '.!?:;': s.grupos.append(g); g = []
            if g: s.grupos.append(g)
        for q, g in enumerate(s.grupos):
            f = s.pal[s.grupos[q + 1][0]]['s'] if q + 1 < len(s.grupos) else s.dur
            if s.pal[g[0]]['s'] <= T < min(f, s.pal[g[-1]]['e'] + .4):
                ps = [s.pal[j]['p'].strip(';:"“”()') for j in g]; F = fonte(62); esp = F.getlength(' '); W = sum(F.getlength(p) for p in ps) + esp * (len(ps) - 1); x = LARG / 2 - W / 2; d = ImageDraw.Draw(im); at = max([j for j in g if s.pal[j]['s'] <= T] or [g[0]])
                for j, p in zip(g, ps): d.text((x, 975), p, font=F, fill=AMARELO if j == at else BRANCO, anchor='lm', stroke_width=8, stroke_fill=NEGRO); x += F.getlength(p) + esp
                return
    def quadro(s, T, escala=1.0, legenda=True):
        i = s.cena_em(T); t = T - s.ini[i]; cena, cam, marcas = montar(s.d['cenas'][i], i, t, s.fim[i] - s.ini[i]); im = renderizar(cena, cam, escala)
        if escala != 1: im = im.resize((LARG, ALT), Image.BILINEAR)
        sobrepor(im, s.its[i], t, cam, marcas)
        if legenda and LONGO: s.legenda_longa(im, T)
        elif legenda:
            for j, w in enumerate(s.pal):
                f = s.pal[j + 1]['s'] if j + 1 < len(s.pal) else s.dur
                if w['s'] <= T < min(f, w['e'] + .25):
                    x = w['p'].strip('.,:;"“”()'); n = caber(x, 98, 900); ImageDraw.Draw(im).text((540, 1200), x, font=fonte(n * (1 + .12 * max(0, 1 - (T - w['s']) / .08))), fill=AMARELO if j in s.dest else BRANCO, anchor='mm', stroke_width=11, stroke_fill=NEGRO); break
        return im
