# -*- coding: utf-8 -*-
"""Gera a narração em português no próprio computador. Não usa site nem chave.
Vozes novas: Supertonic 3 (licença OpenRAIL-M: pode usar em vídeo com monetização, mas é preciso avisar que a voz é de IA)."""
import hashlib, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from cenas import norm, palavras

CASA = Path(os.environ.get('SHORTS_VOZES') or Path.home() / '.shorts-aquario')
ANTIGAS = {'alex': 'caio', 'santa': 'bruno', 'dora': 'livia'}   # nomes das primeiras versões
# nome: (timbre do pacote, ou mistura de dois, e o ajuste que deixa todas no mesmo ritmo)
NOVAS = {'caio': ('M1', 1.015), 'bruno': ('M2', 1.015), 'diego': ('M3', 0.963), 'rafael': ('M4', 1.009), 'heitor': ('M5', 1.073), 'lucas': ('M1+M2', 1.032), 'murilo': ('M3+M4', 0.963),
         'livia': ('F1', 1.027), 'bia': ('F2', 0.963), 'clara': ('F3', 1.16), 'marina': ('F4', 0.963), 'julia': ('F5', 1.09)}
VOZES = NOVAS
SUPER = CASA / 'supertonic-3'; SUPER_URL = 'https://huggingface.co/Supertone/supertonic-3/resolve/main/'; PASSOS = 10; JUNTAS, LINHAS = max(2, min(8, os.cpu_count() or 2)), 1      # frases ao mesmo tempo, e linhas do processador em cada uma
SUPER_ARQS = {'LICENSE': 10_000, 'onnx/tts.json': 5_000, 'onnx/unicode_indexer.json': 200_000, 'onnx/duration_predictor.onnx': 3_600_000, 'onnx/text_encoder.onnx': 36_000_000, 'onnx/vocoder.onnx': 101_000_000, 'onnx/vector_estimator.onnx': 256_000_000,
              **{f'voice_styles/{x}{n}.json': 250_000 for x in 'MF' for n in range(1, 6)}}
# palavras que a voz lê errado -> como escrever para ela falar certo (não muda a legenda)
PRONUNCIA = {'kinguio': 'kínguio', 'kinguios': 'kínguios', 'ph': 'pê agá', 'led': 'lédi', 'co2': 'cê ó dois', 'youtube': 'iutúbi', 'neon': 'neôn', 'guppy': 'gúpi', 'guppys': 'gúpis', 'tetra': 'tétra', 'corydora': 'coridóra', 'corydoras': 'coridóras'}

def baixar():
    for n, mi in SUPER_ARQS.items():
        d = SUPER / n; url = SUPER_URL + n; d.parent.mkdir(parents=True, exist_ok=True)
        if d.exists() and d.stat().st_size > mi: continue
        t = d.with_name(d.name + '.parte'); print(f'Baixando {n} (só na primeira vez)...', flush=True); ult = [-1]
        def anda(b, tam, tot):
            p = min(100, b * tam * 100 // max(tot, 1))
            if p // 20 != ult[0]: ult[0] = p // 20; print(f'  {p}%', flush=True)
        try: urllib.request.urlretrieve(url, t, anda)
        except Exception as e: raise SystemExit(f'Não consegui baixar {n}: {e}\nConfira a internet ou baixe à mão de {url} e coloque em {d.parent}')
        if t.stat().st_size < mi: raise SystemExit(f'O download de {n} veio incompleto. Rode de novo.')
        t.replace(d)

def pronto(): return all((SUPER / n).exists() for n in SUPER_ARQS)

def falar_nova():
    try: from supertonic import TTS; from supertonic.core import Style
    except ImportError: raise SystemExit('Falta o gerador de voz. Rode: pip install supertonic==1.3.1')
    baixar(); k = TTS(model_dir=SUPER, auto_download=False, intra_op_num_threads=LINHAS); est = {}
    def f(txt, v, vel):
        if v not in est: e = [k.get_voice_style(x) for x in v.split('+')]; est[v] = e[0] if len(e) == 1 else Style(sum(x.ttl for x in e) / len(e), sum(x.dp for x in e) / len(e))
        ruins = k.model.text_processor.validate_text(txt)[1]                 # emoji e sinais que a voz não conhece
        txt = ''.join(c for c in txt if c not in ruins).strip()
        if not norm(txt): return np.zeros(int(.1 * k.sample_rate), np.float32), k.sample_rate
        x = np.asarray(k.synthesize(txt, est[v], total_steps=PASSOS, speed=min(2, vel), max_chunk_length=400, lang='pt')[0], np.float32).ravel()
        alto = np.flatnonzero(np.abs(x) > .012 * max(1e-6, np.abs(x).max()) + .002); m = int(.03 * k.sample_rate)  # as pausas quem põe é o programa
        x = x[max(0, alto[0] - m):alto[-1] + 2 * m].copy() if len(alto) else x; r = min(m // 3, len(x) // 2)
        x[:r] *= np.linspace(0, 1, r); x[len(x) - r:] *= np.linspace(1, 0, r); return x, k.sample_rate
    return f

def para_falar(txt, extra=None):
    m = {**PRONUNCIA, **{k.lower(): v for k, v in (extra or {}).items()}}
    return re.sub(r'\w+', lambda x: m.get(x.group().lower(), x.group()), txt)

def frases(d):
    """Junta as cenas em frases inteiras, para a voz não soar picotada. Devolve (texto, nº de palavras, pausa depois)."""
    r, at = [], []
    for i, c in enumerate(d['cenas']):
        if c.get('capitulo') and r and not at: r[-1][2] = .75
        for p in c['fala'].split():
            at.append(p)
            if re.search(r'[.!?…]["”)]*$', p) or len(' '.join(at)) > 260 and re.search(r'[,;:]$', p): r.append([' '.join(at), len(palavras(' '.join(at))), .24 if not p.endswith((',', ';', ':')) else .08]); at = []
    if at: r.append([' '.join(at), len(palavras(' '.join(at))), .24])
    return [x for x in r if x[1]]

def gerar(d, pasta, sr_final=44100):
    """Devolve (áudio, [(início, fim, nº de palavras)])."""
    nome = d.get('voz', 'caio'); nome = ANTIGAS.get(nome, nome); v, ajuste = NOVAS.get(nome, (None, 1))
    if not v: raise SystemExit(f'A voz {nome!r} não existe. Use: ' + ', '.join(VOZES))
    vel = round(float(d.get('velocidade', 1.08)) * ajuste, 3); cache = Path(pasta) / 'saida' / 'voz_frases'; cache.mkdir(parents=True, exist_ok=True); fs = frases(d); o, lim, t = [], [], 0.0
    ditas = [para_falar(x[0], d.get('pronuncia')) for x in fs]; arqs = [cache / (hashlib.md5(f'{f}|{v}|{vel}'.encode()).hexdigest()[:16] + '.npy') for f in ditas]
    faltam = {a: f for a, f in zip(arqs, ditas) if not a.exists()}
    if faltam:
        print('Gerando a voz neste computador...', flush=True); k = falar_nova()
        def dizer(par):
            x, sr = k(par[1], v, vel); x = np.asarray(x, np.float32).ravel(); x = np.interp(np.arange(int(len(x) * sr_final / sr)) * sr / sr_final, np.arange(len(x)), x).astype(np.float32)
            t = par[0].with_suffix('.parte')
            with open(t, 'wb') as w: np.save(w, x)
            t.replace(par[0])
        with ThreadPoolExecutor(JUNTAS) as p:       # várias frases ao mesmo tempo, das mais longas para as mais curtas
            for i, _ in enumerate(p.map(dizer, sorted(faltam.items(), key=lambda q: -len(q[1]))), 1):
                if i % 10 == 0: print(f'  voz {i} de {len(faltam)} frases', flush=True)
    for (txt, n, pausa), a in zip(fs, arqs):
        x = np.load(a)
        # volume igual em todas as frases
        r = np.sqrt((x[np.abs(x) > .01] ** 2).mean()) if (np.abs(x) > .01).any() else 1; x = np.clip(x * min(.13 / r, .95 / (np.abs(x).max() + 1e-6)), -1, 1); z = len(x) / sr_final
        o += [x, np.zeros(int(pausa * sr_final), np.float32)]; lim.append((t, t + z, n)); t += z + int(pausa * sr_final) / sr_final
    return np.concatenate(o + [np.zeros(int(.35 * sr_final), np.float32)]), lim

if __name__ == '__main__': baixar(); print('Vozes prontas em', CASA)
