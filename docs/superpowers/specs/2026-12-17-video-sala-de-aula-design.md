# Videoaula "sala de aula num PC": desenho

- **Data:** 2026-12-17
- **Situação:** rascunho para revisão do aluno (o visual foi aprovado em 2026-12-17; esta especificação ainda não)
- **Onde vai morar:** `docs/superpowers/specs/2026-12-17-video-sala-de-aula-design.md`, na branch `feat/video-sala-de-aula`
- **Parte de:** `docs/superpowers/specs/2026-12-05-video-remotion-design.md` (a spec do Remotion, aprovada em 2026-12-05). Esta spec **muda o visual e acrescenta peças**. O que ela não muda continua valendo como está lá (seção 3).
- **Código que vai ser afetado (na implementação, não nesta spec):** `remotion/src/style/` (tokens, peças), `remotion/src/Lesson.tsx`, as cenas em `remotion/src/scenes/`, `scripts/video_lesson.py` (validação dos campos novos), `references/media-providers.md` (*Local video lessons*) e os testes.
- **Referência visual aprovada:** o canvas "Videoaula AI Tutor — quadros-chave" no Claude (privado do aluno), com três quadros em 1920×1080: cena de código rodando, conceito na lousa e erro com anotação. A imagem que o aluno montou antes (estilo azul-marinho, três colunas, ícones) é a origem do estilo; o canvas é a versão corrigida dela.

## 1. Intenção e porquê

O estilo editorial de 05/12 resolveu a cara "mecânica" do Pillow, mas a folha de quadros das aulas 1 e 2 mostrou outro problema: **parece slide vazio, não sala de aula.**

- Muito espaço morto: o conteúdo ocupa o canto superior esquerdo e metade da tela fica vazia.
- Tudo tem o mesmo peso. Não há cor com significado, nem ícones.
- Cada cena é uma janela solta, com tamanho e posição diferentes. Não existe um "computador" contínuo.
- Falta a presença do professor: nada aponta, marca ou risca a tela enquanto a fala explica.
- O código só aparece sendo digitado. Não se vê o que ele faz por dentro.

O aluno quer uma aula com **cara de sala de aula dentro de um PC**: um ambiente fixo, como uma tela de computador, onde o professor escreve no quadro, roda o código e marca o que importa.

## 2. Decisões do aluno nesta rodada (2026-12-17)

1. **Moldura fixa de computador** em todas as cenas, com quadro, palco, painel de ferramentas e faixa inferior (seção 5).
2. **Estilo azul-marinho** no lugar do grafite com grade e manchas. A paleta tem cores com significado (seção 4).
3. **Duas fontes da mesma família: Geist (sem serifa) para o texto e Geist Mono para o código.** Isso substitui a regra "Geist Mono em tudo" da spec de 05/12. Motivo: texto corrido lê melhor em fonte sem serifa, e a família Geist mantém a identidade já aprovada.
4. **A faixa inferior mostra só a frase-chave da cena, nunca a narração palavra por palavra.** A legenda completa continua no `.srt`, numa faixa separada. Isso mantém a decisão de 05/12 de não gravar a legenda na imagem (princípio da redundância: a tela repetindo a fala atrapalha o aprendizado).

## 3. O que continua valendo da spec de 05/12

- Roteiro como fonte; o Python cuida da voz e da linha do tempo; o Remotion só desenha.
- Catálogo de cenas mais a cena livre (caminho C, o híbrido).
- Tema por disciplina, escolhido no topo do roteiro.
- 1920×1080 a 30 qps; `.srt` em faixa separada.
- Pillow como reserva para os sete tipos antigos.
- Comandos de conferência do diretor (`still`, `sheet`, `check`).
- **Movimento:** cada elemento entra (desliza curto, é digitado ou é desenhado) e depois fica parado. Troca de cena só por esmaecimento. Sem câmera, balanço, zoom ou desfoque.
- **Sincronia:** o que se move num passo termina até 75% da fala; cada passo mostra o que a fala daquele passo diz.
- **Legibilidade:** nada menor que 21 px em 1080p.
- Render sem internet, fontes guardadas no projeto, versões travadas, custo por vídeo de no máximo US$ 2, meta de tempo de render.
- Roteiro antigo continua válido; campos novos são acréscimos.

## 4. Tokens

Os valores abaixo estão em pixels de 1080p. Se o desenho continuar em 1280×720 ampliado 1,5 vez, o construtor divide por 1,5.

### Cores: cada uma tem um significado

| Papel | Uso | Valor |
|---|---|---|
| Fundo | tela inteira | `#070B16` |
| Painel | quadro, painel de ferramentas, faixa | `#0D1424` |
| Palco | janela da IDE ou da lousa | `#0B1120` |
| Terminal | área do terminal | `#080D19` |
| Borda | contorno de painéis e divisórias | `#1C2741` |
| Texto | principal | `#E6EBF5` |
| Texto secundário | rótulos, itens já vistos | `#AAB4C8` |
| Apagado | itens futuros, linhas que não rodam | `#8A95AB` |
| **Roxo: onde estamos** | item ativo do quadro, progresso feito | `#8B5CF6` / `#A78BFA` |
| **Verde: acerto, valor entregue** | `True`, valor devolvido, itens concluídos | `#34D399` |
| **Vermelho: erro** | `False`, exceção, linha do erro | `#F87171` |
| **Âmbar: atenção, pergunta** | linha executando, anotação, pergunta da cena | `#FBBF24` |
| **Azul: interface** | marca, ícones de ferramenta, analogia | `#3B82F6` / `#60A5FA` |

Regras:

- **Um só realce forte por tela.** O roxo marca só o item ativo do quadro.
- **Brilho só no elemento ativo.** Fundos lisos; nada de gradiente, onda ou listra decorativa. Além de cansar num vídeo de 10 minutos, gradiente suave forma faixas visíveis ("banding") na compressão H.264.
- Realce de sintaxe: palavra-chave `#C792EA`, função `#7FB0FF`, texto entre aspas `#A6E3A1`, número `#FF9E64`.

### Tipografia

- **Geist** (texto) e **Geist Mono** (código, terminal, nomes de variáveis), guardadas no projeto pelo `@fontsource/geist` e pelo `@fontsource/geist-mono`, que já está no `package.json`.
- Tamanhos de referência em 1080p:

| Elemento | Tamanho | Peso |
|---|---|---|
| Frase principal do quadro | 44 px | 800 |
| Título no cabeçalho | 30 px | 700 |
| Faixa inferior | 32 px | 400, com o trecho marcado em 700 |
| Código no editor | 30 px, linha de 48 px | 400 |
| Itens do quadro e da pergunta | 24 px | 400 / 700 no ativo |
| Terminal | 21–24 px | 400 |
| Rótulos em caixa alta (QUADRO, VARIÁVEIS…) | **21 px no mínimo** | 700 |

- **Correção em relação ao canvas:** no canvas, os rótulos em caixa alta estão entre 16 e 18 px. Isso fica abaixo do mínimo de 21 px da spec de 05/12, então na implementação eles sobem para 21 px.

### Forma e espaço

- Cantos: 22 px nos painéis, 14–16 px em cartões internos, 8–10 px em etiquetas.
- Margens da tela: 40 px nas laterais; 24 px entre colunas; 28 px entre faixas.
- Ícones de traço fino (sem emoji), sempre com o mesmo peso de traço.

### Movimento: três tokens

Movimento consistente é boa parte da cara de profissional. Por isso a aula usa só três movimentos, sempre os mesmos, guardados num arquivo de tokens (`remotion/src/style/motion.ts`). As três são oscilações amortecidas, o que o `spring()` do Remotion já faz, ajustadas para chegar ao lugar sem passar do ponto.

| Token | Quando | Como |
|---|---|---|
| **Entrada** | um elemento aparece (item do quadro, cartão, linha do terminal) | o `spring` de hoje (`damping: 18`, `mass: 0.7`), deslize curto de até 24 px e opacidade de 0 a 1 |
| **Destaque** | a linha que está rodando, a anotação sendo desenhada, o item ativo do quadro | um `spring` mais firme e mais curto, que chega e para; nada de pulsar ou piscar |
| **Saída** | a troca de cena | só o esmaecimento de 12 quadros do conteúdo do palco; a moldura não esmaece |

Regras:

- Elemento nenhum sai sozinho no meio de uma cena. Ele entra e fica parado até a cena acabar.
- Nenhuma cena chama `spring()` ou `interpolate()` direto para mover alguma coisa. Ela usa os tokens. A cena livre recebe os mesmos tokens pelo `../style`.
- A digitação de código e o desenho da anotação seguem o tempo da fala (até 75% dela), e o token só dá a curva.

## 5. A moldura fixa

A moldura aparece desde a primeira cena e não sai mais. Só o conteúdo de dentro muda; a troca de cena esmaece o conteúdo, não a moldura.

1. **Cabeçalho (88 px).**
   - À esquerda: marca `ai-tutor` e o caminho da aula (`Python › Fundamentos › Aula 2`).
   - No centro: o título da aula.
   - À direita: `Cena X de N` e N bolinhas, calculadas do roteiro (concluídas em roxo, atual em âmbar, futuras apagadas).
   - **Chamada do tutor:** sem relógio correndo. Um número mudando a cada segundo é um elemento que se move o tempo todo, o que contraria a regra de movimento. Se o aluno quiser o tempo, ele aparece como duração total, parado.
2. **Quadro (coluna esquerda, 440 px).**
   - Etiqueta da cena: `QUADRO`, `ERRO COMUM` etc.
   - A frase principal da cena, curta (até 2 ou 3 linhas).
   - A lista "Ideias desta aula", igual em todas as cenas da aula: concluídas com ✓, a atual em destaque roxo, as futuras apagadas.
   - Uma caixa no pé: **pergunta da cena** (âmbar), **analogia** (azul) ou **para pensar** (âmbar). A pergunta nunca entrega a solução de uma tarefa em aberto.
3. **Palco (centro).** Uma janela: a IDE (aba do arquivo, estado de execução, editor e terminal) ou a lousa (comparações, diagramas, cartões).
4. **Painel de ferramentas (coluna direita, 340 px), só nas cenas de código.**
   - **Variáveis**, agrupadas por chamada de função e global.
   - **Chamadas** (a pilha), com a chamada atual em destaque.
   - **Saída** do programa, ou **Exceção** quando houver erro.
   - Nas cenas sem código, o palco ocupa também esse espaço.
5. **Faixa inferior (100 px).** Ícone de voz e a frase-chave da cena, com um trecho marcado na cor do significado. Não é a fala.

## 6. As cenas

| Cena de hoje | Na moldura nova |
|---|---|
| `title` | Abertura: o palco mostra o título e a frase da aula; o quadro já lista as ideias da aula. |
| `list` | O quadro faz o papel da lista; o palco mostra os itens em cartões maiores, um por passo. |
| `compare` | **Lousa:** dois lados, cada um com código, o que aparece na tela, o que chega para quem chamou e um bilhete. |
| `code` | IDE sem digitação, com o estado de execução quando o roteiro pedir. |
| `ide` | IDE com digitação, **estado de execução** e **painel de ferramentas** (seção 7). |
| `terminal` | IDE com o terminal maior, ou o terminal sozinho no palco. |
| `flow`, `data`, `board` | Lousa. |
| `questions` | Encerramento: perguntas no palco, quadro com todas as ideias concluídas. |
| **nova: erro** | IDE parada com erro: linha da causa (âmbar), linha do erro (vermelho), traceback real no terminal, exceção no painel. |

Cena livre: continua igual, mas desenha **só dentro do palco**. A moldura é da skill, não da cena livre.

## 7. Execução, variáveis e anotação

### Estado de execução

- **A linha que está rodando** ganha fundo âmbar e uma barra à esquerda.
- **As linhas que não rodam** nesse caminho ficam esmaecidas (cerca de 30%), e as que ainda vão rodar, meio apagadas. É isso que mostra o caminho da execução.
- **O resultado de cada condição** aparece ao lado dela, como etiqueta: `7 >= 9 → False` em vermelho, `7 >= 7 → True` em verde.
- Guias de indentação em traço fino vertical.
- Uma etiqueta na aba diz o estado: `executando · linha 5` ou `parou com erro · linha 4`. Não há botão "Executar": no vídeo ninguém clica.

### Painel de variáveis

Mostra o valor das variáveis na linha atual, a pilha de chamadas e a saída. Os valores vêm do roteiro e são **conferidos rodando o código antes**, como tudo que aparece no vídeo hoje. O render não executa código (regra de 05/12).

### Anotação

- Formas: círculo à mão, sublinhado ondulado, seta e bilhete.
- **A anotação se prende ao texto, não a coordenadas.** O roteiro diz qual linha e qual trecho (por exemplo, linha 5, `return "B"`), e o Remotion mede onde esse trecho está para desenhar. Isso evita o círculo cortando a palavra, que apareceu na imagem de referência.
- A anotação é desenhada no ritmo da fala e depois fica parada.
- O bilhete tem texto de 24 px no mínimo, fica longe da borda da janela e não cobre código que está sendo explicado.

### Campos do roteiro (esboço; nomes finais ficam com o construtor)

Todos opcionais. Um roteiro sem eles renderiza como hoje, dentro da moldura.

- No topo do roteiro: `ideas`, a lista de ideias da aula, e `path`, o caminho do cabeçalho.
- Na cena: `board` (etiqueta, frase principal, índice da ideia atual e a caixa do pé com tipo e texto) e `key` (a frase-chave da faixa, com o trecho marcado).
- No passo de uma cena de código: `run` (linha atual, resultados das condições, linhas que não rodam), `vars`, `stack`, `output` ou `exception`, e `notes` (anotações presas ao texto).

## 8. Seria um fracasso, mesmo funcionando

- A moldura muda de tamanho ou de lugar entre cenas.
- A faixa inferior repete a fala palavra por palavra.
- Um valor no painel de variáveis ou uma etiqueta de condição não bate com o código rodando de verdade.
- Uma anotação desalinhada do texto que ela marca.
- Mais de um realce forte disputando atenção na mesma tela.
- Texto menor que 21 px, cortado ou sobreposto.
- O roxo, o verde, o vermelho ou o âmbar usados fora do significado.
- O tempo de render passa da meta de 05/12 por causa da moldura. A moldura é fixa e deve custar pouco.

## 9. Fora do escopo

- Tudo o que já estava fora na spec de 05/12: vídeo gerado por IA, apresentador em cena, câmera, contas novas, rodar o código da aula durante o render, mudar a voz ou o áudio de revisão.
- Refazer as videoaulas já entregues. Continua sendo pedido à parte, aula por aula.
- Tema claro.

## 10. O que fica para o construtor

- Nomes e validação dos campos da seção 7.
- Como medir o texto para prender a anotação (por exemplo, largura fixa do caractere da Geist Mono ou medição no navegador).
- Se a moldura vira um componente que envolve todas as cenas no `Lesson.tsx` e como a cena livre recebe só a área do palco.
- Como a cena de erro entra no catálogo (tipo novo ou variação da `ide`).
- Como o Pillow reage a roteiros com campos novos: ignora os campos e desenha como hoje, ou recusa com mensagem clara.
- Estratégia de testes.
- A cena `clip` (clipe fixo da skill, como uma vinheta feita no Blender), que já existe no PR do acabamento, passa a tocar só dentro do palco.
- O acabamento do PR `feat/video-acabamento` (volume normalizado, conferência com o `ffprobe`, miniatura e o comando `build`) vale para a moldura sem mudança. A miniatura sai do fim do primeiro passo, então a abertura na moldura precisa estar completa ali.

## 11. Próximo passo

O plano de implementação está em `docs/superpowers/plans/2026-12-17-video-moldura.md`. A construção começa depois que o PR #25 (acabamento) entrar na `main`.
