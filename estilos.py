"""Os estilos visuais que um molde pode usar. Para criar um estilo novo, basta somar um item aqui.
fonte: 3d (motor de aquário), real (takes e fotos de bancos grátis) ou ia (imagem criada neste computador)."""

ESTILOS = {
    "aquario3d": {"nome": "Animação 3D de aquário", "resumo": "Peixes, aquário e apresentador em 3D. É o estilo que o Vulto já fazia.", "fonte": "3d"},
    "realista": {"nome": "Documentário realista", "resumo": "Takes e fotos de verdade, com clima escuro, legenda discreta e quadros de comparação.", "fonte": "real",
                 "look": "photorealistic macro photograph, dark moody lighting, deep blacks, natural colors, shot on a full-frame camera"},
    "avatar": {"nome": "Avatar UGC", "resumo": "Uma pessoa criada por IA fala com a câmera, como em vídeo de celular, com imagens reais no meio.", "fonte": "real",
               "look": "candid smartphone photo, natural window light, realistic home setting"},
    "cinema": {"nome": "Cinema", "resumo": "Clima de filme: câmera lenta, luz quente, letra elegante e passagens suaves.", "fonte": "ia",
               "look": "photorealistic cinematic film still, dramatic volumetric light, shallow depth of field, rich colors, highly detailed"},
    "colagem": {"nome": "Colagem de papel", "resumo": "Recortes que pulam na tela sobre papel colorido, no ritmo da fala.", "fonte": "ia",
                "look": "single object photo cutout, centered, whole object visible, isolated on a plain pure white background, no shadow, crisp edges"},
    "massinha": {"nome": "Massinha", "resumo": "Um mundinho de massa de modelar, com jeito de stop motion.", "fonte": "ia",
                 "look": "handmade plasticine claymation scene, soft matte clay texture, clean unmarked surfaces, stop motion film set, soft studio light, cute and colorful"},
    "desenho": {"nome": "Desenho no quadro", "resumo": "O desenho vai aparecendo no papel enquanto a voz explica.", "fonte": "ia",
                "look": "simple hand-drawn black marker line drawing with small touches of one accent color, on plain white paper, clean educational sketch, no text"},
    "livre": {"nome": "Do meu jeito", "resumo": "Você descreve o visual com as suas palavras, e a IA desenha tudo assim.", "fonte": "ia", "look": ""}}

PADRAO = "aquario3d"


def eh_3d(estilo):
    return (estilo or PADRAO) == PADRAO


# sem o gerador de imagens, estes só saem com ele; os outros usam foto real
SO_COM_IA = ("avatar", "massinha", "livre")


# moldes que já vêm prontos, um por estilo. Entram uma vez só: se a pessoa apagar, não voltam
MOLDES_PRONTOS = [
    {"nome": "Documentário realista", "estilo": "realista", "voz": "bruno", "formato": "ambos", "duracao": 45, "duracao_longo": 600, "exemplo": "Três coisas da cozinha que ajudam o aquário",
     "instrucoes": "Abra com um problema que a pessoa já viu em casa e uma solução que ela não espera. Explique primeiro o porquê, em linguagem simples, e depois mostre as opções uma por uma, da mais fácil para a mais forte. Compare o jeito comum com o jeito melhor. Tom calmo e seguro, sem susto exagerado. Thumbnail com um assunto grande em fundo escuro e de 2 a 4 palavras fortes. Feche com o cuidado principal para não errar."},
    {"nome": "Cinema", "estilo": "cinema", "voz": "heitor", "formato": "ambos", "duracao": 45, "duracao_longo": 480, "exemplo": "A vida secreta de um betta quando a luz apaga",
     "instrucoes": "Conte como uma pequena história: um lugar, um personagem e um mistério. Frases curtas, com pausas. Revele o fato mais surpreendente só no final."},
    {"nome": "Colagem de papel", "estilo": "colagem", "voz": "bia", "formato": "short", "duracao": 45, "duracao_longo": 480, "exemplo": "Cinco erros que quase todo mundo comete no primeiro aquário",
     "instrucoes": "Lista rápida e divertida, com um item por frase. Tom leve, com humor. Cada item é um objeto fácil de mostrar em um recorte."},
    {"nome": "Desenho no quadro", "estilo": "desenho", "voz": "rafael", "formato": "ambos", "duracao": 45, "duracao_longo": 480, "exemplo": "Como funciona o filtro do aquário em 45 segundos",
     "instrucoes": "Explique uma ideia só, como um professor simpático no quadro. Uma pergunta no começo, três passos no meio e a resposta no final. Use comparações com coisas de casa."}]
