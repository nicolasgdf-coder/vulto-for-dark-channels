"""Envia ao YouTube só o que foi aprovado. O vídeo sobe privado, com o horário marcado: o YouTube publica sozinho, mesmo com o computador desligado."""
import json
import re
import shutil
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

from contas import TESTE, Desconectado, Recusado, http, lido, motivo
from youtube import Erro, dia_pacifico

ENVIO = f"{TESTE}/upload" if TESTE else "https://www.googleapis.com/upload/youtube/v3"
CATEGORIAS = {"15": "Animais", "27": "Educação", "24": "Entretenimento", "28": "Ciência e tecnologia", "26": "Como fazer e estilo", "22": "Pessoas e blogs", "25": "Notícias e política", "20": "Jogos", "17": "Esportes", "19": "Viagens e eventos",
              "23": "Comédia", "10": "Música", "1": "Filmes e animação", "2": "Automóveis"}


class HorarioPassou(Erro):
    pass


def quando(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def conferir_texto(formato, titulo, legenda):
    if not titulo.strip():
        raise Erro("O título está vazio.")
    if "<" in titulo + legenda or ">" in titulo + legenda:
        raise Erro("O YouTube não aceita os sinais < e > no título nem na descrição.")
    n = len(titulo) + len(legenda)
    if formato == "short" and n > 100:
        raise Erro(f"Título e legenda somam {n} caracteres. O máximo é 100.")
    if len(titulo) > 100 or len(legenda.encode()) > 5000:
        raise Erro("O título pode ter até 100 caracteres e a descrição até 5.000.")
    if len(re.findall(r"#\w", legenda)) > 5:
        raise Erro("Use no máximo 5 hashtags.")


def horarios(canal, formato):
    n = canal["shorts_dia" if formato == "short" else "longos_dia"] or 0
    hs = [x.strip() for x in (canal["horarios_short" if formato == "short" else "horarios_longo"] or "").split(",") if x.strip()]
    return sorted(hs[:n])


class Carteiro:
    def __init__(self, banco, cofre, contas, fabrica):
        self.banco, self.cofre, self.contas, self.fabrica = banco, cofre, contas, fabrica
        self.acordar, self.vez, self.espera = threading.Event(), threading.RLock(), {}

    def canal(self, i):
        return self.banco.linhas("SELECT * FROM canais WHERE id=?", i)[0]

    def vaga(self, canal, formato, dia=None):
        """Próximo horário livre do canal, a partir de daqui a 30 minutos (ou num dia certo)."""
        hs = horarios(canal, formato)
        if not hs:
            raise Erro(f"O canal {canal['nome']} não tem horário para {'Shorts' if formato == 'short' else 'vídeos longos'}. Defina em Ajustes.")
        usados = {int(x["agendado_para"]) for x in self.banco.linhas("SELECT agendado_para FROM fila WHERE canal_id=? AND formato=? AND agendado_para IS NOT NULL", canal["id"], formato)}
        hoje = datetime.now().date()
        for d in [dia] if dia else [hoje + timedelta(days=k) for k in range(120)]:
            for x in hs:
                t = datetime.combine(d, datetime.strptime(x, "%H:%M").time()).timestamp()
                if t > time.time() + 1800 and int(t) not in usados:
                    return t
        raise Erro("Não há horário livre " + (f"em {dia:%d/%m}." if dia else "nos próximos meses.") + " Veja os horários do canal em Ajustes.")

    def sozinho(self, i):
        """Postagem automática: só com o botão do canal ligado e só vídeo sem nenhum aviso."""
        with self.vez:
            return self._sozinho(i)

    def _sozinho(self, i):
        it = self.banco.linhas("SELECT * FROM fila WHERE id=?", i)[0]
        c = self.canal(it["canal_id"])
        d = self.fabrica.ler(i)
        if it["status"] != "para_aprovar" or not c["postar_sozinho"] or not c["conectado"] or c["infantil"] is None or d.get("avisos"):
            return False
        try:
            conferir_texto(it["formato"], d["titulo"], d["legenda"])
            t = self.vaga(c, it["formato"])
        except Erro:
            return False
        self.banco.rodar("UPDATE fila SET status='aprovado',agendado_para=?,imediato=0,erro=NULL WHERE id=? AND status='para_aprovar'", t, i)
        self.acordar.set()
        return True

    def ocupado(self, it, t):
        """Outro vídeo do mesmo canal e formato já marcado para este minuto."""
        r = self.banco.linhas("SELECT id FROM fila WHERE id<>? AND canal_id=? AND formato=? AND status IN ('aprovado','enviando','agendado') AND ABS(agendado_para-?)<60", it["id"], it["canal_id"], it["formato"], t)
        return self.fabrica.ler(r[0]["id"]).get("titulo") or "outro vídeo" if r else None

    # ---------- o que vai para o YouTube ----------
    def _status(self, it, c):
        s = {"privacyStatus": "public" if it["imediato"] else "private", "selfDeclaredMadeForKids": bool(c["infantil"])}
        if self.fabrica.ler(it["id"]).get("ia_realista"):  # regra do YouTube: imagem realista feita por IA precisa ser avisada
            s["containsSyntheticMedia"] = True
        if not it["imediato"] and it["agendado_para"]:
            s["publishAt"] = quando(it["agendado_para"])
        return s

    def _snippet(self, it):
        d = self.fabrica.ler(it["id"])
        conferir_texto(it["formato"], d["titulo"], d["legenda"])
        return {"title": d["titulo"], "description": d["legenda"], "categoryId": self.canal(it["canal_id"])["categoria"] or "15", "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"}

    def enviar(self, it):
        i, nome = it["id"], f"envio-{it['id']}"
        with self.vez:  # só até reservar o vídeo: durante o envio, a pessoa continua mexendo nos outros
            it = next(iter(self.banco.linhas("SELECT * FROM fila WHERE id=? AND status IN ('enviando','aprovado')", i)), None)
            if not it or not (it["imediato"] or it["agendado_para"]):
                return
            c, arq = self.canal(it["canal_id"]), self.fabrica.pasta(i) / "saida/video.mp4"
            if not arq.exists():
                raise Recusado(0, "arquivo ausente", "O vídeo não está mais no computador.")
            total, sessao = arq.stat().st_size, json.loads(self.cofre.ler(nome) or "null")
            tarde = not it["imediato"] and it["agendado_para"] < time.time() + 60
            if tarde and not (sessao and sessao.get("inteiro")):
                self.cofre.apagar(nome)
                raise HorarioPassou("O horário marcado passou antes do envio. Escolha outro horário.")
            token = self.contas.token(c["id"])
            self.banco.rodar("UPDATE fila SET status='enviando',erro=NULL,progresso=NULL WHERE id=?", i)
        cab, ini = {"Authorization": f"Bearer {token}"}, 0
        if sessao:  # continua de onde parou, sem enviar duas vezes
            cod, h, b = http("PUT", sessao["url"], b"", {**cab, "Content-Range": f"bytes */{total}"})
            if cod in (200, 201):
                return self._chegou(it, lido(b))
            if cod == 308:
                m = re.search(r"-(\d+)$", h.get("Range") or "")
                ini = int(m[1]) + 1 if m else 0
            elif cod in (404, 410):
                self.cofre.apagar(nome)
                if sessao.get("inteiro"):
                    raise Recusado(cod, "envio sem confirmação", "Confira no YouTube Studio se o vídeo chegou antes de tentar de novo.")
                sessao = None
            else:
                raise Erro("O YouTube não respondeu ao envio. O Vulto tenta de novo sozinho.")
        if not sessao:
            dia = dia_pacifico()[0]
            if self.banco.cota(dia).get("envio", 0) >= 100:
                raise Erro("O limite de envios de hoje acabou. O Vulto continua amanhã.")
            corpo = json.dumps({"snippet": self._snippet(it), "status": self._status(it, c)}).encode()
            self.banco.gastar(dia, "envio")
            cod, h, b = http("POST", f"{ENVIO}/videos?" + urlencode({"uploadType": "resumable", "part": "snippet,status"}), corpo,
                             {**cab, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Length": str(total), "X-Upload-Content-Type": "video/mp4"})
            url = h.get("Location") or ""
            if cod >= 500 or cod == 429:
                raise Erro("O YouTube está ocupado. O Vulto tenta de novo sozinho.")
            casa = urlsplit(url).hostname or ""
            if cod >= 300 or not (casa.endswith(".googleapis.com") or TESTE):
                raise Recusado(cod, motivo(b), {"uploadLimitExceeded": "O canal chegou ao limite de envios do YouTube. Tente amanhã.", "quotaExceeded": "A cota de hoje acabou."}.get(motivo(b), ""))
            sessao = {"url": url}
            self.cofre.guardar(nome, json.dumps(sessao))
        with open(arq, "rb") as f:
            f.seek(ini)
            banco = self.banco

            class Lido:
                feito, ult = ini, -1

                def read(s, n=-1):
                    x = f.read(1 << 18 if n is None or n < 0 else n)
                    s.feito += len(x)
                    pc = s.feito * 100 // total
                    if pc != s.ult:
                        s.ult = pc
                        banco.rodar("UPDATE fila SET progresso=? WHERE id=?", pc, i)
                    return x
            fonte = Lido()
            try:
                cod, _, b = http("PUT", sessao["url"], fonte, {**cab, "Content-Type": "video/mp4", "Content-Length": str(total - ini), **({"Content-Range": f"bytes {ini}-{total - 1}/{total}"} if ini else {})}, 300)
            finally:
                if fonte.feito >= total:
                    self.cofre.guardar(nome, json.dumps({**sessao, "inteiro": True}))
        if cod in (200, 201):
            return self._chegou(it, lido(b))
        if cod >= 500 or cod in (308, 429):
            raise Erro("O envio foi interrompido. O Vulto continua sozinho.")
        self.cofre.apagar(nome)
        raise Recusado(cod, motivo(b))

    def _chegou(self, it, v):
        if not v.get("id"):
            raise Recusado(0, "resposta sem o código do vídeo", "Confira no YouTube Studio se ele chegou.")
        self.banco.rodar("UPDATE fila SET status=?,youtube_id=?,enviado_em=?,postado_em=?,progresso=NULL,erro=NULL,capa_ok=0 WHERE id=?",
                         "postado" if it["imediato"] else "agendado", v["id"], time.time(), time.time() if it["imediato"] else None, it["id"])
        self.cofre.apagar(f"envio-{it['id']}")

    def capa(self, it):
        """A thumbnail só entra depois que o YouTube termina de processar o vídeo."""
        t = self.contas.token(it["canal_id"])
        r = self.contas.pedir("GET", "videos", t, part="processingDetails,status", id=it["youtube_id"]).get("items")
        if not r:
            raise Recusado(404, "vídeo não encontrado", "Ele foi apagado no YouTube?")
        if r[0].get("processingDetails", {}).get("processingStatus") == "processing":
            return
        self.banco.gastar(dia_pacifico()[0], "geral", 50)
        cod, _, b = http("POST", f"{ENVIO}/thumbnails/set?" + urlencode({"videoId": it["youtube_id"]}), (self.fabrica.pasta(it["id"]) / "saida/capa.jpg").read_bytes(), {"Authorization": f"Bearer {t}", "Content-Type": "image/jpeg"})
        if cod >= 500 or cod == 429:
            return
        self.banco.rodar("UPDATE fila SET capa_ok=?,erro=? WHERE id=?", 1 if cod < 300 else 2,
                         None if cod < 300 else f"O vídeo está no YouTube, mas a thumbnail não foi aceita ({motivo(b) or cod}). O canal pode precisar confirmar o telefone em youtube.com/verify.", it["id"])

    def publicados(self):
        """Confere no YouTube se os agendados já saíram. Nunca supõe."""
        ls = self.banco.linhas("SELECT * FROM fila WHERE status='agendado' AND agendado_para<? AND youtube_id IS NOT NULL", time.time() - 60)
        for c in {x["canal_id"] for x in ls}:
            seus = [x for x in ls if x["canal_id"] == c][:50]
            r = self.contas.pedir("GET", "videos", self.contas.token(c), part="status", id=",".join(x["youtube_id"] for x in seus))
            estado = {v["id"]: v["status"].get("privacyStatus") for v in r.get("items", [])}
            for x in seus:
                if estado.get(x["youtube_id"]) == "public":
                    self.banco.rodar("UPDATE fila SET status='postado',postado_em=agendado_para,erro=NULL WHERE id=?", x["id"])
                elif time.time() > x["agendado_para"] + 1800:
                    self.banco.rodar("UPDATE fila SET erro=? WHERE id=?", "O horário passou e o YouTube ainda não publicou. Veja no YouTube Studio." if x["youtube_id"] in estado else "Esse vídeo não está mais no YouTube.", x["id"])

    def atualizar(self, it):
        """Muda título, descrição ou horário de um vídeo que já está no YouTube."""
        c = self.canal(it["canal_id"])
        self.contas.pedir("PUT", "videos", self.contas.token(c["id"]), {"id": it["youtube_id"], "snippet": self._snippet(it), "status": self._status(it, c)}, custo=50, part="snippet,status")

    def apagar(self, i):
        """Tira do computador o vídeo que já está no YouTube. A thumbnail e os textos ficam."""
        s = self.fabrica.pasta(i) / "saida"
        antes = sum(a.stat().st_size for a in s.rglob("*") if a.is_file() and a.name != "capa.jpg") if s.exists() else 0
        for a in s.iterdir() if s.exists() else []:
            if a.name != "capa.jpg":
                shutil.rmtree(a) if a.is_dir() else a.unlink()
        self.banco.rodar("UPDATE fila SET apagado=1 WHERE id=?", i)
        return antes

    # ---------- o trabalho de fundo ----------
    def passo(self):
        ls = self.banco.linhas("""SELECT f.* FROM fila f JOIN canais c ON c.id=f.canal_id WHERE c.conectado=1 AND f.status IN ('enviando','aprovado') AND (f.agendado_para IS NOT NULL OR f.imediato=1)
            ORDER BY f.status='aprovado', f.imediato DESC, f.agendado_para""")
        it = next((x for x in ls if self.espera.get(x["id"], (0, 0))[0] < time.time()), None)
        if it:
            try:
                self.enviar(it)
                self.espera.pop(it["id"], None)
            except HorarioPassou as e:
                self.banco.rodar("UPDATE fila SET status='para_aprovar',agendado_para=NULL,erro=?,progresso=NULL WHERE id=?", str(e), it["id"])
            except Recusado as e:
                self.banco.rodar("UPDATE fila SET status='erro',etapa='envio',erro=?,progresso=NULL WHERE id=?", str(e), it["id"])
            except Desconectado as e:
                self.banco.rodar("UPDATE fila SET erro=? WHERE id=?", str(e), it["id"])
            except (Erro, OSError) as e:  # falha passageira: espera cada vez mais
                n = self.espera.get(it["id"], (0, 0))[1] + 1
                self.espera[it["id"]] = (time.time() + min(1800, 15 * 2 ** n), n)
                self.banco.rodar("UPDATE fila SET erro=? WHERE id=?", str(e) if isinstance(e, Erro) else "A internet caiu durante o envio. O Vulto continua sozinho.", it["id"])
            return True
        if self.espera.get("ronda", 0) < time.time():
            self.espera["ronda"] = time.time() + 60
            for x in self.banco.linhas("SELECT f.* FROM fila f JOIN canais c ON c.id=f.canal_id WHERE c.conectado=1 AND f.capa_ok=0 AND f.youtube_id IS NOT NULL LIMIT 5"):
                try:
                    self.capa(x)
                except Recusado as e:
                    self.banco.rodar("UPDATE fila SET capa_ok=2,erro=? WHERE id=?", str(e), x["id"])
                except (Erro, OSError):
                    pass
            try:
                self.publicados()
            except (Erro, OSError):
                pass
        return False

    def trabalhar(self):
        while True:
            try:
                mais = self.passo()
            except Exception as e:
                print("Erro no envio:", type(e).__name__, e, flush=True)
                mais = False
            if not mais:
                self.acordar.wait(10)
                self.acordar.clear()
