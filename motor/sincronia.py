# -*- coding: utf-8 -*-
"""Descobre em que segundo cada palavra é falada.
1) Se o faster-whisper estiver instalado, escuta o áudio de verdade (melhor resultado).
2) Senão, estima pelas pausas da voz e pelo número de sílabas."""
import difflib, re
import numpy as np
from cenas import norm, palavras

def silabas(p):
    p = re.sub(r'\d', 'aa', p.lower()); return max(1, len(re.findall(r'[aeiouáàâãéêíóôõúüy]+', p)))

def energia(x, sr):
    h = int(sr * .01); n = len(x) // h; return 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-6)

def pausas(x, sr, a, b, lim=-33, dur=.09):
    db = energia(x, sr); q = db < max(lim, db.max() - 45); r = []; i = None
    for k in range(int(a * 100), min(len(q), int(b * 100)) + 1):
        s = k < min(len(q), int(b * 100)) and q[k]
        if s and i is None: i = k
        if not s and i is not None:
            if k - i >= dur * 100: r.append((i / 100, k / 100))
            i = None
    return r

def por_pausas(ps, x, sr, a, b):
    """Casa as frases (pontuação) com as pausas da voz; aceita pausa faltando ou sobrando."""
    P = pausas(x, sr, a, b)
    if P and P[0][0] <= a + .02: a = P.pop(0)[1]
    if P and P[-1][1] >= b - .03: b = P.pop()[0]
    fr = [[]]
    for p in ps:
        fr[-1].append(p)
        if re.search(r'[,.:;!?]["”)]*$', p): fr.append([])
    fr = [f for f in fr if f]; K, J = len(fr) - 1, len(P)
    mudo = lambda t: sum(min(t, q) - p for p, q in P if p < t); fala = lambda t: t - a - mudo(t); tot = max(fala(b), .1)
    sy = np.array([sum(map(silabas, f)) for f in fr], float); cy = np.cumsum(sy) / sy.sum(); fx = [fala(p) / tot for p, _ in P]; forte = [min(1.0, (q - p) / .25) for p, q in P]
    par = {}
    if K and J:
        sob = np.concatenate([[0], np.cumsum([.03 * f for f in forte])]); D = np.full((K, J), 1e9); B = {}
        for k in range(K):
            for j in range(J):
                m, v = .02 * k + sob[j], None
                for kk in range(k):
                    for jj in range(j):
                        z = D[kk, jj] + .02 * (k - kk - 1) + sob[j] - sob[jj + 1]
                        if z < m: m, v = z, (kk, jj)
                D[k, j] = m + abs(cy[k] - fx[j]); B[k, j] = v
        F = [(D[k, j] + .02 * (K - 1 - k) + sob[J] - sob[j + 1], (k, j)) for k in range(K) for j in range(J)]; q = min(F)[1]
        while q: par[q[0]] = q[1]; q = B[q]
    # âncoras em tempo de fala
    pt = [(0.0, 0.0)] + [(cy[k], fala(P[j][0])) for k, j in sorted(par.items())] + [(1.0, tot)]; X, Y = zip(*pt)
    def real(v, inicio):
        t = a + v
        for p, q in P:
            if p < t - 1e-4 or (inicio and p <= t + 1e-4): t += q - p
        return t
    r = []; ac = 0
    for f in fr:
        for p in f:
            n = silabas(p) / sy.sum(); u, v = np.interp([ac, ac + n], X, Y); ac += n; s = real(u, True); r.append({'p': p, 's': round(s, 3), 'e': round(max(s + .05, real(v, False)), 3)})
    return r

def por_ouvido(ps, arq, dur):
    try: from faster_whisper import WhisperModel
    except ImportError: return None
    try:
        print('Ouvindo a voz com o Whisper (na primeira vez ele baixa o modelo)...'); m = WhisperModel('small', device='cpu', compute_type='int8')
        seg, _ = m.transcribe(arq, language='pt', word_timestamps=True, initial_prompt=' '.join(ps)[:600], condition_on_previous_text=False); ouv = [(w.word, w.start, w.end) for s in seg for w in (s.words or [])]
    except Exception as e: print('O Whisper não funcionou (' + str(e)[:90] + '). Vou estimar pelas pausas.'); return None
    return casar(ps, ouv, dur)

def casar(ps, ouv, dur):
    ouv = [w for w in ouv if norm(w[0])]; A, B = [norm(p) for p in ps], [norm(w[0]) for w in ouv]; T = [None] * len(ps)
    for i, j, n in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
        for k in range(n): T[i + k] = (ouv[j + k][1], ouv[j + k][2])
    ok = sum(t is not None for t in T)
    if ok < .5 * len(ps): print(f'O áudio só bateu com {ok} de {len(ps)} palavras do roteiro. Confira se é o áudio certo. Vou estimar pelas pausas.'); return None
    i = 0
    while i < len(T):
        if T[i] is None:
            j = i
            while j < len(T) and T[j] is None: j += 1
            a = T[i - 1][1] if i else 0.0; b = max(a + .02 * (j - i), T[j][0] if j < len(T) else dur); s = np.cumsum([0] + [silabas(p) for p in ps[i:j]]) / sum(silabas(p) for p in ps[i:j])
            for k in range(i, j): T[k] = (a + (b - a) * s[k - i], a + (b - a) * s[k - i + 1])
            i = j
        else: i += 1
    print(f'Sincronizado pelo ouvido: {ok} de {len(ps)} palavras reconhecidas.'); r = []; ant = 0.0
    for p, (a, b) in zip(ps, T): a = max(a, ant); ant = a + .02; r.append({'p': p, 's': round(float(a), 3), 'e': round(float(max(b, a + .05)), 3)})
    return r

def por_frases(d, x, sr, limites):
    """Voz gerada aqui: já se sabe onde cada frase começa e termina."""
    todas = [p for c in d['cenas'] for p in palavras(c['fala'])]; r = []; i = 0
    for a, b, n in limites: r += por_pausas(todas[i:i + n], x, sr, a, b); i += n
    assert i == len(todas); return {'duracao': round(len(x) / sr, 3), 'metodo': 'frases da voz gerada', 'palavras': r}

def sincronizar(d, x, sr, arq):
    dur = len(x) / sr; cs = d['cenas']; todas = [p for c in cs for p in palavras(c['fala'])]; r = por_ouvido(todas, arq, dur); metodo = 'ouvido' if r else 'pausas'
    pos = np.cumsum([0] + [len(palavras(c['fala'])) for c in cs]); anc = [(0, 0.0)] + [(int(pos[i]), float(c['inicio'])) for i, c in enumerate(cs) if i and 'inicio' in c] + [(len(todas), dur)]
    for (_, a), (_, b) in zip(anc, anc[1:]):
        if b <= a: raise SystemExit('Os campos "inicio" das cenas precisam crescer e caber na duração do áudio (%.1f s).' % dur)
    if not r or len(anc) > 2: r = sum((por_pausas(todas[i:j], x, sr, a, b) for (i, a), (j, b) in zip(anc, anc[1:])), [])
    return {'duracao': round(dur, 3), 'metodo': metodo, 'palavras': r}
