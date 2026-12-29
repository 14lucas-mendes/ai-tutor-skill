# Videoaula com cara de curso: desenho do modelo "curso"

- **Data:** 2026-12-29
- **Situação:** rascunho para aprovação do aluno. Nada foi implementado.
- **Origem:** briefing visual "Blueprint Modular Dark" e três quadros de referência enviados pelo aluno em 2026-12-29 (teoria, código e exercício).
- **Parte de:** `2026-12-17-video-sala-de-aula-design.md` (a moldura atual). Esta spec **acrescenta um segundo modelo**; o atual continua existindo.

## 1. Intenção

As videoaulas são para estudo pessoal, mas devem parecer aula de um curso de verdade: identidade fixa, etapas claras e uma tela que muda conforme o momento da explicação. Publicar em canal não faz parte desta rodada.

### O que os roteiros reais mostram

Medição de sete roteiros já gravados do aluno:

| Fato | Consequência no desenho |
|---|---|
| Duração de 4 a 6,5 minutos (os 12:30 da referência são só ilustração) | Quatro etapas cabem; uma quinta, não |
| De 7 a 11 cenas, com teoria e código **alternados** | A etapa precisa ser declarada por cena, não deduzida do tipo |
| Código de no máximo 10 linhas e 59 colunas | Cabe inteiro com letra maior |
| 30 passos dos três roteiros mais novos usam o painel de variáveis | O briefing não prevê esse painel; ele não pode sumir |
| Todos terminam em perguntas sem resposta (regra do validador) | O resumo termina com elas |

## 2. O que vem do briefing

1. **Paleta:** azul-marinho, âmbar para o que está ativo, ciano para estrutura e etapa concluída, branco e cinza-azulado no texto.
2. **Moldura:** cabeçalho com curso, módulo, aula, tempo e módulo; etapas à esquerda; barra de progresso embaixo.
3. **Quatro etapas:** Teoria, Código, Exercício, Resumo.
4. **Tela dinâmica:** os blocos aparecem, crescem e recolhem conforme o momento da aula.
5. **Quatro cenas:** A (teoria e analogia), B (código e fluxo), C (código em foco), D (exercício e flashcard).

## 3. Ajustes propostos ao briefing

| Referência | Problema | Proposta |
|---|---|---|
| Etapa ativa preenchida em âmbar, com brilho | É a área mais clara da tela, fica acesa a aula toda e disputa com a linha de código em foco | Contorno âmbar com fundo escuro, como no quadro de código; sem brilho difuso |
| Exercício e flashcard juntos | São duas perguntas ao mesmo tempo, e a resposta do flashcard já está visível | Dois momentos: primeiro um, depois o outro, cada um com a tela toda |
| Dica "atenção no escopo da variável" | Entrega a resposta do exercício | A dica entra só na metade da pausa e não cita a causa |
| Terminal com linhas que o programa não imprime | O vídeo ensinaria uma saída falsa | Vale a regra atual: só aparece saída conferida rodando o código |
| Duas linhas marcadas, e a dica fala de uma só | O olho não sabe onde ir | Uma linha em foco por vez; a dica fala dessa linha |
| `Completed`, `Active`, `Search`, `PRO TIP` | Idioma misturado, e a busca não serve para nada num vídeo | Textos no idioma da aula (`labels.json`); sem busca nem botões de janela |
| Largura da barra lateral e fontes mudam entre os quadros | Parece três vídeos diferentes | Duas larguras fixas (seção 5) e as fontes atuais, Geist e Geist Mono |
| Verde e vermelho ausentes | Faltam cores para acerto e erro | Ficam: verde só para certo, vermelho só para erro |

A spec de 2026-12-17 proibia relógio correndo, grade e gradiente. O briefing pede os três, e a decisão do aluno prevalece **neste modelo**, com limites: relógio em cinza; grade em traço fino e contraste baixo; gradiente só na barra de progresso, porque em áreas grandes ele forma faixas na compressão do vídeo.

## 4. Abordagens

1. **Projeto Remotion novo só para o curso.** Liberdade total, mas duplica voz, legenda, linha do tempo, cores de código, validação e testes. Descartada.
2. **Trocar a moldura atual.** Um caminho só para manter, mas muda aulas antigas quando forem geradas de novo. Descartada.
3. **Segundo modelo no projeto atual (recomendada).** O roteiro ganha `"template": "curso"`; sem o campo, tudo sai como hoje. Custo: a paleta, hoje fixa em `tokens.ts` e usada por cerca de 20 arquivos, precisa passar a depender do modelo.

## 5. Moldura

Medidas em pixels de 1920×1080, para confirmar no primeiro quadro real.

| Parte | Normal | Foco em código |
|---|---|---|
| Cabeçalho | 120 de altura | igual |
| Etapas (esquerda) | 264 de largura: número, nome e estado | 88 de largura: só número e estado |
| Palco | 1552 × 832 | 1728 × 832 |
| Barra de progresso | 72 de altura | igual |

- Hoje o palco de código com painel tem 1012 de largura: no foco, passa a ter 1728.
- A lateral só muda de largura na troca de cena, num movimento curto. Cabeçalho e barra não se mexem.
- O painel de variáveis deixa de ser coluna e vai para o lado do terminal, só quando o roteiro usa.
- A frase-chave deixa de ter faixa fixa e vira o cartão de dica sobre a linha explicada, ou o ponto-chave da cena B.

## 6. Cenas

| Cena | De onde vem | Trabalho |
|---|---|---|
| Abertura | `title` | Redesenhar: curso, módulo, aula e o que será visto |
| **A. Teoria e analogia** | nova `concept` | Dois lados ligados passo a passo (dia a dia e programação) e até 3 cartões no pé. Entram conforme a fala, não de uma vez |
| **B. Código e fluxo** | nova `code_flow` | Reaproveita o editor e as caixas do `flow` |
| **C. Código em foco** | `ide` e `code` | Reaproveita editor, terminal, variáveis e anotações na moldura nova |
| **D1. Exercício** | nova `quiz` | Código, pergunta, 2 a 4 opções, pausa com contagem e resposta com o porquê |
| **D2. Flashcard** | nova `flashcard` | Pergunta, pausa e resposta |
| Resumo | `questions` | Redesenhar: ideias da aula e, no fim, as perguntas sem resposta |

As outras cenas (`list`, `compare`, `flow`, `data`, `terminal`, `board`, `custom`, `clip`) funcionam no palco novo com a paleta nova, sem redesenho nesta rodada.

A ilustração da analogia começa com ícones de traço próprios. Imagem gerada por IA fica para depois.

## 7. Roteiro

Campos novos, usados só com `"template": "curso"`:

- no topo: `course` (nome do curso, módulo, número do módulo, aula);
- em cada cena: `stage` (`theory`, `code`, `exercise`, `summary`), sempre sem voltar atrás. Uma comparação rápida no meio do código continua sendo etapa `code`;
- em `quiz` e `flashcard`: `pause`, de 3 a 15 segundos. É silêncio de verdade no áudio, então a linha do tempo, a legenda e a conferência da fala precisam conhecê-lo.

### Regras de ensino que não mudam

- O exercício do vídeo só usa verificação de entendimento, que já tem resposta publicada na página da aula. **Nunca** uma tarefa em aberto, um exercício avaliado ou uma prova.
- Responder ao vídeo não é evidência e não muda domínio.
- O último bloco continua sendo de perguntas sem resposta.
- O flashcard vem do roteiro. Quando o estudo tiver cartões registrados, pode repetir a pergunta de um deles; o vídeo não registra revisão.

## 8. Entregas

1. **Quadros reais.** Cenas A, C e D1 como imagem, com o conteúdo de uma aula que já existe. O aluno aprova ou corrige **antes** de qualquer mudança na skill.
2. **PR 1: moldura e código.** Campo `template`, paleta por modelo, moldura, etapas, barra e cena C. Já permite gerar uma aula inteira no visual novo.
3. **PR 2: teoria.** Abertura, cenas A e B e resumo.
4. **PR 3: pausa ativa.** Silêncio na linha do tempo, `quiz` e `flashcard`.
5. **Aula-piloto completa**, avaliada pelo aluno, e uso em três aulas antes de nova mudança visual.
6. **Depois, com desenho próprio:** gravação com a voz do aluno, vinheta com som e ilustrações.

## 9. Seria um fracasso, mesmo funcionando

- Uma aula antiga mudar de aparência sem ninguém pedir.
- Texto cortado, sobreposto ou menor que 21 px.
- Mais de um destaque forte na mesma tela.
- Saída ou resposta que não confere com o código rodando.
- A tela se mexer tanto que atrapalhe ler o código.
- Cada aula passar a exigir ajuste manual de layout.

## 10. Fora do escopo

Publicação em canal, tema claro, apresentador em cena, refazer aulas já entregues e suporte do modelo novo no renderizador reserva (Pillow), que deve recusar o roteiro com mensagem clara.

## 11. O que fica para o construtor

Como a paleta passa a depender do modelo, limites de texto de cada campo, nomes finais dos campos e estratégia de testes.
