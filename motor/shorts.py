#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vídeos de aquário em 3D, do roteiro ao vídeo pronto, tudo neste computador.
Uso: python shorts.py COMANDO PASTA

  checar                  vê se está tudo instalado
  novo PASTA              cria a pasta do vídeo
  tudo PASTA [longo]      faz tudo a partir do roteiro.txt: cenas, voz, prévia e vídeo final
  cenas PASTA [longo]     monta o cenas.json a partir do roteiro.txt ("longo" = horizontal, para vídeo de minutos)
  opcoes                  lista tudo o que dá para usar no cenas.json
  validar PASTA           procura erros no cenas.json
  voz PASTA               gera a voz (ou usa o áudio que estiver na pasta) e sincroniza as palavras
  previa PASTA            gera saida/previa.jpg com um quadro de cada cena
  rascunho PASTA          vídeo rápido e em baixa qualidade, com som
  video PASTA             vídeo final em saida/video.mp4
  amostra                 grava uma frase com cada voz, para escolher
"""
import json, multiprocessing as mp, os, shutil, subprocess, sys, time
from pathlib import Path
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
for f in (sys.stdout, sys.stderr):
    try: f.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass

def checar():
    ok = True
    for m, p in (('numpy', 'numpy'), ('numba', 'numba'), ('PIL', 'pillow'), ('supertonic', 'supertonic (voz)'), ('moderngl', 'moderngl (placa de vídeo)')):
        try: __import__(m); print('ok   ', p)
        except ImportError: ok = False; print('FALTA', p)
    try: import audio; audio.ffmpeg(); print('ok    ffmpeg')
    except (SystemExit, ImportError): ok = False; print('FALTA ffmpeg')
    if ok:
        import voz as v; print('ok    vozes baixadas' if v.pronto() else 'aviso as vozes serão baixadas no primeiro uso (cerca de 400 MB)')
    if not ok: raise SystemExit('\nInstale com: pip install -r "' + str(AQUI.parent / 'requirements.txt') + '"')
    print('\nTudo pronto.')

def achar_voz(p):
    a = sorted(x for x in p.iterdir() if x.suffix.lower() in ('.wav', '.mp3', '.m4a', '.ogg'))
    if not a: return None
    if len(a) > 1: raise SystemExit('Tem mais de um áudio na pasta. Deixe só o da voz: ' + ', '.join(x.name for x in a))
    return a[0]

def fazer_voz(p, refazer=True):
    import audio, cenas, sincronia
    d = cenas.carregar(p); s = p / 'saida'; s.mkdir(exist_ok=True); v, j = s / 'voz.wav', s / 'sincronia.json'; bruto = achar_voz(p)
    chave = [bruto.name if bruto else d.get('voz', 'caio'), bruto.stat().st_size if bruto else d.get('pronuncia'), d.get('velocidade', 1.08), [[c['fala'], c.get('inicio')] for c in d['cenas']]]
    if not refazer and j.exists() and v.exists():
        l = json.loads(j.read_text(encoding='utf-8'))
        if l.get('chave') == chave: return d, l
    if bruto: audio.preparar_voz(bruto, v, d.get('velocidade', 1.08)); x, sr = audio.ler(v); l = sincronia.sincronizar(d, x, sr, str(v))
    else:
        import voz as gerador; x, lim = gerador.gerar(d, p); audio.gravar(v, x); x, sr = audio.ler(v); l = sincronia.por_frases(d, x, sr, lim)
    l['chave'] = chave; j.write_text(json.dumps(l, ensure_ascii=False, indent=1), encoding='utf-8')
    f = cenas.Filme(d, l); print(f'Voz pronta: {l["duracao"]:.1f} s. Sincronia por {l["metodo"]}.')
    for i, c in enumerate(d['cenas']):
        D = f.fim[i] - f.ini[i]; n = sum(sincronia.silabas(q) for q in cenas.palavras(c['fala'])); r = n / max(D, .01)
        av = '  <- cena longa, divida em duas' if D > (7 if d.get('formato') == 'longo' else 3.4) else '  <- cena muito curta, junte com a vizinha' if D < .6 else '  <- confira a sincronia aqui' if (r > 12 or r < 2.8) else ''
        print(f'  cena {i + 1:2d}  {f.ini[i]:5.2f} a {f.fim[i]:5.2f} s  {c["fala"][:46]}{av}')
    return d, l

def previa(p):
    import cenas; from PIL import Image, ImageDraw
    d, l = fazer_voz(p, False); f = cenas.Filme(d, l); n = len(d['cenas']); lg = d.get('formato') == 'longo'; col = 5 if lg else 6; W, H = (384, 216) if lg else (270, 480); S = Image.new('RGB', (W * col, (H + 26) * -(-n // col)), (20, 20, 24)); dr = ImageDraw.Draw(S)
    for i in range(n):
        D = f.fim[i] - f.ini[i]; ult = max([x[2] for x in f.its[i]] + [0]); T = f.ini[i] + min(D - .04, max(D * .6, ult + .2)); x, y = (i % col) * W, (i // col) * (H + 26)
        S.paste(f.quadro(T, .4).resize((W, H), Image.BILINEAR), (x, y + 26)); dr.text((x + 6, y + 3), f'cena {i + 1}  ({f.ini[i]:.1f}s)', font=cenas.fonte(16), fill=(255, 255, 255))
    a = p / 'saida' / 'previa.jpg'; S.save(a, quality=88); print('Prévia pronta:', a)

def _parte(a):
    pasta, i0, i1, fps, esc, lado, arq = a; import audio, cenas, placa; from cartao import Cartao; tinha = placa.abrir() is not None; cartao = Cartao(pasta)
    d = cenas.carregar(pasta); f = cenas.Filme(d, json.loads((Path(pasta) / 'saida' / 'sincronia.json').read_text(encoding='utf-8')))
    p = subprocess.Popen([audio.ffmpeg(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{lado[0]}x{lado[1]}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-threads', '1', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', arq], stdin=subprocess.PIPE)
    for n in range(i0, i1):
        im = cartao.por(f.quadro(min(n / fps, f.dur - .001), esc), n / fps); p.stdin.write((im if im.size == tuple(lado) else im.resize(lado)).tobytes())
    p.stdin.close(); p.wait(); return i1 - i0, tinha and placa.abrir() is None

def video(p, fps=30, esc=1.0, nome='video.mp4'):
    import audio, cenas, placa
    d, l = fazer_voz(p, False); lado = (cenas.LARG, cenas.ALT) if esc == 1 else (cenas.LARG // 2, cenas.ALT // 2); fps = 24 if d.get('formato') == 'longo' and fps == 30 else fps; f = cenas.Filme(d, l); s = p / 'saida'; t0 = time.time(); tmp = s / 'partes'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    f.quadro(0, .1)                                  # compila o motor antes de abrir os processos
    N = int(f.dur * fps + .999); q = max(1, min(int(os.environ.get('VULTO_JUNTOS') or (4 if placa.abrir() else 8)), (os.cpu_count() or 2) - (1 if (os.cpu_count() or 2) > 2 else 0))); passo = fps * 3
    tar = [(str(p), a, min(N, a + passo), fps, esc, lado, str(tmp / f'{k:03d}.mp4')) for k, a in enumerate(range(0, N, passo))]; feito = 0
    with mp.get_context('spawn').Pool(q) as pool:
        for n, perdeu in pool.imap_unordered(_parte, tar):
            if perdeu:                               # metade em cada desenhista ficaria com duas aparências
                pool.terminate(); os.environ['VULTO_SEM_PLACA'] = '1'; placa.desistir(); print('A placa de vídeo falhou. Refazendo no processador.', flush=True); return video(p, fps, esc, nome)
            feito += n; g = time.time() - t0; print(f'  {feito * 100 // N:3d}%  faltam cerca de {g / feito * (N - feito):.0f} s', flush=True)
    (tmp / 'lista.txt').write_text(''.join(f"file '{Path(a[-1]).name}'\n" for a in tar)); audio.mixar(s / 'voz.wav', f, s / 'mix.wav', d.get('volume_musica', .16), d.get('musica', 1))
    fora = s / nome; audio.rodar('-f', 'concat', '-safe', '0', '-i', tmp / 'lista.txt', '-i', s / 'mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', fora)
    caps = [(f.ini[i], c['capitulo']) for i, c in enumerate(d['cenas']) if c.get('capitulo')]
    if caps:
        if caps[0][0] > 0: caps.insert(0, (0, 'Começo'))
        print('Capítulos para a descrição do YouTube:\n' + '\n'.join(f'{int(t) // 60}:{int(t) % 60:02d} {n}' for t, n in caps))
    shutil.rmtree(tmp, ignore_errors=True); print(f'Vídeo pronto: {fora}  ({f.dur:.1f} s de vídeo, feito em {time.time() - t0:.0f} s)')
    if d.get('post'):
        t = d['post']; print(f'Legenda do post ({len(t)} letras' + (', PASSOU de 100' if len(t) > 100 and d.get('formato') != 'longo' else '') + '):\n' + t)

def cenas_auto(p, formato, por_cima=False):
    import cenas, diretor
    r, a = p / 'roteiro.txt', p / 'cenas.json'
    if not r.exists(): raise SystemExit(f'Não achei o roteiro.txt em {p}')
    ant = {}
    if a.exists():
        try: ant = json.loads(a.read_text(encoding='utf-8-sig'))
        except ValueError: pass
        shutil.copy(a, p / 'cenas_antigo.json')
    d = diretor.montar(r.read_text(encoding='utf-8-sig'), formato, ant); diretor.escrever(d, a); er = cenas.validar(d, p)
    if er: raise SystemExit('Montei as cenas, mas falta corrigir:\n- ' + '\n- '.join(er))
    n = sum(len(cenas.palavras(c['fala'])) for c in d['cenas']); print(f'cenas.json pronto: {len(d["cenas"])} cenas, {n} palavras, cerca de {n / PPM:.1f} minutos.')

PPM = 172     # palavras por minuto da voz a 1.08x

def main():
    if len(sys.argv) < 2: print(__doc__); return
    c = sys.argv[1]
    if c == 'checar': return checar()
    if c == 'amostra':
        import voz as v, audio
        for n in sys.argv[2:] or v.NOVAS:
            x, _ = v.gerar({'voz': n, 'cenas': [{'fala': f'Oi! Aqui é {n.capitalize()}, uma das vozes do seu canal de aquário. Seu betta pode estar construindo uma casa de bolhas, e você nem percebeu.'}]}, v.CASA); a = v.CASA / f'amostra_{n}.wav'; audio.gravar(a, x); print(n, '->', a)
        return
    if c == 'opcoes':
        import cenas as k
        for n, v in (('cenario', k.CENARIOS), ('camera', k.CAMERAS), ('movimento', k.MOVIMENTOS), ('agua / agua_vira', list(k.AGUA)), ('peixes.tipo', k.BICHOS), ('peixes.acao', k.ACOES), ('peixes.tamanho', list(k.TAMANHOS)), ('peixes.humor', k.HUMORES), ('apresentador', k.POSES), ('cara', k.CARAS), ('elementos', k.ELEMENTOS), ('placas.cor', list(k.CORES))): print(f'{n}: ' + ', '.join(v))
        return
    if len(sys.argv) < 3 or c not in ('novo', 'validar', 'voz', 'previa', 'rascunho', 'video', 'cenas', 'tudo'): print(__doc__); raise SystemExit(1)
    p = Path(sys.argv[2]).expanduser().resolve()
    if c == 'novo': p.mkdir(parents=True, exist_ok=True); print(f'Pasta criada: {p}\nAgora escreva o roteiro.txt nela.'); return
    if not p.is_dir(): raise SystemExit(f'Não achei a pasta {p}')
    longo = 'longo' in sys.argv[3:]
    if not longo and (p / 'cenas.json').exists() and not (c in ('cenas', 'tudo') and 'short' in sys.argv[3:]):
        try: longo = json.loads((p / 'cenas.json').read_text(encoding='utf-8-sig')).get('formato') == 'longo'
        except (ValueError, AttributeError): pass
    os.environ['SHORTS_FORMATO'] = 'longo' if longo else 'short'      # precisa vir antes de carregar o motor
    if c == 'cenas': cenas_auto(p, os.environ['SHORTS_FORMATO'])
    elif c == 'tudo':
        if not (p / 'cenas.json').exists(): cenas_auto(p, os.environ['SHORTS_FORMATO'])
        previa(p); video(p)
    elif c == 'validar': import cenas; d = cenas.carregar(p); print(f'Tudo certo: {len(d["cenas"])} cenas.')
    elif c == 'voz': fazer_voz(p)
    elif c == 'previa': previa(p)
    elif c == 'rascunho': video(p, 12, .34, 'rascunho.mp4')
    else: video(p)

if __name__ == '__main__': mp.freeze_support(); main()
