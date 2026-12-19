# Videoaula "sala de aula num PC": plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** toda videoaula do Remotion passa a ser desenhada dentro de uma moldura fixa de computador (cabeçalho, quadro, palco, painel de ferramentas e faixa inferior), na paleta azul-marinho com cores de significado. As cenas de código ganham estado de execução, painel de variáveis e anotação presa ao texto.

**Architecture:**
- O Python continua dono do roteiro e do tempo. Um módulo novo, `scripts/frame_fields.py`, valida os campos novos (todos opcionais) e avisa o que talvez não caiba no palco. O `build_props` só repassa os campos.
- No Remotion, a moldura vira uma pasta própria (`remotion/src/frame/`) desenhada pelo `Lesson.tsx` **fora** das `Sequence` das cenas. Ela nunca esmaece. Cada cena desenha só dentro de uma caixa de palco que recebe por propriedade.
- O layout deixa de ser 1280×720 ampliado 1,5 vez: a moldura e as cenas novas usam pixels de 1080p, os mesmos da spec. `SCALE` continua exportado só para a cena livre antiga.

**Tech Stack:** Python 3.11+ só com biblioteca padrão; Remotion 4.0.548, React 19.3.1, TypeScript 5.9.3; `@fontsource/geist` 5.3.1 (novo) e `@fontsource/geist-mono` 5.3.0.

**Spec:** `docs/superpowers/specs/2026-12-17-video-sala-de-aula-design.md` (e, no que ela não muda, `docs/superpowers/specs/2026-12-05-video-remotion-design.md`).

**Depende de:** PR #25 (acabamento) já na `main`. A branch de execução, `feat/video-moldura`, sai da `main` depois disso. Este plano usa `build`, `video_finish.py` e a cena `clip` de lá.

## Global Constraints

- 1920×1080 a 30 qps; H.264 CRF 18, `yuv420p`, `bt709`; `.srt` em faixa separada, nunca gravada na imagem.
- Nada menor que **21 px** em 1080p, rótulos em caixa alta incluídos.
- Movimento: cada elemento entra e fica parado. Troca de cena só por esmaecimento de 12 quadros, e só do conteúdo (a moldura não esmaece). Sem câmera, balanço, zoom, desfoque, pulsação ou relógio correndo.
- O que se move num passo termina até 75% da fala (`DEADLINE_SHARE`).
- **Um só realce forte por tela.** O roxo marca só o item ativo do quadro. Brilho só no elemento ativo. Fundos lisos: nada de gradiente, grade, mancha ou vinheta (formam faixas na compressão H.264).
- Cores só no significado: roxo = onde estamos, verde = acerto/valor entregue, vermelho = erro, âmbar = atenção/pergunta/linha executando, azul = interface/analogia.
- A faixa inferior mostra a frase-chave, nunca a fala palavra por palavra.
- Render sem rede: fontes do `@fontsource`, versões exatas no `package.json`, `package-lock.json` versionado.
- O render não executa código da aula. Valores de variáveis e condições vêm do roteiro e são conferidos rodando o código antes, pelo tutor.
- **Roteiro antigo continua válido.** Campos novos são todos opcionais. O que um roteiro antigo tem e talvez não caiba no palco gera **aviso**, nunca erro. Campo novo errado gera erro.
- Scripts Python só com biblioteca padrão; testes de `npx`/`ffmpeg` com `runner` falso; testes reais pulados sem o estúdio.
- Meta de render da spec de 05/12: 10 min de aula em até 20 min nesta máquina. Passar gera aviso, não bloqueia.

## Decisões deste plano (o que a seção 10 da spec deixou para o construtor)

| Pergunta da spec | Decisão |
|---|---|
| Nomes dos campos | Topo: `ideas`, `path`. Cena: `chalkboard`, `key`. Passo de `code`/`ide`: `run`, `vars`, `stack`, `exception`, `notes`. Formatos na Tarefa 1. |
| Medir o texto da anotação | Largura fixa da Geist Mono: cada caractere tem `0.6 × tamanho da fonte` (18 px no editor de 30 px). Sem medir no navegador. |
| Moldura no `Lesson.tsx` | Componente `Frame` desenhado fora das `Sequence`; cada cena recebe `stage: Box`. A cena livre recebe só `stage.width`/`stage.height`. |
| Cena de erro | Não é tipo novo. É um passo de `code` ou `ide` com `run.error_line` e `exception`. |
| Pillow com campos novos | Ignora os campos e desenha como hoje, com um aviso de uma linha. |
| Painel de ferramentas | Aparece numa cena `code`/`ide` só se algum passo dela tem `vars`, `stack` ou `exception`. O tamanho vale para a cena inteira, então nada pula entre passos. |
| `output` do painel | Não é campo novo: o painel mostra as linhas de saída que o passo já tem (`output` do `code`, linhas `out` do terminal da `ide`). |

## Geometria fixa (px de 1080p)

| Caixa | x | y | w | h |
|---|---|---|---|---|
| Cabeçalho | 0 | 0 | 1920 | 88 |
| Quadro | 40 | 116 | 440 | 808 |
| Palco largo (sem ferramentas) | 504 | 116 | 1376 | 808 |
| Palco com ferramentas | 504 | 116 | 1012 | 808 |
| Painel de ferramentas | 1540 | 116 | 340 | 808 |
| Faixa inferior | 40 | 952 | 1840 | 100 |

Vem da spec: margens laterais de 40, 24 entre colunas, 28 entre faixas.

## Review Focus

1. **Roteiro antigo, sem nenhum campo novo** (as aulas já entregues do aluno): precisa renderizar dentro da moldura. O quadro mostra o título da cena, a lista de ideias some, a faixa mostra o título da cena e não há painel. Teste na Tarefa 1 (`test_old_script_has_no_frame_errors`) e still na Tarefa 3.
2. **`mark` que aparece duas vezes na mesma linha** (`x = x + 1`, marcando `x`): a anotação iria para o lugar errado. A validação exige `mark` exatamente uma vez na linha, senão erro com linha e trecho. Teste na Tarefa 1.
3. **Texto longo demais na moldura** (frase do quadro, ideia, frase-chave, caminho): passaria pela validação e sairia cortado. Limites na Tarefa 1, com teste de cada um.
4. **Linha de código longa num palco estreito** (cena com painel de ferramentas): aviso com limite de 48 caracteres com painel e 68 sem, na Tarefa 1.
5. **Aula com muitas cenas** (14 ou mais): as bolinhas do cabeçalho não cabem. Até 12 cenas, bolinhas; acima disso, só `Cena X de N`. Still na Tarefa 3 com um roteiro de 14 cenas.

---

### Task 1: Campos novos do roteiro (validação e props)

**Files:**
- Create: `scripts/frame_fields.py`
- Modify: `scripts/video_lesson.py` (`validate_video_script` chama a validação; `_load` imprime os avisos; o render Pillow avisa que ignora os campos)
- Modify: `scripts/remotion_render.py` (`build_props` repassa `ideas` e `path`)
- Create: `tests/fixtures/video/moldura.json` (roteiro com todos os campos novos)
- Test: `tests/test_frame_fields.py`

**Interfaces:**
- Produces:
  - `validate_frame_fields(script: dict, errors: list[str]) -> None`
  - `frame_warnings(script: dict) -> list[str]`
  - `uses_frame_fields(script: dict) -> bool`
  - props: `"ideas": list[str]` e `"path": list[str]` no topo (listas vazias quando faltam); `chalkboard`, `key` e os campos de passo chegam como já chegam hoje (cópia da cena e do passo, com `at_s` em todo objeto com `at`).

Formatos (todos opcionais; os tons são `here`, `ok`, `error`, `attention`, `interface`):

```json
{
  "ideas": ["Função recebe valores", "return entrega", "if escolhe o caminho"],
  "path": ["Python", "Fundamentos", "Aula 2"],
  "scenes": [{
    "chalkboard": {"label": "QUADRO", "headline": "`return` devolve, `print` só mostra",
                   "idea": 2, "box": {"kind": "question", "text": "O que chega para quem chamou?"}},
    "key": {"text": "O valor sai pelo return", "mark": "return", "tone": "ok"},
    "steps": [{
      "say": "...",
      "run": {"line": 5, "skipped": [3], "conditions": [{"line": 2, "text": "7 >= 9", "value": false}],
              "error_line": 4, "cause_line": 2},
      "vars": [{"scope": "nota(7)", "name": "n", "value": "7"}],
      "stack": ["<module>", "nota(7)"],
      "exception": {"type": "TypeError", "message": "unsupported operand"},
      "notes": [{"line": 5, "mark": "return \"B\"", "shape": "circle", "text": "entrega", "at": "entrega"}]
    }]
  }]
}
```

Limites (do tamanho de cada caixa e do tamanho da fonte da spec): `path` 1 a 3 itens de até 20 caracteres; `ideas` 1 a 6 itens de até 34; `chalkboard.label` até 18, em caixa alta; `chalkboard.headline` até 60; `chalkboard.idea` índice de `ideas` começando em 1 (erro se a aula não tem `ideas`); `box.kind` em `question`, `analogy`, `think`; `box.text` até 90; `key.text` até 90; `key.mark` um trecho de `key.text`; `vars` até 8, `name` até 14, `value` até 16, `scope` até 18; `stack` até 5 itens de até 22; `exception.type` até 22, `message` até 60; `notes` até 3 por passo, `shape` em `circle`, `underline`, `arrow`, `note`, e `text` (até 28) obrigatório em `note`.

Regras de linha: em `code`, as linhas contam no `code` da cena e precisam estar visíveis no passo (`visible`); em `ide`, contam no arquivo ativo do passo. `run.line`, `error_line`, `cause_line`, `skipped[]`, `conditions[].line` e `notes[].line` dentro do arquivo; `run` só em `code`/`ide`; `notes[].mark` aparece **exatamente uma vez** naquela linha; `notes[].at` segue a regra de `at` que já existe (`validate_cues` já pega).

- [ ] **Step 1: Escrever os testes em `tests/test_frame_fields.py`**
  - `test_full_fixture_is_valid`: `validate_video_script(moldura.json)` devolve `[]`.
  - `test_old_script_has_no_frame_errors`: `tests/fixtures/video/editorial.json` e o `SCRIPT` de `tests/test_video_lesson.py` continuam `[]`, e `uses_frame_fields` é `False` neles.
  - `test_each_limit_is_named`: uma tabela de casos (`path` com 4 itens, ideia com 35 caracteres, `headline` com 61, `key.text` com 91, `box.kind = "tip"`, `tone = "purple"`, `vars` com 9) e, para cada um, um erro que cita o campo.
  - `test_idea_needs_ideas`: `chalkboard.idea` sem `ideas` no topo dá erro; `idea: 4` com 3 ideias dá erro.
  - `test_mark_must_appear_once`: na linha `x = x + 1`, `mark: "x"` dá erro com `line 1` e `'x'`; `mark: "x + 1"` passa; um `mark` que não está na linha dá erro.
  - `test_lines_must_exist_and_be_visible`: `run.line` 9 num código de 6 linhas dá erro; num `code` com `visible: 3`, `notes[].line` 5 dá erro.
  - `test_run_only_in_code_scenes`: `run` num passo de `list` dá erro.
  - `test_long_code_line_is_a_warning`: uma linha de 50 caracteres numa cena com `vars` gera aviso em `frame_warnings` e nenhum erro; sem painel, o aviso vem a partir de 69.
  - `test_props_carry_ideas_and_path`: `build_props` do fixture tem `ideas` e `path`; do roteiro antigo, `[]` e `[]`.
- [ ] **Step 2: Rodar e ver falhar.** `python -m unittest tests.test_frame_fields -v` → `ModuleNotFoundError: scripts.frame_fields`.
- [ ] **Step 3: Implementar `scripts/frame_fields.py`** com as três funções acima e chamar `validate_frame_fields` no fim de `validate_video_script`. Em `_load`, imprimir cada aviso de `frame_warnings` como `VIDEO SCRIPT: warning - ...`, como já se faz com a cena livre. No ramo Pillow de `_render`, se `uses_frame_fields(script)`, imprimir uma vez em `stderr`: `WARNING: the Pillow renderer draws without the frame; ideas, chalkboard, key, run, vars, stack, exception and notes are not shown`. Em `build_props`, acrescentar `"ideas"` e `"path"`.
- [ ] **Step 4: Rodar e ver passar**, e a suíte inteira: `python -m unittest discover tests` → `OK`.
- [ ] **Step 5: Commit.** `git commit -m "feat: campos da moldura no roteiro (validação e props)"`

### Task 2: Tokens, fontes e movimento

**Files:**
- Modify: `remotion/package.json` e `remotion/package-lock.json` (`@fontsource/geist` 5.3.1; `version` passa a `2.0.0`)
- Modify: `remotion/src/style/tokens.ts`
- Create: `remotion/src/style/motion.ts`
- Modify: `remotion/src/style/timing.ts`, `remotion/src/style/index.ts`
- Test: `tests/test_remotion_render.py` (`style_version`)

**Interfaces:**
- Produces:
  - `C`, com os valores da spec: `bg #070B16`, `panel #0D1424`, `stage #0B1120`, `terminal #080D19`, `border #1C2741`, `text #E6EBF5`, `muted #AAB4C8`, `faint #8A95AB`, `purple #8B5CF6`, `purpleSoft #A78BFA`, `green #34D399`, `red #F87171`, `amber #FBBF24`, `blue #3B82F6`, `blueSoft #60A5FA`; e as cores de sintaxe `keyword #C792EA`, `func #7FB0FF`, `string #A6E3A1`, `number #FF9E64`. As chaves antigas que cenas e a cena livre usam (`teal`, `orange`, `yellow`, `panel2`) continuam existindo, apontando para a cor de significado mais próxima.
  - `TONE: Record<"here" | "ok" | "error" | "attention" | "interface", string>`: roxo, verde, vermelho, âmbar e azul.
  - `FONT_TEXT = "'Geist', ui-sans-serif, sans-serif"`, `FONT_CODE = "'Geist Mono', ui-monospace, monospace"`, `FONT = FONT_CODE` (compatibilidade da cena livre).
  - `TYPE` com os tamanhos da spec em px de 1080p: `headline 44/800`, `header 30/700`, `band 32/400` (marca em 700), `code 30` com linha 48, `item 24`, `terminal 22`, `label 21/700`, e `MONO_CHAR = 0.6` (largura do caractere em `em`).
  - `RADIUS = { panel: 22, card: 16, tag: 10 }`.
  - `motion.ts`: `useEnterMotion(seconds: number): number`, o `spring` de hoje (`damping: 18, mass: 0.7`); `useEmphasis(seconds: number): number`, `spring` com `damping: 24, stiffness: 180, mass: 0.5`; os dois com `overshootClamping: true`. `FADE_FRAMES = 12`.
  - `timing.ts`: `useEnter` vira apelido de `useEnterMotion`. Nenhuma cena chama `spring()` direto.
- [ ] **Step 1: Teste.** Em `tests/test_remotion_render.py`, `test_style_version_is_2` afirma `style_version() == "2.0.0"`. Em `tests/test_editorial_scenes.py`, a cena livre do fixture com `style_version: "1.0.0"` passa a gerar o aviso de estilo antigo.
- [ ] **Step 2: Rodar e ver falhar** (`1.0.0 != 2.0.0`).
- [ ] **Step 3: Implementar.** Instalar a fonte com `npm install --save-exact @fontsource/geist@5.3.1` dentro de `remotion/` (atualiza o lock); importar os pesos 400, 700 e 800 da Geist e 400, 500 e 700 da Geist Mono em `tokens.ts`. Trocar `useEnter` e `spring` das cenas e peças por `useEnterMotion`/`useEmphasis`.
- [ ] **Step 4: Rodar** `python -m unittest discover tests` → `OK`, e conferir os tipos: `still` de qualquer passo do `editorial.json` no estúdio (isso sincroniza o projeto) e depois `npx tsc --noEmit` dentro de `$AI_TUTOR_REMOTION_PROJECT` → sem erros.
- [ ] **Step 5: Commit.** `git commit -m "feat: tokens azul-marinho, Geist e tokens de movimento"`

### Task 3: A moldura

**Files:**
- Create: `remotion/src/frame/geometry.ts`, `remotion/src/frame/Header.tsx`, `remotion/src/frame/Chalkboard.tsx`, `remotion/src/frame/Band.tsx`, `remotion/src/frame/icons.tsx`, `remotion/src/frame/index.tsx` (`Frame`)
- Modify: `remotion/src/Lesson.tsx`, `remotion/src/style/types.ts`, `remotion/src/style/primitives.tsx` (`Background` vira fundo liso; `Breadcrumb` sai)
- Modify: `remotion/src/scenes/index.tsx` (embrulho de transição)

**Interfaces:**
- Consumes: `C`, `TONE`, `TYPE`, `FONT_TEXT`, `useEmphasis` (Tarefa 2); `ideas`, `path`, `chalkboard`, `key` (Tarefa 1).
- Produces:
  - `type Box = { x: number; y: number; w: number; h: number }` em `types.ts`.
  - `geometry.ts`: `HEADER`, `CHALKBOARD`, `STAGE_WIDE`, `STAGE_TOOLS`, `TOOLS`, `BAND`, com os valores da tabela de geometria; `hasTools(scene: TimedScene): boolean` (cena `code`/`ide` com `vars`, `stack` ou `exception` em algum passo); `stageFor(scene: TimedScene): Box`.
  - `SceneComponentProps` ganha `stage: Box` (coordenadas da cena começam em 0,0 dentro do palco).
  - `LessonProps` ganha `ideas: string[]` e `path: string[]`.
  - `Frame: React.FC<{ props: LessonProps }>`: desenhado uma vez, fora das `Sequence`; descobre a cena atual pelo quadro (`frame / fps` contra `scene.start`).
- Comportamento:
  - Cabeçalho: à esquerda, marca `ai-tutor` e o caminho (`path`, ou o rótulo do tema quando falta) unido por ` › `; no centro, o título da aula; à direita, `Cena X de N` e N bolinhas (feitas em roxo, atual em âmbar, futuras apagadas). Com mais de 12 cenas, só o texto. Sem relógio.
  - Quadro: etiqueta (`chalkboard.label`, ou `QUADRO`), a frase (`headline`, ou o título da cena), a lista "Ideias desta aula" (concluídas com ✓, a atual em roxo, futuras apagadas; some quando a aula não tem `ideas`) e a caixa do pé (`question`/`think` em âmbar, `analogy` em azul). A frase e a caixa esmaecem com a cena. A lista fica, e só o estado dos itens muda, com `useEmphasis`.
  - Ícones (`icons.tsx`): SVG de traço fino, todos com `strokeWidth` 2 em 24×24 e sem preenchimento; sem emoji. O ✓ da lista também é um desses ícones.
  - Faixa: ícone de voz e `key.text`, com `key.mark` em 700 na cor de `key.tone` (sem `key`, o título da cena, sem marca).
  - `Lesson.tsx`: fundo liso `C.bg`; `Frame`; cada `Sequence` desenha a cena dentro de uma `div` posicionada em `stageFor(scene)`, com `overflow: hidden`, e só essa `div` esmaece (`FADE_FRAMES`). O painel de ferramentas (Tarefa 6) entra depois.
  - Transição: até cada cena ser redesenhada (Tarefas 4 e 5), `scenes/index.tsx` embrulha a cena antiga num `LegacyStage` que a desenha em 1280×720 e a reduz para caber no palco. As Tarefas 4 e 5 tiram o embrulho cena por cena, e a Tarefa 7 apaga o `LegacyStage` (a cena livre antiga passa a usar a mesma redução).
- [ ] **Step 1: Still de referência.** Rodar `build tests/fixtures/video/moldura.json --out-dir <tmp> --skip-check` no estúdio só para gerar a voz, depois `still` dos passos `s01_p01` e `s03_p02` com `--at end`, e guardar os PNGs como "antes".
- [ ] **Step 2: Implementar** as peças e o `Lesson.tsx` acima.
- [ ] **Step 3: Conferir com stills** (`--at start` e `--at end`) do `moldura.json`, do `editorial.json` (roteiro antigo, Review Focus 1) e de um roteiro de 14 cenas montado no teste (Review Focus 5). Confere: a moldura não muda de lugar nem de tamanho entre cenas; nada menor que 21 px; um só realce roxo; o cabeçalho sem relógio.
- [ ] **Step 4: Tipos e testes.** `npx tsc --noEmit` no estúdio → sem erros; `python -m unittest discover tests` → `OK`.
- [ ] **Step 5: Commit.** `git commit -m "feat: moldura fixa (cabeçalho, quadro e faixa)"`

### Task 4: Cenas de lousa no palco

**Files:**
- Modify: `remotion/src/scenes/TitleScene.tsx`, `ListScene.tsx` (`list` e `questions`), `CompareScene.tsx`, `FlowScene.tsx`, `DataScene.tsx`, `BoardScene.tsx`, `TerminalScene.tsx`, `ClipScene.tsx`
- Modify: `scripts/editorial_scenes.py` (limites de `data`, `board` e `terminal` recalculados para o palco)
- Test: `tests/test_editorial_scenes.py`

**Interfaces:**
- Consumes: `stage: Box` e os tokens.
- Comportamento por cena (tabela da seção 6 da spec):
  - `title` (abertura): o palco mostra o título da aula e o `subtitle`; o quadro já lista as ideias.
  - `list`: cartões grandes no palco, um por passo (`show`).
  - `questions` (encerramento): as perguntas no palco; no quadro, todas as ideias concluídas.
  - `compare` (lousa): dois lados, cada um com cabeçalho, linhas e bilhete; o `footer` vira o bilhete de baixo.
  - `flow`, `data`, `board`: lousa, desenhadas na largura do palco.
  - `terminal`: o terminal ocupa o palco.
  - `clip`: o vídeo com `objectFit: contain` dentro do palco.
  - Sem `Title` próprio na cena: o título vive no quadro e na faixa.
- Limites: cada limite de caracteres em `editorial_scenes.py` vira `floor(largura_disponível_px / (MONO_CHAR × fonte_px))`, com as fontes de `TYPE`. O limite antigo continua sendo o **erro**; passar só do novo vira **aviso** (via `frame_warnings`), para roteiros antigos continuarem válidos.
- [ ] **Step 1: Teste.** Em `tests/test_editorial_scenes.py`, `test_stage_limits_warn_not_fail`: uma linha de `terminal` de 80 caracteres (válida antes) gera aviso e nenhum erro; uma de 91 continua erro.
- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar** as oito cenas e os limites. Tirar o `LegacyStage` de cada uma.
- [ ] **Step 4: Conferir.** Testes → `OK`; `npx tsc --noEmit` → sem erros; stills `--at end` de cada cena do `editorial.json` e do `moldura.json`: nada cortado, nada sobreposto, nada menor que 21 px, cores só no significado.
- [ ] **Step 5: Commit.** `git commit -m "feat: cenas de lousa desenhadas no palco"`

### Task 5: IDE no palco com estado de execução

**Files:**
- Create: `remotion/src/style/editor.tsx` (editor compartilhado por `code` e `ide`)
- Modify: `remotion/src/scenes/CodeScene.tsx`, `remotion/src/scenes/IdeScene.tsx`, `remotion/src/style/primitives.tsx` (`Code` usa as cores de sintaxe novas)

**Interfaces:**
- Consumes: `run` do passo (Tarefa 1), `TYPE.code`, `MONO_CHAR`, `useEmphasis`.
- Produces: `Editor: React.FC<{ box: Box; lines: string[]; first: number; run?: RunState; highlight?: number[]; cursorLine?: number; cursorOn?: boolean; accent: string }>` e `lineTop(box: Box, first: number, line: number): number`, `columnLeft(box: Box, column: number): number` (usados pela anotação na Tarefa 7). `type RunState = { line?: number; skipped?: number[]; conditions?: { line: number; text: string; value: boolean }[]; error_line?: number; cause_line?: number }`.
- Comportamento (seção 7 da spec):
  - Janela com aba do arquivo e uma etiqueta de estado na aba: `executando · linha N` (âmbar) ou `parou com erro · linha N` (vermelho). Sem botão "Executar".
  - Código em 30 px com linha de 48 px; guias de indentação em traço fino.
  - `run.line`: fundo âmbar e barra à esquerda. `skipped`: 30% de opacidade. Linhas depois da atual que ainda vão rodar: meio apagadas (60%). `conditions`: etiqueta ao lado da linha, `7 >= 9 → False` em vermelho ou `→ True` em verde. `error_line`: fundo e barra vermelhos; `cause_line`: âmbar.
  - A troca de linha atual entre passos usa `useEmphasis` e termina parada.
  - O terminal fica embaixo, no fundo `C.terminal`, 22 px; o traceback real aparece nele, em vermelho.
  - Editor com 10 linhas visíveis e terminal com 4, nas duas cenas. A rolagem continua pela regra de `editor_first_line`.
- [ ] **Step 1: Still de referência** dos passos de código do `moldura.json` (passo normal, passo com condição falsa, passo de erro).
- [ ] **Step 2: Implementar** o `Editor` e trocar as duas cenas para ele.
- [ ] **Step 3: Conferir** com stills `--at start` e `--at end`: a linha atual muda sem pular; o resultado da condição bate com o roteiro; a cena de erro mostra causa em âmbar e erro em vermelho, e um só realce forte por tela. `npx tsc --noEmit` → sem erros.
- [ ] **Step 4: Commit.** `git commit -m "feat: IDE no palco com estado de execução"`

### Task 6: Painel de ferramentas

**Files:**
- Create: `remotion/src/frame/Tools.tsx`
- Modify: `remotion/src/Lesson.tsx` (desenha `Tools` em `TOOLS` nas cenas com `hasTools`, dentro da mesma `Sequence`, esmaecendo com a cena)

**Interfaces:**
- Consumes: `vars`, `stack`, `exception` do passo; a saída do passo (`output` do `code`; linhas `out`/`err` do terminal da `ide` vindas das `shots`); `hasTools`, `TOOLS`.
- Produces: `Tools: React.FC<{ scene: LocalScene; box: Box }>`.
- Comportamento: três blocos com rótulo de 21 px em caixa alta: **VARIÁVEIS** (agrupadas por `scope`, na ordem do roteiro), **CHAMADAS** (`stack`, a última em destaque âmbar), **SAÍDA** (as linhas de saída do passo) ou **EXCEÇÃO** (`type` em vermelho e `message`) quando o passo tem `exception`. Valor que mudou desde o passo anterior entra com `useEmphasis`; o resto fica parado.
- [ ] **Step 1: Implementar.**
- [ ] **Step 2: Conferir** com stills do `moldura.json`: o painel tem o mesmo tamanho em todos os passos da cena; uma cena `code` sem esses campos não tem painel e usa o palco largo; os valores batem com o roteiro.
- [ ] **Step 3: Commit.** `git commit -m "feat: painel de variáveis, chamadas e saída"`

### Task 7: Anotação presa ao texto e a cena livre no palco

**Files:**
- Create: `remotion/src/style/annotate.tsx`
- Modify: `remotion/src/style/editor.tsx` (desenha as `notes` do passo)
- Modify: `remotion/src/style/custom.ts`, `remotion/src/scenes/index.tsx` (apaga o `LegacyStage`)
- Modify: `tests/fixtures/video/cenas/exemplo.tsx` (reescrita para o palco, `style_version: "2.0.0"`)

**Interfaces:**
- Consumes: `lineTop`, `columnLeft` (Tarefa 5); `notes` com `at_s` (Tarefa 1).
- Produces:
  - `Annotation: React.FC<{ box: Box; first: number; line: string; note: Note; at: number }>`, com `type Note = { line: number; mark: string; shape: "circle" | "underline" | "arrow" | "note"; text?: string }`.
  - `CustomSceneProps` ganha `stage: { width: number; height: number }`.
- Comportamento:
  - Posição: começo do trecho `= columnLeft(box, line.indexOf(mark))`, largura `= mark.length × MONO_CHAR × 30` px; altura da linha `= 48`. Medida por conta, sem consulta ao navegador.
  - Desenho em SVG, em âmbar, traço de 3 px: círculo à mão (elipse com 10 px de folga), sublinhado ondulado, seta e bilhete. O traço é desenhado de 0 a 100% com `useEmphasis` a partir de `at_s` (sem `at`, 0,3 s depois do começo do passo) e depois fica parado.
  - Bilhete: texto de 24 px no mínimo, à direita do código; se não couber, abaixo da linha, nunca em cima de outra linha marcada no passo; pelo menos 16 px longe da borda da janela.
  - Cena livre: recebe o tamanho do palco e desenha a partir de 0,0. Uma cena com `style_version` 1.x continua funcionando, desenhada em 1280×720 e reduzida para caber no palco, e o `validate` já avisa que ela é de estilo antigo.
- [ ] **Step 1: Implementar.**
- [ ] **Step 2: Conferir** com stills `--at end` dos passos com `notes` no `moldura.json`: o círculo envolve o trecho sem cortar letra; o bilhete não cobre código marcado; a cena livre de exemplo aparece inteira no palco.
- [ ] **Step 3: Rodar** `python -m unittest discover tests` → `OK`; `npx tsc --noEmit` → sem erros.
- [ ] **Step 4: Commit.** `git commit -m "feat: anotação presa ao texto e cena livre no palco"`

### Task 8: Documentação, teste real e tempo de render

**Files:**
- Modify: `references/media-providers.md` (campos novos, *Style rules* reescritas pela spec de 17/12, regra de conferir valores rodando o código)
- Modify: `remotion/README.md` (pasta `frame/`, Geist + Geist Mono, layout em 1080p)
- Modify: `tests/test_remotion_integration.py` (renderiza também o `moldura.json`)

- [ ] **Step 1: Documentar.** Em *Style rules*, trocar a paleta grafite, a grade, as manchas e a vinheta pela paleta de significado, a moldura, as duas fontes e os três tokens de movimento. Nos campos, os formatos da Tarefa 1. No fluxo, antes do `build`: "rode cada trecho de código com os valores do roteiro e confira cada `vars`, `conditions` e `exception` contra a execução real".
- [ ] **Step 2: Teste real.** Com `AI_TUTOR_REMOTION_PROJECT` definido, `python -m unittest tests.test_remotion_integration -v` → `OK`.
- [ ] **Step 3: Aula de ponta a ponta.** `build tests/fixtures/video/moldura.json --out-dir <tmp>` → `BUILD: PASS`. Abrir o `aula.sheet.png` e conferir a lista "Seria um fracasso" da seção 8 da spec, item por item.
- [ ] **Step 4: Tempo de render.** Medir o `build` de uma aula real de 10 minutos (por exemplo, uma parte da lição 19 já roteirizada) com o tempo do `render`. Até 20 min passa; acima, registrar o número no PR como aviso e investigar se a moldura é redesenhada a cada quadro sem necessidade.
- [ ] **Step 5: Commit.** `git commit -m "docs: moldura nas regras de estilo e teste real"`
