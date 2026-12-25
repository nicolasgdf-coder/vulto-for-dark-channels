# -*- coding: utf-8 -*-
"""Lê o roteiro.txt e monta sozinho um primeiro cenas.json, escolhendo o visual pelas palavras da fala."""
import json, re
from cenas import norm, palavras

ORACAO = {'que', 'porque', 'mas', 'quando', 'entao', 'para', 'se', 'como', 'enquanto', 'por', 'com', 'sem', 'ate', 'e', 'ou', 'onde'}
def dividir(fr, lo, hi):
    """Parte uma frase em pedaços de lo a hi palavras, de preferência nas vírgulas."""
    ws = fr.split(); r = []
    while len(ws) > hi:
        best, bi = -9, hi
        for i in range(lo, min(hi, len(ws) - 2) + 1):
            s = (3 if ws[i - 1][-1] in ',;:' else 1.5 if norm(ws[i]) in ORACAO else 0) - abs(i - (lo + hi) / 2) * .25 - (3 if norm(ws[i - 1]) in ORACAO | {'o', 'a', 'os', 'as', 'um', 'uma', 'de', 'do', 'da', 'no', 'na', 'seu', 'sua'} else 0)
            if s > best: best, bi = s, i
        r.append(' '.join(ws[:bi])); ws = ws[bi:]
    return r + ([' '.join(ws)] if ws else [])

PEIXES = [('betta', r'\bbettas?\b'), ('kinguio', r'kinguio|peixe dourado|goldfish'), ('neon', r'\bneons?\b|tetra'), ('guppy', r'guppy|lebiste'), ('corydora', r'cor[iy]dora|limpa.?fundo'), ('acara', r'acara|bandeira'), ('caramujo', r'caramujo|caracol'), ('camarao', r'camar')]
P = lambda acao='nadar', tam='medio', hum='feliz': [{'tipo': None, 'acao': acao, 'tamanho': tam, 'humor': hum}]
# (o que procurar na fala, visual, texto da placa, cor). A primeira regra que combinar vale.
REGRAS = [
 (r'\binscrev', {'cenario': 'sala', 'camera': 'media', 'apresentador': 'acenar', 'inscreva': True}, None, None),
 (r'\bcoment[ae]\b', {'camera': 'perto', 'peixes': P('parado', 'grande', 'bocao'), 'elementos': ['bolhas'], 'comente': True}, None, None),
 (r'mentira|\bmito\b|nao e verdade', {'cenario': 'sala', 'camera': 'media', 'apresentador': 'negar', 'cara': 'bravo'}, '!MITO!', None),
 (r'amonia|nitrito|veneno|toxic', {'camera': 'media', 'agua': 'limpa', 'agua_vira': 'verde', 'peixes': P('doente'), 'elementos': ['bacterias_ruins']}, 'AMÔNIA', 'vermelho'),
 (r'bacteria|ciclo|ciclar|ciclad|nitrato|amadurec', {'camera': 'fundo', 'elementos': ['bacterias_boas']}, 'BACTÉRIAS DO BEM', 'verde'),
 (r'\btest', {'camera': 'media', 'elementos': ['teste_ruim'], 'peixes': P('parado')}, 'TESTE A ÁGUA', 'azul'),
 (r'troca.*agua|trocar|sifon|balde', {'camera': 'aberta', 'elementos': ['balde'], 'peixes': P()}, 'TROCA DE ÁGUA', 'azul'),
 (r'ninho', {'camera': 'superficie', 'elementos': ['ninho'], 'peixes': P('superficie')}, 'NINHO', 'azul'),
 (r'aquecedor|temperatura|graus|quente', {'camera': 'media', 'elementos': ['termometro_quente', 'aquecedor'], 'peixes': P('parado')}, 'TEMPERATURA', 'laranja'),
 (r'\bfri[oa]\b|gelad', {'camera': 'media', 'agua': 'fria', 'elementos': ['termometro_frio'], 'peixes': P('parado', 'medio', 'triste')}, 'ÁGUA FRIA', 'vermelho'),
 (r'sem filtro', {'camera': 'filtro', 'agua': 'turva', 'elementos': ['sem_filtro'], 'peixes': P('parado', 'medio', 'triste')}, 'SEM FILTRO', 'vermelho'),
 (r'filtr', {'camera': 'filtro', 'elementos': ['filtro_forte'], 'peixes': P()}, 'FILTRO', 'verde'),
 (r'bolinha|bola de vidro|globo', {'cenario': 'bola', 'camera': 'media', 'peixes': P('parado', 'medio', 'triste')}, 'BOLINHA', 'vermelho'),
 (r'copinho|\bcopo|pote', {'cenario': 'copo', 'camera': 'media', 'peixes': P('parado', 'medio', 'triste')}, None, None),
 (r'\bloja|compra|vende', {'cenario': 'loja', 'camera': 'aberta', 'peixes': P('parado')}, None, None),
 (r'preco|dinheiro|gast[ao]|barat|\bcaro\b|cara\b|reais|econom', {'camera': 'media', 'elementos': ['moedas'], 'peixes': P()}, 'DINHEIRO', 'laranja'),
 (r'racao|comida|aliment|come\b|comer', {'camera': 'superficie', 'elementos': ['racao'], 'peixes': P('comer')}, None, None),
 (r'suj|coco|residuo|sobra', {'camera': 'fundo', 'agua_vira': 'suja', 'elementos': ['sujeira'], 'peixes': P('fundo', 'medio', 'triste')}, 'SUJEIRA', 'vermelho'),
 (r'alga|verde', {'camera': 'media', 'agua_vira': 'verde', 'peixes': P()}, None, None),
 (r'turva|branca|leitos', {'camera': 'media', 'agua_vira': 'turva', 'peixes': P()}, 'ÁGUA TURVA', 'laranja'),
 (r'doen|morre|morte|mata\b|matam|sofre|machuca|estress', {'camera': 'perto', 'peixes': P('doente')}, None, None),
 (r'cresce\b|tamanho|centimetro|adulto', {'camera': 'media', 'elementos': ['regua'], 'peixes': P('crescer', 'grande')}, 'ELE CRESCE', 'laranja'),
 (r'\blitros?\b|espaco|aquario (grande|maior)', {'cenario': 'aquario_grande', 'camera': 'aberta', 'peixes': P('nadar', 'grande')}, 'ESPAÇO', 'verde'),
 (r'\banos?\b|mes(es)?\b|semanas?\b|\bdias?\b', {'camera': 'media', 'elementos': ['calendario'], 'peixes': P()}, None, None),
 (r'\bhoras?\b|minuto|segundos\b|espera', {'camera': 'media', 'elementos': ['relogio'], 'peixes': P()}, None, None),
 (r'respira|oxigenio|superficie', {'camera': 'superficie', 'elementos': ['bolhas'], 'peixes': P('superficie')}, None, None),
 (r'planta', {'camera': 'aberta', 'elementos': ['bolhas'], 'peixes': P()}, 'PLANTAS', 'verde'),
 (r'\btampa', {'camera': 'media', 'elementos': ['tampa'], 'peixes': P()}, None, None),
 (r'melhor|diferenca|em vez', {'cenario': 'comparar', 'camera': 'aberta', 'agua': 'suja', 'peixes': P()}, None, None),
 (r'feliz|saudavel|tranquil|bem\b', {'camera': 'perto', 'elementos': ['coracoes'], 'peixes': P('nadar', 'grande')}, None, None),
 (r'\?', {'cenario': 'sala', 'camera': 'media', 'apresentador': 'duvida', 'cara': 'surpreso'}, None, None),
 (r'\bnunca|\bnao\b|cuidado|erro', {'camera': 'aberta', 'apresentador': 'negar', 'cara': 'triste', 'peixes': P()}, None, None)]
SOLTAS = [{'camera': 'media', 'peixes': P()}, {'camera': 'perto', 'peixes': P('nadar', 'grande')}, {'camera': 'aberta', 'apresentador': 'explicar', 'peixes': P()}, {'camera': 'fundo', 'peixes': P('fundo')}, {'camera': 'aberta', 'peixes': P(), 'elementos': ['bolhas']}, {'cenario': 'sala', 'camera': 'media', 'apresentador': 'explicar'}, {'cenario': 'aquario_grande', 'camera': 'aberta', 'peixes': P('nadar', 'grande')}, {'camera': 'superficie', 'peixes': P('superficie'), 'elementos': ['bolhas']}]
VARIA = ['aberta', 'perto', 'media', 'superficie', 'fundo']
COMUNS = set('para pode como mais muito quando porque voce isso esse essa este esta entao depois antes sobre todo toda cada ainda mesmo seus suas eles elas aqui agora assim tambem sempre outro outra fica ficam fazer estar'.split())

def montar(texto, formato='short', anterior=None):
    longo = formato == 'longo'; lo, hi = (6, 13) if longo else (3, 7); cs = []; cap = None; peixe = 'peixe'; solta = 0; usadas = {}; ult = (None, None)
    t = norm(texto)
    q = [(len(re.findall(r.replace(r'\b', ''), t)), n) for n, r in PEIXES]; peixe = max(q, key=lambda x: x[0])[1] if max(q)[0] else 'peixe'      # o peixe mais citado
    for linha in texto.splitlines():
        linha = linha.strip()
        if not linha: continue
        if linha.startswith('#'): cap = linha.lstrip('# ').strip(); continue
        for fr in re.findall(r'[^.!?…]+[.!?…]*["”)]*', linha):
            for ped in dividir(fr.strip(), lo, hi):
                if not palavras(ped): continue
                if cs and len(palavras(ped)) < 2 and not cap: cs[-1]['fala'] += ' ' + ped; continue
                b = ' '.join(re.sub(r'[^a-z0-9?]', '', __import__('unicodedata').normalize('NFD', p.lower()).encode('ascii', 'ignore').decode()) for p in ped.replace('?', ' ?').split()); esc = None
                for j, (rg, vis, placa, cor) in enumerate(REGRAS):
                    m = re.search(rg, b)
                    if m and (j < 3 or len(cs) - usadas.get(j, -99) > (3 if longo else 2)): 
                        if j > 2 and vis.get('cenario') == 'sala' and cs and cs[-1].get('cenario') == 'sala': continue
                        esc = (j, vis, placa, cor, m); break
                c = {'fala': ped}
                if cap: c['capitulo'] = cap[:34]; cap = None
                if cs and cs[-1].get('comente') and esc and esc[0] > 2: esc = None
                if esc:
                    j, vis, placa, cor, m = esc; usadas[j] = len(cs); c.update(json.loads(json.dumps(vis))); pal = b[:m.start()].count(' '); wd = [p for p in ped.replace('?', ' ?').split()]
                    alvo = wd[min(pal, len(wd) - 1)].strip('.,:;!?"“”') if wd else ''; ok = norm(alvo) and norm(alvo) in [norm(p) for p in palavras(ped)]
                    if placa and placa[0] == '!': c['letreiro'] = {'texto': placa.strip('!') + '!', **({'quando': alvo} if ok else {})}
                    elif placa and usadas.get(placa, -99) < len(cs) - 12: c['placas'] = [{'texto': placa, 'cor': cor, **({'quando': alvo} if ok else {})}]; usadas[placa] = len(cs)
                    if ok and len(norm(alvo)) > 2: c['destaque'] = [alvo]
                elif cs and cs[-1].get('comente'): c.update(camera='media', peixes=P('comer', 'grande'), elementos=['bolhas'], comente=True)
                else:
                    if SOLTAS[solta % len(SOLTAS)].get('cenario') == 'sala' and cs and cs[-1].get('cenario') == 'sala': solta += 1
                    c.update(json.loads(json.dumps(SOLTAS[solta % len(SOLTAS)]))); solta += 1
                if not cs and c.get('cenario') == 'sala': c = {k: v for k, v in c.items() if k in ('fala', 'capitulo', 'destaque')}; c.update(camera='perto', peixes=P('nadar', 'grande'), elementos=['bolhas'])
                tp = next((n for n, r in PEIXES if re.search(r, b)), peixe)
                for p in c.get('peixes', []): p['tipo'] = tp
                if (c.get('cenario', 'aquario'), c.get('camera')) == ult and c.get('cenario') not in ('sala', 'comparar', 'loja'): c['camera'] = next(x for x in VARIA if x != c['camera'] and not (c.get('cenario') in ('bola', 'copo', 'aquario_grande') and x in ('superficie', 'fundo')) and not (c.get('apresentador') and x in ('superficie', 'fundo')))
                ult = (c.get('cenario', 'aquario'), c.get('camera'))
                if 'destaque' not in c:
                    g = [p.strip('.,:;!?"“”()') for p in palavras(ped) if len(norm(p)) > 5 and norm(p) not in COMUNS]
                    if g: c['destaque'] = [max(g, key=len)]
                cs.append(c)
    d = dict(anterior or {}); d.pop('cenas', None); d['formato'] = formato; m = re.search(r'[Cc]oment[ae]\s+["“]?(\w+(?:\s+\w+)?)', texto)
    if not d.get('palavra_comentario'):
        w = m.group(1).split() if m else ['peixe']; d['palavra_comentario'] = ' '.join(w if len(w) > 1 and norm(w[0]) == norm(w[1]) else w[:1])
    d.setdefault('titulo_post', 'TÍTULO'); d.setdefault('post', ''); d.setdefault('voz', 'caio'); d['cenas'] = cs; return d

def escrever(d, arq):
    L = ['{'] + [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},' for k, v in d.items() if k != 'cenas'] + ['  "cenas": [', ',\n'.join('    ' + json.dumps(c, ensure_ascii=False) for c in d['cenas']), '  ]', '}']
    open(arq, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
