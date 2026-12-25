"""Cria imagens por IA neste computador, de graça, com o FLUX.2 klein (licença Apache 2.0) e o stable-diffusion.cpp (licença MIT)."""
import hashlib
import os
import shutil
import threading
import urllib.request
import zipfile
from pathlib import Path

from locais import ANTIGA

_nova = Path(os.environ.get("VULTO_DADOS") or Path.home() / ".vulto") / "gerador"
CASA = ANTIGA / "imagem" if (ANTIGA / "imagem/klein.gguf").exists() else _nova
PROG, PESOS = CASA / "prog/sd-cli.exe", {"--diffusion-model": CASA / "klein.gguf", "--llm": CASA / "qwen.gguf", "--vae": CASA / "vae.safetensors"}
HF = "https://huggingface.co/"
ARQUIVOS = [  # nome, endereço, tamanho e a conta que prova que o arquivo é exatamente o conferido
    ("sd.zip", "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1307-0a45f1e/sd-master-0a45f1e-bin-win-vulkan-x64.zip", 32977078, "c5243240d92027d2b59e835e8e863d83bfad5494b2ba551707189767ef56b8f8"),
    ("vae.safetensors", HF + "black-forest-labs/FLUX.2-small-decoder/resolve/main/full_encoder_small_decoder.safetensors", 249519092, "ea4273f02d1fafbf8e1d1c2cf6018ed8748652eb0bf34f2dd91171f16f15ab62"),
    ("klein.gguf", HF + "leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q4_0.gguf", 2460378560, "d1023499ef3f2f82ff7c50e6778495195c1b6cc34835741778868428111f9ff4"),
    ("qwen.gguf", HF + "unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf", 2497281312, "f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a")]
_vez = {"baixando": False, "pct": 0, "erro": None}


def pronto():
    return PROG.exists() and all(a.exists() for a in PESOS.values())


def situacao():
    return {**_vez, "pronto": pronto() and not _vez["baixando"]}


def _baixar():
    try:
        CASA.mkdir(parents=True, exist_ok=True)
        total, feito = sum(a[2] for a in ARQUIVOS), 0
        for nome, url, tam, conta in ARQUIVOS:
            a, parte = CASA / nome, CASA / (nome + ".parte")
            if not a.exists():
                soma, n = hashlib.sha256(), 0
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Vulto"}), timeout=60) as r, open(parte, "wb") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
                        soma.update(b)
                        n += len(b)
                        _vez["pct"] = min(99, (feito + n) * 100 // total)
                if soma.hexdigest() != conta:
                    parte.unlink()
                    raise OSError("um arquivo veio diferente do esperado")
                parte.replace(a)
            feito += tam
        with zipfile.ZipFile(CASA / "sd.zip") as z:
            z.extractall(CASA / "prog")
    except Exception as e:
        _vez["erro"] = f"O download parou: {e}. Clique para continuar; o que já veio inteiro não baixa de novo."
    finally:
        _vez["baixando"] = False


def baixar():
    if not pronto() and not _vez["baixando"]:
        CASA.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(CASA.parent).free < 8e9:
            raise ValueError("Faltam pelo menos 8 GB livres no disco para o gerador.")
        _vez.update(baixando=True, pct=0, erro=None)
        threading.Thread(target=_baixar, daemon=True).start()
    return situacao()


def criar(rodar, texto, saida, largura, altura, semente=1, referencia=None):
    """Uma imagem por vez, com prioridade baixa. rodar é a função que prende o programa filho ao Vulto."""
    args = [PROG, *(x for k, v in PESOS.items() for x in (k, v)), "-p", texto, "--cfg-scale", "1.0", "--steps", "4", "--offload-to-cpu", "-W", largura, "-H", altura, "--seed", semente, "-o", saida]
    if referencia:
        args += ["-r", referencia]
    rodar(args, limite=1200)
    return Path(saida).exists()
