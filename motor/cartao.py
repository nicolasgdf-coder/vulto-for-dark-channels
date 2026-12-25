# -*- coding: utf-8 -*-
"""Cartão do produto, desenhado junto com o vídeo enquanto a voz fala dele."""
import json
from pathlib import Path

from PIL import Image


class Cartao:
    def __init__(s, pasta):
        a = Path(pasta) / 'saida' / 'anuncio.json'
        s.j = json.loads(a.read_text(encoding='utf-8')) if a.exists() else None
        s.im = Image.open(a.with_suffix('.png')).convert('RGBA') if s.j else None

    def por(s, im, t):
        if s.j and s.j['t0'] <= t <= s.j['t1']:
            w, h = s.im.size; topo = s.j['y'] - h / 2; k = max(0, 1 - (t - s.j['t0']) / .4) ** 3
            im.paste(s.im, (int(s.j['x'] - w / 2), int(topo + (im.height - topo) * k)), s.im)
        return im
