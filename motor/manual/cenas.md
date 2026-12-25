# Como ajustar o cenas.json

O comando `cenas` já cria este arquivo a partir do roteiro. Aqui está o que você pode mudar.

Os nomes são sempre **sem acento e em minúsculas** (`aquario`, `racao`). Os textos que aparecem na tela têm acento normal.
Para ver a lista na hora: `RODAR opcoes`

## Começo do arquivo

```json
{
  "titulo_post": "O Erro Que Encurta a Vida do Seu Kinguio",
  "post": "Seu kinguio morre em meses? Comenta GLUB GLUB! #kinguio #aquario #peixes #aquarismo",
  "palavra_comentario": "glub glub",
  "cenas": [ ... ]
}
```
Opcionais: `"formato"` (`short` vertical ou `longo` horizontal), `"voz"` (`alex`, `santa`, `dora`), `"pronuncia"`, `"volume_musica": 0.16`, `"musica": 2` (muda a melodia), `"velocidade": 1.08`.

## Uma cena

```json
{"fala": "e em pouca água a amônia sobe rápido.",
 "cenario": "bola", "camera": "media", "agua": "suja", "agua_vira": "verde",
 "peixes": [{"tipo": "kinguio", "acao": "parado", "humor": "triste"}],
 "placas": [{"texto": "AMÔNIA SOBE", "cor": "vermelho", "quando": "amônia"}],
 "destaque": ["amônia"]}
```
Só a `fala` é obrigatória. O que você não escrever usa o padrão.

| Campo | O que aceita |
|---|---|
| `cenario` | `aquario` (padrão), `aquario_grande`, `bola`, `copo`, `comparar` (bolinha com X ao lado de aquário com ✓), `sala` (apresentador na frente), `loja` (prateleira com bettas em copinhos) |
| `camera` | `perto`, `media`, `aberta`, `superficie`, `fundo`, `filtro`. Na `sala`, só `media` ou `aberta` |
| `movimento` | `aproxima`, `afasta`, `esquerda`, `direita`, `parada`. Sem isso, alterna sozinho |
| `agua` | `limpa`, `turva` (branca), `suja` (marrom), `verde`, `quente`, `fria` |
| `agua_vira` | a água muda para esta cor durante a cena |
| `peixes` | até 4. `tipo`, `acao`, `tamanho`, `humor` |
| `apresentador` | `parado`, `acenar`, `apontar`, `duvida`, `comemorar`, `pensar`, `negar`, `explicar`. Fora da `sala`, fica ao lado do aquário |
| `cara` | `feliz`, `triste`, `bravo`, `surpreso` (do apresentador) |
| `elementos` | lista, veja abaixo |
| `titulo` | texto amarelo no alto, até 34 letras. Bom para "2. ELE CRESCE" |
| `letreiro` | explosão de quadrinhos, até 16 letras. Bom para "NHAC!", "MENTIRA!" |
| `placas` | até 2 etiquetas brancas de até 24 letras. `cor`: `vermelho` (ruim), `verde` (bom), `azul`, `roxo`, `laranja` |
| `destaque` | palavras da fala que ficam amarelas na legenda |
| `inscreva` | `true` mostra o botão INSCREVA-SE quando a voz diz "inscreve" |
| `comente` | `true` mostra COMENTE "PALAVRA" |
| `capitulo` | faixa com o nome do capítulo, até 34 letras, na primeira cena dele |
| `inicio` | só para corrigir a sincronia: segundo em que a cena começa |

`titulo`, `letreiro` e cada placa aceitam `"quando": "palavra"`, para aparecer na hora em que a palavra é dita. Exemplo: `"letreiro": {"texto": "VENENO!", "quando": "veneno"}`. A palavra precisa estar na fala da mesma cena.

**Peixes, `tipo`:** `kinguio`, `betta` (azul e rosa), `betta_vermelho`, `betta_femea`, `neon`, `guppy`, `corydora`, `acara` (acará-bandeira), `peixe` (genérico rosa), `caramujo`, `camarao`.
**`acao`:** `nadar`, `parado`, `superficie`, `fundo`, `crescer`, `comer`, `fugir`, `doente` (tomba e desbota), `inchar`, `pular`.
**`tamanho`:** `mini`, `pequeno`, `medio`, `grande`. **`humor`:** `feliz`, `triste`, `bravo`, `bocao`.

**Elementos:** `bolhas`, `racao`, `sujeira`, `coco`, `bacterias_boas`, `bacterias_ruins`, `ninho`, `ninho_desmancha`, `ovos`, `coracoes`, `termometro_quente`, `termometro_frio`, `aquecedor`, `regua`, `relogio`, `calendario`, `teste_ruim`, `teste_bom`, `moedas`, `balde` (troca de água), `filtro_forte`, `sem_filtro`, `sem_plantas`, `tampa`.

## Ideia da fala → cena

| A fala diz | Use |
|---|---|
| pergunta, dúvida | `sala` + `duvida` + cara `surpreso` + letreiro |
| tempo, anos, meses | `calendario` ou `relogio` |
| tamanho, cresce | `crescer` + `regua` |
| amônia, veneno | `agua_vira: verde` + `bacterias_ruins` |
| comida | `comer` + `racao`, câmera `superficie` |
| bom contra ruim | `comparar` |
| preço, comprar | `loja` + `moedas` |
| mito, mentira | `sala` + `negar` + letreiro |
| se inscreve | `sala` + `acenar` + `inscreva` |
| comenta | peixe em `perto` + `comente` |

## Regras que deixam o vídeo bom

- Cena de Short: 1 a 2 segundos (3 a 8 palavras). Cena de vídeo longo: 2 a 5 segundos (6 a 13 palavras).
- Mude `cenario` ou `camera` a cada cena. Nunca duas iguais seguidas.
- `sala` em no máximo 1 a cada 5 cenas, e nunca na primeira.
- Por cena: um `titulo` **ou** um `letreiro`, e no máximo 2 placas. Letreiro demais esconde o desenho.
- `calendario` e `relogio` ficam no alto: evite usar com `letreiro` na mesma cena.
- 1 ou 2 palavras em `destaque` por cena.
