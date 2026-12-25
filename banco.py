"""Tudo que o Vulto lembra fica num arquivo só: vulto.db, na pasta de dados."""
import json
import sqlite3
import time
from contextlib import contextmanager

DIA = 86400
ESQUEMA = """
CREATE TABLE IF NOT EXISTS canais(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, nicho TEXT, idioma TEXT, conectado INTEGER DEFAULT 0, postar_sozinho INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS videos(id TEXT PRIMARY KEY, dados TEXT, buscado_em REAL);
CREATE TABLE IF NOT EXISTS buscas(chave TEXT PRIMARY KEY, dados TEXT, em REAL);
CREATE TABLE IF NOT EXISTS salvos(video_id TEXT PRIMARY KEY, em REAL);
CREATE TABLE IF NOT EXISTS analises(video_id TEXT PRIMARY KEY, dados TEXT, em REAL);
CREATE TABLE IF NOT EXISTS fila(id INTEGER PRIMARY KEY, formato TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'na_fila', canal_id INTEGER, molde TEXT, duracao INTEGER, tema TEXT, ref_video_id TEXT, variacao INTEGER DEFAULT 1, criado_em REAL);
CREATE TABLE IF NOT EXISTS config(nome TEXT PRIMARY KEY, valor REAL);
CREATE TABLE IF NOT EXISTS moldes(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, skill TEXT NOT NULL, exemplo TEXT, voz TEXT, formato TEXT, duracao INTEGER, instrucoes TEXT);
CREATE TABLE IF NOT EXISTS resultados(canal_id INTEGER, dias INTEGER, dados TEXT, em REAL, PRIMARY KEY(canal_id, dias));
CREATE TABLE IF NOT EXISTS cota(dia TEXT, tipo TEXT, usado INTEGER, PRIMARY KEY(dia, tipo));
"""


# colunas que chegaram depois: entram sem mexer no que já existe
NOVAS = {
    "moldes": {"duracao_longo": "INTEGER DEFAULT 480", "ref_video_id": "TEXT", "anuncio_ligado": "INTEGER DEFAULT 0", "anuncio_nome": "TEXT", "anuncio_link": "TEXT", "anuncio_fala": "TEXT", "anuncio_foto": "INTEGER", "estilo": "TEXT DEFAULT 'aquario3d'", "estilo_texto": "TEXT DEFAULT ''"},
    "fila": {"etapa": "TEXT", "progresso": "INTEGER", "erro": "TEXT", "molde_id": "INTEGER DEFAULT 1", "agendado_para": "REAL", "imediato": "INTEGER DEFAULT 0", "youtube_id": "TEXT", "enviado_em": "REAL",
             "postado_em": "REAL", "capa_ok": "INTEGER", "apagado": "INTEGER DEFAULT 0", "origem": "INTEGER", "gasto": "REAL"},
    "canais": {"youtube_id": "TEXT", "youtube_nome": "TEXT", "foto": "TEXT", "infantil": "INTEGER", "molde_id": "INTEGER", "longos_dia": "INTEGER DEFAULT 1", "shorts_dia": "INTEGER DEFAULT 2",
               "horarios_longo": "TEXT DEFAULT '18:00'", "horarios_short": "TEXT DEFAULT '12:00, 19:00'", "categoria": "TEXT DEFAULT '15'"}}


class Banco:
    def __init__(self, pasta):
        pasta.mkdir(parents=True, exist_ok=True)
        self.arq = pasta / "vulto.db"
        with self.con() as c:
            c.executescript(ESQUEMA)
            for tabela, colunas in NOVAS.items():
                tem = {x["name"] for x in c.execute(f"PRAGMA table_info({tabela})")}
                for col, tipo in colunas.items():
                    if col not in tem:
                        c.execute(f"ALTER TABLE {tabela} ADD COLUMN {col} {tipo}")
            # as vozes antigas saíram da lista em 23/12/2026
            c.execute("UPDATE moldes SET voz=CASE voz WHEN 'dora' THEN 'livia' WHEN 'santa' THEN 'bruno' ELSE 'caio' END WHERE voz IN ('alex','santa','dora')")
            if not c.execute("SELECT 1 FROM moldes").fetchone():
                c.execute("INSERT INTO moldes(nome,skill,exemplo,voz,formato,duracao,instrucoes) VALUES('Aquário 3D','shorts-aquario-3d','O betta constrói uma casa de bolhas','caio','ambos',45,'')")
            if not c.execute("SELECT 1 FROM canais").fetchone():
                c.execute("INSERT INTO canais(nome,nicho,idioma) VALUES('Meu canal','aquário','pt')")
        self.limpar()

    @contextmanager
    def con(self):
        c = sqlite3.connect(self.arq, timeout=15)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def limpar(self):
        """Regra do YouTube: dados de vídeos de terceiros ficam no máximo 30 dias. Usamos 29."""
        lim = time.time() - 29 * DIA
        with self.con() as c:
            c.execute("UPDATE videos SET dados=NULL WHERE buscado_em<?", (lim,))
            c.execute("DELETE FROM analises WHERE em<?", (lim,))
            c.execute("DELETE FROM resultados WHERE em<?", (lim,))
            c.execute("DELETE FROM buscas WHERE em<?", (time.time() - DIA,))

    def linhas(self, sql, *a):
        with self.con() as c:
            return [dict(x) for x in c.execute(sql, a)]

    def rodar(self, sql, *a):
        with self.con() as c:
            return c.execute(sql, a).rowcount

    def guardar_videos(self, vs):
        with self.con() as c:
            c.executemany("INSERT OR REPLACE INTO videos VALUES(?,?,?)", [(v["id"], json.dumps(v), time.time()) for v in vs])

    def video(self, vid):
        r = self.linhas("SELECT dados FROM videos WHERE id=?", vid)
        return json.loads(r[0]["dados"]) if r and r[0]["dados"] else None

    def gastar(self, dia, tipo, n=1):
        self.rodar("INSERT INTO cota VALUES(?,?,?) ON CONFLICT(dia,tipo) DO UPDATE SET usado=usado+excluded.usado", dia, tipo, n)

    def cota(self, dia):
        return {x["tipo"]: x["usado"] for x in self.linhas("SELECT tipo,usado FROM cota WHERE dia=?", dia)}
