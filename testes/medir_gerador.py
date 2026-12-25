"""Cria uma pessoa fictícia e uma pose dela com o gerador local, e diz quanto tempo levou. Uso: python testes/medir_gerador.py PASTA"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import imagem
import producao

sai = Path(sys.argv[1])
sai.mkdir(parents=True, exist_ok=True)
base = "Candid vertical smartphone selfie video frame of a fictional 35 year old Brazilian man, short brown hair, plain green t-shirt without logos, looking straight at the camera, face centered in the upper half, shoulders visible, mouth closed with a relaxed friendly expression, a planted home aquarium softly blurred behind, natural window light, real skin texture, no text"
pose = "Keep the exact same person, pose, framing, clothes, light and background. Change only this: mouth wide open as if saying AH, some upper teeth visible."
for nome, texto, ref in (("neutra", base, None), ("a", pose, sai / "neutra.png")):
    t = time.time()
    ok = imagem.criar(producao.rodar, texto, sai / f"{nome}.png", 576, 1024, 710, ref)
    print(nome, ok, round(time.time() - t), "s", flush=True)
