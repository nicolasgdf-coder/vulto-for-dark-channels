"""Monta o Vulto.exe e, com o Inno Setup, o instalador. Uso: python montar.py PASTA_DO_WEBVIEW2 PASTA_DO_JUNTAR ISCC.exe"""
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CODIGO, SAIDA = AQUI.parent, AQUI / "montado"
wv = Path(sys.argv[1])
shutil.rmtree(SAIDA, ignore_errors=True)
SAIDA.mkdir()
dlls = [wv / "lib/net462/Microsoft.Web.WebView2.Core.dll", wv / "lib/net462/Microsoft.Web.WebView2.WinForms.dll"]
for a in (*dlls, wv / "runtimes/win-x64/native/WebView2Loader.dll"):
    shutil.copy2(a, SAIDA)
shutil.copy2(wv / "LICENSE.txt", SAIDA / "WebView2-LICENSE.txt")
csc = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
subprocess.run([csc, "/nologo", "/optimize", "/target:winexe", "/platform:x64", "/codepage:65001", f"/out:{SAIDA / 'Vulto.exe'}", f"/win32icon:{AQUI / 'vulto.ico'}", f"/win32manifest:{AQUI / 'Vulto.manifest'}",
                "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/r:System.Web.Extensions.dll", *(f"/r:{SAIDA / d.name}" for d in dlls), AQUI / "Vulto.cs"], check=True)
# só o programa: nenhum dado, chave ou vídeo entra
prog = SAIDA / "programa"
(prog / "web").mkdir(parents=True)
for a in ("acervo", "estilos", "imagem", "locais", "visual", "anuncio", "banco", "capa", "cofre", "contas", "desempenho", "postagem", "producao", "produtor", "servidor", "youtube"):
    shutil.copy2(CODIGO / f"{a}.py", prog)
for a in ("app.css", "app.js", "index.html"):
    shutil.copy2(CODIGO / "web" / a, prog / "web")
shutil.copytree(CODIGO / "web/exemplos", prog / "web/exemplos")
shutil.copytree(CODIGO / "motor", prog / "motor", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy2(CODIGO / "LICENCAS.md", SAIDA)
subprocess.run([sys.argv[3], "/Qp", f"/DFER={Path(sys.argv[2]).resolve()}", AQUI / "instalador.iss"], check=True)
print("pronto", *(p.name for p in SAIDA.iterdir()))
