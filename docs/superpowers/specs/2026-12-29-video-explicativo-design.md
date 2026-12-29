# Videoaula explicativa: desenho do modelo "explainer"

- **Data:** 2026-12-29
- **Situação:** estilo aprovado pelo aluno a partir de uma prévia de 37 segundos (assunto: funções).
- **Substitui:** dois rascunhos do mesmo dia. O "modelo curso" (cabeçalho, barra lateral e relógio) tinha informação demais na tela. A "história ilustrada" (robô, mesa e fábrica) chamava atenção para o personagem, e não para a ideia.
- **Parte de:** `2026-12-17-video-sala-de-aula-design.md`. Esta spec **acrescenta um segundo modelo**; o atual continua existindo e nenhum roteiro antigo muda de aparência.

## 1. Intenção

A videoaula é para estudo pessoal, com cara de vídeo explicativo profissional: **poucos elementos simples que flutuam, se juntam e se transformam**, num movimento só, do começo ao fim. A ideia vem primeiro; o código entra no fim, para dar nome a ela, e só quando o assunto pede.

O que o aluno pediu, na ordem: menos informação por tela; movimento contínuo, "em vez de quadro a quadro"; formato de vídeo explicativo; sem personagem, com elementos flutuantes e sem transição de slide.

## 2. Princípios

1. **Continuidade.** Uma peça que entra continua na tela até sair. Trocar de cena não apaga nada.
2. **Uma ideia por vez:** um título curto e um movimento importante.
3. **Desenho só para explicar.** Nada na tela é enfeite; não há personagem nem cenário.
4. **Tudo flutua de leve, e para quando há código para ler.**
5. **Quem manda no tempo é a fala.** Cada movimento aponta para um trecho da narração (`at`), como nas cenas atuais.
6. **Áreas com nome, nunca pixels.** O roteiro diz "vai para `left`"; a área arruma o que está nela.
7. **Cor é papel.** Âmbar entra, ciano trabalha, laranja sai, cinza apoia. Uma palavra que já apareceu com uma cor mantém essa cor no código.

## 3. Abordagens

1. **Componente livre por aula** (cena `custom`). Liberdade total, mas cada aula vira um projeto de animação e nada se reaproveita. Descartada.
2. **Animação no chat, como no vídeo de referência.** Serve para vídeo avulso; perde voz, legenda, sincronia, conferência da fala e identidade entre as aulas. Descartada.
3. **Peças e ações no roteiro (escolhida).** O roteiro lista ações sobre peças prontas; o Python confere, posiciona e calcula o tempo; o Remotion desenha. Custo: um assunto que não cabe nas peças precisa de peça nova.

## 4. Roteiro

`"template": "explainer"` no topo liga o modelo; sem o campo, tudo sai como hoje. Também no topo: `music` (`false` tira a trilha). As cenas são do tipo `story`, com `title` e, em cada passo, `actions`. A última cena continua sendo `questions`, sem respostas.

Peças: número ou termo curto (`chip`), palavra (`word`), sinal (`sign`), bloco (`block`) e código (`code`).

| Ação | O que faz |
|---|---|
| `enter`, `move`, `change`, `leave` | A peça entra, muda de área, muda de texto ou de cor, sai |
| `enter` com `from` | Nasce de outras: sinais viram um bloco, palavras voam para o seu lugar no código |
| `send`, `enter` com `out_of` | Peças entram num bloco; outra sai dele |
| `link` | Uma linha une duas peças e as acompanha |
| `open`, `close` | O bloco cresce, mostra o código que tem dentro, e fecha |

A lista completa de campos, áreas e limites está em `references/media-providers.md`.

## 5. Quem faz o quê

- `scripts/story.py`: valida a história (área cheia, peça que não existe, dois arranjos na mesma tela), **calcula a posição e o tempo de cada movimento** e entrega tudo pronto. Assim "nada se sobrepõe" é teste automático, que roda sem Node.
- `scripts/story_sound.py`: gera a trilha e os efeitos por código, só com a biblioteca padrão. Nenhum áudio de terceiros.
- `remotion/src/explainer/`: só desenha o que recebe.
- O Pillow recusa o modelo com a mensagem que já existe para cenas só do Remotion.

## 6. Regras de ensino que não mudam

- O vídeo nunca entrega a resposta de tarefa em aberto, exercício avaliado ou prova.
- Assistir não é evidência e não muda domínio.
- Toda saída mostrada foi conferida rodando o código.
- O storyboard (uma linha por cena: título, o que se move, o que é dito) é aprovado pelo aluno **antes** do roteiro. É o ponto mais barato para mudar a história.

## 7. Entregas

1. **Esta PR:** o modelo, as peças acima, a trilha e os efeitos.
2. **Aula-piloto:** storyboard da aula de funções, aprovação e vídeo com a voz escolhida.
3. **Depois de três aulas:** peças novas, só as que as aulas pediram.
4. **Mais tarde, com desenho próprio:** pausa ativa com exercício, voz gravada pelo aluno, vinheta e ilustrações.

## 8. Seria um fracasso, mesmo funcionando

- Uma aula antiga mudar de aparência sem ninguém pedir.
- Texto cortado, sobreposto ou menor que 24 px.
- Movimento que atrapalha ler o código.
- Trilha que atrapalha entender a voz.
- Cada aula exigir ajuste manual de posição.
