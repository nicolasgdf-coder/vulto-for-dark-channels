"""Login oficial do Google (OAuth para programas de computador). A senha é digitada só no site do Google."""
import base64
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import winreg
from pathlib import Path

from youtube import Erro, dia_pacifico

TESTE = os.environ.get("VULTO_API_TESTE")
ENTRAR = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = f"{TESTE}/token" if TESTE else "https://oauth2.googleapis.com/token"
REVOGAR = f"{TESTE}/revoke" if TESTE else "https://oauth2.googleapis.com/revoke"
DADOS = TESTE or "https://www.googleapis.com/youtube/v3"
# enviar e editar vídeos do canal, ler o canal e ler os resultados
ESCOPOS = ["https://www.googleapis.com/auth/youtube.force-ssl", "https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly"]


LIGAR = 'Falta ativar o YouTube no Google. No Vulto, clique em Conectar canal e faça o passo 2. Se você acabou de ativar, espere uns minutos e tente de novo.'


class Desconectado(Erro):
    pass


class Recusado(Erro):
    """O Google respondeu não. Guarda o código e o motivo para quem chamou decidir."""

    def __init__(self, cod, motivo, texto=""):
        self.cod, self.motivo = cod, motivo
        super().__init__(f"O YouTube recusou o pedido (código {cod}{': ' + motivo if motivo else ''}). {texto}".strip())


def http(metodo, url, corpo=None, cab=None, limite=60):
    """Devolve (código, cabeçalhos, bytes). Erro de rede vira OSError."""
    req = urllib.request.Request(url, corpo, cab or {}, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=limite) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def lido(b):
    try:
        d = json.loads(b or b"{}")
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def motivo(b):
    err = lido(b).get("error", {})
    if isinstance(err, str):
        return err
    nomes = [x.get("reason") for x in err.get("errors", []) + err.get("details", []) if isinstance(x, dict) and x.get("reason")]
    return nomes[0] if nomes else err.get("status", "")


def downloads():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")[0]))
    except OSError:
        return Path.home() / "Downloads"


class Contas:
    def __init__(self, banco, cofre, volta):
        self.banco, self.cofre, self.volta = banco, cofre, volta
        self.pedidos, self.curtos, self.vez = {}, {}, threading.Lock()

    # ---------- credencial do aplicativo ----------
    def cliente(self):
        return json.loads(self.cofre.ler("cliente") or "null")

    def procurar(self, desde, usar=False):
        """Acha na pasta Downloads o arquivo que o Google baixou. Só olha nomes client_secret*.json."""
        ls = []
        for a in downloads().glob("client_secret*.json"):
            try:
                s = a.stat()
                if s.st_size < 20000:
                    ls.append((max(s.st_mtime, s.st_ctime), a))
            except OSError:
                pass
        if not ls:
            return {"pronto": False, "antigo": None}
        t, a = max(ls)
        if t < desde and not usar:  # pode ser de outro programa: a pessoa decide
            return {"pronto": False, "antigo": t}
        try:
            texto = a.read_text(encoding="utf-8-sig")
        except (OSError, ValueError):
            return {"pronto": False, "antigo": None}
        self.guardar_cliente(texto)
        return {"pronto": True, "antigo": None}

    def ativar(self):
        """Página do Google que ativa as duas APIs de uma vez, já no projeto certo."""
        c = self.cliente()
        if not c:
            return None
        return "https://console.cloud.google.com/flows/enableapi?" + urllib.parse.urlencode({"apiid": "youtube.googleapis.com,youtubeanalytics.googleapis.com", "project": c.get("projeto") or c["id"].split("-")[0]}, safe=",")

    def guardar_cliente(self, texto):
        t, projeto = texto.strip(), ""
        try:
            d = json.loads(t)
            d = d.get("installed") or d
            cid, seg, projeto = d.get("client_id", ""), d.get("client_secret", ""), str(d.get("project_id") or "")
            if "web" in d:
                raise Erro('Essa credencial é do tipo "Aplicativo da Web". Crie outra do tipo "App para computador".')
        except (ValueError, AttributeError):
            partes = t.split()
            cid, seg = (partes + ["", ""])[:2]
        if not re.fullmatch(r"[\w-]+\.apps\.googleusercontent\.com", cid) or not re.fullmatch(r"[\w-]{0,120}", seg):
            raise Erro("Não reconheci essa credencial. Cole o conteúdo inteiro do arquivo que o Google baixou, ou o ID do cliente e a chave secreta separados por espaço.")
        self.cofre.guardar("cliente", json.dumps({"id": cid, "segredo": seg, "projeto": projeto if re.fullmatch(r"[\w:.-]{1,80}", projeto) else ""}))

    # ---------- entrar ----------
    def iniciar(self, canal):
        c = self.cliente()
        if not c:
            raise Erro("Antes, registre o Vulto no Google. Clique em Conectar canal, em Ajustes.")
        estado, prova = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
        self.pedidos = {k: v for k, v in self.pedidos.items() if v[2] > time.time()}
        self.pedidos[estado] = (canal, prova, time.time() + 900)
        desafio = base64.urlsafe_b64encode(hashlib.sha256(prova.encode()).digest()).rstrip(b"=").decode()
        return ENTRAR + "?" + urllib.parse.urlencode({"client_id": c["id"], "redirect_uri": self.volta, "response_type": "code", "scope": " ".join(ESCOPOS), "state": estado,
                                                      "code_challenge": desafio, "code_challenge_method": "S256", "access_type": "offline", "prompt": "consent select_account"})

    def _token(self, **p):
        c = self.cliente() or {}
        corpo = {"client_id": c.get("id", ""), **({"client_secret": c["segredo"]} if c.get("segredo") else {}), **p}
        try:
            cod, _, b = http("POST", TOKEN, urllib.parse.urlencode(corpo).encode(), {"Content-Type": "application/x-www-form-urlencoded"}, 30)
        except OSError:
            raise Erro("Não consegui falar com o Google. Confira a internet e tente de novo.") from None
        return cod, lido(b)

    def concluir(self, q):
        canal, prova, ate = self.pedidos.pop(q.get("state", ""), (None, None, 0))
        if not canal or ate < time.time():
            raise Erro("Esse pedido de login expirou. Volte ao Vulto e clique em Conectar de novo.")
        if q.get("error") or not q.get("code"):
            raise Erro("O login foi cancelado. Nada foi conectado.")
        cod, d = self._token(grant_type="authorization_code", code=q["code"], code_verifier=prova, redirect_uri=self.volta)
        if cod != 200 or not d.get("refresh_token"):
            raise Erro(f"O Google não aceitou o login ({d.get('error', cod)}). Confira a credencial em Ajustes e tente de novo.")
        if set(ESCOPOS) - set(d.get("scope", "").split()):
            raise Erro("Faltou marcar uma das permissões na tela do Google. Conecte de novo e deixe todas marcadas.")
        r = self.pedir("GET", "channels", d["access_token"], part="snippet,statistics", mine="true")
        if not r.get("items"):
            raise Erro("Essa conta do Google não tem canal no YouTube. Conecte de novo e escolha a conta do canal.")
        c = r["items"][0]
        if self.banco.linhas("SELECT 1 FROM canais WHERE youtube_id=? AND conectado=1 AND id<>?", c["id"], canal):
            raise Erro("Esse canal do YouTube já está conectado em outro canal do Vulto.")
        antigo = self.banco.linhas("SELECT youtube_id FROM canais WHERE id=?", canal)
        if antigo and antigo[0]["youtube_id"] not in (None, c["id"]) and self.banco.linhas("SELECT 1 FROM fila WHERE canal_id=? AND youtube_id IS NOT NULL AND status='agendado'", canal):
            raise Erro("Este canal do Vulto tem vídeos agendados em outro canal do YouTube. Conecte o mesmo canal de antes.")
        self.cofre.guardar(f"canal-{canal}", d["refresh_token"])
        self.curtos[canal] = (d["access_token"], time.time() + int(d.get("expires_in", 3600)) - 120)
        foto = c["snippet"].get("thumbnails", {}).get("default", {}).get("url")
        self.banco.rodar("UPDATE canais SET conectado=1,youtube_id=?,youtube_nome=?,foto=? WHERE id=?", c["id"], c["snippet"]["title"], foto, canal)
        return c["snippet"]["title"]

    def token(self, canal):
        with self.vez:
            t, ate = self.curtos.get(canal, (None, 0))
            if t and ate > time.time():
                return t
            longo = self.cofre.ler(f"canal-{canal}")
            if not longo:
                raise Desconectado("O canal não está conectado. Abra Ajustes e clique em Conectar.")
            cod, d = self._token(grant_type="refresh_token", refresh_token=longo)
            if cod != 200:
                if d.get("error") in ("invalid_grant", "invalid_client", "unauthorized_client", "client_user_mismatch"):
                    self.banco.rodar("UPDATE canais SET conectado=0 WHERE id=?", canal)
                    raise Desconectado("O login do canal venceu ou foi retirado. Abra Ajustes e clique em Conectar de novo.")
                raise Erro("O Google não renovou o login agora. O Vulto tenta de novo sozinho.")
            self.curtos[canal] = (d["access_token"], time.time() + int(d.get("expires_in", 3600)) - 120)
            return d["access_token"]

    def sair(self, canal):
        t = self.cofre.ler(f"canal-{canal}")
        if t:
            try:
                http("POST", REVOGAR, urllib.parse.urlencode({"token": t}).encode(), {"Content-Type": "application/x-www-form-urlencoded"}, 20)
            except OSError:
                pass
        self.cofre.apagar(f"canal-{canal}")
        self.curtos.pop(canal, None)
        self.banco.rodar("UPDATE canais SET conectado=0,postar_sozinho=0,foto=NULL,youtube_nome=NULL WHERE id=?", canal)
        self.banco.rodar("DELETE FROM resultados WHERE canal_id=?", canal)

    # ---------- pedidos em nome do canal ----------
    def pedir(self, metodo, rota, token, corpo=None, custo=1, base=DADOS, **p):
        if base == DADOS:
            self.banco.gastar(dia_pacifico()[0], "geral", custo)
        cab = {"Authorization": f"Bearer {token}", **({"Content-Type": "application/json; charset=UTF-8"} if corpo is not None else {})}
        try:
            cod, _, b = http(metodo, f"{base}/{rota}?{urllib.parse.urlencode(p)}", json.dumps(corpo).encode() if corpo is not None else None, cab)
        except OSError:
            raise Erro("Não consegui falar com o YouTube. Confira a internet.") from None
        if cod >= 300:
            m = motivo(b)
            extra = {"accessNotConfigured": LIGAR, "SERVICE_DISABLED": LIGAR,
                     "quotaExceeded": "A cota gratuita de hoje acabou e volta sozinha."}.get(m, "")
            raise Recusado(cod, m, extra)
        return lido(b)
