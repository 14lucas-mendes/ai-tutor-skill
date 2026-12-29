# Videoaula explicativa: desenho do modelo "explainer"

- **Data:** 2026-12-29
- **Situação:** estilo aprovado pelo aluno a partir de uma prévia de 31 segundos (assunto: funções).
- **Substitui:** o rascunho "modelo curso" do mesmo dia (cabeçalho, barra lateral e relógio), recusado por ter informação demais na tela.
- **Parte de:** `2026-12-17-video-sala-de-aula-design.md`. Esta spec **acrescenta um segundo modelo**; o atual continua existindo e nenhum roteiro antigo muda de aparência.

## 1. Intenção

A videoaula é para estudo pessoal, com cara de vídeo explicativo profissional: uma **história curta ilustrada** em que o conteúdo se transforma, em vez de telas que trocam. A ideia vem primeiro; o código entra no fim, para dar nome a ela, e só quando o assunto pede.

O que o aluno pediu, na ordem: menos informação por tela; movimento contínuo que organiza as ideias, "em vez de quadro a quadro"; formato de vídeo explicativo.

## 2. Princípios

1. **Continuidade.** Uma peça que entra continua na tela até sair. Trocar de cena não apaga nada.
2. **Uma ideia por vez:** um título curto e um movimento importante.
3. **Só se move o que está sendo explicado.** Com código para ler, a tela para.
4. **Quem manda no tempo é a fala.** Cada movimento aponta para um trecho da narração (`at`), como nas cenas atuais.
5. **Lugares com nome, nunca pixels.** O roteiro diz "vai para `desk_1`"; a posição é do modelo. Assim não há ajuste manual de layout por aula.
6. **Sem brilho piscando.** Fundo escuro e plano; nenhum elemento pisca.

## 3. Abordagens

1. **Componente livre por aula** (cena `custom`). Liberdade total, mas cada aula vira um projeto de animação e nada se reaproveita. Descartada.
2. **Animação no chat, como no vídeo de referência.** Serve para vídeo avulso; perde voz, legenda, sincronia, conferência da fala e identidade entre as aulas. Descartada.
3. **Peças e ações no roteiro (escolhida).** O roteiro lista ações sobre peças prontas; o Python confere e calcula o tempo; o Remotion desenha. Custo: um assunto que não cabe nas peças precisa de peça nova.

## 4. Roteiro

`"template": "explainer"` no topo liga o modelo; sem o campo, tudo sai como hoje. Também no topo: `places` (os lugares, da esquerda para a direita; o primeiro é onde a história começa) e `music` (`false` tira a trilha).

As cenas são do tipo `story`, com `title`, `chapter` (`question`, `how`, `example`, `summary`, sem voltar atrás) e, em cada passo, `actions`. A última cena continua sendo `questions`, sem respostas.

| Lugar | Para quê |
|---|---|
| `desk` | O problema, feito à mão |
| `factory` | Um processo: esteira, máquina e saída |
| `open` | Comparar ou apresentar até três coisas |
| `board` | Ler código, até 8 linhas |

| Ação | O que faz |
|---|---|
| `enter`, `move`, `change`, `leave` | A peça entra, muda de lugar, muda de texto, sai |
| `feed`, `deliver` | Um papel entra na máquina; uma caixa sai dela |
| `go` | O robô anda até outro lugar e a câmera acompanha |
| `mood` | O robô fica calmo, cansado, com uma ideia ou feliz |

Peças: papel, caixa, calendário, valor, etiqueta e código. Uma linha de código pode **nascer das etiquetas** (`from`): cada uma voa para a sua palavra.

## 5. Quem faz o quê

- `scripts/story.py`: valida a história (lugar ocupado, peça que não existe, texto que não cabe) e transforma as ações em eventos com segundos. Duas ações nunca disputam a mesma peça: a segunda espera, e um atraso grande vira aviso.
- `scripts/story_sound.py`: gera a trilha e os efeitos por código, só com a biblioteca padrão. Nenhum áudio de terceiros.
- `remotion/src/explainer/`: desenha. `stage.json` tem as posições e é lido pelos dois lados, como o `labels.json`.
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
