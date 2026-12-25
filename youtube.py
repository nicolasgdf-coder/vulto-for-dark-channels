"""Conversa com a API oficial do YouTube (Data API v3). Nada aqui usa métodos não oficiais."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from itertools import zip_longest

BASE = os.environ.get("VULTO_API_TESTE") or "https://www.googleapis.com/youtube/v3"
# Cotas padrão, conferidas na documentação em 23/12/2026
LIMITE = {"busca": 100, "geral": 10000, "envio": 100}
SHORT_MAX = 180  # segundos


class Erro(Exception):
    pass


def dia_pacifico(agora=None):
    """A cota zera à meia-noite da Califórnia. Devolve (dia, momento em que zera)."""
    u = agora or datetime.now(timezone.utc)

    def domingo(mes, n):
        d = datetime(u.year, mes, 1, tzinfo=timezone.utc)
        return d + timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    verao = domingo(3, 2) + timedelta(hours=10) <= u < domingo(11, 1) + timedelta(hours=9)
    fuso = timezone(timedelta(hours=-7 if verao else -8))
    local = u.astimezone(fuso)
    zera = (local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return local.date().isoformat(), zera.astimezone(timezone.utc).isoformat()


def segundos(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def limpar_termo(t):
    """'vídeos sobre aquário' -> 'aquário'. Essas palavras só confundem a pesquisa."""
    while m := re.match(r"(?:me d[êe]\s+|quero\s+)?(?:ideias?|shorts?|v[íi]deos?|canais|canal)(?:\s+longos?)?\s+(?:de|sobre|para)\s+(.+)", t, re.I):
        t = m[1]
    return t


def entender(texto):
    """'15 ideias de aquário' -> (15, 'aquário')"""
    t = " ".join(texto.split())
    m = re.match(r"(?:me d[êe] |quero )?(\d{1,3})\s+(?:(?:ideias?|shorts?|v[íi]deos?)\s+)+(?:(?:de|sobre|para|do|da)\s+)?(.+)", t, re.I)
    if m:
        return max(1, min(50, int(m[1]))), limpar_termo(m[2])
    return 15, limpar_termo(t)


MOTIVOS = {
    "quotaExceeded": "A cota gratuita de hoje acabou. Ela volta sozinha no horário mostrado no topo da tela.",
    "dailyLimitExceeded": "A cota gratuita de hoje acabou. Ela volta sozinha no horário mostrado no topo da tela.",
    "rateLimitExceeded": "Muitas buscas em pouco tempo. Espere um minuto e tente de novo.",
    "accessNotConfigured": "A chave existe, mas a \"YouTube Data API v3\" ainda não foi ativada no projeto. Faça o passo 2 do guia e espere alguns minutos.",
    "SERVICE_DISABLED": "A chave existe, mas a \"YouTube Data API v3\" ainda não foi ativada no projeto. Faça o passo 2 do guia e espere alguns minutos.",
    "API_KEY_INVALID": "O Google não reconheceu essa chave. Copie de novo, inteira, sem espaços.",
    "keyInvalid": "O Google não reconheceu essa chave. Copie de novo, inteira, sem espaços.",
    "API_KEY_SERVICE_BLOCKED": "Essa chave não tem permissão para a YouTube Data API v3. Ajuste a restrição da chave (passo 4 do guia).",
    "ipRefererBlocked": "Essa chave está restrita a outro site ou computador. Em \"Restrições do aplicativo\", escolha \"Nenhuma\".",
}


class YouTube:
    def __init__(self, banco, cofre):
        self.banco, self.cofre, self.contas = banco, cofre, None

    def pronta(self):
        """A busca funciona com a chave ou, sem ela, com o login de um canal conectado."""
        return self.cofre.tem("youtube") or bool(self.contas and self.banco.linhas("SELECT 1 FROM canais WHERE conectado=1"))

    def cota(self):
        dia, zera = dia_pacifico()
        u = self.banco.cota(dia)
        return {"zera": zera, **{t: {"resta": max(0, l - u.get(t, 0)), "total": l} for t, l in LIMITE.items()}}

    def _pedir(self, rota, chave=None, **p):
        chave = chave or self.cofre.ler("youtube")
        if chave:
            quem = {"X-Goog-Api-Key": chave}
        else:
            c = self.banco.linhas("SELECT id FROM canais WHERE conectado=1 ORDER BY id LIMIT 1") if self.contas else []
            if not c:
                raise Erro("Falta conectar o YouTube. Em Ajustes, clique em Conectar canal.")
            quem = {"Authorization": f"Bearer {self.contas.token(c[0]['id'])}"}
        tipo = "busca" if rota == "search" else "geral"
        if self.cota()[tipo]["resta"] < 1:
            raise Erro(MOTIVOS["quotaExceeded"])
        self.banco.gastar(dia_pacifico()[0], tipo)
        # a chave vai no cabeçalho, nunca no endereço
        req = urllib.request.Request(f"{BASE}/{rota}?{urllib.parse.urlencode(p)}", headers=quem)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                err = json.load(e).get("error", {})
            except ValueError:
                err = {}
            nomes = [x.get("reason") for x in err.get("errors", []) + err.get("details", [])]
            for n in nomes:
                if n in MOTIVOS:
                    raise Erro(MOTIVOS[n]) from None
            raise Erro(f"O YouTube recusou o pedido (código {e.code}). Tente de novo daqui a pouco.") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise Erro("Não consegui falar com o YouTube. Confira a internet e tente de novo.") from None

    def testar(self, chave):
        self._pedir("i18nLanguages", chave, part="snippet")

    def detalhes(self, ids):
        """Dados oficiais de cada vídeo e do canal, na ordem pedida."""
        achados, canais = {}, {}
        for i in range(0, len(ids), 50):
            r = self._pedir("videos", part="snippet,contentDetails,statistics,player", id=",".join(ids[i:i + 50]), maxWidth=720, maxHeight=720)
            achados.update({v["id"]: v for v in r.get("items", [])})
        cids = list({v["snippet"]["channelId"] for v in achados.values()})
        for i in range(0, len(cids), 50):
            r = self._pedir("channels", part="statistics", id=",".join(cids[i:i + 50]))
            canais.update({c["id"]: c.get("statistics", {}) for c in r.get("items", [])})
        return [self._montar(achados[i], canais) for i in ids if i in achados]

    @staticmethod
    def _montar(v, canais):
        s, e, c, pl = v["snippet"], v.get("statistics", {}), canais.get(v["snippet"]["channelId"], {}), v.get("player", {})
        num = lambda d, k: int(d[k]) if k in d else None
        th = s.get("thumbnails", {})
        # estes tamanhos são 16:9 sem faixa preta, então o corte vertical fica certo
        capa = next((th[k]["url"] for k in ("maxres", "fhd", "medium", "high", "default") if k in th), None)
        w, h = num(pl, "embedWidth"), num(pl, "embedHeight")
        dur, vertical = segundos(v.get("contentDetails", {}).get("duration")), (h >= w) if w and h else None
        # a API não tem etiqueta "Short": usamos até 3 minutos e imagem vertical ou quadrada
        formato = "short" if dur <= SHORT_MAX and vertical is not False else "longo" if dur > SHORT_MAX else "outro"
        return {"formato": formato, "id": v["id"], "titulo": s["title"], "descricao": s.get("description", "")[:1500], "canal": s["channelTitle"], "canal_id": s["channelId"],
                "publicado": s["publishedAt"], "idioma": s.get("defaultAudioLanguage") or s.get("defaultLanguage"), "capa": capa,
                "duracao": dur, "vertical": vertical,
                "views": num(e, "viewCount"), "curtidas": num(e, "likeCount"), "comentarios": num(e, "commentCount"),
                "inscritos": None if c.get("hiddenSubscriberCount") else num(c, "subscriberCount")}

    def _procurar(self, termo, dias, idioma, ordem, **mais):
        p = dict(part="snippet", type="video", q=termo, order=ordem, maxResults=50, safeSearch="moderate", **mais)
        if dias:
            p["publishedAfter"] = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
        if idioma:
            p["relevanceLanguage"] = idioma
            p["regionCode"] = {"pt": "BR", "en": "US", "es": "MX"}[idioma]
        r = self._pedir("search", **p)
        ids = list(dict.fromkeys(i["id"]["videoId"] for i in r.get("items", []) if i["id"].get("videoId")))
        vs = [v for v in (self.detalhes(ids) if ids else []) if v["duracao"] and not (idioma and v["idioma"] and v["idioma"].split("-")[0].lower() != idioma)]
        return vs, r.get("nextPageToken")

    @staticmethod
    def _escolher(vs, notas, quantos, ordem, minimo=2):
        """Primeiro garante os que mais têm a ver, depois mostra na ordem que a pessoa pediu."""
        chave = {"date": lambda v: v["publicado"], "viewCount": lambda v: v["views"] or 0}.get(ordem)
        vs = [v for v in vs if notas.get(v["id"], 0) >= minimo]
        if chave:
            vs.sort(key=chave, reverse=True)
        vs = sorted(vs, key=lambda v: -notas[v["id"]])[:quantos]
        return sorted(vs, key=chave, reverse=True) if chave else vs

    def shorts(self, termo, quantos, dias, idioma, ordem, julgar):
        return self._juntar(termo, quantos, dias, idioma, ordem, julgar, "short", ["short"])

    def _juntar(self, termo, quantos, dias, idioma, ordem, julgar, formato, tamanhos):
        """Busca na ordem pedida. Pedir "mais vistos" ao YouTube traz famosos de outros assuntos: se, tirando esses, faltar vídeo, busca de novo pelos mais relevantes."""
        achados, notas, mais = {}, {}, {t: {} for t in tamanhos}
        for o in (ordem, "relevance"):  # no máximo 2 buscas da cota por tamanho
            listas = []
            for t in tamanhos:
                vs, pagina = self._procurar(termo, dias, idioma, o, videoDuration=t, **mais[t])
                listas.append([v for v in vs if v["formato"] == formato and v["id"] not in achados])
                mais[t] = {"pageToken": pagina} if ordem == "relevance" and pagina else {}
            novos = [v for par in zip_longest(*listas) for v in par if v]
            achados.update({v["id"]: v for v in novos})
            notas.update(julgar(novos) if novos else {})
            if sum(n >= 2 for n in notas.values()) >= quantos or (ordem == "relevance" and not any(mais.values())):
                break
        return self._escolher(list(achados.values()), notas, quantos, ordem)

    def longos(self, termo, quantos, dias, idioma, ordem, tamanho, julgar):
        """O YouTube separa em 4 a 20 minutos e mais de 20. "Todos" junta as duas buscas."""
        return self._juntar(termo, quantos, dias, idioma, ordem, julgar, "longo", [tamanho] if tamanho else ["medium", "long"])

    def canais(self, termo, quantos, dias, idioma, julgar):
        """Canais que mais aparecem entre os vídeos do assunto. Só contagem, sem nota inventada."""
        vs, _ = self._procurar(termo, dias, idioma, "relevance")
        notas = julgar(vs) if vs else {}
        certos = self._escolher(vs, notas, 50, "viewCount", 3)
        vs = certos if len({v["canal_id"] for v in certos}) >= 3 else self._escolher(vs, notas, 50, "viewCount")
        grupos = {}
        for v in vs:
            grupos.setdefault(v["canal_id"], []).append(v)
        ids = sorted(grupos, key=lambda c: -len(grupos[c]))[:min(quantos, 50)]
        r = {c["id"]: c for c in self._pedir("channels", part="snippet,statistics", id=",".join(ids)).get("items", [])} if ids else {}
        saida = []
        for c in ids:
            if c in r:
                s, e = r[c]["snippet"], r[c].get("statistics", {})
                foto = s.get("thumbnails", {}).get("medium") or s.get("thumbnails", {}).get("default") or {}
                saida.append({"id": c, "nome": s["title"], "foto": foto.get("url"), "criado": s.get("publishedAt"), "inscritos": None if e.get("hiddenSubscriberCount") else int(e.get("subscriberCount", 0)),
                              "views": int(e.get("viewCount", 0)), "videos": int(e.get("videoCount", 0)), "destaques": grupos[c]})
        return saida
