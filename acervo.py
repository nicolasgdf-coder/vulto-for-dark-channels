"""Acha takes e fotos em bancos grátis. Sem chave: Wikimedia Commons, iNaturalist e Openverse (fotos). Com a chave grátis do Pexels: vídeos e fotos.
Em Shorts só entra o que não exige crédito, porque ele não cabe na legenda. Nos longos, o crédito vai para a descrição."""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AGENTE = {"User-Agent": "Vulto/1.1 (editor de video local)"}
PEXELS = "https://api.pexels.com"
OPENVERSE, COMMONS, INATURALIST = "https://api.openverse.org", "https://commons.wikimedia.org", "https://api.inaturalist.org"
TESTE = "VULTO_API_TESTE" in os.environ
LIMITE = 90_000_000
MEMORIA = Path(os.environ.get("VULTO_DADOS") or Path.home() / ".vulto") / "buscas_de_imagem.json"  # o que cada busca achou, por 20 dias


class ErroAcervo(Exception):
    pass


def _json(url, cab=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers={**AGENTE, **(cab or {})}), timeout=20) as r:
        return json.loads(r.read(6_000_000))


def _https(u):
    return isinstance(u, str) and u.startswith(("https://", "http://127.0.0.1:"))


def pexels(busca, chave, vertical, segundos=2.5):
    lado = "portrait" if vertical else "landscape"
    r = []
    d = _json(f"{PEXELS}/videos/search?" + urllib.parse.urlencode({"query": busca, "orientation": lado, "per_page": 8, "size": "medium"}), {"Authorization": chave})
    for v in d.get("videos", []):
        fs = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and _https(f.get("link")) and min(f.get("width") or 0, f.get("height") or 0) >= 700]
        if not fs or (v.get("duration") or 0) < segundos:
            continue
        f = min(fs, key=lambda x: abs(min(x["width"], x["height"]) - 1080))
        r.append({"tipo": "video", "url": f["link"], "mini": v.get("image"), "autor": (v.get("user") or {}).get("name") or "", "pagina": v.get("url") or "", "banco": "Pexels", "credito": False})
    return r


_vez = {"commons": 0.0, "inaturalist": 0.0, "openverse": 0.0}


def _esperar(nome, intervalo):
    """Um pedido por vez, com folga: são serviços gratuitos."""
    falta = _vez[nome] + (0 if TESTE else intervalo) - time.time()
    if falta > 0:
        time.sleep(falta)
    _vez[nome] = time.time()


def _sem_html(t):
    return " ".join(re.sub(r"<[^>]*>", " ", str(t or "")).split())[:80]


def commons(busca, credito):
    """Fotos da Wikimedia Commons."""
    licenca = "haslicense:attribution" if credito else "haslicense:unrestricted"
    q = {"action": "query", "format": "json", "maxlag": 5, "generator": "search", "gsrsearch": f"{busca} filetype:bitmap {licenca}", "gsrnamespace": 6, "gsrlimit": 14,
         "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920, "iiextmetadatafilter": "LicenseShortName|Artist"}
    for vez in range(4):
        _esperar("commons", 2.5 + vez * 3)
        try:
            d = _json(f"{COMMONS}/w/api.php?" + urllib.parse.urlencode(q))
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            continue
        if "error" not in d:
            break
    else:
        return []
    r = []
    for p in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 99)):
        v = (p.get("imageinfo") or [{}])[0]
        ex = v.get("extmetadata") or {}
        lic = _sem_html((ex.get("LicenseShortName") or {}).get("value"))
        livre, by = re.match(r"(CC0|Public domain|PDM)", lic, re.I), re.fullmatch(r"CC BY \d\.\d.*", lic)
        if v.get("mime") != "image/jpeg" or min(v.get("width") or 0, v.get("height") or 0) < 700 or not (livre or (credito and by)) or not _https(v.get("thumburl") or v.get("url")):
            continue
        r.append({"tipo": "foto", "url": v.get("thumburl") or v["url"], "mini": (v.get("thumburl") or v["url"]).replace("/1920px-", "/500px-"), "autor": _sem_html((ex.get("Artist") or {}).get("value")), "pagina": v.get("descriptionurl") or "", "banco": "Wikimedia Commons",
                  "credito": not livre, "licenca": lic})
    return r


def inaturalist(especie, credito):
    """Fotos de bichos e plantas pelo nome científico."""
    _esperar("inaturalist", 1.2)
    d = _json(f"{INATURALIST}/v1/observations?" + urllib.parse.urlencode({"taxon_name": especie, "photo_license": "cc0,cc-by" if credito else "cc0", "per_page": 8, "order_by": "votes"}))
    r = []
    for o in d.get("results", []):
        for f in (o.get("photos") or [])[:1]:
            by, lado = f.get("license_code") == "cc-by", f.get("original_dimensions") or {}
            if f.get("license_code") not in (("cc0", "cc-by") if credito else ("cc0",)) or not _https(f.get("url")) or min(lado.get("width") or 0, lado.get("height") or 0) < 700:
                continue
            r.append({"tipo": "foto", "url": f["url"].replace("/square.", "/original."), "mini": f["url"].replace("/square.", "/medium."), "autor": _sem_html((o.get("user") or {}).get("name") or (o.get("user") or {}).get("login")),
                      "pagina": o.get("uri") or "", "banco": "iNaturalist", "credito": by, "licenca": "CC BY 4.0" if by else "CC0"})
    return r


def openverse(busca, credito):
    """Só 10 buscas por dia sem cadastro. Passou disso, fica quieto até o dia seguinte."""
    if time.time() < _vez["openverse"]:
        return []
    try:
        d = _json(f"{OPENVERSE}/v1/images/?" + urllib.parse.urlencode({"q": busca, "license": "cc0,pdm,by" if credito else "cc0,pdm", "page_size": 12, "mature": "false", "category": "photograph"}))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            _vez["openverse"] = time.time() + min(86400, int(e.headers.get("Retry-After") or 3600))
        return []
    r = []
    for x in d.get("results", []):
        if min(x.get("width") or 0, x.get("height") or 0) >= 700 and _https(x.get("url")) and x.get("license") in ("cc0", "pdm", *(("by",) if credito else ())):
            by = x["license"] == "by"
            r.append({"tipo": "foto", "url": x["url"], "mini": x.get("thumbnail") or x["url"], "autor": _sem_html(x.get("creator")), "pagina": x.get("foreign_landing_url") or "", "banco": x.get("source") or "Openverse",
                      "credito": by, "licenca": f"CC BY {x.get('license_version') or ''}".strip() if by else "domínio público"})
    return r


def lembrar(chave, valor=None):
    if TESTE:
        return None
    try:
        d = {k: v for k, v in json.loads(MEMORIA.read_text(encoding="utf-8")).items() if v[0] > time.time() - 20 * 86400}
    except (OSError, ValueError):
        d = {}
    if valor is None:
        return d[chave][1] if chave in d else None
    d[chave] = [time.time(), valor]
    MEMORIA.parent.mkdir(parents=True, exist_ok=True)
    t = MEMORIA.with_suffix(".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    t.replace(MEMORIA)


def buscar(busca, chave, vertical, credito, especie=""):
    k = f"{busca}|{especie}|{int(vertical)}{int(credito)}{int(bool(chave))}".lower()
    r = lembrar(k)
    if r is None:
        r = _buscar(busca, chave, vertical, credito, especie)
        if r:
            lembrar(k, r)
    return r


def _buscar(busca, chave, vertical, credito, especie):
    """Vídeos primeiro, fotos depois. Uma fonte fora do ar não derruba a outra."""
    limpa = lambda t: " ".join(re.sub(r"[^\w\s-]", " ", str(t or "")).split())[:80]
    busca, especie = limpa(busca), limpa(especie)
    fontes = [lambda: pexels(busca, chave, vertical)[:4]] if busca and chave else []
    if especie:
        fontes.append(lambda: inaturalist(especie, credito)[:2])
    if busca:
        fontes += [lambda: commons(busca, False)] + ([lambda: commons(busca, True)] if credito else []) + [lambda: openverse(busca, credito)]
    r = []
    for f in fontes:
        if len(r) < 4:
            try:
                r += f()
            except (OSError, ValueError):
                pass
    return r[:4]


def testar_pexels(chave):
    try:
        _json(f"{PEXELS}/videos/search?query=aquarium&per_page=1", {"Authorization": chave})
    except urllib.error.HTTPError as e:
        raise ErroAcervo("O Pexels não aceitou essa chave. Copie de novo, inteira." if e.code in (401, 403) else "O Pexels não respondeu agora. Tente daqui a pouco.") from None
    except (OSError, ValueError):
        raise ErroAcervo("Não consegui falar com o Pexels. Confira a internet.") from None


def baixar(url, destino):
    """Baixa para um arquivo .parte e só troca o nome no fim."""
    if not _https(url):
        return False
    t = destino.with_name(destino.name + ".parte")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=40) as r, open(t, "wb") as f:
            if not (r.headers.get("Content-Type") or "").lower().startswith(("image/", "video/", "application/octet-stream", "binary/")):
                return False
            n = 0
            while b := r.read(1 << 18):
                n += len(b)
                if n > LIMITE:
                    return False
                f.write(b)
        if n < 2000:
            return False
        t.replace(destino)
        return True
    except (OSError, ValueError):
        return False
    finally:
        t.unlink(missing_ok=True)
