# Videoaula no estilo editorial, com Remotion: plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** o `video_lesson.py` ganha um segundo renderizador, em Remotion, que desenha o mesmo roteiro no estilo aprovado no teste v3. Ele traz um catálogo de cenas novas e uma cena livre escrita pelo diretor. O Pillow fica como reserva.

**Architecture:**
- O Python continua dono do roteiro, da voz e da linha do tempo.
- O pacote novo `scripts/remotion_render.py`:
  - transforma roteiro, tempos de fala e quadros da cena `ide` num JSON de propriedades;
  - copia o projeto Remotion da skill (`remotion/`) para o estúdio;
  - chama `npx remotion`.
- O Remotion só desenha, sem nenhuma regra de tempo própria. A cena `ide` recebe as telas já calculadas pelo `ide_scene.py`.

**Tech Stack:**
- Python 3.11+, só biblioteca padrão nos scripts;
- Remotion 4.0.548, React 19.3.1, TypeScript 5.x;
- `@fontsource/geist-mono` 5.3.0;
- ffmpeg.

**Spec:** `docs/superpowers/specs/2026-12-05-video-remotion-design.md`

## Global Constraints

- **Scripts Python só com a biblioteca padrão.** O CI (Ubuntu, Windows e macOS, `unittest`, `validate_skill`, `compileall`) roda sem Node, sem rede e sem as dependências do estúdio.
  - Todo teste que chamaria `npx` ou `ffmpeg` usa um `runner` falso.
  - O teste de integração real só roda quando `AI_TUTOR_REMOTION_PROJECT` está definido.
- **Versões exatas** em `remotion/package.json`: `remotion`, `@remotion/cli` 4.0.548; `react`, `react-dom` 19.3.1; `@fontsource/geist-mono` 5.3.0; `typescript` na última 5.x (`npm view typescript@5 version`); `@types/react` 19.x. O `package-lock.json` é versionado.
- **Render sem rede.** Nada de `@remotion/google-fonts` nem de URL externa no projeto. A fonte vem do pacote `@fontsource/geist-mono`, empacotado pelo bundler.
- **Uma fonte só:** Geist Mono, pesos 400 a 700, em todo texto, inclusive no SVG.
- **Saída:** 1920×1080, 30 fps, H.264 com `crf` 18, AAC; legenda `.srt` em faixa separada (`mov_text`), nunca gravada na imagem.
- **Desenho:** layout em 1280×720 dentro de um contêiner com `transform: scale(1.5)` e origem `0 0`, como no teste v3. Isso espelha o `SCALE = 1.5` do Pillow.
- **Movimento:**
  - um elemento entra (surge, desliza no máximo 24 px, é digitado ou é desenhado) e depois fica parado;
  - a troca de cena é só por fade de 12 quadros (`TRANSITION_FRAMES`);
  - sem câmera, sem balanço, sem desfoque, sem partículas.
- **Sincronia:**
  - o que se move num passo termina até 75% da fala (`DEADLINE_SHARE` do `ide_scene.py`);
  - uma marca `at` vale `min(índice do texto na fala / tamanho da fala, 0,75) × duração da fala`.
- **Paleta e peças:** as do `theme.tsx` do teste v3, sem `Camera`, `useFloat` nem partículas: fundo `#17181b`, grade de 48 px, roxo `#A78BFA`, azul `#7AA2F7`, verde `#9ECE6A`, vermelho `#F7768E`, âmbar `#E0AF68`, verde-azulado `#5EBABE`, texto `#ECEDEF`, apagado `#8D919B`.
- **Mensagens** em inglês, como no resto dos scripts. Nenhum comando passa pelo shell: a lista de argumentos vai direto ao `subprocess.run`, e o `npx` é achado com `shutil.which("npx")`.
- **Rede só com permissão.** O `npm ci` baixa pacotes, então `install-remotion` exige `--download-ok`. O tutor só passa essa opção depois do sim do aluno.
- **Git.** Commits na branch `feat/video-remotion`. Push e PR só com o ok do aluno.

## Review Focus

1. **Marca `at` ambígua ou ausente.** Um texto que aparece duas vezes na fala usa a primeira ocorrência. Um texto que não está na fala é erro de validação, com cena e passo. Teste na Task 1.
2. **Caminhos com espaço no Windows**, como `E:\Lucas\Documents\Faculdade AI\...`, e o `npx.cmd`. Os comandos são listas, sem shell. Teste na Task 3, com um runner falso e uma pasta com espaço.
3. **Cena livre fora da caixa.**
   - Caminho absoluto, `..` que sai da pasta do roteiro, extensão diferente de `.tsx` ou `import` de módulo fora da lista permitida (`react`, `remotion`, `../style`): tudo rejeitado no `validate`.
   - Teste na Task 8.
4. **Cena livre velha no projeto.** Uma cena livre da aula anterior não pode sobrar em `src/custom/` e entrar no pacote da aula seguinte: cada sincronização limpa a pasta. Teste na Task 8.
5. **Texto longo demais.** Os limites de tamanho de chave, valor, rótulo e número são checados no `validate`, para nada sair cortado na tela. Teste na Task 1.

---

### Task 1: validação do catálogo novo, das marcas e do tema

**Files:**
- Create: `scripts/editorial_scenes.py`
- Create: `tests/test_editorial_scenes.py`
- Create: `tests/fixtures/video/editorial.json`, um roteiro que usa `data`, `terminal`, `board` e `custom`, além de `title` e `questions`
- Create: `tests/fixtures/video/cenas/exemplo.tsx` (pode ser um componente mínimo; a Task 8 o usa)
- Modify: `scripts/video_lesson.py`:
  - `SCENE_TYPES` passa a ser a união com `EDITORIAL_TYPES`;
  - `_validate_scene` despacha os tipos novos;
  - `validate_video_script` aceita `theme` no topo e chama `validate_cues`.
- Modify: `scripts/validate_skill.py`, para pôr `scripts/editorial_scenes.py` na lista de arquivos exigidos

**Interfaces:**
- **Produces** em `editorial_scenes.py`:
  - `EDITORIAL_TYPES = {"data", "terminal", "board", "custom"}`
  - `THEMES = {"programacao"}`, e o tema padrão `DEFAULT_THEME = "programacao"`
  - `IMPORT_ALLOWLIST = ("react", "remotion", "../style")`
  - `def validate_editorial_scene(scene: dict, where: str, errors: list[str]) -> None`
  - `def validate_cues(script: dict, errors: list[str]) -> None`: em cada passo, todo objeto (em qualquer nível) com a chave `at` precisa de um texto que exista na `say` daquele passo
  - `def needs_remotion(script: dict) -> list[str]`, com mensagens no formato `"scene 3 (board) needs the Remotion renderer"`
- **Campos dos tipos novos.** As marcas `at` são opcionais em todo elemento que aparece num passo.
  - **`data`**: o cartão de estrutura de dados, com terminal e número em destaque opcionais.
    - Cena: `title`, `name` (como `viagem`) e um `label` opcional (padrão `"dict"`).
    - Passo: `rows` (`[{"key", "value", "error"?: bool, "at"?}]`, que se acumulam entre passos, no máximo 8 no total); `note` (`{"text", "at"?}`); `terminal` (linhas `{"cmd"|"out"|"err": str, "at"?}`, e o painel de terminal aparece à direita no primeiro uso); `stat` (`{"value", "label", "detail"?, "at"?}`, o número em destaque).
    - Limites: `key` até 24 caracteres; `value` até 28; `stat.value` até 6; `stat.label` até 28.
  - **`terminal`**: terminal em largura cheia.
    - Cena: `title` e `cwd` opcional (padrão `"~/curso"`).
    - Passo: `terminal` (como acima) e `clear_terminal` opcional (bool).
    - Linhas de até 90 caracteres. O terminal mostra as últimas 12.
  - **`board`**: o tabuleiro isométrico.
    - Cena: `title` e `blocks` com 2 a 4 itens. Cada bloco é `{"id", "name", "role": "class"|"object"}`. Uma classe tem `fields: [str]`. Um objeto tem `values: [[campo, valor]]` e `from: <id da classe>`.
    - Exatamente uma classe. Os campos dos objetos são os da classe, na mesma ordem.
    - Passo: `show` (`[id]` ou `[{"id", "at"?}]`); `highlight` (`{"id", "field", "at"?}`); `chips` (`[{"label", "text", "code"?, "at"?}]`, os itens da coluna da esquerda).
    - Um objeto só aparece depois da sua classe. `name` vai até 12 caracteres, e cada valor até 10.
  - **`custom`**: a cena livre.
    - Cena: `title`, `component` (caminho relativo ao roteiro, terminado em `.tsx`), `style_version` e `props` opcional (objeto).
    - Passo: `say` e quaisquer outras chaves serializáveis em JSON.

- [ ] **Step 1: Escrever os testes que falham** em `tests/test_editorial_scenes.py`:
  - `test_fixture_script_is_valid`: `validate_video_script(json.load(editorial.json)) == []`;
  - `test_old_scripts_still_validate`: o `SCRIPT` de `tests/test_video_lesson.py` continua sem erros;
  - `test_unknown_theme_is_rejected`: `theme: "culinaria"` gera um erro que contém `"theme"`;
  - `test_cue_must_be_in_say`: `at: "inexistente"` gera um erro que contém `"scene 2, step 1"` e `"at"` (Review Focus 1);
  - `test_cue_uses_first_occurrence` fica na Task 2, onde o tempo é calculado;
  - `test_data_value_too_long`: um `value` de 29 caracteres gera um erro (Review Focus 5); o mesmo vale para `stat.value` de 7;
  - `test_board_needs_one_class_and_known_from`: zero classes, duas classes, ou um `from` com id desconhecido, cada caso gera um erro;
  - `test_board_object_shown_before_class`: um objeto em `show` antes da classe gera um erro;
  - `test_board_object_fields_match_class`;
  - `test_needs_remotion_lists_new_types`: `needs_remotion(editorial) == ["scene 2 (data) needs the Remotion renderer", ...]`, na ordem das cenas; um roteiro antigo dá `[]`.

- [ ] **Step 2: Rodar e ver falhar.**
  Comando: `python -m unittest tests.test_editorial_scenes -v`
  Esperado: `ModuleNotFoundError` em `scripts.editorial_scenes`.

- [ ] **Step 3: Implementar `editorial_scenes.py` e ligar no `video_lesson.py`.** As mensagens usam o mesmo formato `where` de hoje (`"scene N"`, `"scene N, step M"`).

- [ ] **Step 4: Rodar a suíte inteira.**
  Comando: `python -m unittest discover -s tests -p "test_*.py"`
  Esperado: tudo passa, inclusive os testes antigos de vídeo.
  Rodar também `python scripts/validate_skill.py .`, que deve dar PASS.

- [ ] **Step 5: Commit**: `feat: catálogo editorial de cenas na validação do roteiro`

### Task 2: propriedades para o Remotion (puro)

**Files:**
- Create: `scripts/remotion_render.py` (a parte pura nesta task)
- Create: `tests/test_remotion_render.py`
- Modify: `scripts/video_lesson.py`. Tirar de `render_video` a leitura dos WAV e a junção da fala, que viram `join_speech`; tirar a etapa de legenda, que vira `add_subtitles`. O `render_video` passa a usar as duas, sem mudar o que faz.

**Interfaces:**
- **Produces** em `video_lesson.py`:
  - `@dataclass class Speech: params: wave._wave_params; chunks: list[bytes]; seconds: list[float]; step_seconds: dict[str, tuple[float, float]]`
  - `def join_speech(script: dict, audio_dir: Path) -> Speech`, com o mesmo erro de hoje para WAV de formato diferente
  - `def write_speech(speech: Speech, path: Path) -> None`
  - `def add_subtitles(plain: Path, srt: Path, out: Path, language: str, runner=subprocess.run) -> None`
- **Produces** em `remotion_render.py`:
  - `STYLE_VERSION_FILE = SKILL_ROOT / "remotion" / "package.json"`; `def style_version() -> str` lê o campo `version`, que começa em `"1.0.0"`
  - `def cue_seconds(say: str, at: str, speech: float) -> float`, pela fórmula das Global Constraints
  - `def build_props(script: dict, step_seconds: dict[str, tuple[float, float]], *, audio_file: str) -> dict`, que devolve:

    ```json
    {"fps": 30, "width": 1920, "height": 1080, "duration_frames": 0,
     "audio": "lesson-audio.wav", "theme": "programacao", "title": "...", "style_version": "1.0.0",
     "scenes": [{"number": 1, "type": "data", "scene": {"title": "...", "...": "campos sem steps"},
                 "start": 0.0, "end": 0.0,
                 "steps": [{"id": "s01_p01", "say": "...", "start": 0.0, "speech": 0.0, "end": 0.0,
                            "step": {"...": "o passo, e cada objeto com at ganha at_s"},
                            "shots": [{"t": 0.0, "screen": {}}]}]}]}
    ```

    - Os tempos são absolutos, em segundos. `start` e `end` de uma cena são os do primeiro e do último passo.
    - `duration_frames` é `ceil(fim do último passo × 30)`.
    - `shots` só existe em cena `ide`: são os pares de `quantize(step_events(...))`, com `t` relativo ao início do passo e `screen` vindo de `dataclasses.asdict(IdeScreen)`.
    - O `title` de cada cena e o roteiro original não são alterados (cópia profunda).

- [ ] **Step 1: Escrever os testes que falham:**
  - `test_cue_seconds_share_and_cap`: `cue_seconds("abcd efgh", "efgh", 4.0) == 2.0`; um texto no fim da fala fica limitado a `0.75 * speech`;
  - `test_cue_uses_first_occurrence` (Review Focus 1);
  - `test_props_timeline_matches_build_timeline`: os `start`, `speech` e `end` batem com `build_timeline` para durações `[2.0, 3.0]` e a pausa de 0,6 s;
  - `test_props_add_at_s_without_touching_script`;
  - `test_ide_scene_gets_shots`: com o `SCRIPT` de ide de `tests/test_ide_scene.py`, cada passo tem `shots`; o último `screen` tem `cursor_on`, e a soma dos tempos dá a duração do passo;
  - `test_duration_frames_rounds_up`;
  - `test_join_speech_rejects_mixed_formats`: o erro de hoje passa a vir de `join_speech`.

- [ ] **Step 2: Rodar e ver falhar.**
  Comando: `python -m unittest tests.test_remotion_render -v`
  Esperado: falha de importação.

- [ ] **Step 3: Implementar** `join_speech`, `write_speech`, `add_subtitles`, `cue_seconds` e `build_props`.

- [ ] **Step 4: Rodar a suíte inteira.** Esperado: tudo passa, inclusive `RenderTests`, que continua usando o Pillow quando ele está instalado.

- [ ] **Step 5: Commit**: `feat: propriedades do Remotion a partir do roteiro e da fala`

### Task 3: projeto Remotion, instalação no estúdio e render de ponta a ponta

**Files:**
- Create `remotion/`:
  - `package.json` (`"name": "ai-tutor-video"`, `"private": true`, `"version": "1.0.0"`, versões exatas);
  - `package-lock.json`;
  - `tsconfig.json` (`strict`, `jsx: react-jsx`);
  - `src/index.ts`;
  - `src/Root.tsx`: uma `Composition` `id="Lesson"`, 1920×1080, 30 fps, com `calculateMetadata` que usa `props.duration_frames`;
  - `src/Lesson.tsx`: fundo, contêiner escalado 1,5×, uma `Sequence` por cena com fade de entrada de 12 quadros, e `<Audio src={staticFile(props.audio)} />`;
  - `src/style/index.ts`, que reexporta `tokens.ts`, `primitives.tsx` (`Background`, `Breadcrumb`, `Kicker`, `Title`, `Chip`, `Caption`, `Panel`, `Cursor`, `Code`, `Typed`, `Reveal`) e `timing.ts`;
  - `src/style/timing.ts`: `useSceneTime()`, `useEnter(seconds: number): number` (mola de 0 a 1), `stepAt(steps, seconds)`;
  - `src/style/themes.ts`: o tema `programacao` (destaque roxo, rótulo `"Python"`, que aparece no caminho do topo);
  - `src/scenes/index.ts`: o registro `type → componente`. Nesta task, só `title` e `questions`; um tipo sem componente desenha um painel `"scene type X not drawn yet"`.
- Create: `remotion/README.md`, com a licença do Remotion (gratuita para pessoa física) e como instalar.
- Modify: `scripts/remotion_render.py`, `scripts/video_lesson.py` (CLI), `scripts/validate_skill.py` (exigir `scripts/remotion_render.py`), `.gitignore` (`remotion/node_modules/`, que já é coberto por `node_modules/`; conferir)
- Test: `tests/test_remotion_render.py`
- Create: `tests/test_remotion_integration.py`, pulado sem `AI_TUTOR_REMOTION_PROJECT`

**Interfaces:**
- **Produces** em `remotion_render.py`:
  - `def project_ready(project: Path) -> bool`: confere se existe `project / "node_modules" / "remotion" / "package.json"`
  - `def install_project(project: Path, *, download_ok: bool, runner=subprocess.run) -> None`: copia `package.json` e `package-lock.json` e roda `[npm, "ci"]` com `cwd=project`. Sem `download_ok`, levanta `ValueError("installing downloads packages from npm; pass --download-ok after the learner agrees")`.
  - `def sync_project(project: Path, custom: list[tuple[str, Path]] = ()) -> None`: troca `project/src` pela cópia de `remotion/src` e nunca toca em `node_modules` (a Task 8 completa a parte da cena livre).
  - `def remotion_command(project: Path, *args: str) -> list[str]`: `[shutil.which("npx"), "remotion", *args]`, com erro claro se o `npx` não existir.
  - `def render_remotion(script: dict, script_path: Path, audio_dir: Path, out: Path, project: Path, runner=subprocess.run) -> float`:
    - `join_speech`;
    - grava `project/public/lesson-audio.wav` e o `props.json` numa pasta temporária;
    - `sync_project`;
    - `render src/index.ts Lesson <plain.mp4> --props=<arquivo> --codec=h264 --crf=18 --log=error`, com `cwd=project`;
    - `add_subtitles`;
    - devolve a duração.
- **Modify** no CLI do `video_lesson.py`:
  - `render` ganha `--renderer {auto,remotion,pillow}` (padrão `auto`) e `--remotion-project`, com padrão vindo da variável `AI_TUTOR_REMOTION_PROJECT`;
  - `--frames` deixa de ser obrigatório e só é exigido pelo Pillow;
  - `auto` escolhe o Remotion quando `project_ready` dá verdadeiro e o `npx` existe; senão, o Pillow;
  - no Pillow, um roteiro com `needs_remotion` não vazio para com `VIDEO: FAIL` e as mensagens, mais a dica `install-remotion`;
  - comando novo: `install-remotion --project <dir> --download-ok`.

- [ ] **Step 1: Escrever os testes que falham**, com um runner falso que registra `(args, cwd)`:
  - `test_install_needs_download_ok`;
  - `test_install_copies_lock_and_runs_npm_ci`;
  - `test_sync_keeps_node_modules`: um arquivo em `node_modules` sobrevive; um arquivo velho em `src` some;
  - `test_render_command_has_props_and_no_shell`: os argumentos são uma lista, o `cwd` é o projeto e `--props=` aponta para um JSON válido com `duration_frames`. Use uma pasta de projeto e um roteiro numa pasta com espaço no nome (Review Focus 2);
  - `test_auto_falls_back_to_pillow_when_project_missing`;
  - `test_pillow_refuses_editorial_scenes`: `main(["render", editorial, "--renderer", "pillow", ...])` sai com `SystemExit` contendo `"needs the Remotion renderer"`;
  - `test_frames_required_only_for_pillow`.

- [ ] **Step 2: Rodar e ver falhar.**

- [ ] **Step 3: Implementar o Python.**

- [ ] **Step 4: Criar o projeto `remotion/` e gerar o lock.**
  - Numa pasta temporária, rodar `npm install` com as versões fixas e copiar o `package-lock.json` de volta.
  - Portar as peças do `theme.tsx` do teste v3, sem `Camera`, `useFloat`, partículas e `@remotion/google-fonts`.
  - A fonte entra com `import "@fontsource/geist-mono/400.css"` (e os arquivos 500, 600 e 700).

- [ ] **Step 5: Instalar no estúdio e conferir tipos.**
  - `python -I scripts/video_lesson.py install-remotion --project C:\Users\lucka\ai-tutor-estudio\video-remotion --download-ok`, rodado só depois do sim do aluno para o download;
  - depois, no projeto, `npx tsc --noEmit`, que deve terminar sem erro.

- [ ] **Step 6: Teste de integração** (`tests/test_remotion_integration.py`):
  - gera WAVs de silêncio de 2 s para um roteiro com `title` e `questions`;
  - renderiza com o projeto real;
  - confere com `ffprobe` 1920×1080, uma faixa de legenda e duração igual a `build_timeline` (tolerância de 0,1 s).
  Comando: `AI_TUTOR_REMOTION_PROJECT=<dir> python -m unittest tests.test_remotion_integration -v`
  Esperado: PASS. Sem a variável, SKIP.

- [ ] **Step 7: Rodar a suíte, o `validate_skill` e o `compileall`.**

- [ ] **Step 8: Commit**: `feat: renderizador Remotion com instalação no estúdio`

### Task 4: ferramentas do diretor (quadro solto e folha de quadros)

**Files:** Modify `scripts/remotion_render.py` e `scripts/video_lesson.py`; Test `tests/test_remotion_render.py`

**Interfaces:**
- **Produces:**
  - `def step_frame(props: dict, step_id: str, at: str = "end") -> int`:
    - `"start"` é o primeiro quadro do passo mais 12 (depois do fade);
    - `"end"` é o último quadro do passo;
    - um passo desconhecido dá um erro que lista os ids válidos.
  - `def render_still(script, script_path, audio_dir, project, step_id, out_png, at="end", runner=...) -> Path`: `still src/index.ts Lesson <out> --props=... --frame=N`.
  - `def contact_sheet(video: Path, out_png: Path, count: int = 9, runner=...) -> Path`: `count` quadros igualmente espaçados, em grade 3×3, com 640 px de largura cada. Usa `ffprobe` para a duração e um `select` do `ffmpeg` com `-fps_mode passthrough`, porque o ffmpeg 9 não aceita mais `-vsync`.
- **CLI:**
  - `still <script> --audio <dir> --step <id> [--at start|end] --out <png> [--remotion-project]`;
  - `sheet <video> --out <png> [--count 9]`.

- [ ] **Step 1: Escrever os testes que falham:**
  - `test_step_frame_start_and_end`;
  - `test_step_frame_unknown_step_lists_ids`;
  - `test_still_command_has_frame`;
  - `test_sheet_command_uses_fps_mode`.

- [ ] **Step 2: Rodar, implementar e rodar de novo.** Esperado: PASS.

- [ ] **Step 3: Conferência manual.** Rodar `still` e `sheet` no roteiro da Task 3 e ver as imagens.

- [ ] **Step 4: Commit**: `feat: quadro solto e folha de quadros para o diretor`

### Task 5: os seis tipos parados no estilo novo

**Files:**
- Create em `remotion/src/scenes/`: `TitleScene.tsx`, `ListScene.tsx` (usada por `list` e `questions`, com numeração em `questions`), `FlowScene.tsx`, `CodeScene.tsx` e `CompareScene.tsx`
- Modify: `remotion/src/scenes/index.ts`

**Interfaces:**
- **Consumes:** os props da Task 2 e as peças de `../style`.
- **Comportamento:** o mesmo que o `_still_steps` do Pillow decide, passo a passo:
  - `list` mostra os itens até `show`;
  - `flow` acende o `active` e mantém a nota depois que ela aparece;
  - `code` mostra `visible`, `highlight`, `output` e `error`;
  - `compare` acumula `show`;
  - crases no texto viram trechos de código com o fundo de chip.

- [ ] **Step 1: Escrever o roteiro de teste** `tests/fixtures/video/still-scenes.json`, um passo por variação, e acrescentar um caso ao teste de integração que renderiza esse roteiro.

- [ ] **Step 2: Implementar os componentes.**

- [ ] **Step 3: Conferir.**
  - Pela integração: 1920×1080 e a duração.
  - Pelo `still`: o fim de cada passo, conferido a olho contra as regras de estilo do spec, seção 6 (nada cortado, nada menor que 14 px no layout de 1280, nada se movendo depois de entrar).

- [ ] **Step 4: Commit**: `feat: cenas title, list, questions, flow, code e compare no Remotion`

### Task 6: a cena `ide` no Remotion

**Files:** Create `remotion/src/scenes/IdeScene.tsx`; Modify `remotion/src/scenes/index.ts`

**Interfaces:**
- **Consumes:** `steps[].shots` da Task 2. O componente desenha o `screen` do último shot com `t ≤ tempo do passo`.
- **Desenho:** como no teste v3 (abas, explorador, números de linha, linha atual realçada, terminal embaixo, cursor de bloco que pisca a cada 0,5 s depois da digitação), com 11 linhas de editor e 4 de terminal, as mesmas capacidades do Pillow.
- **Nenhuma regra de tempo nova no TypeScript.**

- [ ] **Step 1: Acrescentar ao teste de integração o roteiro de `ide` de `tests/test_ide_scene.py`.**

- [ ] **Step 2: Implementar.**

- [ ] **Step 3: Conferir com `still`** no meio da digitação (`--at start`) e no fim; e com `sheet` no vídeo.

- [ ] **Step 4: Commit**: `feat: cena ide no Remotion a partir das telas calculadas em Python`

### Task 7: as cenas novas `data`, `terminal` e `board`

**Files:** Create `remotion/src/scenes/DataScene.tsx`, `TerminalScene.tsx`, `BoardScene.tsx` e `remotion/src/style/iso.ts`; Modify `remotion/src/scenes/index.ts`

**Interfaces:**
- `iso.ts`: `P(x, y, z) → [sx, sy]`, com origem `(760, 232)` no layout de 1280 e eixos `0.866`/`0.5`; e `Cuboid` com faces de texto em `matrix(...)`, como no `Board.tsx` do teste v3.
- **`data`**, no layout do teste v3:
  - o cartão à esquerda, com as linhas entrando uma a uma (em `at_s` ou no início do passo);
  - uma linha `error` em vermelho, que treme uma vez ao entrar e depois fica parada;
  - a nota em vermelho embaixo;
  - o terminal à direita (o comando é digitado até 75% da fala; a saída surge de uma vez);
  - o número em destaque embaixo do terminal.
- **`terminal`**: painel em largura cheia, com as mesmas regras de digitação.
- **`board`**:
  - lugares fixos: a classe atrás, à esquerda (`x=40, y=150, 150×150×120`); os objetos nas vagas `(270,40)`, `(270,270)` e `(40,380)`, com `90×90×70`;
  - cada objeto sai do molde com um salto de cerca de 1,2 s e o molde "carimba" (achata 14%) ao soltá-lo;
  - cada bloco tem um cartão em pé, ligado por traço, com o nome e os campos;
  - `highlight` acende a linha do campo no cartão;
  - `chips` ficam na coluna da esquerda.

- [ ] **Step 1: Usar `tests/fixtures/video/editorial.json`** (sem a cena `custom`, que é da Task 8) no teste de integração.

- [ ] **Step 2: Implementar as três cenas.**

- [ ] **Step 3: Conferir com `still` cada passo.** Os blocos têm de estar legíveis, os cartões não podem se sobrepor nem cobrir blocos, e nada pode ficar abaixo de 14 px no layout de 1280.

- [ ] **Step 4: Commit**: `feat: cenas data, terminal e board no estilo editorial`

### Task 8: a cena livre

**Files:** Modify `scripts/editorial_scenes.py`, `scripts/remotion_render.py`, `scripts/video_lesson.py` e `remotion/src/scenes/index.ts`; Create `remotion/src/style/custom.ts`; Test `tests/test_editorial_scenes.py` e `tests/test_remotion_render.py`

**Interfaces:**
- **Contrato do componente**, documentado em `remotion/src/style/custom.ts`:
  - `export type StepTiming = {id: string; say: string; start: number; speech: number; end: number; step: Record<string, unknown>}`;
  - `export type CustomSceneProps = {scene: Record<string, unknown>; steps: StepTiming[]}`;
  - o arquivo da cena livre faz `export default function Scene(props: CustomSceneProps)` e só importa de `react`, `remotion` e `../style`.
- **Em `editorial_scenes.py`:** `def check_custom_files(script: dict, base: Path, current_style: str) -> tuple[list[str], list[str]]`, que devolve `(erros, avisos)`.
  - Erros:
    - caminho absoluto;
    - caminho que sai de `base`;
    - extensão diferente de `.tsx`;
    - arquivo ausente;
    - `import ... from "<x>"` com `x` fora de `IMPORT_ALLOWLIST`;
    - `require(` ou `fetch(` no arquivo.
  - Aviso: `style_version` diferente de `current_style` (`"scene 4: written for style 1.0.0, current is 1.1.0"`).
  - O `validate` e o `_load` passam a chamar essa função com a pasta do roteiro, imprimindo os avisos em stderr.
- **Em `remotion_render.py`:**
  - `sync_project(project, custom)` apaga `project/src/custom/`, copia cada arquivo para `src/custom/scene_<NN>.tsx` e escreve `src/custom/registry.ts` (`export const custom = {"scene_04": Scene04, ...}`);
  - sem cena livre, escreve um registro vazio;
  - `def preflight_custom(script, script_path, audio_dir, project, runner=...) -> None` roda `still` no último quadro de cada cena livre antes do render longo. Uma falha vira `RuntimeError("scene 4 (custom: cenas/molde.tsx) failed: <últimas 20 linhas do stderr>")`;
  - o `render_remotion` chama `preflight_custom` antes do render.

- [ ] **Step 1: Escrever os testes que falham:**
  - `test_custom_path_must_stay_inside` (absoluto e `../../x.tsx`) e `test_custom_imports_allowlist` (Review Focus 3);
  - `test_custom_style_version_warns`;
  - `test_sync_clears_old_custom_scenes` (Review Focus 4);
  - `test_registry_lists_scene_keys`;
  - `test_preflight_names_failing_scene`: o runner falso falha no `still` da cena 4.

- [ ] **Step 2: Rodar, implementar e rodar de novo.** Esperado: PASS.

- [ ] **Step 3: Integração.**
  - `tests/fixtures/video/cenas/exemplo.tsx` vira uma cena livre real e pequena: um chip e um texto que surgem num `at_s`.
  - Renderizar o `editorial.json` inteiro.
  - Conferir que uma cena livre com erro de sintaxe para no `preflight`, com a mensagem da cena.

- [ ] **Step 4: Commit**: `feat: cena livre com conferência antes do render`

### Task 9: documentação, piloto e PR

**Files:**
- Modify `references/media-providers.md`, seção *Local video lessons*:
  - o renderizador Remotion e a reserva em Pillow;
  - os campos de `data`, `terminal`, `board` e `custom`, as marcas `at` e o `theme`;
  - as regras de estilo da seção 6 do spec, em forma de lista curta;
  - `install-remotion`, `still` e `sheet`;
  - a conferência do diretor: quadros soltos antes, folha de quadros depois;
  - o registro com o renderizador na nota.
- Modify `references/workflows/media.md`: uma linha sobre quando escrever cena livre (metáfora que o catálogo não cobre).
- Modify `README.md` e `requirements-video.txt`: um comentário dizendo que as dependências de Node ficam em `remotion/package.json`.

- [ ] **Step 1: Escrever a documentação** e rodar `python scripts/validate_skill.py .`. Esperado: PASS.

- [ ] **Step 2: Piloto.**
  - Converter o roteiro da lição 19, parte 1 (`media/lesson_19-python-intermediario/video/roteiro-parte1.json`, no estudo), para o catálogo novo: `theme`, a cena "O problema" como `data` e os nomes técnicos como `board`.
  - Gerar a voz com a mesma voz Charon, que sai do cache, mas só com o consentimento do aluno no momento.
  - Renderizar e conferir com `sheet` e com `check`.
  - Entregar ao aluno e registrar no `media-index.json`.
  - Medir o tempo do render. A meta é até 20 minutos para 10 minutos de vídeo; passar dela gera aviso, não bloqueia.

- [ ] **Step 3: Pôr a variável no lançador.** Acrescentar `AI_TUTOR_REMOTION_PROJECT` ao `estudio.cmd` do estúdio, que fica fora do repositório, avisando o aluno.

- [ ] **Step 4: Commit da documentação**; push e PR só com o ok do aluno, e o CI verde nos três sistemas.
