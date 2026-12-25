"""Testes com um YouTube de mentira. Nunca usa a pasta de dados real. Rode: python testes/teste.py  (ou  ... demo  para ver a tela)."""
import json, os, re, sys, tempfile, threading, urllib.error, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlsplit

pedidos, G = [], {"videos": {}, "sessoes": {}, "falhar": None, "capas": [], "token": 200, "puts": 0}
class Falso(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def dizer(self, cod, r=None, **cab):
        b = json.dumps(r or {}).encode(); self.send_response(cod); self.send_header("Content-Length", len(b)); [self.send_header(k.replace("_", "-"), v) for k, v in cab.items()]; self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        u = urlsplit(self.path); q = dict(parse_qsl(u.query)); b = self.rfile.read(int(self.headers.get("Content-Length") or 0)); pedidos.append((u.path.strip("/"), q, self.path))
        if u.path == "/token":
            f = dict(parse_qsl(b.decode())); G["ultimo_token"] = f
            return self.dizer(G["token"], {"access_token": "curto", "refresh_token": "LONGO-SECRETO", "expires_in": 3600, "scope": G.get("escopo", " ".join(contas.ESCOPOS))} if G["token"] == 200 else {"error": "invalid_grant"})
        if u.path == "/upload/videos":
            s = str(len(G["sessoes"]) + 1); G["sessoes"][s] = {"corpo": json.loads(b), "total": int(self.headers["X-Upload-Content-Length"]), "bytes": b""}
            return self.dizer(200, Location=f"http://127.0.0.1:{self.server.server_port}/sessao/{s}")
        if u.path == "/upload/thumbnails/set": G["capas"].append((q["videoId"], b)); return self.dizer(200)
        self.dizer(200)
    def do_PUT(self):
        u = urlsplit(self.path); n = int(self.headers.get("Content-Length") or 0)
        if u.path == "/videos":
            G["puts"] += 1
            if G["falhar"] == "atualizar": G["falhar"] = None; self.rfile.read(n); return self.dizer(403, {"error": {"errors": [{"reason": "forbidden"}]}})
            c = json.loads(self.rfile.read(n)); G["videos"][c["id"]] = c; return self.dizer(200, c)
        s = G["sessoes"][u.path.split("/")[-1]]; faixa = self.headers.get("Content-Range") or ""
        if not faixa.startswith("bytes */"):
            if G["falhar"] == "meio":
                G["falhar"] = None; s["bytes"] += self.rfile.read(n // 2); self.rfile.read(n - n // 2); return self.dizer(503)
            s["bytes"] += self.rfile.read(n)
            if G["falhar"] == "fim": G["falhar"] = None; return self.dizer(503)
        if len(s["bytes"]) == s["total"]:
            v = s.setdefault("id", "yt" + str(len(G["videos"]) + 1)); G["videos"].setdefault(v, {**s["corpo"], "id": v}); return self.dizer(201, {"id": v})
        self.dizer(308, **({"Range": f"bytes=0-{len(s['bytes']) - 1}"} if s["bytes"] else {}))
    def do_GET(self):
        u = urlsplit(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; rota = u.path.strip("/"); pedidos.append((rota, q, self.path))
        ids = q.get("id", "").split(","); cod = 200
        if "RUIM" in self.headers.get("X-Goog-Api-Key", ""): cod, r = 400, {"error": {"errors": [{"reason": "badRequest"}], "details": [{"reason": "API_KEY_INVALID"}]}}
        elif rota == "search" and q.get("videoDuration") != "short":
            n = {"medium": 100, "long": 200}.get(q.get("videoDuration"), 100)
            r = {"items": [{"id": {"videoId": f"v{i}"}} for i in range(n, n + 20)]}
        elif rota == "search":
            ini = 30 if q.get("pageToken") else 0
            r = {"items": [{"id": {"videoId": f"v{i}"}} for i in range(ini, ini + 30)], **({} if ini else {"nextPageToken": "p2"})}
        elif rota == "channels" and q.get("mine"): r = {"items": [{"id": "UC1", "snippet": {"title": "Meu canal", "thumbnails": {"default": {"url": "https://yt3.ggpht.com/x"}}}}]}
        elif rota == "videos" and ids[0].startswith("yt"):
            r = {"items": [{"id": i, "processingDetails": {"processingStatus": G.get("proc", "succeeded")}, "status": {"privacyStatus": G["videos"][i]["status"]["privacyStatus"]}, "snippet": {"title": "Vídeo " + i}, "contentDetails": {"duration": "PT45S"}} for i in ids if i in G["videos"]]}
        elif rota == "reports":
            ms = q["metrics"].split(","); d = q.get("dimensions")
            if d == "video" and "subscribersGained" in ms and G.get("sem_inscritos"): cod, r = 400, {"error": {"errors": [{"reason": "badRequest"}]}}
            else: r = {"columnHeaders": [{"name": x} for x in ([d] if d else []) + ms], "rows": [([k] if d else []) + [50] * len(ms) for k in ({"video": [f"yt{n}" for n in range(1, 3)], "creatorContentType": ["shorts", "videoOnDemand"]}.get(d, [0]))]}
        elif rota == "videos":
            r = {"items": []}
            for i in ids:
                n = int(i[1:]); deitado, comprido, ingles = n % 5 == 1 or n >= 100, n % 7 == 2, n % 11 == 3
                r["items"].append({"id": i, "snippet": {"title": f"Vídeo de teste {n} <b>com título comprido para conferir o espaço</b>", "description": "x", "channelId": f"c{n % 9}", "channelTitle": f"Canal de teste {n % 9}", "publishedAt": "2026-12-10T12:00:00Z", "defaultAudioLanguage": "en-US" if ingles else "pt-BR", "thumbnails": {}},
                    "contentDetails": {"duration": "PT1H2M3S" if n >= 200 else "PT12M5S" if n >= 100 else "PT3M20S" if comprido else "PT45S"}, "statistics": {"viewCount": str(1234567 // (n + 1)), "likeCount": "10"}, "player": {"embedWidth": "720" if deitado else "405", "embedHeight": "405" if deitado else "720"}})
        elif rota == "channels": r = {"items": [{"id": i, "snippet": {"title": "Canal de teste " + i, "publishedAt": "2020-01-01T00:00:00Z"}, "statistics": {"viewCount": "987654", "videoCount": "120", "subscriberCount": "15300", "hiddenSubscriberCount": i == "c4"}} for i in ids]}
        else: r = {"items": []}
        b = json.dumps(r).encode(); self.send_response(cod); self.end_headers(); self.wfile.write(b)

falso = ThreadingHTTPServer(("127.0.0.1", 0), Falso); threading.Thread(target=falso.serve_forever, daemon=True).start()
tmp = tempfile.mkdtemp(prefix="vulto-teste-")
os.environ.update(VULTO_API_TESTE=f"http://127.0.0.1:{falso.server_port}", VULTO_DADOS=tmp, VULTO_PORTA="8799")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import contas, produtor, servidor, youtube
IA = {"cai": False, "pedidos": []}
def busca_falsa(texto, imagem=None, web=False, rapido=False):
    IA["pedidos"].append(texto)
    if IA["cai"]: raise produtor.ErroProdutor("fora do ar")
    if 'Crie' in texto or '"moldes"' in texto: return {"nome": "Lista de erros", "exemplo": "Três erros com o betta", "instrucoes": "Abra com o erro mais comum.", "aprendi": "A lista prende.", "estilo": "realista"}
    if '"pesquisa"' in texto: return {"assunto": "peixes de aquário", "pesquisa": "aquário -signo"}
    n = len(re.findall(r"\[\d+, ", texto)); return {"exato": [k for k in range(n) if k % 10], "assunto": []}  # um em cada dez é de outro assunto
produtor.pedir_json = busca_falsa
if "demo" in sys.argv:
    servidor.cofre.guardar("youtube", "CHAVE-DE-TESTE-000000000"); servidor.main(); sys.exit()
s = servidor.Servidor(("127.0.0.1", 8799), servidor.Pedido); threading.Thread(target=s.serve_forever, daemon=True).start()

def ir(rota, corpo=None, **cab):
    req = urllib.request.Request("http://127.0.0.1:8799" + rota, json.dumps(corpo).encode() if corpo is not None else None, {"Content-Type": "application/json", "X-Vulto": servidor.SEGREDO, **cab})
    try:
        with urllib.request.urlopen(req) as r: return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()

assert youtube.entender("15 ideias de aquário") == (15, "aquário")
assert youtube.entender("10 ideias de Shorts sobre betta")[0] == 10
assert youtube.entender("peixe betta") == (15, "peixe betta") and youtube.entender("5 peixes fáceis") == (15, "5 peixes fáceis")
assert youtube.entender("10 ideias de vídeos sobre aquário em animação") == (10, "aquário em animação") and youtube.entender("canais de aquarismo") == (15, "aquarismo") and youtube.entender("curiosidade sobre peixes")[1] == "curiosidade sobre peixes"
V = lambda i, t: {"id": i, "titulo": t, "descricao": "", "canal": "x"}
ns = produtor.notas_simples([V("a", "Peixes estranhos"), V("b", "Sonic o filme"), V("c", "AQUÁRIO hoje: tarot")], "curiosidade sobre peixes"); assert ns == {"a": 3, "b": 0, "c": 0}
assert youtube.segundos("PT1M5S") == 65 and youtube.segundos("P0D") == 0
U = lambda *a: datetime(*a, tzinfo=timezone.utc)
assert youtube.dia_pacifico(U(2026, 12, 23, 7, 59))[0] == "2026-12-22" and youtube.dia_pacifico(U(2026, 12, 23, 8))[0] == "2026-12-23"
assert youtube.dia_pacifico(U(2026, 7, 1, 7))[0] == "2026-07-01"
K = "CHAVE-SECRETA-1234567890"; busca = {"texto": "15 ideias de aquário", "dias": 30, "idioma": "pt", "ordem": "viewCount"}
c, r = ir("/api/buscar", busca); assert c == 400 and "Falta conectar" in r
c, r = ir("/api/chave", {"chave": "RUIM" + K}); assert c == 400 and "não reconheceu" in r and not servidor.cofre.tem("youtube")
assert ir("/api/chave", {"chave": K})[0] == 200
assert K.encode() not in (Path(tmp) / "cofre/youtube.bin").read_bytes() and K not in ir("/api/estado")[1] and not any(K in p[2] for p in pedidos)
c, r = ir("/api/buscar", busca); r = json.loads(r); assert c == 200 and len(r["videos"]) == 15, r
for v in r["videos"]: assert v["duracao"] <= 180 and v["vertical"] and v["idioma"] == "pt-BR"
assert r["filtro"]["claude"] and r["filtro"]["fora"] > 0 and not any("<b>" in t for t in IA["pedidos"])
IA["cai"] = True; x = json.loads(ir("/api/buscar", {**busca, "texto": "teste sem claude", "ordem": "date"})[1]); assert not x["filtro"]["claude"]; IA["cai"] = False; servidor.banco.rodar("UPDATE cota SET usado=1 WHERE tipo='busca'")
q = next(p[1] for p in pedidos if p[0] == "search"); assert q["q"] == "aquário -signo" and q["videoDuration"] == "short" and q["regionCode"] == "BR"
n = len(pedidos); r2 = json.loads(ir("/api/buscar", busca)[1]); assert r2["guardada"] and len(pedidos) == n and r2["cota"]["busca"]["resta"] == 99
r3 = json.loads(ir("/api/buscar", {**busca, "texto": "40 ideias de aquário"})[1]); assert 15 < len(r3["videos"]) <= 40 and r3["cota"]["busca"]["resta"] == 97
vid = r["videos"][0]["id"]; assert ir("/api/salvar", {"id": vid, "salvar": True})[0] == 200
assert [v["id"] for v in json.loads(ir("/api/salvos")[1])["videos"]] == [vid]
assert ir("/api/enfileirar", {"ref": vid})[0] == 200 and ir("/api/enfileirar", {"ref": vid})[0] == 400
assert ir("/api/enfileirar", {"tema": "betta", "quantidade": 3})[0] == 200 and ir("/api/enfileirar", {"tema": "x", "quantidade": 99})[0] == 400
f = json.loads(ir("/api/fila")[1])["itens"]; assert len(f) == 4 and ir("/api/tirar", {"id": f[0]["id"]})[0] == 200
assert ir("/api/estado", Host="site-mau.com")[0] == 403 and ir("/api/tirar", {"id": 1}, Origin="https://site-mau.com")[0] == 403
# vídeos longos e canais
q0 = json.loads(ir("/api/estado")[1])["cota"]["busca"]["resta"]
l = json.loads(ir("/api/buscar", {**busca, "formato": "longo"})[1]); assert len(l["videos"]) == 15 and l["cota"]["busca"]["resta"] == q0 - 2
assert all(v["formato"] == "longo" for v in l["videos"]) and {v["duracao"] > 1200 for v in l["videos"]} <= {True, False} and [v["views"] for v in l["videos"]] == sorted((v["views"] for v in l["videos"]), reverse=True)
l2 = json.loads(ir("/api/buscar", {**busca, "formato": "longo", "tamanho": "long"})[1]); assert all(v["duracao"] > 1200 for v in l2["videos"]) and l2["cota"]["busca"]["resta"] == q0 - 3
k = json.loads(ir("/api/buscar", {**busca, "formato": "canais"})[1]); n = [len(c["destaques"]) for c in k["videos"]]; assert n and n == sorted(n, reverse=True) and k["cota"]["busca"]["resta"] == q0 - 4 and "salvo" in k["videos"][0]["destaques"][0]
assert ir("/api/enfileirar", {"ref": l["videos"][0]["id"], "formato": "longo"})[0] == 200
x = json.loads(ir("/api/fila")[1])["itens"][-1]; assert x["formato"] == "longo" and x["duracao"] == 480 and servidor.fabrica.proximo()["formato"] == "short"; assert ir("/api/tirar", {"id": x["id"]})[0] == 200
# molde a partir de um vídeo, e anúncio
mv = json.loads(ir("/api/molde-de-video", {"id": l["videos"][0]["id"]})[1]); assert mv["formato"] == "longo" and mv["duracao_longo"] == 600 and mv["ref_video_id"] == l["videos"][0]["id"] and len(json.loads(ir("/api/estado")[1])["moldes"]) == 1
import base64
FOTO = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"f" * 50000).decode(); ma = {**mv, "voz": "caio", "anuncio_ligado": True, "anuncio_nome": "E-book #1", "anuncio_link": "https://loja.com/ebook", "foto": FOTO}
assert ir("/api/molde", {**ma, "anuncio_link": "javascript:alert(1)"})[0] == 400 and ir("/api/molde", {**ma, "anuncio_nome": ""})[0] == 400 and ir("/api/molde", {**ma, "foto": "data:image/jpeg;base64,AAAA"})[0] == 400
x = json.loads(ir("/api/molde", ma)[1]); novo = x["moldes"][-1]; assert novo["anuncio_nome"] == "E-book 1" and novo["anuncio_foto"] and ir(f"/arquivo/molde/{novo['id']}.jpg", Range="bytes=5-9")[0] == 206
y = json.loads(ir("/api/molde", {**ma, "foto": None, "copia_de": novo["id"], "nome": "Cópia"})[1]); assert servidor.foto_do_molde(y["id"]).exists()
assert ir("/api/molde", {**ma, "foto": None, "id": y["id"], "sem_foto": True})[0] == 200 and not servidor.foto_do_molde(y["id"]).exists() and servidor.foto_do_molde(novo["id"]).exists()
assert ir("/api/apagar-molde", {"id": y["id"]})[0] == 200 and ir("/api/apagar-molde", {"id": novo["id"]})[0] == 200 and not servidor.foto_do_molde(novo["id"]).exists() and ir("/api/apagar-molde", {"id": 1})[0] == 400
# senha interna
assert ir("/api/estado", **{"X-Vulto": "errada"})[0] == 403 and ir("/api/tirar", {"id": 1}, **{"X-Vulto": "", "Origin": "null"})[0] == 403
assert ir("/api/estado", Origin="null")[0] == 403 and ir("/painel?k=" + servidor.SEGREDO)[0] == 404
pg = urllib.request.urlopen("http://127.0.0.1:8799/"); assert "Access-Control-Allow-Origin" not in pg.headers and "frame-ancestors 'none'" in pg.headers["Content-Security-Policy"]
assert ir("/../servidor.py")[0] == 404
servidor.banco.rodar("UPDATE videos SET buscado_em=1"); servidor.banco.limpar(); assert servidor.banco.video(vid) is None
novo = servidor.Banco(Path(tmp)); assert len(novo.linhas("SELECT * FROM fila")) == 3
# ---------- produção, com um Claude e um molde de mentira ----------
import producao
from produtor import LimiteDeUso
F = servidor.fabrica
bom = {"titulo": "O neon apaga à noite", "legenda": "Já viu? Comenta APAGOU! #neon #aquario", "palavra_comentario": "apagou", "capa_texto": "ELE APAGA", "analise": "x",
       "roteiro": "Peixe " * 60 + "se inscreve aqui. " + "peixe " * 57 + "Comenta apagou se você não sabia!"}
assert producao.problemas(bom, 45) == [], producao.problemas(bom, 45)
assert any("palavras" in x for x in producao.problemas({**bom, "roteiro": "curto"}, 45)) and any("91" not in x and "92" in x for x in producao.problemas({**bom, "legenda": "#a " + "x" * 99}, 45))
assert producao.parecido(bom, {"titulo": "O Neon apaga à noite!", "descricao": ""}) and producao.parecido({**bom, "roteiro": "um dois três quatro cinco"}, {"titulo": "z", "descricao": "Um, dois, tres quatro CINCO seis"})
assert producao.parecido(bom, {"titulo": "Peixes coloridos", "descricao": "nada igual"}) is None
AN = {"nome": "E-book", "link": "https://loja.com/e", "pedido": ""}; FALA = "E tem o nosso e-book do primeiro aquário, o link está no perfil do canal."; com = {**bom, "roteiro": "Peixe " * 60 + "se inscreve aqui. " + "peixe " * 43 + FALA + " Comenta apagou se você não sabia!", "anuncio": AN}
assert producao.problemas({**com, "anuncio_fala": FALA}, 45) == [] and "cópia exata" in producao.problemas({**com, "anuncio_fala": "outra coisa"}, 45)[0]
pt = Path(tmp) / "tempo"; (pt / "saida").mkdir(parents=True); fs = ["Olha isso - aqui.", "Tem o e-book,", "link no perfil. Comenta!"]
(pt / "cenas.json").write_text(json.dumps({"cenas": [{"fala": x} for x in fs]})); ws = [w for x in fs for w in x.split() if producao.simples(w)]; (pt / "saida/sincronia.json").write_text(json.dumps({"palavras": [{"p": w, "s": k, "e": k + .9} for k, w in enumerate(ws)]}))
assert servidor.fabrica.tempo_do_anuncio(pt, {"anuncio_fala": "Tem o e-book, link no perfil."}) == ([1, 2], 2.95, 9.15), servidor.fabrica.tempo_do_anuncio(pt, {"anuncio_fala": "Tem o e-book, link no perfil."})
passos, plano = [], {}
def falso_json(texto, imagem=None, web=False):
    t = "fatos" if web else "revisao" if "diretor de arte" in texto else "roteiro"; passos.append(t)
    if plano.get(t): raise plano.pop(t)
    return {"roteiro": bom, "revisao": {"cenas": [{"fala": "x"}]}, "fatos": {"fatos": [{"frase": "a", "situacao": "confirmado", "fonte": "javascript:alert(1)"}, {"frase": "b", "situacao": "confirmado", "fonte": "https://x.org"}], "correcoes": [{"de": "não existe", "para": "y"}]}}[t]
def falso_molde(cmd, p, *a, ao_linha=None, limite=0):
    passos.append(cmd); (p / "saida").mkdir(exist_ok=True); (p / "saida/previa.jpg").write_bytes(b"x")
    if cmd == "video":
        ao_linha("  50%  faltam"); (p / "saida/video.mp4").write_bytes(bytes(range(256)) * 10)
    if plano.get(cmd): raise plano.pop(cmd)
    return ""
producao.pedir_json, producao.molde = falso_json, falso_molde
real_rodar = producao.rodar
producao.rodar = lambda a, **k: ""; producao.medir = lambda a: (1080, 1920, 45.2, True)
um = lambda i: next(x for x in json.loads(ir("/api/fila")[1])["itens"] if x["id"] == i)
i1, i2 = [x["id"] for x in json.loads(ir("/api/fila")[1])["itens"]][:2]
# contador: soma o que já tinha, aparece andando só no vídeo em produção e para no fim
assert um(i1)["gasto"] is None and "contando_desde" not in um(i1); B0 = servidor.banco; visto = []; fazer0 = F.fazer
B0.rodar("UPDATE fila SET gasto=100,status='gerando' WHERE id=?", i1); F.fazer = lambda it: (visto.append((um(i1), um(i2))), F.marcar(it["id"])); F.produzir(F.proximo()); F.fazer = fazer0
assert 99 < __import__("time").time() - visto[0][0]["contando_desde"] < 105 and "contando_desde" not in visto[0][1] and 100 <= um(i1)["gasto"] < 105 and "contando_desde" not in um(i1) and F.relogio is None
B0.rodar("UPDATE fila SET gasto=NULL,status='na_fila' WHERE id=?", i1)
plano["video"] = producao.ErroProducao("quebrou"); F.produzir(F.proximo()); assert um(i1)["status"] == "erro" and um(i1)["etapa"] == "video"
assert ir("/api/tentar", {"id": i1})[0] == 200; passos.clear(); F.produzir(F.proximo())
assert passos == ["video"] and um(i1)["status"] == "para_aprovar", passos  # retomou sem refazer o roteiro
assert um(i1)["resultado"]["legenda"] == "Já viu? Comenta APAGOU! Voz: IA #neon #aquario"
r = um(i1)["resultado"]; assert r["fatos"][0]["situacao"] == "nao_confirmado" and not r["fatos"][0]["fonte"] and r["fatos"][1]["situacao"] == "confirmado" and len(r["avisos"]) == 2
plano["fatos"] = LimiteDeUso("x"); assert F.proximo()["id"] == i2; F.produzir(F.proximo()); assert um(i2)["status"] == "gerando" and json.loads(ir("/api/fila")[1])["espera_ate"]
outra = producao.Fabrica(servidor.Banco(Path(tmp)), Path(tmp)); assert outra.proximo()["id"] == i2; passos.clear(); outra.produzir(outra.proximo())  # como se o PC tivesse reiniciado
assert passos[0] == "fatos" and "roteiro" not in passos and um(i2)["status"] == "para_aprovar"
assert ir("/api/tirar", {"id": i2})[0] == 400
c, b = ir(f"/arquivo/{i1}/video.mp4", Range="bytes=10-19"); assert c == 206 and len(b) == 10
assert ir(f"/arquivo/{i1}/dados.json")[0] == 404 and ir("/arquivo/../vulto.db")[0] == 404
m = {"nome": "Mitos", "voz": "bia", "formato": "short", "duracao": 30}; assert len(json.loads(ir("/api/molde", m)[1])["moldes"]) == 2 and ir("/api/molde", {**m, "voz": "x"})[0] == 400
assert ir("/api/enfileirar", {"tema": "x", "molde": 2})[0] == 200 and json.loads(ir("/api/fila")[1])["itens"][-1]["duracao"] == 30
try: real_rodar([sys.executable, "-c", "print('oi'); raise SystemExit('falhou aqui')"]); assert 0
except producao.ErroProducao as e: assert "falhou aqui" in str(e)
# ---------- login oficial ----------
B, C, T = servidor.banco, servidor.carteiro, __import__("time").time
abertos = []; servidor.webbrowser.open = abertos.append
seis = lambda: next(c for c in json.loads(ir("/api/estado")[1])["canais"] if c["id"] == 1)
assert ir("/api/conectar", {"id": 1})[0] == 400 and ir("/api/cliente", {"credencial": "qualquer coisa"})[0] == 400
baixados = Path(tmp) / "baixados"; baixados.mkdir(); contas.downloads = lambda: baixados
pr = lambda **k: ir("/api/procurar", {"desde": T() - 60, **k}); assert json.loads(pr()[1]) == {"pronto": False, "antigo": None}
(baixados / "client_secret_1.json").write_text(json.dumps({"web": {"client_id": "9-x.apps.googleusercontent.com"}})); assert pr()[0] == 400 and "computador" in pr()[1]
(baixados / "client_secret_1.json").write_text(json.dumps({"installed": {"client_id": "77-abc.apps.googleusercontent.com", "client_secret": "GOCSPX-x", "project_id": "vulto-77"}}))
r = json.loads(ir("/api/procurar", {"desde": T() + 60})[1]); assert not r["pronto"] and r["antigo"] and not json.loads(ir("/api/estado")[1])["cliente"]  # arquivo velho só com a pessoa confirmando
assert json.loads(pr()[1])["pronto"]; e = json.loads(ir("/api/estado")[1]); assert e["cliente"] and e["ativar"].endswith("apiid=youtube.googleapis.com,youtubeanalytics.googleapis.com&project=vulto-77")
cred = json.dumps({"installed": {"client_id": "123-abc.apps.googleusercontent.com", "client_secret": "GOCSPX-segredo"}})
assert ir("/api/cliente", {"credencial": cred})[0] == 200 and "GOCSPX" not in ir("/api/estado")[1]
def entrar(**q):
    assert ir("/api/conectar", {"id": 1})[0] == 200; u = dict(parse_qsl(urlsplit(abertos[-1]).query)); assert abertos[-1].startswith("https://accounts.google.com/") and u["code_challenge_method"] == "S256"
    from urllib.parse import urlencode; return ir("/oauth?" + urlencode({"state": u["state"], "code": "c", **q}))[1]
assert "expirou" in ir("/oauth?state=falso&code=x")[1] and not seis()["conectado"]
assert "cancelado" in entrar(error="access_denied", code=""); G["escopo"] = contas.ESCOPOS[0]; assert "Faltou marcar" in entrar(); G.pop("escopo"); assert not seis()["conectado"]
assert "Canal conectado" in entrar() and seis()["conectado"] and seis()["youtube_nome"] == "Meu canal"
assert b"LONGO" not in (Path(tmp) / "cofre/canal-1.bin").read_bytes() and "LONGO" not in ir("/api/estado")[1]
servidor.cofre.apagar("youtube"); assert ir("/api/buscar", {**busca, "texto": "sem chave"})[0] == 200  # busca pelo login
# ---------- aprovar, enviar, agendar ----------
C.passo(); assert not G["sessoes"]  # nada sobe sem aprovação
amanha = int(T()) + 86400
assert ir("/api/aprovar", {"id": i1, "quando": amanha})[0] == 400  # falta dizer se é para crianças
assert ir("/api/aprovar", {"id": i1, "quando": T() - 5, "infantil": False})[0] == 400 and ir("/api/aprovar", {"id": i1, "quando": amanha, "infantil": False, "legenda": "#a " + "x" * 100})[0] == 400 and um(i1)["status"] == "para_aprovar"
assert ir("/api/aprovar", {"id": i1, "quando": amanha, "infantil": False, "titulo": "Novo título"})[0] == 200 and um(i1)["status"] == "aprovado"
G["falhar"] = "meio"; C.passo(); assert um(i1)["status"] == "enviando" and len(G["sessoes"]) == 1 and not G["videos"]
C.espera.clear(); C.passo(); a = um(i1); assert a["status"] == "agendado" and len(G["sessoes"]) == 1 and len(G["videos"]) == 1, a
v = G["videos"]["yt1"]; assert G["sessoes"]["1"]["bytes"] == bytes(range(256)) * 10 and v["status"]["privacyStatus"] == "private" and v["status"]["publishAt"].endswith("Z") and v["status"]["selfDeclaredMadeForKids"] is False and v["snippet"]["title"] == "Novo título"
(F.pasta(i1) / "saida/capa.jpg").write_bytes(b"\xff\xd8\xffcapa"); G["proc"] = "processing"; C.espera.clear(); C.passo(); assert not G["capas"]; G["proc"] = "succeeded"; C.espera.clear(); C.passo(); assert G["capas"][0][0] == "yt1" and um(i1)["capa_ok"] == 1
G["falhar"] = "atualizar"; assert ir("/api/aprovar", {"id": i1, "quando": amanha + 60, "titulo": "Outro"})[0] == 400 and um(i1)["titulo"] == "Novo título" and um(i1)["agendado_para"] == amanha
assert ir("/api/aprovar", {"id": i1, "quando": amanha + 60, "titulo": "Outro"})[0] == 200 and G["videos"]["yt1"]["snippet"]["title"] == "Outro"
assert ir("/api/descartar", {"id": i1})[0] == 400 and ir("/api/tirar", {"id": i1})[0] == 400
B.rodar("UPDATE fila SET agendado_para=? WHERE id=?", T() - 120, i1); C.espera.clear(); C.passo(); assert um(i1)["status"] == "agendado"  # ainda privado: não finge que postou
G["videos"]["yt1"]["status"]["privacyStatus"] = "public"; C.espera.clear(); C.passo(); assert um(i1)["status"] == "postado"
assert ir("/api/apagar", {"ids": [i1, i2]})[0] == 200 and not (F.pasta(i1) / "saida/video.mp4").exists() and (F.pasta(i1) / "saida/capa.jpg").exists() and (F.pasta(i2) / "saida/video.mp4").exists()
# resposta perdida no fim: não envia duas vezes
assert ir("/api/aprovar", {"id": i2})[0] == 200; C.passo(); assert um(i2)["status"] == "aprovado" and len(G["sessoes"]) == 1  # aprovado sem horário espera
from datetime import date, timedelta
dia = (date.today() + timedelta(days=2)).isoformat(); g = json.loads(ir("/api/agendar", {"dia": dia})[1]); assert len(g["agendados"]) == 1 and datetime.fromtimestamp(g["agendados"][0]["quando"]).strftime("%Y-%m-%d %H:%M") == dia + " 12:00"
G["falhar"] = "fim"; C.passo(); C.espera.clear(); C.passo(); assert um(i2)["status"] == "agendado" and len(G["videos"]) == 2 and len(G["sessoes"]) == 2
assert ir("/api/desaprovar", {"id": i2})[0] == 200 and "publishAt" not in G["videos"]["yt2"]["status"] and um(i2)["agendado_para"] is None
# horário que passou volta para aprovação, login vencido espera
novo_id = lambda: (ir("/api/enfileirar", {"tema": "y"}), um(max(x["id"] for x in json.loads(ir("/api/fila")[1])["itens"]))["id"])[1]
def pronto(formato="short", **d):
    i = novo_id(); F.gravar(i, {**bom, "avisos": [], "fatos": [], "segundos": 45, **d}); (F.pasta(i) / "saida").mkdir(); (F.pasta(i) / "saida/video.mp4").write_bytes(b"v" * 999); B.rodar("UPDATE fila SET status='para_aprovar',formato=? WHERE id=?", formato, i); return i
i3 = pronto(); assert ir("/api/aprovar", {"id": i3, "quando": amanha})[0] == 200; B.rodar("UPDATE fila SET agendado_para=? WHERE id=?", T() - 9, i3); C.passo(); assert um(i3)["status"] == "para_aprovar" and "passou" in um(i3)["erro"]
assert ir("/api/aprovar", {"id": i3, "quando": amanha})[0] == 200; servidor.contas.curtos.clear(); G["token"] = 400; C.passo(); assert um(i3)["status"] == "aprovado" and not seis()["conectado"] and len(G["sessoes"]) == 2; G["token"] = 200; assert "Canal conectado" in entrar()
C.passo(); assert um(i3)["status"] == "agendado"
# postagem automática: desligada por padrão; ligada, só vídeo sem aviso
i4 = pronto(); assert not C.sozinho(i4) and um(i4)["status"] == "para_aprovar"; assert ir("/api/automatico", {"id": 1, "ligar": True})[0] == 200
i5 = pronto(avisos=["confira"]); assert not C.sozinho(i5) and C.sozinho(i4) and um(i4)["status"] == "aprovado" and um(i4)["agendado_para"] > T(); assert ir("/api/automatico", {"id": 1, "ligar": False})[0] == 200
assert ir("/api/capa-arquivo", {"id": i5, "imagem": "data:image/jpeg;base64,AAAA"})[0] == 400 and ir("/api/descartar", {"id": i5})[0] == 200 and not F.pasta(i5).exists()
# canais e horários
can = {"nome": "Outro", "nicho": "plantas", "longos_dia": 0, "horarios_longo": "", "shorts_dia": 2, "horarios_short": "09:00, 25:00"}
assert ir("/api/canal", can)[0] == 400 and ir("/api/canal", {**can, "horarios_short": "09:00"})[0] == 400 and ir("/api/canal", {**can, "horarios_short": "09:00, 10:30"})[0] == 200
# resultados
G["sem_inscritos"] = 1; r = json.loads(ir("/api/desempenho", {"dias": 28})[1]); d = r["canais"][0]; assert d["total"]["views"] == 50 and d["short"]["views"] == 50 and len(d["videos"]) == 2 and "subscribersGained" not in d["videos"][0] and not r["erros"], r
assert "poucos vídeos" in ir("/api/resumo", {"dias": 28})[1]
# ---------- vídeo longo ----------
P6 = {"analise": "x", "titulo": "Seu primeiro aquário", "descricao": "Um guia. #aquario #peixes", "palavra_comentario": "aquário", "capa_texto": "COMECE CERTO", "capitulos": [{"nome": f"Parte {k}", "pontos": "z"} for k in range(1, 4)]}
chamadas = []
def json_longo(texto, imagem=None, web=False):
    if web: chamadas.append("fatos"); return {"fatos": [{"frase": "a", "situacao": "confirmado", "fonte": "https://x.org"}], "correcoes": []}
    if "planeja vídeos" in texto: chamadas.append("plano"); return P6
    if "diretor de arte" in texto: chamadas.append("arte"); return {"cenas": {"1": {"fala": "MUDOU", "camera": "perto"}, "2": {"camera": "ruim"}, "99": {}}}
    if "3 a 5 assuntos" in texto: return {"shorts": [{"tema": f"t{k}", "gancho": "g"} for k in range(4)]}
    if "Escreva o anúncio falado" in texto: chamadas.append("anuncio"); return {"texto": "E se você quer começar sem erro, o nosso e-book mostra cada passo do primeiro aquário, e o link está na descrição."}
    chamadas.append("parte"); n = int(re.search(r"perto de (\d+) palavras", texto)[1])
    if plano.get("parte") and chamadas.count("parte") == 3: raise plano.pop("parte")
    return {"texto": " ".join(["peixe"] * (n - 6)) + (" se inscreve no canal." if "se inscreve no canal" in texto.split("- Precisa ter")[1].split("- Só o texto")[0] else "") + (" Comenta aquário aqui." if "só o FINAL" in texto else "")}
def molde_longo(cmd, p, *a, ao_linha=None, limite=0):
    (p / "saida").mkdir(exist_ok=True)
    if cmd == "cenas": assert a == ("longo",); (p / "cenas.json").write_text(json.dumps({"formato": "longo", "cenas": [{"fala": f"f{k}", **({"capitulo": "c"} if k in (3, 9) else {})} for k in range(20)]}), encoding="utf-8")
    if cmd == "validar" and "ruim" in (p / "cenas.json").read_text(encoding="utf-8"): raise producao.ErroProducao("câmera")
    if cmd == "video": (p / "saida/video.mp4").write_bytes(b"v" * 999); return "Capítulos para a descrição do YouTube:\n0:00 Começo\n0:20 1. Parte 1\nVídeo pronto: x"
    return ""
producao.pedir_json, producao.molde = json_longo, molde_longo; servidor.pedir_json = json_longo
def rodar_longo(a, **k):
    if a[0] == "ffmpeg": Path(a[-1]).write_bytes(b"x"); return ""
    return ""
producao.rodar = rodar_longo; producao.medir = lambda a: (1920, 1080, 181.0, True)
B.rodar("UPDATE moldes SET anuncio_ligado=1,anuncio_nome='E-book',anuncio_link='https://loja.com/e' WHERE id=1"); cartoes = []
F.tempo_do_anuncio = lambda p, d: ([4], 1, 5); F.mostrar_anuncio = lambda it, d: cartoes.append(d["anuncio"]["nome"])
B.rodar("DELETE FROM fila WHERE status IN ('na_fila','gerando')"); assert ir("/api/enfileirar", {"tema": "primeiro aquário", "formato": "longo", "duracao": 180})[0] == 200
il = F.proximo()["id"]; plano["parte"] = LimiteDeUso("x"); F.produzir(F.proximo()); assert um(il)["status"] == "gerando"
F.produzir(F.proximo()); x = um(il); assert x["status"] == "para_aprovar", x["erro"]; assert chamadas.count("plano") == 1 and chamadas.count("parte") == 6, chamadas  # não refaz o que já escreveu
assert x["resultado"]["legenda"].count("voz de inteligência artificial") == 1
d = x["resultado"]; assert cartoes == ["E-book"] and chamadas.count("anuncio") == 1 and "E-book: https://loja.com/e" in d["legenda"] and d["anuncio_fala"] in d["roteiro"]
assert d["roteiro"].count("\n\n# ") == 3 and "0:20 1. Parte 1" in d["legenda"] and d["legenda"].endswith("#aquario #peixes") and chamadas.count("fatos") == 2 and d["avisos"] == [], d
cj = F.ler(il, "cenas.json")["cenas"]; assert cj[0] == {"camera": "perto", "fala": "f0"} and cj[1] == {"fala": "f1"} and len(cj) == 20
g = json.loads(ir("/api/sugerir", {"id": il})[1])
# o Short tirado de um longo sai com o molde do longo, mesmo sendo molde só de longos, e avisa se o molde sumiu
antigo = B.linhas("SELECT molde_id FROM fila WHERE id=?", il)[0]["molde_id"]; B.rodar("INSERT INTO moldes(id,nome,skill,voz,formato,duracao,instrucoes,estilo) VALUES(77,'Do longo','shorts-aquario-3d','bia','longo',45,'','realista')"); B.rodar("UPDATE fila SET molde_id=77 WHERE id=?", il)
assert json.loads(ir("/api/sugerir", {"id": il})[1])["molde"] == "Do longo" and ir("/api/enfileirar", {"tema": "herda", "origem": il, "molde": antigo})[0] == 200
x = json.loads(ir("/api/fila")[1])["itens"][-1]; assert x["molde_id"] == 77 and x["formato"] == "short" and x["duracao"] == 45; B.rodar("DELETE FROM fila WHERE id=?", x["id"]); B.rodar("DELETE FROM moldes WHERE id=77")
assert ir("/api/enfileirar", {"tema": "herda", "origem": il})[0] == 400; B.rodar("UPDATE fila SET molde_id=? WHERE id=?", antigo, il)
assert len(g["shorts"]) == 4 and ir("/api/enfileirar", {"tema": "t0", "origem": g["origem"]})[0] == 200
assert ir("/api/desconectar", {"id": 1})[0] == 200 and not servidor.cofre.tem("canal-1") and not seis()["conectado"]
assert ir("/api/chave", {"chave": K})[0] == 200
servidor.banco.rodar("UPDATE cota SET usado=100 WHERE tipo='busca'"); c, r = ir("/api/buscar", {**busca, "texto": "novo"}); assert c == 400 and "cota" in r
# ---------- estilos ----------
import acervo, estilos
assert json.loads(ir("/api/estado")[1])["moldes"][0]["estilo"] == "aquario3d" and set(json.loads(ir("/api/estado")[1])["estilos"]) == set(estilos.ESTILOS)
mr = {"nome": "Real", "voz": "bruno", "formato": "short", "duracao": 45, "estilo": "realista"}
assert ir("/api/molde", {**mr, "estilo": "xyz"})[0] == 400 and ir("/api/molde", {**mr, "estilo": "livre", "estilo_texto": ""})[0] == 400
mr = json.loads(ir("/api/molde", mr)[1]); mid = mr["id"]; assert mr["moldes"][-1]["estilo"] == "realista"
class Banco2(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        cod, base2 = 200, f"http://127.0.0.1:{self.server.server_port}"
        if "/videos/" in self.path and self.headers.get("Authorization") != "C" * 40: cod, r = 401, {}
        elif "/videos/" in self.path: r = {"videos": [{"duration": 9, "image": base2 + "/m.jpg", "url": "https://pexels.com/v", "user": {"name": "Ana"}, "video_files": [{"file_type": "video/mp4", "link": base2 + "/a.mp4", "width": 1080, "height": 1920}, {"file_type": "video/mp4", "link": "file:///c:/x", "width": 1080, "height": 1920}]}]}
        else: r = {"results": [{"url": base2 + "/f.jpg", "thumbnail": base2 + "/t.jpg", "width": 2000, "height": 1500, "license": "by", "license_version": "4.0", "creator": "Bia", "foreign_landing_url": "https://x.org/f", "source": "flickr"}, {"url": base2 + "/p.jpg", "width": 200, "height": 100, "license": "cc0"}]}
        if "/w/api.php" in self.path: G["commons"] = G.get("commons", 0) + 1; ii = lambda **k: {"imageinfo": [{"mime": "image/jpeg", "width": 2000, "height": 1500, "thumburl": base2 + "/c.jpg", "descriptionurl": "https://c.org", "extmetadata": {"LicenseShortName": {"value": k["l"]}, "Artist": {"value": "<a href=x>Rui</a>"}}}]}; r = {"error": {"code": "cirrussearch-too-busy-error"}} if G["commons"] == 1 else {"query": {"pages": {"1": ii(l="CC BY-SA 4.0"), "2": ii(l="CC0")}}}
        b = json.dumps(r).encode() if "?" in self.path else b"\xff\xd8\xff" + b"i" * 5000 if ".jpg" in self.path else b"<html>" * 900
        self.send_response(cod); self.send_header("Content-Type", "image/jpeg" if ".jpg" in self.path else "video/mp4" if ".mp4" in self.path else "text/html"); self.end_headers(); self.wfile.write(b)
b2 = ThreadingHTTPServer(("127.0.0.1", 0), Banco2); threading.Thread(target=b2.serve_forever, daemon=True).start(); acervo.PEXELS = acervo.OPENVERSE = acervo.COMMONS = acervo.INATURALIST = f"http://127.0.0.1:{b2.server_port}"
assert ir("/api/pexels", {"chave": "x"})[0] == 400 and ir("/api/pexels", {"chave": "D" * 40})[0] == 400 and not servidor.cofre.tem("pexels") and ir("/api/pexels", {"chave": "C" * 40})[0] == 200
assert "C" * 40 not in ir("/api/estado")[1] and json.loads(ir("/api/estado")[1])["pexels"]
r = acervo.buscar("betta <fish>", "C" * 40, True, True); assert [(x["tipo"], x["banco"]) for x in r] == [("video", "Pexels"), ("foto", "Wikimedia Commons"), ("foto", "Wikimedia Commons"), ("foto", "flickr")] and r[1]["autor"] == "Rui" and not r[1]["credito"] and r[3]["licenca"] == "CC BY 4.0", r
assert not any(x["credito"] for x in acervo.buscar("betta", None, True, False))
assert acervo.baixar(acervo.PEXELS + "/f.jpg", Path(tmp) / "f.jpg") and not acervo.baixar(acervo.PEXELS + "/pagina", Path(tmp) / "g.jpg") and not acervo.baixar("file:///c:/windows/win.ini", Path(tmp) / "h.jpg") and not list(Path(tmp).glob("*.parte"))
ordem = []
def falso_desenhar(cmd, p, *a, ao_linha=None, limite=0):
    ordem.append(cmd); (p / "saida").mkdir(exist_ok=True) if cmd != "validar" else None
    if cmd == "dividir": x = json.loads((p / "planos.json").read_text(encoding="utf-8")); x["cenas"] = [{"fala": f, "tipo": "take"} for f in ["Olha isso agora.", "Tem dois lados.", "Se inscreve aqui.", "O peixe nada.", "Comenta apagou!"]]; (p / "planos.json").write_text(json.dumps(x), encoding="utf-8")
    if cmd == "folha": Path(a[1]).write_bytes(b"x")
    if cmd == "video": (p / "saida/video.mp4").write_bytes(b"v" * 999)
    return "ok x" if cmd == "validar" else ""
def json_estilo(texto, imagem=None, web=False):
    if web: return {"fatos": [{"frase": "a", "situacao": "confirmado", "fonte": "https://x.org"}], "correcoes": []}
    if "vão cobrir cenas" in texto: assert imagem; return {"boas": ["1B", "9Z", 3]}
    if "Escolha a melhor imagem" in texto: assert imagem; return {str(k): "A" if k != 4 else "nenhuma" for k in range(1, 7)}
    if "diretor de arte" in texto: return {"cenas": {"1": {"tipo": "numero", "texto": "9", "busca": "betta"}, "2": {"tipo": "comparar", "busca": "bowl", "itens": [{"nome": "A", "valor": "1"}, {"nome": "B", "valor": "2"}]}, "4": {"tipo": "avatar", "busca": "tank"}, "5": "torto"}, "reserva": [{"busca": "coral"}, "x"], "capa": {"busca": "fish"}}
    return bom
producao.pedir_json, producao.desenhar = json_estilo, falso_desenhar
producao.rodar = lambda a, **k: ""; producao.medir = lambda a: (1080, 1920, 45.0, True)
B.rodar("DELETE FROM fila WHERE status IN ('na_fila','gerando')"); assert ir("/api/enfileirar", {"tema": "betta", "molde": mid})[0] == 200; ie = F.proximo()["id"]; F.produzir(F.proximo()); x = um(ie); assert x["status"] == "para_aprovar", x["erro"]
pl = F.ler(ie, "planos.json"); cs = pl["cenas"]; assert [c["tipo"] for c in cs] == ["take", "comparar", "take", "take", "take"] and cs[2]["inscreva"] and cs[4]["comente"] and all(c["midia"] for c in cs), cs
assert ordem[0] == "dividir" and ordem[-2:] == ["video", "capa"] and not (F.pasta(ie) / "cenas.json").exists() and not list((F.pasta(ie) / "midia").glob("mini_*")) and "Voz: IA" in x["resultado"]["legenda"]
B.rodar("UPDATE moldes SET estilo='aquario3d' WHERE id=?", mid); assert F.estilo(ie, {"estilo": "aquario3d"}) == "realista"; ordem.clear(); servidor.desenhar = falso_desenhar; assert ir("/api/capa-texto", {"id": ie, "texto": "OI"})[0] == 200 and ordem == ["capa"]
st = lambda: servidor.carteiro._status({"id": ie, "imediato": 0, "agendado_para": None}, {"infantil": 0}); assert "containsSyntheticMedia" not in st(); F.gravar(ie, {**F.ler(ie), "ia_realista": True}); assert st()["containsSyntheticMedia"] is True
B.rodar("UPDATE moldes SET estilo='massinha' WHERE id=?", mid); producao.imagem.pronto = lambda: False; ir("/api/enfileirar", {"tema": "x", "molde": mid}); iz = F.proximo()["id"]; F.produzir(F.proximo()); assert um(iz)["status"] == "erro" and "gerador de imagens" in um(iz)["erro"]
feitas, vez = [], []
def falso_criar(rodar, texto, saida, largura, altura, semente=1, referencia=None): feitas.append((Path(saida).stem, bool(referencia))); Path(saida).write_bytes(b"i"); return True
def json_avatar(texto, imagem=None, web=False):
    if "mesma pessoa em 5 fotos" in texto: vez.append(1); return {"erradas": ["1B", "9"] if len(vez) == 1 else []}
    if "onde estão a boca" in texto: return {"boca": [35, 30, 65, 45], "olhos": [30, 20, 70, 27]}
    return json_estilo(texto, imagem, web)
producao.imagem.pronto = lambda: True; producao.imagem.criar = falso_criar; producao.pedir_json = json_avatar; B.rodar("UPDATE moldes SET estilo='avatar' WHERE id=?", mid)
for q in range(2): ir("/api/enfileirar", {"tema": "x", "molde": mid}); iv = F.proximo()["id"]; F.produzir(F.proximo()); assert um(iv)["status"] == "para_aprovar", um(iv)["erro"]; assert json.loads((F.pasta(iv) / "avatar/avatar.json").read_text())["boca"] == [202, 307, 374, 461] and F.ler(iv)["ia_realista"]
assert [f for f in feitas if f[0] in ("neutra", "a", "e", "o", "pisca")] == [("neutra", False), ("a", True), ("e", True), ("o", True), ("pisca", True), ("a", True)], feitas
for q in ("realista.mp4", "cinema.jpg"):
    with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8799/arquivo/exemplo/" + q, headers={"X-Vulto": servidor.SEGREDO})) as r: assert r.status == 200 and len(r.read()) > 9000
assert ir("/arquivo/exemplo/app.js")[0] == 404 and ir("/arquivo/exemplo/../app.mp4")[0] == 404 and json.loads(ir("/api/estado")[1])["estilos"]["aquario3d"]["exemplo"]
n = len(servidor.moldes()); servidor.moldes_prontos(); servidor.moldes_prontos(); assert len(servidor.moldes()) == n + 4 and all(m["voz"] in servidor.VOZES and m["estilo"] in estilos.ESTILOS and len(m["instrucoes"]) < 1500 for m in servidor.moldes())
# ---------- revisão geral (1.3.0) ----------
import threading, postagem
# tirar da fila apaga os arquivos, e o número de um vídeo antigo nunca volta
v1 = novo_id(); F.gravar(v1, {"titulo": "velho"}); F.gravar(v1, {"plano": 1}, "rascunho.json"); assert ir("/api/tirar", {"id": v1})[0] == 200 and not F.pasta(v1).exists()
F.pasta(v1 + 5).mkdir(parents=True); v2 = novo_id(); assert v2 == v1 + 6 and um(v2)["titulo"] is None; ir("/api/tirar", {"id": v2})
# recusado no envio: volta para a pessoa, com o motivo, e dá para excluir; erro de produção não entra por aqui
v3 = pronto(); B.rodar("UPDATE fila SET status='erro',etapa='envio',erro='recusado' WHERE id=?", v3); assert ir("/api/desaprovar", {"id": v3})[0] == 200 and um(v3)["status"] == "para_aprovar" and um(v3)["erro"] == "recusado" and ir("/api/descartar", {"id": v3})[0] == 200
v4 = novo_id(); B.rodar("UPDATE fila SET status='erro',etapa='video' WHERE id=?", v4); assert ir("/api/desaprovar", {"id": v4})[0] == 400; ir("/api/tirar", {"id": v4})
# dois no mesmo horário: avisa; o mesmo vídeo pode manter o dele
hora = T() + 40 * 86400; a1, a2 = pronto(), pronto(); assert ir("/api/aprovar", {"id": a1, "quando": hora, "infantil": False})[0] == 200; c, t = ir("/api/aprovar", {"id": a2, "quando": hora + 20}); assert c == 400 and "nesse horário" in t
assert ir("/api/aprovar", {"id": a1, "quando": hora})[0] == 200 and ir("/api/aprovar", {"id": a2, "quando": hora + 3600})[0] == 200
# durante um envio, os outros vídeos continuam livres e o que está subindo não
B.rodar("UPDATE fila SET status='aprovado',agendado_para=NULL WHERE id=?", a2); http0, dentro, solta = postagem.http, threading.Event(), threading.Event()
def http_lento(m, u, *a, **k): dentro.set(); solta.wait(20); return http0(m, u, *a, **k)
B.rodar("UPDATE fila SET status='para_aprovar',agendado_para=NULL WHERE status IN ('aprovado','enviando') AND id NOT IN (?,?)", a1, a2); C.espera.clear(); B.rodar("UPDATE canais SET conectado=1"); servidor.contas.curtos[um(a1)["canal_id"]] = ("t", T() + 999); postagem.http = http_lento; fio = threading.Thread(target=C.passo); fio.start(); assert dentro.wait(10), "não começou a enviar"
t0 = T(); assert ir("/api/desaprovar", {"id": a2})[0] == 200 and T() - t0 < 2 and um(a1)["status"] == "enviando" and ir("/api/desaprovar", {"id": a1})[0] == 400; solta.set(); fio.join(); postagem.http = http0; assert um(a1)["status"] == "agendado", um(a1)
# categoria do canal, canal removido e avatar que não passa para outro molde
base = {"nome": "Outro", "nicho": "finanças", "longos_dia": 0, "shorts_dia": 0, "categoria": "27"}; assert ir("/api/canal", base)[0] == 200 and ir("/api/canal", {**base, "categoria": "99"})[0] == 400
cs = json.loads(ir("/api/estado")[1])["canais"]; assert cs[-1]["categoria"] == "27" and cs[0]["categoria"] == "15" and C._snippet({**um(a1), "canal_id": cs[-1]["id"]})["categoryId"] == "27"
assert ir("/api/apagar-canal", {"id": cs[0]["id"]})[0] == 400 and ir("/api/apagar-canal", {"id": cs[-1]["id"]})[0] == 200 and len(json.loads(ir("/api/estado")[1])["canais"]) == len(cs) - 1
mx = servidor.guardar_molde({"nome": "x", "voz": "bia", "formato": "ambos", "duracao": 45})["id"]; (Path(tmp) / f"avatares/{mx}-m").mkdir(parents=True); servidor.apagar_molde({"id": mx}); assert not (Path(tmp) / f"avatares/{mx}-m").exists()
print("Tudo certo: todos os testes passaram.")
