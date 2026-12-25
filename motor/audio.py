# -*- coding: utf-8 -*-
"""Voz (1.08x), música original e efeitos sonoros. Nada aqui tem direito autoral de terceiros."""
import shutil, subprocess, wave
import numpy as np
SR = 44100

def ffmpeg():
    p = shutil.which('ffmpeg')
    if p: return p
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: raise SystemExit('Falta o ffmpeg. Rode: pip install imageio-ffmpeg')
def rodar(*a):
    r = subprocess.run([ffmpeg(), '-y', '-hide_banner', '-loglevel', 'error', *map(str, a)], capture_output=True, text=True, errors='replace')
    if r.returncode: raise SystemExit('Erro no ffmpeg: ' + r.stderr[-500:])
def ler(p):
    with wave.open(str(p)) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; return x.reshape(-1, w.getnchannels()).mean(1), w.getframerate()
def gravar(p, x):
    with wave.open(str(p), 'wb') as w: w.setnchannels(x.shape[1] if x.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
def preparar_voz(ent, sai, vel=1.08):
    rodar('-i', ent, '-af', f'silenceremove=stop_periods=-1:stop_duration=0.22:stop_threshold=-35dB:stop_silence=0.10,atempo={vel},loudnorm=I=-16:TP=-1.5:LRA=9', '-ar', SR, '-ac', 1, '-c:a', 'pcm_s16le', sai)

def _t(d): return np.arange(int(d * SR)) / SR
def _env(d, q): x = _t(d); return np.exp(-x * q) * np.minimum(1, x * 300) * np.minimum(1, (d - x) * 200)
def varre(d, f0, f1, v, q=8): x = _t(d); return v * np.sin(2 * np.pi * (f0 * x + (f1 - f0) * x * x / (2 * d))) * _env(d, q)
def sopro(d=.34, v=.10, seed=0):
    n = np.random.default_rng(seed).standard_normal(int(d * SR)); n = np.convolve(n, np.ones(9) / 9, 'same') - np.convolve(n, np.ones(60) / 60, 'same'); return v * 2 * n * np.sin(np.pi * np.linspace(0, 1, len(n))) ** 2
def musica(dur, seed=1):
    """Marimba leve e animada, em dó maior."""
    r = np.random.default_rng(seed); o = np.zeros(int((dur + 2) * SR)); b = 60 / 104 / 2; ac = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]; f = lambda m: 440 * 2 ** ((m - 69) / 12)
    def nota(t, m, d, v, q):
        x = _t(d); y = v * (np.sin(2 * np.pi * f(m) * x) + .25 * np.sin(2 * np.pi * 4 * f(m) * x) * np.exp(-x * 18)) * _env(d, q); i = int(t * SR); k = min(len(y), len(o) - i)
        if k > 0: o[i:i + k] += y[:k]
    n = 0
    while n * b < dur:
        a = ac[(n // 8) % 4]
        if n % 4 == 0: nota(n * b, a[0] - 24, .8, .30, 4)
        if n % 2 == 1: [nota(n * b, m, .3, .07, 12) for m in a]
        if r.random() < .62: nota(n * b, int(r.choice(a)) + 12, .5, .16, 7)
        n += 1
    o = o[:int(dur * SR)]; o /= np.abs(o).max() + 1e-9; k = int(1.2 * SR); o[-k:] *= np.linspace(1, 0, k); return o

SONS = {'placa': lambda: varre(.13, 700, 1400, .16), 'titulo': lambda: varre(.16, 600, 1200, .16), 'letreiro': lambda: varre(.35, 190, 60, .42, 9) + varre(.35, 900, 1700, .08, 14),
        'inscreva': lambda: varre(.7, 1318, 1318, .16, 5) + varre(.7, 1976, 1976, .09, 5), 'comente': lambda: varre(.25, 400, 1100, .18), 'capitulo': lambda: varre(.5, 180, 70, .35, 7) + varre(.5, 523, 784, .10, 6)}
def mixar(voz, filme, sai, vol_musica=.16, seed=1):
    v, _ = ler(voz); n = int(filme.dur * SR); v = np.pad(v, (0, max(0, n - len(v))))[:n]; fx = np.zeros(n)
    def em(t, y):
        i = max(0, int(t * SR)); k = min(len(y), n - i)
        if k > 0: fx[i:i + k] += y[:k]
    for i, (a, its) in enumerate(zip(filme.ini, filme.its)):
        if i: em(a - .14, sopro(v=.05 if filme.d.get('formato') == 'longo' else .10, seed=i))
        for tp, _, t0, _ in its: em(a + t0, SONS[tp]())
        el = filme.d['cenas'][i].get('elementos', []); D = filme.fim[i] - a
        if set(el) & {'bolhas', 'ninho', 'filtro_forte', 'balde'}: [em(a + .2 + k * .16, varre(.07, 420 + 90 * (k % 3), 1000, .07)) for k in range(int(min(6, D / .16)))]
        if 'ninho_desmancha' in el: [em(a + .2 + k * .11, varre(.05, 1100, 1700, .10)) for k in range(int(min(9, D / .12)))]
        if 'moedas' in el: [em(a + .1 + k * .1, varre(.2, 2100 + 160 * k, 2100 + 160 * k, .06, 14)) for k in range(6)]
        if 'relogio' in el: [em(a + k * .3, varre(.03, 1900, 1700, .10, 40)) for k in range(int(D / .3))]
    h = SR // 20; q = np.sqrt((np.pad(v, (0, -n % h)).reshape(-1, h) ** 2).mean(1)); q = np.convolve(q, np.ones(5) / 5, 'same'); e = np.interp(np.arange(n), np.arange(len(q)) * h, q)   # volume da voz
    x = v + fx + musica(filme.dur, seed) * vol_musica * (1 - .45 * np.clip(e / .08, 0, 1)); p = np.abs(x).max(); gravar(sai, np.tanh(x) * .97 if p > 1 else x)
