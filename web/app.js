'use strict'
const $ = s => document.querySelector(s)
// Monta elementos sempre como texto: nada vindo do YouTube vira código na página.
function h(tag, props, ...filhos) {
  const e = document.createElement(tag)
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v)
    else if (k in e && k !== 'list') e[k] = v
    else e.setAttribute(k, v)
  }
  e.append(...filhos.flat().filter(x => x != null && x !== false))
  return e
}
const icone = d => {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path')
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', d); s.append(p); return s
}
const MENU = [
  ['ideias', 'Ideias', 'M12 12l6-6M21 12a9 9 0 1 1-4-7.5M16 12a4 4 0 1 1-2-3.5'],
  ['shorts', 'Shorts', 'M7 3h10v18H7zM11 9.5v5l3.5-2.5z'],
  ['moldes', 'Moldes', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM16.500 13.500v6M13.500 16.500h6'],
  ['postagens', 'Postagens', 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4'],
  ['desempenho', 'Desempenho', 'M4 20V11M10 20V4M16 20v-7M21 20H3'],
  ['ajustes', 'Ajustes', 'M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4']]
let E = null, vez = 0
const nova = () => ({ res: null, erro: null, ocupado: false })
const B = { texto: '', dias: 30, idioma: 'pt', ordem: 'viewCount', tamanho: '', longo: nova(), short: nova(), canais: nova() }
const SENHA = document.querySelector('meta[name=vulto]').content

async function api(rota, corpo) {
  let r
  try {
    r = await fetch('/api/' + rota, corpo ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Vulto': SENHA }, body: JSON.stringify(corpo) } : { headers: { 'X-Vulto': SENHA } })
  } catch { throw Error('O Vulto está desligado. Abra de novo pelo atalho Vulto for Dark Channels.') }
  const d = await r.json()
  if (!r.ok) throw Error(d.erro)
  return d
}
let relogio
function recado(t) { $('#recado').textContent = t; clearTimeout(relogio); relogio = setTimeout(() => { $('#recado').textContent = '' }, 5000) }
let ocupados = 0 // enquanto um botão trabalha, a tela não se refaz sozinha
async function comBotao(b, texto, f) {
  const antes = b.textContent; ocupados++; b.disabled = true; b.textContent = texto
  try { return await f() } catch (e) { recado(e.message) } finally { ocupados--; b.disabled = false; if (b.textContent === texto) b.textContent = antes }
}
const numero = n => n == null ? 'não informado' : new Intl.NumberFormat('pt-BR', n >= 10000 ? { notation: 'compact', maximumFractionDigits: 1 } : {}).format(n)
const data = s => new Date(s).toLocaleDateString('pt-BR', { day: 'numeric', month: 'short', year: 'numeric' })
const tempo = s => Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0')
const opcoes = (l, v) => l.map(([k, t]) => h('option', { value: k, selected: String(k) === String(v) }, t))

const quando = s => {
  const d = Math.max(0, (Date.now() - new Date(s)) / 864e5), f = new Intl.RelativeTimeFormat('pt-BR', { numeric: 'auto' })
  return d < 1 ? f.format(-Math.floor(d * 24), 'hour') : d < 14 ? f.format(-Math.floor(d), 'day') : d < 60 ? f.format(-Math.floor(d / 7), 'week') : d < 730 ? f.format(-Math.floor(d / 30.4), 'month') : f.format(-Math.floor(d / 365), 'year')
}
function cota() {
  const c = E.cota.busca, hora = new Date(E.cota.zera).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }), n = c.resta, meia = Math.floor(n / 2)
  return h('details', { className: 'cota' },
    h('summary', {}, h('b', {}, n), ` de ${c.total} buscas hoje`, h('progress', { value: n, max: c.total, 'aria-label': 'Buscas restantes' })),
    h('div', {}, h('p', {}, 'Com o que sobrou, você ainda faz um destes:'),
      h('ul', {}, h('li', {}, `${Math.floor(n / 4)} a ${meia} pesquisas de vídeos longos (2 a 4 buscas cada)`), h('li', {}, `${meia} a ${n} pesquisas de Shorts (1 ou 2 cada)`), h('li', {}, `${n} pesquisas de canais (1 cada)`)),
      h('p', { className: 'fraco' }, `Volta a ${c.total} às ${hora}. Repetir a mesma pesquisa em até 6 horas não gasta nada.`)))
}
// O Vultinho aparece quando a tela está vazia
const nada = (t, d) => { const v = document.querySelector('.marca .vultinho').cloneNode(true); return h('div', { className: 'nada' }, v, h('div', {}, h('h2', {}, t), h('p', {}, d))) }
const topo = t => h('div', { className: 'topo' }, h('h1', {}, t))
const abas = (base, atual, l) => h('div', { className: 'abas' }, l.map(([k, t]) => h('a', { href: `#${base}/${k}`, 'aria-current': k === atual ? 'page' : null }, t)))

/* ---------- Ideias ---------- */
function cartao(v) {
  const curto = v.formato === 'short'
  const salvar = h('button', { 'aria-pressed': String(v.salvo), onclick: () => comBotao(salvar, 'Salvando…', async () => {
    await api('salvar', { id: v.id, salvar: !v.salvo }); v.salvo = !v.salvo
    salvar.setAttribute('aria-pressed', v.salvo); salvar.textContent = v.salvo ? 'Salvo' : 'Salvar'
  }) }, v.salvo ? 'Salvo' : 'Salvar')
  return h('article', { className: 'carta ' + (curto ? 'curto' : 'deitado') },
    h('a', { className: 'capa', href: 'https://www.youtube.com/' + (curto ? 'shorts/' : 'watch?v=') + encodeURIComponent(v.id), target: '_blank', rel: 'noopener', 'aria-label': 'Assistir no YouTube: ' + v.titulo },
      v.capa && h('img', { src: v.capa, alt: '', loading: 'lazy' }), h('span', {}, relogioDe(v.duracao))),
    h('div', { className: 'corpo' },
      h('h3', { title: v.titulo }, v.titulo),
      h('div', { className: 'meta' }, h('b', {}, v.canal), ` · ${quando(v.publicado)}`),
      h('div', { className: 'numeros' }, h('div', {}, h('b', {}, numero(v.views)), 'views'), h('div', {}, h('b', {}, v.inscritos == null ? 'Ocultos' : numero(v.inscritos)), 'inscritos')),
      curto && v.vertical == null && h('div', { className: 'meta' }, 'Formato vertical não confirmado'),
      h('div', { className: 'acoes' },
        h('button', { className: 'forte', onclick: e => mandarIdeia(v, e.target) }, 'Mandar para a fila'),
        salvar,
        h('button', { onclick: e => comBotao(e.target, 'Analisando…', async () => explicar(v, await api('analisar', { id: v.id }))) }, 'Por que funcionou'),
        h('button', { className: 'inteiro', onclick: e => comBotao(e.target, 'Criando o molde…', async () => editarMolde({ voz: 'caio', ...await api('molde-de-video', { id: v.id }) })) }, 'Adicionar como novo molde'))))
}
const preferido = (canal, ms) => ms.find(m => m.id === E.canais.find(c => c.id === canal)?.molde_id) || ms[0]
// Com mais de um molde ou canal, a pessoa escolhe qual usar nesta ideia.
function mandarIdeia(v, botao) {
  const formato = v.formato === 'short' ? 'short' : 'longo', ms = E.moldes.filter(m => m.formato === formato || m.formato === 'ambos')
  const mandar = (b, molde, canal) => comBotao(b, 'Enviando…', async () => { await api('enfileirar', { ref: v.id, formato, ...(molde ? { molde } : {}), ...(canal ? { canal } : {}) }); recado(formato === 'short' ? 'Ideia enviada para a fila de Shorts.' : 'Ideia guardada na fila dos vídeos longos.'); return true })
  if (ms.length < 2 && E.canais.length < 2) return mandar(botao)
  if (!ms.length) return recado('Nenhum molde faz esse formato. Crie um na aba Moldes.')
  const j = $('#janela'), s = h('select', {}, opcoes(ms.map(m => [m.id, m.nome]), preferido(E.canais[0].id, ms).id)), c = h('select', { onchange: () => { s.value = preferido(+c.value, ms).id } }, opcoes(E.canais.map(x => [x.id, x.nome])))
  j.replaceChildren(h('div', { className: 'form' }, h('h2', { id: 'janela-titulo' }, E.canais.length > 1 ? 'Qual canal e molde usar?' : 'Qual molde usar?'), h('p', { className: 'fraco' }, v.titulo), E.canais.length > 1 && h('label', {}, 'Canal', c), h('label', {}, 'Molde', s),
    h('div', { className: 'botoes' }, h('button', { className: 'forte', onclick: async e => { if (await mandar(e.target, +s.value, +c.value)) j.close() } }, 'Mandar para a fila'), h('button', { onclick: () => j.close() }, 'Cancelar'))))
  j.showModal()
}
const relogioDe = s => s < 3600 ? tempo(s) : Math.floor(s / 3600) + ':' + String(Math.floor(s % 3600 / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0')
function cartaoCanal(c) {
  return h('details', { className: 'canal' }, h('summary', {}, c.foto ? h('img', { src: c.foto, alt: '' }) : h('i', {}),
    h('div', {}, h('h3', {}, c.nome), h('span', { className: 'meta' }, `${c.inscritos == null ? 'Inscritos ocultos' : numero(c.inscritos) + ' inscritos'} · ${numero(c.views)} views no total · ${numero(c.videos)} vídeos`)),
    h('b', { className: 'conta' }, c.destaques.length === 1 ? '1 vídeo em alta' : c.destaques.length + ' vídeos em alta')),
    h('div', { className: 'grade' }, c.destaques.map(cartao)),
    h('p', {}, h('a', { href: 'https://www.youtube.com/channel/' + encodeURIComponent(c.id), target: '_blank', rel: 'noopener' }, 'Abrir o canal no YouTube')))
}
async function buscar(tipo) {
  const x = B[tipo]
  if (x.ocupado) return
  if (!B.texto.trim()) { Object.assign(x, { res: null, erro: 'Escreva um assunto para buscar.' }); return mostrar() }
  Object.assign(x, { ocupado: true, erro: null }); mostrar()
  try { x.res = await api('buscar', { formato: tipo, texto: B.texto, dias: +B.dias, idioma: B.idioma, ordem: B.ordem, tamanho: B.tamanho }); E.cota = x.res.cota }
  catch (e) { x.res = null; x.erro = e.message; try { E = await api('estado') } catch {} }
  x.ocupado = false; mostrar()
}
const TIPOS = [['longo', 'Vídeos longos'], ['short', 'Shorts'], ['canais', 'Canais em alta'], ['salvos', 'Salvos']]
async function ideias(tipo) {
  const partes = [h('div', { className: 'topo' }, h('div', { className: 'grupo' }, TIPOS.map(([k, t]) => h('a', { href: '#ideias/' + k, 'aria-current': k === tipo ? 'page' : null }, t))), cota())]
  if (tipo === 'salvos') {
    const s = await api('salvos'); E.cota = s.cota
    if (s.aviso) partes.push(h('p', { className: 'fraco', role: 'status' }, s.aviso))
    if (!s.videos.length && !s.aviso) partes.push(nada('Nada salvo ainda', 'Use o botão Salvar em um resultado da busca.'))
    for (const [k, t] of [['longo', 'Vídeos longos'], ['short', 'Shorts']]) {
      const vs = s.videos.filter(v => (v.formato === 'short') === (k === 'short'))
      if (vs.length) partes.push(h('h2', {}, t), h('div', { className: 'grade' }, vs.map(cartao)))
    }
    return partes
  }
  const x = B[tipo], campo = (rot, k, l) => h('label', {}, rot, h('select', { onchange: e => { B[k] = e.target.value; if (x.res) buscar(tipo) } }, opcoes(l, B[k])))
  partes.push(h('form', { className: 'barra', onsubmit: e => { e.preventDefault(); buscar(tipo) } },
    h('input', { type: 'search', value: B.texto, 'aria-label': 'O que você quer buscar', placeholder: tipo === 'canais' ? 'Ex.: 10 canais de aquário' : 'Ex.: 15 ideias de aquário', maxLength: 200, oninput: e => { B.texto = e.target.value } }),
    h('button', { className: 'forte', disabled: x.ocupado }, x.ocupado ? 'Buscando…' : 'Buscar')),
  h('div', { className: 'filtros' },
    campo('Período', 'dias', [[7, 'Últimos 7 dias'], [30, 'Últimos 30 dias'], [90, 'Últimos 3 meses'], [365, 'Último ano'], [0, 'Qualquer data']]),
    campo('Idioma', 'idioma', [['pt', 'Português'], ['en', 'Inglês'], ['es', 'Espanhol'], ['', 'Todos']]),
    tipo !== 'canais' && campo('Ordem', 'ordem', [['viewCount', 'Mais vistos'], ['date', 'Mais novos'], ['relevance', 'Mais relevantes']]),
    tipo === 'longo' && campo('Tamanho', 'tamanho', [['', 'Todos'], ['medium', '4 a 20 minutos'], ['long', 'Mais de 20 minutos']])))
  if (!E.busca) partes.push(h('section', { className: 'painel' }, h('h2', {}, 'Falta conectar o YouTube'),
    h('p', {}, 'O Vulto só mostra vídeos reais, vindos do próprio YouTube. Para isso, conecte o seu canal. É gratuito.'),
    h('button', { className: 'contorno', onclick: e => E.canais.length === 1 ? conectarCanal(E.canais[0].id, e.target) : location.hash = '#ajustes' }, 'Conectar meu canal')))
  const r = x.res, nome = { longo: 'vídeos longos', short: 'Shorts', canais: 'canais' }[tipo]
  const fora = r?.filtro.fora ? ` ${r.filtro.fora} ${r.filtro.fora === 1 ? 'vídeo de outro assunto ficou' : 'vídeos de outros assuntos ficaram'} de fora.` : '', semClaude = r && !r.filtro.claude ? ' O Claude não respondeu agora, então o filtro usou só as palavras da busca.' : ''
  const nota = x.erro || (x.ocupado ? 'Procurando no YouTube e tirando o que não é do assunto. Leva cerca de 30 segundos…' : r && (r.videos.length
    ? `${r.videos.length} ${nome} de “${r.termo}”.` + fora + (r.videos.length < r.pedidos ? ` Você pediu ${r.pedidos}, mas só estes têm a ver com o assunto. Um período maior pode trazer mais.` : '') + semClaude + (r.guardada ? ' Resultado guardado há pouco, sem gastar cota.' : '')
    : `Não achei ${nome} de “${r.termo}” com esses filtros.${fora}${semClaude} Tente um período maior ou outro idioma.`))
  if (nota) partes.push(h('p', { className: x.erro ? 'ruim' : 'fraco', role: 'status' }, nota))
  if (tipo === 'canais' && r?.videos.length) partes.push(h('p', { className: 'fraco' }, 'A ordem é pela quantidade de vídeos do canal sobre o assunto nesta busca. Clique em um canal para ver quais são.'))
  if (r?.videos.length && !x.ocupado) partes.push(tipo === 'canais' ? h('div', { className: 'canais' }, r.videos.map(cartaoCanal)) : h('div', { className: 'grade' }, r.videos.map(cartao)))
  return partes
}
function explicar(v, a) {
  const j = $('#janela')
  j.replaceChildren(h('h2', { id: 'janela-titulo' }, 'Por que pode ter funcionado'), h('p', { className: 'fraco' }, v.titulo),
    ...[['O assunto', a.tema], ['O gancho', a.gancho], ['O título', a.titulo], ['Um caminho seu', a.para_voce]].flatMap(([t, x]) => [h('h3', {}, t), h('p', {}, x)]),
    h('p', { className: 'fraco', style: 'margin-top:20px' }, 'São hipóteses do Claude, feitas com o título, a descrição e os números. Ele não assistiu ao vídeo nem viu a thumbnail.'),
    h('button', { className: 'forte', onclick: () => j.close() }, 'Fechar'))
  j.showModal()
}
/* ---------- Shorts ---------- */
const DURACOES = { short: [[30, '30 segundos'], [45, '45 segundos'], [60, '60 segundos']], longo: [[180, '3 minutos'], [300, '5 minutos'], [480, '8 minutos'], [600, '10 minutos']] }
function criar(formato) {
  const curto = formato === 'short', ms = E.moldes.filter(m => m.formato === formato || m.formato === 'ambos'), nome = curto ? 'Short' : 'vídeo longo'
  if (!ms.length) return [h('p', { className: 'aviso' }, `Nenhum molde faz ${nome}. Crie um na aba Moldes.`)]
  const m0 = preferido(E.canais[0].id, ms), acertar = m => { f.elements.duracao.value = curto ? m.duracao : m.duracao_longo || 480 }
  const f = h('form', { className: 'painel form', onsubmit: async e => {
    e.preventDefault(); const d = new FormData(f), b = f.querySelector('button')
    const r = await comBotao(b, 'Enviando…', () => api('enfileirar', { formato, tema: d.get('tema'), canal: +d.get('canal'), molde: +d.get('molde'), duracao: +d.get('duracao'), quantidade: +d.get('quantidade') }))
    if (r) { location.hash = curto ? '#shorts/fila' : '#postagens/producao'; recado(r.criados > 1 ? r.criados + ' vídeos entraram na fila.' : `O ${nome} entrou na fila.`) }
  } },
    h('label', {}, 'Tema', h('textarea', { name: 'tema', required: true, maxLength: 300, placeholder: curto ? 'Ex.: por que o betta faz bolhas na superfície' : 'Ex.: como montar o primeiro aquário sem gastar muito' })),
    h('div', { className: 'linha' },
      h('label', {}, 'Canal', h('select', { name: 'canal', onchange: e => { const m = preferido(+e.target.value, ms); f.elements.molde.value = m.id; acertar(m) } }, opcoes(E.canais.map(c => [c.id, c.nome])))),
      h('label', {}, 'Molde', h('select', { name: 'molde', onchange: e => acertar(ms.find(m => m.id === +e.target.value)) }, opcoes(ms.map(m => [m.id, m.nome]), m0.id)))),
    h('div', { className: 'linha' },
      h('label', {}, 'Duração', h('select', { name: 'duracao' }, opcoes(DURACOES[formato], curto ? m0.duracao : m0.duracao_longo || 480))),
      h('label', {}, 'Quantidade', h('input', { type: 'number', name: 'quantidade', min: 1, max: 10, value: 1, required: true }))),
    h('p', { className: 'fraco' }, curto ? 'Se pedir mais de um, cada Short vai usar um ângulo diferente do mesmo tema.' : 'Um vídeo longo demora: dependendo do estilo e da duração, pode passar de uma hora. Ele é feito em segundo plano.'),
    h('div', {}, h('button', { className: 'forte' }, 'Gerar')))
  return [f]
}
const nomeItem = i => i.titulo || i.tema || (i.referencia ? 'Ideia inspirada em: ' + i.referencia.titulo : 'Ideia de um vídeo salvo')
const agir = (rota, corpo) => e => comBotao(e.target, 'Um momento…', async () => { await api(rota, corpo); mostrar() })
let filaVista = ''
const SITUACAO = { na_fila: 'Na fila', gerando: 'Gerando', para_aprovar: 'Para aprovar', aprovado: 'Aprovado', enviando: 'Enviando', agendado: 'Agendado', postado: 'Postado', erro: 'Erro' }
const dataHora = t => new Date(t * 1000).toLocaleString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
const duracaoDe = i => i.resultado?.segundos ? relogioDe(Math.round(i.resultado.segundos)) : i.duracao < 180 ? i.duracao + ' s' : i.duracao / 60 + ' min'
const levou = s => { s = Math.round(s); const m = Math.floor(s / 60); return s < 60 ? s + ' s' : m < 60 ? `${m} min` + (s % 60 ? ` ${s % 60} s` : '') : `${Math.floor(m / 60)} h` + (m % 60 ? ` ${m % 60} min` : '') }
const contagem = desde => relogioDe(Math.max(0, Math.floor(Date.now() / 1000 - desde)))
setInterval(() => document.querySelectorAll('[data-desde]').forEach(x => { x.textContent = contagem(+x.dataset.desde) }), 1000)
const cronometro = i => { const x = h('b', { className: 'cronometro' }, contagem(i.contando_desde)); x.dataset.desde = i.contando_desde; return h('span', { className: 'tempo' }, 'Tempo: ', x) }
function chaveProducao(r) {
  const andando = r.itens.some(i => i.status === 'gerando')
  const situacao = r.espera_ate ? 'O plano do Claude chegou ao limite. A fila tenta de novo às ' + new Date(r.espera_ate * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) + '.'
    : r.ligada ? 'Faz um vídeo por vez e continua de onde parou se o computador desligar.' : andando ? 'Pausando: o vídeo atual termina e a fila para.' : 'Desligada. Os pedidos ficam guardados até você ligar.'
  return h('section', { className: 'painel chave' }, h('div', {}, h('h2', {}, r.ligada ? 'Produção ligada' : 'Produção pausada'), h('p', { className: 'fraco' }, situacao)),
    h('button', { className: r.ligada ? '' : 'forte', onclick: agir('ligar', { ligada: !r.ligada }) }, r.ligada ? 'Pausar' : 'Ligar produção'))
}
const textoPasso = i => `Passo ${i.passo.n} de ${i.passo.de}: ${i.passo.nome}` + (i.progresso != null ? ` (${i.progresso}%)` : '')
const valorPasso = i => i.passo.n - 1 + (i.progresso || 0) / 100
// o que muda a cada segundo fica de fora: só isso não refaz a tela inteira
const resumoFila = r => JSON.stringify({ ...r, itens: r.itens.map(i => ['gerando', 'enviando'].includes(i.status) ? { ...i, progresso: null, passo: null, etapa: null, contando_desde: i.contando_desde && 1, temPasso: !!i.passo } : i) })
function atualizarAndamento(r) {
  for (const i of r.itens) {
    const a = i.passo && $('#andamento-' + i.id), e = i.status === 'enviando' && $('#envio-' + i.id)
    if (a) { a.firstChild.textContent = textoPasso(i); a.querySelector('progress').value = valorPasso(i); const c = a.querySelector('.cronometro'); if (c && i.contando_desde) c.dataset.desde = i.contando_desde }
    if (e) e.textContent = i.progresso != null ? ` · ${i.progresso}%` : ''
  }
}
const linhaProducao = i => h('li', {},
  i.referencia?.capa && h('img', { src: i.referencia.capa, alt: '', className: i.formato === 'longo' ? 'larga' : '' }),
  h('div', {}, h('h3', {}, nomeItem(i)), h('span', { className: 'meta' }, h('i', { className: 'ponto ' + i.formato }), `${i.formato === 'longo' ? 'Longo' : 'Short'} · ${i.canal} · ${i.molde_nome} · ${duracaoDe(i)}` + (i.variacao > 1 ? ` · variação ${i.variacao}` : '')),
    i.status === 'gerando' && i.passo && h('div', { className: 'andamento', id: 'andamento-' + i.id }, h('span', {}, textoPasso(i)),
      i.contando_desde ? cronometro(i) : i.gasto > 0 && h('span', { className: 'tempo' }, `Tempo até agora: ${levou(i.gasto)} (esperando)`),
      h('progress', { value: valorPasso(i), max: i.passo.de, 'aria-label': 'Andamento' })),
    i.status === 'erro' && h('p', { className: 'ruim erro' }, i.erro), i.status === 'erro' && i.gasto > 0 && h('span', { className: 'meta' }, 'Parou depois de ' + levou(i.gasto))),
  i.status === 'na_fila' && h('span', { className: 'fraco' }, 'Na fila'),
  i.status === 'erro' && h('button', { onclick: agir('tentar', { id: i.id }) }, 'Tentar de novo'),
  ['na_fila', 'erro'].includes(i.status) && i.etapa !== 'envio' && h('button', { onclick: agir('tirar', { id: i.id }) }, 'Tirar'))
function cartaoPronto(i) {
  const marcaTempo = i.imediato && i.status !== 'postado' ? 'Assim que terminar o envio' : i.agendado_para ? dataHora(i.agendado_para) : i.status === 'agendado' ? 'Privado no YouTube, sem horário' : i.status === 'aprovado' ? 'Aprovado, sem horário' : i.status === 'postado' && i.postado_em ? dataHora(i.postado_em) : null
  return h('article', { className: 'carta ' + (i.formato === 'longo' ? 'deitado' : 'curto') },
    h('button', { className: 'capa', onclick: () => revisar(i), 'aria-label': 'Abrir: ' + i.titulo }, h('img', { src: `/arquivo/${i.id}/capa.jpg?${i.status}`, alt: '', loading: 'lazy' }), h('span', {}, duracaoDe(i))),
    h('div', { className: 'corpo' }, h('h3', {}, i.titulo), h('div', { className: 'meta' }, h('i', { className: 'ponto ' + i.formato }), `${i.formato === 'longo' ? 'Longo' : 'Short'} · ${i.canal}` + (i.molde_nome ? ` · ${i.molde_nome}` : '')),
      (i.gasto > 0 || i.status === 'para_aprovar') && h('div', { className: 'meta' }, 'Tempo para gerar: ', h('b', {}, i.gasto > 0 ? levou(i.gasto) : 'não medido')),
      h('div', { className: 'meta' }, h('b', {}, SITUACAO[i.status]), marcaTempo && ' · ' + marcaTempo, i.status === 'enviando' && h('span', { id: 'envio-' + i.id }, i.progresso != null ? ` · ${i.progresso}%` : '')),
      i.erro && h('div', { className: 'ruim erro' }, i.erro),
      i.status === 'para_aprovar' && i.resultado.avisos.map(a => h('div', { className: 'atencao' }, a)),
      h('div', { className: 'acoes' },
        i.status === 'erro' ? [h('button', { onclick: agir('tentar', { id: i.id }) }, 'Tentar de novo'), h('button', { onclick: e => comBotao(e.target, 'Um momento…', async () => { await api('desaprovar', { id: i.id }); location.hash = '#postagens/aprovar'; recado('O vídeo voltou para Para aprovar. Ali você pode corrigir, mudar o horário ou excluir.') }) }, 'Corrigir ou excluir')] : h('button', { className: i.status === 'para_aprovar' ? 'forte' : '', onclick: () => revisar(i) }, i.status === 'para_aprovar' ? 'Conferir e aprovar' : 'Abrir'),
        i.youtube_id && h('a', { className: 'botao', target: '_blank', rel: 'noopener', href: 'https://www.youtube.com/watch?v=' + encodeURIComponent(i.youtube_id) }, 'Ver no YouTube'),
        i.formato === 'longo' && i.status !== 'erro' && h('button', { onclick: e => comBotao(e.target, 'Lendo o roteiro…', () => escolherShorts(i)) }, 'Criar Shorts deste vídeo'),
        i.youtube_id && !i.apagado && h('button', { className: 'perigo', onclick: () => apagarDoPC([i]) }, icone(LIXEIRA), 'Apagar do PC'))))
}
const LIXEIRA = 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5'
const apagarDoPC = ls => confirmar(`Apagar do computador ${ls.length === 1 ? 'este vídeo' : `estes ${ls.length} vídeos`}? No YouTube nada muda. O arquivo não dá para recuperar daqui.`, 'Apagar', async () => { const r = await api('apagar', { ids: ls.map(i => i.id) }); recado(`Pronto. ${r.mb} MB liberados.`); mostrar() }, true)
async function fila(formato) {
  const r = await api('fila'), itens = r.itens.filter(i => i.formato === formato)
  filaVista = resumoFila(r)
  const prontos = itens.filter(i => i.status === 'para_aprovar').reverse(), resto = itens.filter(i => ['na_fila', 'gerando'].includes(i.status) || (i.status === 'erro' && i.etapa !== 'envio')), partes = [chaveProducao(r)]
  if (resto.length) partes.push(h('section', { className: 'painel' }, h('ul', { className: 'limpa' }, resto.map(linhaProducao))))
  if (prontos.length) partes.push(h('h2', {}, 'Para aprovar'), h('div', { className: 'grade' }, prontos.map(cartaoPronto)))
  const indo = itens.filter(i => ['aprovado', 'enviando', 'agendado'].includes(i.status) || (i.status === 'erro' && i.etapa === 'envio')).reverse()
  if (indo.length) partes.push(h('h2', {}, 'Aprovados e agendados'), h('p', { className: 'fraco' }, 'Com a postagem automática ligada, o vídeo sem avisos vem direto para cá.'), h('div', { className: 'grade' }, indo.map(cartaoPronto)))
  if (!resto.length && !prontos.length) partes.push(h('section', { className: 'painel' }, h('h2', {}, 'A fila está vazia'), h('p', { className: 'fraco' }, 'Mande uma ideia da busca ou escreva um tema seu.'), h('a', { className: 'botao forte', href: '#shorts/criar' }, 'Escrever um tema')))
  return partes
}
setInterval(async () => {
  if (!/^#(shorts\/fila|postagens)/.test(location.hash) || location.hash === '#postagens/novo' || document.hidden || $('#janela').open) return
  const livre = () => !ocupados && !$('#janela').open && !(document.activeElement?.tagName === 'SELECT' && $('#tela').contains(document.activeElement))
  if (!livre()) return
  try { const r = await api('fila'); if (!livre()) return; if (resumoFila(r) !== filaVista) mostrar(); else atualizarAndamento(r) } catch {}
}, 3000)
async function lerFoto(a, lado) {
  const b = await createImageBitmap(a), k = Math.min(1, lado / Math.max(b.width, b.height)), c = h('canvas', { width: Math.round(b.width * k), height: Math.round(b.height * k) }), x = c.getContext('2d')
  x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(b, 0, 0, c.width, c.height)
  return c.toDataURL('image/jpeg', .92)
}
const paraCampo = t => { const d = new Date(t * 1000); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16) }
function revisar(i) {
  const j = $('#janela'), r = i.resultado, curto = i.formato === 'short', canal = E.canais.find(c => c.id === i.canal_id), nome = { confirmado: 'Confirmado', corrigido: 'Corrigido', nao_confirmado: 'Não confirmado' }
  const muda = ['para_aprovar', 'aprovado', 'agendado'].includes(i.status), pre = i.agendado_para || i.sugestao, conta = h('span', { className: 'fraco' })
  const titulo = h('input', { value: i.titulo, maxLength: 100, disabled: !muda }), legenda = h('textarea', { value: r.legenda, maxLength: 5000, disabled: !muda, rows: curto ? 2 : 8 })
  const contar = () => { const n = titulo.value.length + legenda.value.length; conta.textContent = curto ? `Título e legenda: ${n} de 100 caracteres` : `Título: ${titulo.value.length} de 100 caracteres`; conta.className = curto && n > 100 ? 'ruim' : 'fraco' }
  titulo.oninput = legenda.oninput = contar; contar()
  const hora = h('input', { type: 'datetime-local', value: pre ? paraCampo(pre) : '' })
  const crianca = h('select', {}, opcoes([['', 'Escolha uma resposta'], ['nao', 'Não, é para todo mundo'], ['sim', 'Sim, é feito para crianças']], canal.infantil == null ? '' : canal.infantil ? 'sim' : 'nao'))
  const mandar = (extra, texto) => async e => {
    const k = await comBotao(e.target, 'Um momento…', () => api('aprovar', { id: i.id, titulo: titulo.value, legenda: legenda.value, ...(crianca.value ? { infantil: crianca.value === 'sim' } : {}), ...extra() }))
    if (k) { j.close(); mostrar(); recado(k.conectado ? texto : 'Aprovado. Falta conectar o canal em Ajustes para o vídeo subir.') }
  }
  const comHora = () => { if (!hora.value) throw Error('Escolha o dia e a hora.'); return { quando: new Date(hora.value).getTime() / 1000 } }
  const imagem = h('img', { src: `/arquivo/${i.id}/capa.jpg?${Date.now()}`, alt: 'Thumbnail', className: 'miniatura' }), texto = h('input', { value: r.capa_texto || '', maxLength: 24, 'aria-label': 'Texto da thumbnail' })
  const arquivo = h('input', { type: 'file', accept: 'image/png,image/jpeg', hidden: true, onchange: async () => {
    try {
      await api('capa-arquivo', { id: i.id, imagem: await lerFoto(arquivo.files[0], 1920) }); imagem.src = `/arquivo/${i.id}/capa.jpg?${Date.now()}`; recado('Thumbnail trocada.')
    } catch (e) { recado(e.message) }
  } })
  j.classList.add('larga')
  j.replaceChildren(h('div', { className: 'dupla ' + (curto ? '' : 'longa') },
    h('div', {}, i.apagado ? imagem : h('video', { src: `/arquivo/${i.id}/video.mp4`, controls: true, poster: `/arquivo/${i.id}/capa.jpg`, playsInline: true }), !!i.apagado && h('p', { className: 'fraco' }, 'O vídeo foi apagado deste computador. Ele continua no YouTube.')),
    h('div', { className: 'form' }, h('h2', { id: 'janela-titulo' }, SITUACAO[i.status]), i.gasto > 0 && h('p', { className: 'fraco' }, 'Gerado em ' + levou(i.gasto)),
      i.erro && h('p', { className: 'ruim' }, i.erro), r.avisos.map(a => h('p', { className: 'atencao' }, a)),
      h('label', {}, 'Título', titulo), h('label', {}, curto ? 'Legenda e hashtags' : 'Descrição e hashtags', legenda), conta,
      muda && h('div', { className: 'capinha' }, !i.apagado && imagem, h('div', {}, i.status !== 'agendado' && h('label', {}, 'Texto da thumbnail', texto),
        h('div', { className: 'botoes' }, i.status !== 'agendado' && h('button', { onclick: e => comBotao(e.target, 'Desenhando…', async () => { await api('capa-texto', { id: i.id, texto: texto.value }); imagem.src = `/arquivo/${i.id}/capa.jpg?${Date.now()}` }) }, 'Redesenhar'),
          h('button', { onclick: () => arquivo.click() }, 'Usar minha imagem'), arquivo))),
      muda && i.status !== 'agendado' && h('label', {}, 'O conteúdo deste canal é feito para crianças? O YouTube exige essa resposta.', crianca),
      muda && h('label', {}, 'Dia e hora de postar', hora),
      muda && !pre && h('p', { className: 'fraco' }, 'Este canal não tem horário livre definido. Escolha um aqui ou cadastre em Ajustes.'),
      muda && h('div', { className: 'botoes' },
        h('button', { className: 'forte', onclick: e => { try { comHora(); mandar(comHora, i.status === 'agendado' ? 'Mudança feita no YouTube.' : 'Aprovado. O vídeo sobe privado e o YouTube publica na hora marcada.')(e) } catch (x) { recado(x.message) } } }, i.status === 'para_aprovar' ? 'Aprovar e agendar' : 'Salvar'),
        i.status === 'para_aprovar' && h('button', { onclick: mandar(() => ({}), 'Aprovado, sem horário. Ele espera você marcar um.') }, 'Aprovar sem horário'),
        i.status === 'para_aprovar' && h('button', { onclick: e => comBotao(e.target, 'Salvando…', async () => { await api('editar', { id: i.id, titulo: titulo.value, legenda: legenda.value }); j.close(); mostrar(); recado('Textos salvos. Ainda falta aprovar.') }) }, 'Só salvar'),
        !!canal.conectado && h('button', { onclick: e => { const f = mandar(() => ({ agora: true }), 'Aprovado. Vai ao ar assim que terminar.'); if (e.target.dataset.certeza) f(e); else { e.target.dataset.certeza = 1; e.target.textContent = 'Clique de novo: fica público já' } } }, 'Postar agora'),
        i.status !== 'para_aprovar' && h('button', { onclick: e => comBotao(e.target, 'Um momento…', async () => { await api('desaprovar', { id: i.id }); j.close(); mostrar(); recado(i.youtube_id ? 'Horário retirado. O vídeo ficou privado no YouTube.' : 'Voltou para a aprovação.') }) }, i.youtube_id ? 'Tirar o horário' : 'Desaprovar'),
        i.status === 'para_aprovar' && h('button', { className: 'perigo', onclick: () => confirmar('Excluir este vídeo e o roteiro dele? Não dá para recuperar.', 'Excluir', async () => { await api('descartar', { id: i.id }); mostrar(); recado('Vídeo excluído.') }, true) }, icone(LIXEIRA), 'Excluir')),
      r.fatos && h('details', { open: r.fatos.some(f => f.situacao === 'nao_confirmado') }, h('summary', {}, `Fatos conferidos (${r.fatos.length})`), h('ul', { className: 'fatos' }, r.fatos.map(f => h('li', {}, h('b', { className: f.situacao === 'nao_confirmado' ? 'ruim' : 'bom' }, nome[f.situacao]), ' ', f.frase,
        f.nota && h('div', { className: 'meta' }, f.nota), f.fonte && h('a', { href: f.fonte, target: '_blank', rel: 'noopener noreferrer', className: 'meta' }, 'Ver a fonte'))))),
      h('details', {}, h('summary', {}, 'Roteiro completo'), h('p', { className: 'quebras' }, r.roteiro)),
      h('div', {}, h('button', { onclick: () => j.close() }, 'Fechar')))))
  j.showModal()
}
async function escolherShorts(i) {
  const r = await api('sugerir', { id: i.id }), j = $('#janela')
  const f = h('form', { className: 'form', onsubmit: async e => {
    e.preventDefault(); const ids = new FormData(f).getAll('s').map(Number)
    if (!ids.length) return recado('Marque pelo menos um.')
    await comBotao(f.querySelector('.forte'), 'Enviando…', async () => {
      for (const k of ids) await api('enfileirar', { formato: 'short', canal: r.canal, origem: r.origem, tema: (r.shorts[k].tema + ' Gancho: ' + r.shorts[k].gancho).slice(0, 300) })
      j.close(); location.hash = '#shorts/fila'; recado(ids.length === 1 ? '1 Short entrou na fila.' : ids.length + ' Shorts entraram na fila.')
    })
  } }, h('h2', { id: 'janela-titulo' }, 'Shorts deste vídeo'), h('p', { className: 'fraco' }, 'Cada um terá roteiro próprio, feito do zero.'),
    r.molde ? h('p', {}, 'Molde: ', h('b', {}, r.molde), ', o mesmo do vídeo longo.') : h('p', { className: 'atencao' }, 'O molde deste vídeo longo foi apagado. Crie o Short na aba Shorts e escolha outro molde.'),
    r.shorts.map((s, k) => h('label', { className: 'marcar' }, h('input', { type: 'checkbox', name: 's', value: k, checked: true }), h('span', {}, h('b', {}, s.tema), h('br'), s.gancho))),
    h('div', { className: 'botoes' }, h('button', { className: 'forte' }, 'Gerar os marcados'), h('button', { type: 'button', onclick: () => j.close() }, 'Cancelar')))
  j.replaceChildren(f); j.showModal()
}
$('#janela').addEventListener('close', () => { $('#janela').classList.remove('larga'); $('#janela').replaceChildren() })

/* ---------- Postagens ---------- */
const P = { canal: '', formato: '', mes: 0, abertos: {} } // abertos: o que a pessoa abriu ou fechou fica assim
const ABAS_P = [['aprovar', 'Para aprovar', i => i.status === 'para_aprovar'], ['producao', 'Produção', i => ['na_fila', 'gerando'].includes(i.status) || (i.status === 'erro' && i.etapa !== 'envio')],
  ['upload', 'Fila de upload', i => ['aprovado', 'enviando'].includes(i.status) || (i.status === 'erro' && i.etapa === 'envio')], ['agendados', 'Agendados', i => i.status === 'agendado'], ['postados', 'Postados', i => i.status === 'postado']]
const foto = c => c.foto ? h('img', { src: c.foto, alt: '' }) : h('i', { className: 'letra' }, c.nome[0].toUpperCase())
async function postagens(sub) {
  const r = await api('fila'); filaVista = resumoFila(r)
  const itens = r.itens.filter(i => (!P.canal || i.canal_id === +P.canal) && (!P.formato || i.formato === P.formato))
  sub = [...ABAS_P.map(a => a[0]), 'calendario', 'novo'].includes(sub) ? sub : itens.some(ABAS_P[0][2]) ? 'aprovar' : 'producao'
  const filtro = (rot, k, l) => h('label', {}, rot, h('select', { onchange: e => { P[k] = e.target.value; mostrar() } }, opcoes(l, P[k])))
  const partes = [h('div', { className: 'topo' }, h('h1', {}, 'Postagens'), h('div', { className: 'botoes' }, h('a', { className: 'botao', href: '#postagens/calendario', 'aria-current': sub === 'calendario' ? 'page' : null }, 'Calendário'), h('a', { className: 'botao', href: '#postagens/novo' }, 'Novo vídeo longo'))),
    h('div', { className: 'contadores' }, ABAS_P.map(([k, t, f]) => { const ls = itens.filter(f), erros = ls.filter(i => i.status === 'erro').length; return h('a', { href: '#postagens/' + k, 'aria-current': k === sub ? 'page' : null }, h('b', {}, ls.length), h('span', {}, t), erros > 0 && h('small', { className: 'ruim' }, erros + ' com erro')) }))]
  if (sub === 'novo') return [...partes, h('h2', {}, 'Novo vídeo longo'), ...criar('longo')]
  partes.push(h('div', { className: 'filtros' }, filtro('Canal', 'canal', [['', 'Todos os canais'], ...E.canais.map(c => [c.id, c.nome])]), filtro('Formato', 'formato', [['', 'Longos e Shorts'], ['longo', 'Vídeos longos'], ['short', 'Shorts']])))
  if (sub === 'calendario') return [...partes, calendario(itens)]
  const f = ABAS_P.find(a => a[0] === sub)[2], ls = itens.filter(f)
  if (sub === 'producao') partes.push(chaveProducao(r))
  if (sub === 'upload' && ls.some(i => i.status === 'aprovado' && !E.canais.find(c => c.id === i.canal_id).conectado)) partes.push(h('p', { className: 'aviso' }, 'Falta conectar o canal para estes vídeos subirem. ', h('a', { href: '#ajustes' }, 'Conectar em Ajustes')))
  if (sub === 'postados' || sub === 'agendados') { const g = ls.filter(i => i.youtube_id && !i.apagado); if (g.length > 1) partes.push(h('p', {}, h('button', { className: 'perigo', onclick: () => apagarDoPC(g) }, icone(LIXEIRA), `Apagar do PC os ${g.length} já enviados`))) }
  for (const c of E.canais) {
    const seus = ls.filter(i => i.canal_id === c.id)
    if (P.canal && c.id !== +P.canal) continue
    partes.push(h('details', { className: 'canal', open: P.abertos[sub + c.id] ?? seus.length > 0 }, h('summary', { onclick: e => { P.abertos[sub + c.id] = !e.currentTarget.parentElement.open } }, foto(c), h('div', {}, h('h3', {}, c.nome), h('span', { className: 'meta' }, c.conectado ? 'Conectado: ' + c.youtube_nome : 'Canal não conectado')), h('b', { className: 'conta' }, seus.length === 1 ? '1 vídeo' : seus.length + ' vídeos')),
      seus.length ? sub === 'producao' ? h('ul', { className: 'limpa dentro' }, seus.map(linhaProducao)) : h('div', { className: 'grade' }, seus.slice().sort((a, b) => sub === 'postados' ? b.postado_em - a.postado_em : (a.agendado_para || 9e12) - (b.agendado_para || 9e12) || b.id - a.id).map(cartaoPronto)) : nada('Tudo quieto por aqui', 'Nenhum vídeo deste canal nesta etapa.')))
  }
  return partes
}
function calendario(itens) {
  const h0 = new Date(), ini = new Date(h0.getFullYear(), h0.getMonth() + P.mes, 1), dias = new Date(ini.getFullYear(), ini.getMonth() + 1, 0).getDate(), vazios = ini.getDay()
  const ls = itens.filter(i => i.agendado_para || i.postado_em).map(i => ({ i, d: new Date((i.postado_em || i.agendado_para) * 1000) })).filter(x => x.d.getMonth() === ini.getMonth() && x.d.getFullYear() === ini.getFullYear()).sort((a, b) => a.d - b.d)
  const mes = n => { P.mes += n; mostrar() }
  return h('div', {}, h('div', { className: 'topo' }, h('h2', {}, ini.toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' })), h('div', { className: 'botoes' }, h('button', { onclick: () => mes(-1) }, 'Mês anterior'), h('button', { onclick: () => mes(1) }, 'Próximo mês'))),
    h('p', { className: 'fraco' }, h('i', { className: 'ponto longo' }), 'Vídeo longo  ', h('i', { className: 'ponto short' }), 'Short'),
    h('div', { className: 'mes' }, ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'].map(d => h('b', {}, d)), Array.from({ length: vazios }, () => h('i', {})),
      Array.from({ length: dias }, (_, k) => h('div', { className: P.mes === 0 && k + 1 === h0.getDate() ? 'hoje' : '' }, h('span', {}, k + 1), ls.filter(x => x.d.getDate() === k + 1).map(({ i, d }) =>
        h('button', { className: i.formato, title: `${i.titulo} (${SITUACAO[i.status]})`, onclick: () => revisar(i) }, h('b', {}, d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })), h('span', {}, i.titulo)))))),
    !ls.length && h('p', { className: 'fraco' }, 'Nenhum vídeo marcado neste mês.'))
}

/* ---------- Desempenho ---------- */
const D = { dias: 28, canal: '' }
const minutos = s => s == null ? 'sem dado' : tempo(Math.round(s)), pct = x => x == null ? 'sem dado' : x.toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + '%', num = x => x == null ? 'sem dado' : numero(x)
async function desempenho(forcar) {
  const ligados = E.canais.filter(c => c.conectado), partes = [topo('Desempenho')]
  if (!ligados.length) return [...partes, h('section', { className: 'painel' }, h('h2', {}, 'Falta conectar um canal'), h('p', { className: 'fraco' }, 'Views, inscritos, retenção e melhores vídeos aparecem aqui depois que o canal for conectado.'), h('a', { className: 'botao forte', href: '#ajustes' }, 'Conectar em Ajustes'))]
  const r = await api('desempenho', { dias: +D.dias, forcar: forcar === true }), vistos = r.canais.filter(c => !D.canal || c.canal === +D.canal)
  const filtro = (rot, k, l) => h('label', {}, rot, h('select', { onchange: e => { D[k] = e.target.value; mostrar() } }, opcoes(l, D[k])))
  partes.push(h('div', { className: 'filtros' }, filtro('Período', 'dias', [[7, 'Últimos 7 dias'], [28, 'Últimos 28 dias'], [90, 'Últimos 3 meses'], [365, 'Último ano']]), filtro('Canal', 'canal', [['', 'Todos'], ...ligados.map(c => [c.id, c.nome])])), r.erros.map(e => h('p', { className: 'ruim' }, e)))
  const soma = k => vistos.some(c => c.total?.[k] != null) ? vistos.reduce((a, c) => a + (c.total?.[k] || 0), 0) : null
  const cx = (n, t) => h('div', {}, h('b', {}, n), h('span', {}, t))
  if (vistos.length > 1) partes.push(h('h2', {}, 'Todos os canais'), h('div', { className: 'contadores' }, cx(num(soma('views')), 'views'), cx(num(soma('subscribersGained')), 'inscritos ganhos'), cx(num(soma('subscribersLost')), 'inscritos perdidos')))
  for (const c of vistos) {
    const t = c.total || {}
    partes.push(h('h2', {}, c.nome), h('div', { className: 'contadores' }, cx(num(t.views), 'views'), cx(num(t.subscribersGained), 'inscritos ganhos'), cx(num(t.subscribersLost), 'inscritos perdidos'), cx(pct(t.averageViewPercentage), 'retenção média')),
      h('div', { className: 'linha' }, [['longo', 'Vídeos longos'], ['short', 'Shorts']].map(([k, n]) => h('section', { className: 'painel' }, h('h3', {}, h('i', { className: 'ponto ' + k }), n), c[k] ? h('p', {}, `${num(c[k].views)} views · retenção ${pct(c[k].averageViewPercentage)} · tempo médio ${minutos(c[k].averageViewDuration)}`) : h('p', { className: 'fraco' }, 'Sem dados neste período.')))),
      c.videos.length ? h('section', { className: 'painel' }, h('h3', {}, 'Melhores vídeos'), h('ol', { className: 'melhores' }, c.videos.slice(0, 10).map(v => h('li', {}, v.capa && h('img', { src: v.capa, alt: '' }), h('div', {}, h('a', { href: 'https://www.youtube.com/watch?v=' + encodeURIComponent(v.video), target: '_blank', rel: 'noopener' }, v.titulo), h('div', { className: 'meta' }, `${num(v.views)} views · retenção ${pct(v.averageViewPercentage)} · ${num(v.subscribersGained)} inscritos`)))))) : h('p', { className: 'fraco' }, 'O YouTube ainda não tem dados de vídeos neste período. Costuma demorar uns 2 dias.'))
  }
  const caixa = h('section', { className: 'painel' }, h('h2', {}, 'O que repetir e o que parar'), h('p', { className: 'fraco' }, 'O Claude compara os números oficiais acima. Os títulos e números dos seus vídeos são enviados a ele.'),
    h('button', { className: 'forte', onclick: e => comBotao(e.target, 'Analisando…', async () => { const s = await api('resumo', { dias: +D.dias }); caixa.replaceChildren(h('h2', {}, 'O que repetir e o que parar'), ...[['Repetir', s.repetir], ['Parar', s.parar], ['Testar', s.testar]].flatMap(([t, l]) => [h('h3', {}, t), h('ul', {}, (l.length ? l : ['Nada claro com estes dados.']).map(x => h('li', {}, x)))]), h('p', { className: 'fraco' }, 'São hipóteses a partir dos números, não certezas.')) }) }, 'Gerar resumo'))
  if (vistos.length) partes.push(caixa, h('p', { className: 'fraco' }, `Dados oficiais do YouTube, atualizados em ${dataHora(Math.min(...vistos.map(c => c.em)))}. `, h('button', { onclick: async e => { await comBotao(e.target, 'Atualizando…', () => api('desempenho', { dias: +D.dias, forcar: true })); mostrar() } }, 'Atualizar agora')))
  return partes
}
/* ---------- Moldes ---------- */
const FORMATOS = { short: 'Short', longo: 'Longo', ambos: 'Short e longo' }
function moldes() {
  const novo = () => editarMolde({ nome: '', exemplo: '', voz: 'caio', estilo: 'realista', formato: 'ambos', duracao: 45, duracao_longo: 480, instrucoes: '' })
  return [h('section', { className: 'painel chave' }, h('div', {}, h('h2', {}, 'Novo molde'), h('p', { className: 'fraco' }, 'Um molde é a receita de um tipo de vídeo. O jeito mais fácil: ache um vídeo de que você gosta em Ideias e clique em “Adicionar como novo molde”.')),
      h('div', { className: 'botoes' }, h('a', { className: 'botao forte', href: '#ideias/longo' }, 'Achar um vídeo'), h('button', { onclick: novo }, 'Criar do zero'))),
    h('div', { className: 'grade larga' }, E.moldes.map(m => h('article', { className: 'carta' },
      m.video ? h('a', { className: 'capa', href: '#postagens/aprovar', 'aria-label': 'Ver nas postagens' }, h('img', { src: `/arquivo/${m.video}/capa.jpg`, alt: '' }), h('span', {}, 'Último vídeo')) : E.estilos[m.estilo].exemplo ? h('div', { className: 'capa', onmouseenter: e => { if (!matchMedia('(prefers-reduced-motion: reduce)').matches) e.currentTarget.firstChild.play().catch(() => {}) }, onmouseleave: e => e.currentTarget.firstChild.pause() },
        h('video', { src: `/arquivo/exemplo/${m.estilo}.mp4`, poster: `/arquivo/exemplo/${m.estilo}.jpg`, preload: 'none', loop: true, muted: true, playsInline: true, tabIndex: -1 }), h('span', {}, 'Exemplo do estilo')) : h('div', { className: 'capa vazia' }, 'O primeiro vídeo pronto aparece aqui'),
      h('div', { className: 'corpo' }, h('h2', {}, m.nome), h('p', { className: 'selo-estilo' }, E.estilos[m.estilo].nome), h('div', { className: 'meta' }, h('b', {}, FORMATOS[m.formato]), m.formato !== 'longo' && ` · Short de ${m.duracao} s`, m.formato !== 'short' && ` · Longo de ${(m.duracao_longo || 480) / 60} min`, h('br'), 'Voz: ' + E.vozes[m.voz], ...(m.exemplo ? [h('br'), 'Exemplo: ' + m.exemplo] : []),
          ...(m.ref_video_id ? [h('br'), h('a', { href: 'https://www.youtube.com/watch?v=' + encodeURIComponent(m.ref_video_id), target: '_blank', rel: 'noopener' }, 'Ver o vídeo que inspirou')] : [])),
        !!m.anuncio_ligado && h('div', { className: 'anuncio' }, !!m.anuncio_foto && h('img', { src: `/arquivo/molde/${m.id}.jpg?${m.anuncio_foto}`, alt: '' }), h('span', {}, 'Anuncia: ', h('b', {}, m.anuncio_nome))),
        h('audio', { controls: true, preload: 'none', src: `/arquivo/voz/${m.voz}.wav`, 'aria-label': 'Ouvir a voz' }),
        h('div', { className: 'acoes' }, h('button', { onclick: () => editarMolde(m) }, 'Editar'), h('button', { onclick: () => editarMolde({ ...m, id: null, copia_de: m.id, nome: m.nome + ' (cópia)' }) }, 'Duplicar'),
          !m.anuncio_ligado && h('button', { className: 'inteiro', onclick: () => editarMolde({ ...m, anuncio_ligado: 1 }) }, 'Anunciar meu produto'),
          E.moldes.length > 1 && h('button', { className: 'perigo inteiro', onclick: () => confirmar(`Apagar o molde “${m.nome}”? Os vídeos já feitos continuam aqui.`, 'Apagar', async () => { E.moldes = (await api('apagar-molde', { id: m.id })).moldes; recado('Molde apagado.'); mostrar() }, true) }, icone(LIXEIRA), 'Apagar'))))))]
}
function editarMolde(m) {
  let foto = null, semFoto = false
  const j = $('#janela'), dono = m.id || m.copia_de, mini = h('img', { alt: 'Foto do produto', className: 'miniatura' }), tira = h('button', { type: 'button', onclick: () => { foto = null; semFoto = true; verFoto() } }, 'Remover foto')
  const verFoto = () => { mini.src = foto || (m.anuncio_foto && !semFoto ? `/arquivo/molde/${dono}.jpg?${m.anuncio_foto}` : ''); mini.hidden = tira.hidden = !mini.getAttribute('src') }
  const arquivo = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true, onchange: async () => {
    try { foto = await lerFoto(arquivo.files[0], 1400); semFoto = false; verFoto() } catch { recado('Não consegui abrir essa foto. Use JPG ou PNG.') }
    arquivo.value = ''
  } })
  const ouvir = h('audio', { controls: true, preload: 'none', src: `/arquivo/voz/${m.voz}.wav`, 'aria-label': 'Ouvir a voz escolhida' })
  const liga = h('input', { type: 'checkbox', checked: !!m.anuncio_ligado, onchange: () => { area.hidden = !liga.checked } })
  const area = h('div', { className: 'form', hidden: !m.anuncio_ligado },
    h('div', { className: 'capinha' }, mini, h('div', { className: 'botoes' }, h('button', { type: 'button', className: 'contorno', onclick: () => arquivo.click() }, 'Escolher foto'), tira, arquivo)),
    h('label', {}, 'Nome do produto', h('input', { name: 'anuncio_nome', value: m.anuncio_nome || '', maxLength: 60, placeholder: 'Ex.: e-book Meu Primeiro Aquário' })),
    h('label', {}, 'O que falar dele', h('textarea', { name: 'anuncio_fala', value: m.anuncio_fala || '', maxLength: 400, placeholder: 'Ex.: temos um e-book que ensina a montar o primeiro aquário sem erro' })),
    h('label', {}, 'Link', h('input', { name: 'anuncio_link', type: 'url', value: m.anuncio_link || '', maxLength: 300, placeholder: 'https://' })),
    h('p', { className: 'fraco' }, 'Nos vídeos longos, o link entra sozinho na descrição. Nos Shorts, o YouTube não deixa clicar em link na legenda: a voz diz que o link está no perfil do canal, então coloque ele lá também.'))
  verFoto()
  let visual = m.estilo || 'aquario3d'
  const descreve = h('textarea', { value: m.estilo_texto || '', maxLength: 300, rows: 3, placeholder: 'Ex.: pintura em aquarela com cores suaves, como livro infantil antigo' })
  const caixa = h('label', { hidden: visual !== 'livre' }, 'Descreva o visual', descreve)
  const parado = matchMedia('(prefers-reduced-motion: reduce)').matches
  const exemplo = (k, e) => {
    if (!e.exemplo) return h('div', { className: 'exemplo vazio' }, k === 'livre' ? 'O visual que você descrever' : 'Exemplo em breve')
    const v = h('video', { src: `/arquivo/exemplo/${k}.mp4`, poster: `/arquivo/exemplo/${k}.jpg`, preload: 'none', loop: true, muted: true, playsInline: true, tabIndex: -1 })
    const som = h('button', { type: 'button', className: 'som', onclick: ev => {
      ev.preventDefault(); const ligar = v.muted || v.paused
      calar(); if (ligar) { v.muted = false; v.currentTime = 0; v.play().catch(() => v.calar()); som.textContent = 'Parar'; som.setAttribute('aria-label', 'Parar o exemplo: ' + e.nome) }
    } }, 'Ver com som')
    som.setAttribute('aria-label', 'Ver exemplo com som: ' + e.nome)
    v.calar = () => { v.muted = true; v.pause(); som.textContent = 'Ver com som'; som.setAttribute('aria-label', 'Ver exemplo com som: ' + e.nome) }
    const caixa = h('div', { className: 'exemplo', onmouseenter: () => { if (!parado && v.paused) v.play().catch(() => {}) }, onmouseleave: () => { if (v.muted) v.pause() } }, v, som)
    return caixa
  }
  const calar = () => estilos.querySelectorAll('video').forEach(v => v.calar())
  $('#janela').addEventListener('close', calar, { once: true })
  const estilos = h('fieldset', { className: 'estilos' }, h('legend', {}, 'Estilo do vídeo'), h('p', { className: 'fraco' }, 'Passe o mouse em cima para ver o exemplo se mexendo.'), h('div', {}, Object.entries(E.estilos).map(([k, e]) => h('label', { className: e.falta ? 'falta' : '' }, exemplo(k, e), h('div', { className: 'escolha' },
    h('input', { type: 'radio', name: 'estilo', value: k, checked: k === visual, disabled: e.falta && k !== visual, onchange: () => { visual = k; caixa.hidden = k !== 'livre' } }), h('span', {}, h('b', {}, e.nome), h('small', {}, e.falta ? 'Precisa do gerador de imagens, que ainda não está instalado.' : e.resumo + (k === 'livre' && e.exemplo ? ' No exemplo, o pedido foi papel recortado em 3D.' : ''))))))), caixa)
  const f = h('form', { className: 'form', onsubmit: async e => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(f))
    const r = await comBotao(f.querySelector('.salvar'), 'Salvando…', () => api('molde', { ...d, id: m.id, duracao: +d.duracao, duracao_longo: +d.duracao_longo, anuncio_ligado: liga.checked, estilo: visual, estilo_texto: descreve.value, ref_video_id: m.ref_video_id, copia_de: m.copia_de, foto, sem_foto: semFoto }))
    if (r) { E.moldes = r.moldes; j.close(); mostrar(); recado('Molde salvo. Agora você pode escolher ele ao criar um vídeo.') }
  } }, h('h2', { id: 'janela-titulo' }, m.id ? 'Editar molde' : 'Novo molde'),
    m.aprendi && h('div', { className: 'aviso' }, h('p', {}, h('b', {}, 'Inspirado em: '), m.titulo_original), h('p', {}, m.aprendi), h('p', { className: 'fraco' }, 'O Claude usou o título, a descrição, a duração e a thumbnail. Ele não assistiu ao vídeo. O molde aproveita só o jeito, e os seus vídeos saem com tudo novo. Confira o estilo abaixo, mude o que quiser e salve.')),
    m.aviso && h('p', { className: 'atencao' }, m.aviso),
    h('label', {}, 'Nome', h('input', { name: 'nome', value: m.nome, required: true, maxLength: 60 })),
    h('label', {}, 'Exemplo de vídeo', h('input', { name: 'exemplo', value: m.exemplo || '', maxLength: 200, placeholder: 'Ex.: cinco erros de quem começa' })),
    estilos,
    h('div', { className: 'voz' }, h('label', {}, 'Voz', h('select', { name: 'voz', onchange: e => { ouvir.src = `/arquivo/voz/${e.target.value}.wav`; ouvir.play().catch(() => {}) } }, opcoes(Object.entries(E.vozes), m.voz))), ouvir,
      h('p', { className: 'fraco' }, 'Escolha uma voz para ouvir. O Vulto avisa na legenda do vídeo que a voz é de IA, porque a licença da voz pede.')),
    h('div', { className: 'linha' }, h('label', {}, 'Formato', h('select', { name: 'formato' }, opcoes(Object.entries(FORMATOS), m.formato))),
      h('label', {}, 'Duração do Short', h('select', { name: 'duracao' }, opcoes(DURACOES.short, m.duracao))),
      h('label', {}, 'Duração do longo', h('select', { name: 'duracao_longo' }, opcoes(DURACOES.longo, m.duracao_longo || 480)))),
    h('label', {}, 'Como o vídeo deve ser', h('textarea', { name: 'instrucoes', value: m.instrucoes || '', maxLength: 1500, rows: m.instrucoes ? 9 : 4, placeholder: 'Ex.: sempre em lista de três erros, tom bem-humorado' })),
    h('section', { className: 'extra' }, h('label', { className: 'marcar' }, liga, h('span', {}, h('b', {}, 'Anunciar meu produto nos vídeos deste molde'), h('br'), 'A voz fala do produto e a foto aparece na tela nessa hora.')), area),
    h('div', { className: 'botoes' }, h('button', { className: 'forte salvar' }, 'Salvar molde'), h('button', { type: 'button', onclick: () => j.close() }, 'Cancelar')))
  j.replaceChildren(f); j.showModal()
  if (m.anuncio_ligado && !m.anuncio_nome) area.scrollIntoView({ block: 'center' })
}

/* ---------- Ajustes ---------- */
function editarCanal(c) {
  const j = $('#janela'), f = h('form', { className: 'form', onsubmit: async e => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(f))
    const r = await comBotao(f.querySelector('.forte'), 'Salvando…', () => api('canal', { ...d, id: c.id, longos_dia: +d.longos_dia, shorts_dia: +d.shorts_dia, molde_id: d.molde_id ? +d.molde_id : null, infantil: d.infantil ? d.infantil === 'sim' : null }))
    if (r) { j.close(); mostrar(); recado('Canal salvo.') }
  } }, h('h2', { id: 'janela-titulo' }, c.id ? 'Editar canal' : 'Novo canal'),
    h('label', {}, 'Nome', h('input', { name: 'nome', value: c.nome || '', required: true, maxLength: 60 })),
    h('label', {}, 'Assunto do canal', h('input', { name: 'nicho', value: c.nicho || '', required: true, maxLength: 200, placeholder: 'Ex.: aquário para iniciantes' })),
    h('div', { className: 'linha' }, h('label', {}, 'Idioma', h('select', { disabled: true }, opcoes([['pt', 'Português']]))), h('label', {}, 'Molde preferido', h('select', { name: 'molde_id' }, opcoes([['', 'O primeiro da lista'], ...E.moldes.map(m => [m.id, m.nome])], c.molde_id || '')))),
    h('div', { className: 'linha' }, h('label', {}, 'Vídeos longos por dia', h('input', { type: 'number', name: 'longos_dia', min: 0, max: 10, value: c.longos_dia ?? 1 })), h('label', {}, 'Horários dos longos', h('input', { name: 'horarios_longo', value: c.horarios_longo ?? '18:00', placeholder: '18:00' }))),
    h('div', { className: 'linha' }, h('label', {}, 'Shorts por dia', h('input', { type: 'number', name: 'shorts_dia', min: 0, max: 10, value: c.shorts_dia ?? 2 })), h('label', {}, 'Horários dos Shorts', h('input', { name: 'horarios_short', value: c.horarios_short ?? '12:00, 19:00', placeholder: '12:00, 19:00' }))),
    h('label', {}, 'O conteúdo é feito para crianças? O YouTube exige essa resposta.', h('select', { name: 'infantil' }, opcoes([['', 'Responder depois'], ['nao', 'Não, é para todo mundo'], ['sim', 'Sim, é feito para crianças']], c.infantil == null ? '' : c.infantil ? 'sim' : 'nao'))),
    h('label', {}, 'Categoria no YouTube', h('select', { name: 'categoria' }, opcoes(Object.entries(E.categorias).sort((a, b) => a[1].localeCompare(b[1])), c.id ? c.categoria || '15' : '27'))),
    h('p', { className: 'fraco' }, 'A quantidade por dia limita os agendamentos. O Vulto não cria vídeos sem você pedir.'),
    h('div', { className: 'botoes' }, h('button', { className: 'forte' }, 'Salvar canal'), h('button', { type: 'button', onclick: () => j.close() }, 'Cancelar')))
  j.replaceChildren(f); j.showModal()
}
const site = (u, t) => h('a', { href: u, target: '_blank', rel: 'noopener' }, t)
function cartaoAjuste(c) {
  const hs = (n, x) => n ? `${n} por dia (${x})` : 'nenhum'
  return h('section', { className: 'painel' }, h('div', { className: 'dono' }, foto(c), h('div', {}, h('h3', {}, c.nome), h('span', { className: 'meta' }, c.conectado ? 'Conectado ao canal ' + c.youtube_nome : 'Ainda não conectado ao YouTube'))),
    h('p', { className: 'fraco' }, `Assunto: ${c.nicho}. Longos: ${hs(c.longos_dia, c.horarios_longo)}. Shorts: ${hs(c.shorts_dia, c.horarios_short)}.`),
    h('div', { className: 'botoes' }, h('button', { className: c.conectado ? '' : 'forte', onclick: e => conectarCanal(c.id, e.target) }, c.conectado ? 'Conectar de novo' : 'Conectar canal'),
      h('button', { onclick: () => editarCanal(c) }, 'Editar'), !!c.conectado && h('button', { onclick: () => confirmar(`Desconectar ${c.nome} do YouTube? Os vídeos já agendados continuam lá.`, 'Desconectar', async () => { await api('desconectar', { id: c.id }); E = await api('estado'); mostrar() }) }, 'Desconectar'),
      E.canais.length > 1 && h('button', { className: 'perigo', onclick: () => confirmar(`Remover o canal ${c.nome} do Vulto? No YouTube nada muda.`, 'Remover', async () => { await api('apagar-canal', { id: c.id }); E = await api('estado'); mostrar(); recado('Canal removido.') }, true) }, icone(LIXEIRA), 'Remover')),
    h('label', { className: 'marcar' }, h('input', { type: 'checkbox', checked: !!c.postar_sozinho, onchange: async e => { const b = e.target, ligar = b.checked
      const f = async () => { await api('automatico', { id: c.id, ligar }); E = await api('estado'); mostrar() }
      if (!ligar) return f().catch(x => recado(x.message))
      b.checked = false; confirmar(`Ligar a postagem automática em ${c.nome}? Vídeos sem nenhum aviso serão agendados e publicados sem a sua aprovação.`, 'Ligar', f) } }),
      h('span', {}, h('b', {}, 'Postagem automática'), h('br'), 'Desligada, nada vai ao ar sem você aprovar.')))
}
/* Conexão guiada: registrar (uma vez), ativar (uma vez) e entrar com o canal. */
function conectarCanal(id, botao) {
  if (E.cliente && E.canais.some(c => c.youtube_id)) return comBotao(botao, 'Abrindo o Google…', () => entrarNoGoogle(id))
  assistente(id, E.cliente ? 2 : 1)
}
async function entrarNoGoogle(id) {
  await api('conectar', { id }); recado('O login abriu no seu navegador. Escolha a conta do canal e deixe todas as permissões marcadas.'); esperarLogin(id)
}
function assistente(id, passo) {
  const j = $('#janela'), desde = Date.now() / 1000 - 60
  let olho
  j.addEventListener('close', () => clearInterval(olho), { once: true })
  const pronto = async () => { clearInterval(olho); E = await api('estado'); passo = 2; desenhar(); recado('Arquivo encontrado e guardado com segurança.') }
  const procurar = async usar => { const r = await api('procurar', { desde, usar }); if (r.pronto) await pronto(); return r }
  const abrir = u => window.open(u, '_blank', 'noopener')
  const etapa = (n, titulo, ...corpo) => h('li', { className: n === passo ? 'agora' : n < passo ? 'feito' : '' }, h('b', { className: 'numero' }, n < passo ? '✓' : n), h('div', {}, h('h3', {}, titulo), n === passo && corpo))
  function desenhar() {
    clearInterval(olho)
    const situacao = h('p', { className: 'fraco', role: 'status' }), antigo = h('div', {})
    const arquivo = h('input', { type: 'file', accept: '.json,application/json', hidden: true, onchange: async () => { try { await api('cliente', { credencial: await arquivo.files[0].text() }); await pronto() } catch (e) { recado(e.message) } } })
    const jaAtivei = h('button', { onclick: () => { passo = 3; desenhar() } }, 'Já ativei')
    j.replaceChildren(h('h2', { id: 'janela-titulo' }, 'Conectar seu canal'), h('p', { className: 'fraco' }, 'Os passos 1 e 2 são só na primeira vez. É gratuito: se pedirem cartão, pare.'),
      h('ol', { className: 'etapas' },
        etapa(1, 'Registrar o Vulto no Google', h('p', {}, 'Entre com a conta do seu canal, use o nome Vulto e vá até o fim. Lá, clique para baixar o arquivo JSON. Não precisa abrir nem copiar nada: o Vulto acha o arquivo sozinho.'),
          h('div', { className: 'botoes' }, h('button', { className: 'forte', onclick: () => { abrir('https://console.cloud.google.com/auth/overview/personal'); situacao.textContent = 'Esperando o arquivo aparecer na pasta Downloads…' } }, 'Abrir o Google'), h('button', { onclick: () => arquivo.click() }, 'Escolher o arquivo'), arquivo), situacao, antigo,
          h('details', {}, h('summary', {}, 'A página não abriu ou está diferente?'), h('p', {}, 'Abra ', site('https://console.cloud.google.com/auth/clients', 'esta outra página'), ', clique em Criar cliente, escolha o tipo App para computador e baixe o JSON no fim. Se pedir usuários de teste, coloque o seu e-mail. Nesse caminho, o Google pede para conectar de novo a cada 7 dias.'))),
        etapa(2, 'Ativar o YouTube', h('p', {}, 'A página já abre no registro certo. Confirme e clique em Ativar. Depois, volte aqui.'),
          h('div', { className: 'botoes' }, h('button', { className: 'forte', onclick: () => abrir(E.ativar) }, 'Abrir e ativar'), jaAtivei)),
        etapa(3, 'Entrar com o seu canal', h('p', {}, 'Escolha a conta do canal e deixe todas as permissões marcadas.'),
          h('div', { className: 'botoes' }, h('button', { className: 'forte', onclick: e => comBotao(e.target, 'Abrindo o Google…', () => entrarNoGoogle(id)) }, 'Entrar com o Google'), h('button', { onclick: () => { passo = 2; desenhar() } }, 'Voltar')))),
      h('div', { className: 'botoes' }, h('button', { onclick: () => j.close() }, 'Fechar')))
    if (passo !== 1) return
    let ultimo = ''
    const olhar = async () => {
      try {
        const r = await procurar(false)
        if (r.antigo && !antigo.firstChild) antigo.append(h('p', {}, `Já existe um arquivo do Google na pasta Downloads, de ${dataHora(r.antigo)}. `, h('button', { onclick: e => comBotao(e.target, 'Lendo…', () => procurar(true)) }, 'Usar esse')))
      } catch (e) { if (e.message !== ultimo) recado(ultimo = e.message) }
    }
    olhar(); olho = setInterval(olhar, 2500)
  }
  desenhar(); if (!j.open) j.showModal()
}
let olhando
function esperarLogin(id) {
  clearInterval(olhando); const fim = Date.now() + 6e5, antes = JSON.stringify(E.canais.find(c => c.id === id))
  olhando = setInterval(async () => {
    if (Date.now() > fim) return clearInterval(olhando)
    try { const e = await api('estado'); if (JSON.stringify(e.canais.find(c => c.id === id)) !== antes) { clearInterval(olhando); E = e; if ($('#janela').open) $('#janela').close(); recado('Pronto! Canal conectado.'); mostrar() } } catch {}
  }, 3000)
}
function cartaoGerador() {
  const g = E.gerador, d = h('p', { className: 'fraco' }), b = h('button', { onclick: e => comBotao(e.target, 'Começando…', async () => { await api('gerador', {}); acompanhar() }) }, 'Baixar o gerador (5 GB)')
  const mostra = g => { d.textContent = g.pronto ? 'Instalado. Funciona neste computador, sem gastar nada.' : g.baixando ? `Baixando: ${g.pct}%. Pode usar o Vulto enquanto isso.` : g.erro || 'Os estilos Avatar, Massinha e Do meu jeito criam imagens neste computador, de graça. É um download único de 5 GB e pede placa de vídeo com uns 4 GB.'; b.hidden = g.pronto || g.baixando }
  const acompanhar = async () => { E = await api('estado'); mostra(E.gerador); if (E.gerador.baixando && location.hash === '#ajustes') setTimeout(acompanhar, 3000) }
  mostra(g); if (g.baixando) setTimeout(acompanhar, 3000)
  return h('section', { className: 'painel' }, h('h2', {}, 'Imagens criadas por IA'), d, b)
}
function ajustes() {
  const item = (ok, t, d) => h('li', {}, h('div', {}, h('h3', {}, t), h('span', { className: 'meta' }, d)), h('b', { className: ok ? 'bom' : 'fraco' }, ok ? 'Pronto' : 'Falta'))
  const formulario = (tem, rotulo, area, salvar, tirar) => { const f = h('form', { className: 'form', onsubmit: async e => {
    e.preventDefault(); const c = f.querySelector('input,textarea'), v = c.value
    const r = await comBotao(f.querySelector('button'), 'Testando…', () => salvar(v)); c.value = ''
    if (r) { E = await api('estado'); mostrar(); recado('Guardado, criptografado neste computador.') }
  } }, h('label', {}, rotulo, area ? h('textarea', { required: true, spellcheck: false, autocomplete: 'off', className: 'segredo' }) : h('input', { type: 'password', autocomplete: 'off', required: true, spellcheck: false })),
    h('div', { className: 'botoes' }, h('button', {}, 'Guardar'), tem && h('button', { type: 'button', className: 'perigo', onclick: () => confirmar('Remover deste computador?', 'Remover', async () => { await tirar(); E = await api('estado'); mostrar() }, true) }, icone(LIXEIRA), 'Remover'))); return f }
  return [h('h2', {}, 'Seus canais'), ...E.canais.map(cartaoAjuste), h('p', {}, h('button', { onclick: () => editarCanal({}) }, 'Adicionar canal')),
  h('details', { className: 'painel' }, h('summary', {}, 'Opções avançadas do Google'),
    h('p', { className: 'fraco' }, E.cliente ? 'O Vulto já está registrado no Google. Só mexa aqui para trocar o registro.' : 'Você não precisa disto: o botão Conectar canal faz o caminho mais fácil.'),
    formulario(E.cliente, 'Colar o registro (JSON) à mão', true, v => api('cliente', { credencial: v }), () => api('cliente', { apagar: true })), h('br'),
    h('p', { className: 'fraco' }, 'A chave de API é opcional. Serve só para buscar ideias sem conectar um canal.'),
    formulario(E.chave, E.chave ? 'Trocar a chave de API' : 'Chave de API', false, v => api('chave', { chave: v }), () => api('chave', { apagar: true }))),
  h('section', { className: 'painel' }, h('h2', {}, 'Vídeos reais do Pexels'),
    h('p', {}, E.pexels ? 'Conectado. Os estilos com imagens reais usam vídeos do Pexels.' : 'Sem isto, os estilos com imagens reais usam só fotos, com movimento. Com a chave grátis do Pexels, entram takes de vídeo de verdade.'),
    !E.pexels && h('p', { className: 'fraco' }, 'Crie a conta e peça a chave em ', h('a', { href: 'https://www.pexels.com/api/', target: '_blank', rel: 'noopener' }, 'pexels.com/api'), '. É grátis. Depois cole aqui.'),
    formulario(E.pexels, E.pexels ? 'Trocar a chave do Pexels' : 'Chave do Pexels', false, v => api('pexels', { chave: v }), () => api('pexels', { apagar: true }))),
  cartaoGerador(),
  h('section', { className: 'painel' }, h('h2', {}, 'O que está pronto e o que falta'), h('ul', { className: 'limpa' },
    item(E.busca, 'Busca de ideias', E.busca ? 'Funcionando com o YouTube oficial.' : 'Falta conectar um canal.'),
    item(E.produtor.ok, E.produtor.nome, E.produtor.ok ? 'Encontrado. Usa a sua assinatura.' : 'Não encontrei. Instale o Claude Code em claude.com/claude-code e entre com a sua conta.'),
    item(E.molde.ok, 'Motores de vídeo e voz', E.molde.ok ? 'Vieram junto com o Vulto.' : 'Falta uma parte. Instale o Vulto de novo.'),
    item(E.ffmpeg, 'Montagem de vídeo (FFmpeg)', E.ffmpeg ? 'Encontrado neste computador.' : 'Não encontrei neste computador.'))),
  h('section', { className: 'painel' }, h('h2', {}, 'Limites do YouTube'),
    h('p', {}, `Hoje restam ${E.cota.busca.resta} de ${E.cota.busca.total} buscas, ${E.cota.envio.resta} de ${E.cota.envio.total} envios e ${E.cota.geral.resta.toLocaleString('pt-BR')} de ${E.cota.geral.total.toLocaleString('pt-BR')} consultas.`),
    h('p', { className: 'fraco' }, 'A contagem é do que o Vulto usou. Repetir a mesma pesquisa em até 6 horas não gasta nada.'),
    h('h2', {}, 'Desligar o Vulto'), h('p', { className: 'fraco' }, 'Se desligar, a fila continua de onde parou na próxima vez.'),
    h('p', {}, h('button', { onclick: () => confirmar('Desligar o Vulto agora?', 'Desligar', async () => { await api('desligar', {}); recado('Vulto desligado.') }) }, 'Desligar')),
    h('h2', {}, 'Seus dados'), h('p', { className: 'fraco' }, 'Ficam em ' + E.pasta + '. Para escrever e analisar, o Vulto envia ao Claude os textos e números dos vídeos.'))]
}

function confirmar(pergunta, sim, f, perigo) {
  const j = $('#janela'); if (j.open) j.close()
  setTimeout(() => { // depois que a janela anterior terminar de fechar
    j.replaceChildren(h('h2', { id: 'janela-titulo' }, pergunta), h('div', { className: 'botoes' }, h('button', { className: perigo ? 'perigo' : 'forte', onclick: () => { j.close(); f().catch(e => recado(e.message)) } }, perigo && icone(LIXEIRA), sim), h('button', { onclick: () => j.close() }, 'Cancelar')))
    j.showModal()
  }, 30)
}

/* ---------- Navegação ---------- */

// Cantinho do menu que mostra o que está sendo feito agora
async function verAgora() {
  const a = $('#agora')
  try {
    const i = (await api('fila')).itens.find(i => ['gerando', 'enviando'].includes(i.status))
    a.hidden = !i
    if (i) a.replaceChildren(i.status === 'enviando' ? 'Enviando ao YouTube' : i.passo?.nome || 'Produzindo', h('b', {}, i.titulo || i.tema || 'Vídeo novo'), h('progress', { value: i.status === 'enviando' ? i.progresso || 0 : i.passo ? valorPasso(i) : 0, max: i.status === 'enviando' ? 100 : i.passo?.de || 1, 'aria-label': 'Andamento' }))
  } catch { a.hidden = true }
}
verAgora(); setInterval(verAgora, 15000)

const VELHOS = { radar: 'ideias/longo', 'shorts/ideias': 'ideias/short' }
async function mostrar() {
  const rota = location.hash.slice(1) || 'ideias/longo', minha = ++vez, [aba, sub] = (VELHOS[rota] || rota).split('/'), tela = $('#tela'), foco = document.activeElement?.type === 'search'
  $('#menu').replaceChildren(...MENU.map(([k, t, i]) => h('a', { href: '#' + (k === 'ideias' ? 'ideias/longo' : k), 'aria-current': k === aba ? 'page' : null }, icone(i), h('span', {}, t))))
  let partes
  try {
    E = !E || ['moldes', 'ajustes', 'postagens'].includes(aba) ? await api('estado') : E
    if (aba === 'shorts') {
      const s = sub === 'fila' ? 'fila' : 'criar'
      partes = [abas('shorts', s, [['criar', 'Criar'], ['fila', 'Fila de Shorts']]), ...await (s === 'fila' ? fila('short') : criar('short'))]
    } else if (aba === 'moldes') partes = [topo('Moldes'), ...moldes()]
    else if (aba === 'postagens') partes = await postagens(sub)
    else if (aba === 'desempenho') partes = await desempenho()
    else if (aba === 'ajustes') partes = [topo('Ajustes'), ...ajustes()]
    else partes = await ideias(TIPOS.some(([k]) => k === sub) ? sub : 'longo')
    if (E.teste) partes.unshift(h('p', { className: 'teste' }, 'MODO DE TESTE: estes vídeos e números são falsos.'))
  } catch (e) { partes = [h('h1', {}, 'Vulto for Dark Channels'), h('p', { className: 'ruim' }, e.message), h('button', { onclick: () => { E = null; mostrar() } }, 'Tentar de novo')] }
  if (minha !== vez) return // a pessoa já mudou de tela
  tela.replaceChildren(...partes.filter(Boolean))
  if (foco) tela.querySelector('input[type=search]')?.focus()
}
addEventListener('hashchange', () => { mostrar(); scrollTo(0, 0) })
mostrar()
