"""Junta as ferramentas que vão dentro do instalador: Python, bibliotecas, ffmpeg e vozes. Uso: python juntar.py PASTA_CURTA (ex.: C:/vf)
Baixa versões fixas dos endereços oficiais. Não instala nada no Windows. As vozes já baixadas em ~/.shorts-aquario são aproveitadas."""
import hashlib
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

CASA = Path(sys.argv[1])
PY, FER, TMP = CASA / "python", CASA / "ferramentas", CASA / "baixados"
PACOTES = ["numpy==2.5.5", "numba==0.68.1", "llvmlite==0.50.0", "pillow==13.0.0", "onnxruntime==1.32.0", "supertonic==1.3.1", "moderngl==5.13.0", "glcontext==3.3.0"]
EMBED = ("https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip", "fe8ef205f2e9c3ba44d0cf9954e1abd3")
pip = [sys.executable, "-m", "pip", "--disable-pip-version-check"]
TMP.mkdir(parents=True, exist_ok=True)
FER.mkdir(exist_ok=True)

if not (PY / "python.exe").exists():
    z = TMP / "python.zip"
    urllib.request.urlretrieve(EMBED[0], z)
    if hashlib.md5(z.read_bytes()).hexdigest() != EMBED[1]:
        raise SystemExit("O Python baixado não confere.")
    zipfile.ZipFile(z).extractall(PY)
    (PY / "python312._pth").write_text("python312.zip\n.\nLib\\site-packages\nimport site\n")
livros = PY / "Lib/site-packages"
if not (livros / "supertonic").exists():
    subprocess.run([*pip, "install", "--no-deps", "--only-binary=:all:", "--python-version", "3.12", "--target", livros, *PACOTES], check=True)
# este Python não procura módulos na pasta do programa que está rodando: aqui ele aprende
(livros / "sitecustomize.py").write_text("import os, sys\na = next((x for x in sys.orig_argv[1:] if x.endswith('.py')), None)\nif a:\n    sys.path.insert(0, os.path.dirname(os.path.abspath(a)))\n")

if not (FER / "ffmpeg.exe").exists():
    subprocess.run([*pip, "download", "--no-deps", "--platform", "win_amd64", "--only-binary=:all:", "-d", TMP, "imageio-ffmpeg==0.6.0"], check=True)
    subprocess.run([*pip, "download", "--no-deps", "--platform", "win_amd64", "--python-version", "3.12", "--only-binary=:all:", "-d", TMP, "msvc-runtime"], check=True)
    with zipfile.ZipFile(next(TMP.glob("imageio_ffmpeg*.whl"))) as z:
        (FER / "ffmpeg.exe").write_bytes(z.read(next(n for n in z.namelist() if n.endswith(".exe"))))
    with zipfile.ZipFile(next(TMP.glob("msvc_runtime*.whl"))) as z:  # peças da Microsoft que faltam em Windows recém-instalado
        for n in z.namelist():
            if Path(n).name.lower().startswith(("msvcp140", "vcruntime140", "concrt140", "vcomp140")):
                (PY / Path(n).name).write_bytes(z.read(n))

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))
VOZES = ("LICENSE", "onnx/tts.json", "onnx/unicode_indexer.json", "onnx/duration_predictor.onnx", "onnx/text_encoder.onnx", "onnx/vector_estimator.onnx", "onnx/vocoder.onnx", *(f"voice_styles/{x}{n}.json" for x in "MF" for n in range(1, 6)))
for n in VOZES:
    a, tem = FER / "supertonic-3" / n, Path.home() / ".shorts-aquario/supertonic-3" / n
    if not a.exists():
        a.parent.mkdir(parents=True, exist_ok=True)
        if tem.exists():
            shutil.copy2(tem, a)
        else:
            urllib.request.urlretrieve("https://huggingface.co/Supertone/supertonic-3/resolve/main/" + n, a)
for a in PY.rglob("__pycache__"):
    shutil.rmtree(a, ignore_errors=True)
print("Ferramentas prontas em", CASA)
