"""Onde ficam os motores. No programa instalado, tudo vem junto; em desenvolvimento, VULTO_FERRAMENTAS aponta para a pasta das ferramentas."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MOTOR = AQUI / "motor"
FERRAMENTAS = Path(os.environ.get("VULTO_FERRAMENTAS") or AQUI.parent / "ferramentas")
PYTHON = next((p for p in (AQUI.parent / "python/python.exe", FERRAMENTAS / "python/python.exe") if p.exists()), Path(sys.executable))
ANTIGA = Path.home() / ".shorts-aquario"  # onde as primeiras versões guardavam as vozes e o gerador de imagens
VOZES = FERRAMENTAS if (FERRAMENTAS / "supertonic-3/onnx").exists() else ANTIGA
os.environ["SHORTS_VOZES"] = str(VOZES)
if (FERRAMENTAS / "ffmpeg.exe").exists():
    os.environ["PATH"] = f"{FERRAMENTAS}{os.pathsep}{os.environ.get('PATH', '')}"


def falta():
    """O que falta para gerar vídeos, em palavras simples. Vazio quando está tudo certo."""
    r = []
    if not (MOTOR / "shorts.py").exists():
        r.append("o motor de vídeo")
    if not shutil.which("ffmpeg"):
        r.append("o ffmpeg")
    if not (VOZES / "supertonic-3/onnx/vocoder.onnx").exists():
        r.append("as vozes")
    return r


def medir(arq):
    """Largura, altura, segundos e se tem som."""
    t = subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-hide_banner", "-i", str(arq)], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW).stderr
    v, d = re.search(r"Video: .*?[ ,](\d{2,5})x(\d{2,5})", t), re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    return (int(v[1]) if v else 0, int(v[2]) if v else 0, int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0.0, "Audio:" in t)
