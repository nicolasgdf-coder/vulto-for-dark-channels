# Vulto for Dark Channels

Aplicativo de Windows, em português, para cuidar de canais do YouTube sem aparecer: acha ideias, escreve o roteiro, grava a voz, desenha o vídeo, faz a thumbnail, agenda e mostra os resultados. Faz Shorts e vídeos longos, em vários estilos. Os vídeos são feitos no seu computador.

## Como instalar
1. Em **Releases**, baixe o instalador e abra. Se o Windows avisar que não reconhece o aplicativo, clique em "Mais informações" e "Executar assim mesmo".
2. Instale o [Claude Code](https://claude.com/claude-code) e entre com a sua conta. É ele que escreve os roteiros e confere os fatos, e pede um plano pago da Anthropic.
3. No Vulto, abra **Ajustes > Conectar canal** e siga os passos. O login é sempre na página do Google.

Já vêm no instalador: os motores de vídeo, 12 vozes, o ffmpeg e o Python. Os estilos Avatar, Massinha e Do meu jeito criam imagens por IA e pedem um download extra de 5 GB, em Ajustes.

**Precisa de:** Windows 10 ou 11 de 64 bits, 8 GB de memória e 3 GB livres. Placa de vídeo com OpenGL 3.3 acelera muito; sem ela, o processador desenha.

## Seus dados
Ficam na pasta `.vulto`, dentro da sua pasta de usuário. Os logins ficam lá, criptografados pelo Windows.

Quem escreve e produz é o Claude Code instalado no computador, com o login da própria pessoa. Nada é postado sem aprovação: a postagem automática vem desligada em cada canal.

Para remover: Configurações > Aplicativos > Vulto. Os vídeos, canais e ajustes ficam guardados.

## Para quem mexer no código
- `python testes/teste.py` testa tudo com dados falsos.
- `python aplicativo/juntar.py C:/vf` baixa o Python, as bibliotecas, o ffmpeg e as vozes, em versões fixas.
- `python aplicativo/montar.py PASTA_DO_WEBVIEW2 C:/vf ISCC.exe` monta o instalador em `aplicativo/pronto` (precisa do Inno Setup 6 e do pacote Microsoft.Web.WebView2 aberto em uma pasta).
- Para rodar sem instalar: `VULTO_FERRAMENTAS=C:/vf/ferramentas`, e `C:/vf/python/python.exe servidor.py`.

As licenças do que veio de outras pessoas estão em [LICENCAS.md](LICENCAS.md).

## Novidades da versão 2.0.0
- **3D desenhado na placa de vídeo:** cerca de 10 vezes mais rápido por quadro, com escamas, água, sombras e madeira mais bonitas. Os outros estilos também usam a placa.
- **Voz mais rápida:** grava várias frases ao mesmo tempo.
- O cartão do produto é desenhado junto com o vídeo, sem uma segunda gravação.
- **Tudo em um instalador só**, e o gerador de imagens baixa com um clique em Ajustes.
- **Visual novo**, com menu na lateral, o Vultinho e o que está sendo feito agora no canto da tela.

## Novidades da versão 1.0.2
- **Busca por assunto:** o Claude entende o pedido junto com o assunto do canal e tira os vídeos que não têm a ver (signo, anime, jogo). Leva cerca de 30 segundos. Vídeos longos gastam de 2 a 4 buscas da cota.
- **Adicionar como novo molde:** botão embaixo de cada vídeo em Ideias. O Vulto lê título, descrição, duração e thumbnail (ele não assiste ao vídeo) e monta a receita. Você revisa e salva.
- **Anunciar meu produto:** dentro do molde. Foto, nome, o que falar e link. A voz fala do produto e a foto aparece na tela. Nos longos o link entra na descrição. Nos Shorts a voz manda para o link no perfil do canal.

## Novidades da versão 1.0.3
- **12 vozes novas** (7 de homem e 5 de mulher), do pacote gratuito Supertonic 3, que roda no próprio computador. As vozes antigas saíram da lista.
- A licença do pacote permite vídeos com monetização, mas pede para avisar que a voz é de IA. O Vulto põe "Voz: IA" na legenda dos Shorts e uma frase na descrição dos longos.

## Novidades da versão 1.3.0
- Tirar um vídeo da fila apaga os arquivos dele, e o número nunca é reaproveitado.
- Vídeo recusado pelo YouTube tem o botão "Corrigir ou excluir".
- A tela Criar começa no molde preferido do canal. Com mais de um canal, "Mandar para a fila" pergunta qual.
- A tela não se refaz enquanto um botão trabalha, e dá para mexer nos outros vídeos durante um envio.
- Aviso quando dois vídeos do mesmo formato ficam no mesmo horário.
- Categoria do YouTube por canal, em Ajustes > Editar. Canal sem vídeos pode ser removido.

## Novidades da versão 1.2.0
- O programa agora se chama **Vulto for Dark Channels**.
- **Contador de tempo:** enquanto o vídeo é feito, a fila mostra o tempo andando. Pronto, o cartão mostra "Gerado em 12 min 34 s". Só conta o tempo de trabalho: pausas, espera pelo limite do Claude e computador dormindo ficam de fora. Vídeos feitos antes desta versão não têm o tempo.
- **Prévia de cada estilo** na hora de escolher. A de "Do meu jeito" é só um exemplo: papel recortado em 3D. O visual é o que você descrever.
- **Avatar UGC:** a IA cria uma pessoa por molde e usa sempre a mesma.

- 1.2.2: "Criar Shorts deste vídeo" usa o mesmo molde do vídeo longo. A fila de Shorts mostra também os aprovados e agendados.

## Novidades da versão 1.1.0
- **Cada molde tem o seu estilo.** Em Moldes > Editar, escolha: Animação 3D de aquário, Documentário realista, Cinema, Colagem de papel ou Desenho no quadro. Um molde pronto de cada estilo já vem na lista.
- Avatar UGC, Massinha e "Do meu jeito" usam o gerador de imagens por IA. Em um computador sem o gerador, eles aparecem apagados.
- As fotos vêm da Wikimedia Commons, do iNaturalist e do Openverse. Nos Shorts só entram fotos que não exigem crédito; nos longos, o crédito vai para a descrição.
- Com a chave grátis do Pexels (Ajustes), entram também takes de vídeo de verdade.
- "Adicionar como novo molde" agora olha a thumbnail e sugere o estilo mais parecido.
- Para criar mais um estilo: some um item em `estilos.py` e o jeito dele em `visual.py`.
- 1.1.1: som mais alto nos estilos novos.
