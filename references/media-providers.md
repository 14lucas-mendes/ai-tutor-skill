# Media Providers: Local, NotebookLM, and Gemini

Media is made either locally by the tutor (a video lesson or an audio review, below) or by an external provider (NotebookLM or Gemini). For an external provider, always create a local learning pack first (*Learning pack*). External generation is optional and cannot block study.

## Local video lessons

When the learner chooses tutor-made media (made locally instead of by NotebookLM), a video lesson is rendered on the learner's machine with `scripts/video_lesson.py`; nothing leaves the computer, so no upload consent is needed.

1. **Script.** Write a scene script (`schema_version: 1`) from the lesson's written theory and registered sources only, using the theory's own examples:
   - top level: `title`, `lesson_id`, `source_ids`, an optional `pronunciation` map, an optional `language`, an optional `theme` (only `programacao` today; it sets the accent color), and `scenes`. Set `language` (`pt-BR`, `en`, `es`; the default is Portuguese) in every lesson that is not in Portuguese: it picks the fixed texts of the frame (`Scene 2 of 5`, `VARIABLES`), the subtitle track and the speech check. Any other language gets the fixed texts in English, with a warning from `validate`. It does not change the voice: choose one that speaks the language;
   - each scene has a `type`, a `title` and `steps`, and each step has a `say` (the narration, in correct spelling);
   - `title` takes a `subtitle` (up to 120 characters);
   - `list` takes `items` (up to 6, of up to 80 characters each), and each step takes `show`. Up to 3 items are drawn larger, so prefer short lists;
   - `flow` takes 1 to 3 `boxes` with `label` (up to 24 characters) and `detail` (up to 4 rows of 22), and an optional `note` (up to 110); each step takes `active` and `note`;
   - `code` takes `file`, `language` (the programming language, by its Pygments name: `python`, `sql`, `r`, `javascript`; `text` for none), `code` and an optional `command`; each step takes `visible`, `highlight`, `output` and `error`;
   - `compare` takes `left`, `right` and `footer` (up to 110 characters); each side has a `head` (up to 40) and `lines` (up to 5, and 6 rows of 32 characters in all, each line in up to 2 rows); each step's `show` is `left`, `right` or `footer`;
   - `ide` shows code being typed in an editor and run in a terminal (see *The `ide` scene* below);
   - `data`, `terminal`, `board`, `custom` and `clip` are drawn only by the Remotion renderer (see *Editorial scenes* below);
   - an element of a step may take `at`: a piece of that step's `say`. It enters when that piece is spoken (its share of the text, capped at 75% of the speech). Without `at`, elements enter in order from the start of the step. An `at` that is not in the `say` fails validation;
   - an optional `template`: `explainer` tells the lesson as simple pieces in continuous movement, with other scenes (see *The explainer template* below);
   - the last scene is `questions`: retrieval questions without answers, in `items` with the limits of `list`;
   - in these five scenes the `title` has up to 60 characters, or 40 when the script has `ideas` and the scene has no `chalkboard.headline` (backticks never count). Text over a limit fails validation, because the stage would cut it: shorten it or split the scene;
   - the frame fields (*The lesson frame* below) are all optional: `ideas` and `path` at the top, `chalkboard` and `key` in a scene, and `run`, `vars`, `stack`, `exception` and `notes` in a step of `code` or `ide`;
   - in on-screen text (titles, items, boxes, compare lines, notes and footers), wrap inline code in backticks, as in `` `print(__name__)` ``. It is drawn in the monospaced font, because proportional fonts merge `__` into one stroke. Unbalanced backticks fail validation.
2. **Verify before rendering.**
   - Run every code sample and output in the script, with the script's own values, and check each `vars`, `run.conditions` and `exception` against that real run. The render never runs the lesson's code: a value on screen is only as true as the script.
   - Run `python scripts/video_lesson.py validate <script.json>`.
   - Draw single frames of the scenes you are unsure of with `still` (step 5) before the long render.

**One command for the rest.** `build <script.json> --out-dir <dir>` takes the same voice options as `speak` and the same renderer options as `render`, and runs steps 3 to 5 in order: speak, render, thumbnail, verify, sheet and check. It writes `audio/`, `aula.mp4`, `aula.srt`, `aula.thumb.jpg` and `aula.sheet.png`, and stops at the first stage that fails with `BUILD: FAIL at <stage> - <reason>`. `--reuse-audio` keeps the WAVs already in `<dir>/audio` (to render again without speaking again; it fails naming any missing file and any step whose text or pronunciation changed since it was spoken), and `--skip-check` skips the transcription. The check stage fails when less than 70% of the script words are heard (`--min-match` changes it): listen to the video before lowering it. A cloud voice still needs `--external-ok` after the learner's consent for this lesson. The single commands below stay available for the director.

3. **Speech.** Run `speak --voice piper --model <voice.onnx>` (any OS) or `--voice sapi` (Windows). The `pronunciation` map turns terms into their spoken form for the voice only; the subtitles keep the script text. `manifest.json`, written next to the WAVs, records what each one says; `render` refuses audio spoken from an older text. A cloud voice is also available (see *Cloud voice* below).
4. **Render.**
   - `render --audio <dir> --out <lesson.mp4>` picks the renderer with `--renderer auto` (the default): Remotion when the studio project is installed (`--remotion-project <dir>` or `$AI_TUTOR_REMOTION_PROJECT`) and `npx` is on `PATH`, else Pillow. `--renderer remotion` fails with the install command when the project is missing. Each `render`, `still` and `install-remotion` holds the studio project while it runs, so a second one stops with a message; run it again when the first ends.
   - Remotion draws the editorial style (*Style rules* below) and is the renderer to use. Pillow is the fallback: it draws the older dark-theme frames, needs `--frames <dir>`, and refuses `data`, `terminal`, `board`, `custom`, `clip` and `story`, naming each scene.
   - Before the long render, Remotion draws one frame of each `custom` scene; a scene that fails stops the render with its number, its file and the last 20 lines of the error.
   - The video is 1920×1080 at 30 frames per second, H.264 at CRF 18 in `yuv420p`, with the index at the front (`+faststart`) so it starts playing before it is fully loaded.
   - The narration is normalized before it is mixed (`scripts/video_finish.py`): two-pass `loudnorm` to -16 LUFS, true peak -1.5 dB, 48 kHz, in linear mode, so the voice keeps its dynamics and its length. The audio review MP3 gets the same treatment.
   - `--concurrency <n|50%>` sets how many frames Remotion draws at once; without it Remotion uses its own default. Lower it if the machine struggles during a render.
   - A `WARNING: <step> has more than its narration can show` line means an `ide` step had to show its code line by line, or its terminal at once. Split that step and render again.
   - The subtitle file (`.srt`) is written next to the video and added as a separate track. It also serves as the transcript. A long `say` becomes several captions of up to two lines of 42 characters, each timed by its share of the text.
   - Subtitles are not burned into the image: on-screen text identical to the narration hurts learning (redundancy principle).
5. **Check, as the director.**
   - Before the full render, draw single frames of the scenes you are unsure of: `still <script.json> --audio <dir> --step s02_p01 [--at start|end] --out <frame.png>` (Remotion only). `end` is the step's last frame, when everything has entered.
   - After the render, `sheet <lesson.mp4> --out <sheet.png> [--count 9]` puts evenly spaced frames in one image. Look for clipped, overlapping or tiny text and for anything that moves after it entered.
   - `build` also checks the delivery with `ffprobe`: one H.264 video at 1920×1080 and 30 fps in `yuv420p`, one AAC audio, the `mov_text` subtitle track, the duration of the timeline (±0.1 s), and the final loudness (-16 LUFS ±1). It saves a 1280×720 thumbnail from the end of the first step.
   - Run `check <script.json> <lesson.mp4>` to transcribe the speech locally and list words that differ from the script. Recognizer noise (accents, digits) is expected; fix real mispronunciations in the `pronunciation` map. The script's `language` labels the subtitle track and tells the check what to expect. Use the older `subtitle_language` (ISO 639-2, such as `fra`) only to name the track of a language other than Portuguese, English and Spanish.
   - Voice naturalness is judged by the learner.
6. **Register** the item in `media-index.json` with `type: "video"`, `provider: "local"`, the `.srt` as `transcript`, and `evidence_eligible: false`, and name in its `objective` the renderer that drew it (`remotion` or `pillow`), as printed by `render`. Keep the MP4 out of version control; the script and subtitles are enough to render it again.

### The `ide` scene

Use it when the lesson shows code running: the code is typed in an editor, letter by letter, in time with the narration, and then it runs in a terminal below. Use `code` to show a file without typing.

**Scene fields:**
- `title`, drawn small so the editor has room;
- `files`: 1 to 4 files, each with `name`, `language` and `code`. Each file is a tab.

**Step fields** (all optional except `say`):
- `file`: the active tab. Without it, the tab stays the same; the first step starts on the first file.
- `type`: how many lines of the active file are visible at the end of the step. The missing lines are typed during the narration.
- `show`: like `type`, but the lines appear at once. A step uses `type` or `show`, never both. Lines never disappear: the count never goes down within a file.
- `highlight`: lines highlighted at the end of the step; the others are dimmed.
- `terminal`: lines added to the terminal, in order. Each line has exactly one key:
  - `cmd`: a command, typed after `$`;
  - `out`: program output, shown at once;
  - `err`: error output, shown at once in red;
  - `in`: what the user types after the last `out` (the prompt of an `input()`), on the same line.
- `clear_terminal`: `true` clears the terminal before this step's lines. The terminal starts empty in each scene.

Each terminal text is one line: write one `out` per line of output.

**Room on screen:** the editor shows 10 lines and the terminal 4. A longer file scrolls to keep the highlighted lines in view, or the last line when nothing is highlighted; the terminal keeps its last lines.

**Pacing:** everything that moves in a step ends by 75% of its narration. Typing runs at one speed for the whole step, between about 8 and 60 characters per second. Each `out` and `err` appears 0.3 s after the line before it. Afterwards the cursor blinks.

**Writing rule: one idea per step.** The narration talks about what appears in that step, not what comes next. When the narration announces the output ("it prints 212.0"), type the code in one step and run it in the next, so the output never appears after the narration has said it.

```json
{"type": "ide", "title": "Who imports",
 "files": [{"name": "conv.py", "language": "python", "code": "def f(c):\n    return c * 9 / 5 + 32"},
           {"name": "use.py", "language": "python", "code": "import conv\nprint(conv.f(100))"}],
 "steps": [{"file": "conv.py", "show": 2, "say": "The module we already wrote."},
           {"file": "use.py", "type": 2, "highlight": [1], "say": "A second file imports it."},
           {"terminal": [{"cmd": "python use.py"}, {"out": "212.0"}], "say": "Running it prints 212.0."}]}
```

### The explainer template (Remotion only)

A lesson told as one continuous movement: a few simple pieces that float, join and turn into each other, with no character, no scenery and no slide changes. Use it when the lesson explains an **idea or a process**; keep the classroom look (every section below) when most of the lesson is reading or running code line by line. The complete example is `tests/fixtures/video/explicativa.json`.

**Storyboard first.** Before the script, show the learner one line per scene (title, what moves, what is said) and wait for approval: that is the cheapest moment to change the story. Let the learner *see* the idea happen (what repeats comes together and becomes the function) instead of showing it ready. The code enters near the end, to name the idea, and only when the subject has code.

**Top of the script:** `"template": "explainer"` and an optional `"music": false`. `ideas`, `path` and the frame fields do not exist here and fail validation.

**Scenes:** `story` scenes and, last, `questions`. A story scene has `title` (one idea, up to 44 characters) and steps with `say` and optional `actions`. **Pieces stay on screen across scenes until they leave**; before the questions, everything leaves by itself.

| Kind | Text | Use |
|---|---|---|
| `chip` | up to 10 characters | a value, an item, a short term |
| `word` | up to 16 | a plain name or caption; `"mono": true` makes it a code name |
| `sign` | up to 2 | `+`, `=`, `→` |
| `block` | its name, up to 12, drawn below it | what does the work: a function, a server, a table; optional `symbol` (up to 3 characters) drawn inside, or else the first letter |
| `code` | see the areas | code, with `language` |

No script has positions: a piece goes `to` an area, and each area arranges what it holds, in order of arrival.

| Area | Takes | Arrangement |
|---|---|---|
| `loose` | chip, word, sign | up to 8 pieces scattered over the screen |
| `row_1`, `row_2`, `row_3` | chip, word, sign | a table: the first pieces of each row share a column, and so on |
| `left`, `center`, `right` | chip, word, block (`center` also code, up to 8 lines of 44 characters) | one under the other; more than three chips go two by two |
| `over_left`, `over_center`, `over_right` | word | a caption above the column |
| `below` | word or one line of code (up to 50 characters) | under everything |

`loose`, the rows and the columns are three arrangements of the same screen: when a step ends, only one of them may have pieces.

| Action (`do`) | Fields | What happens |
|---|---|---|
| `enter` | `piece` (its name), `kind`, `text`, `to`, optional `tone` | the piece arrives |
| `enter` with `from` | names of pieces | it is born from them: they join and disappear into it. Code is born from words and blocks whose text it contains: each word flies to its place in the line, and a block stays and lends its name |
| `enter` with `out_of` | the name of a block | it comes out of the block |
| `move` | `piece`, `to` | it goes to another area |
| `change` | `piece` and `text`, `tone` or `mono`; or, alone, `line` (0 for none) for code or an open block | the text or the color turns into another; the highlight moves to that line |
| `leave` | `piece` | it goes away |
| `link` | `piece`, `to` (another piece) | a line joins them and follows them until one leaves |
| `send` | `piece`, `to` (a block) | it goes into the block and disappears |
| `open` | `piece` (the only one in `center`), `text`, `language` | the block grows and shows the code inside it; everything but `below` hides |
| `close` | `piece` | the block closes and the rest comes back |

- In `move`, `change`, `leave`, `link` and `send`, `piece` may be a list; the pieces go one after the other.
- Tones: `amber` (goes in), `cyan` (does the work), `orange` (comes out), `gray` (supports). A word that already appeared with a tone keeps it in the code.
- Every action takes `at`, as in any step. Without it, actions follow each other from the start of the step. Two actions on the same piece never overlap: the second waits. `open` and `close` wait for everything before them, and everything after waits for them, so give each a sentence of its own.
- `render` and `still` print `WARNING: s03_p02 action 4 ... after its words` when a step has more movement than narration: say more, or move the action to the next step.
- One important movement per sentence. Pieces float a little and stop while there is code on screen.
- Music and effects are made by code at render time (`scripts/story_sound.py`), far below the voice; nothing is downloaded or licensed.

### Editorial scenes (Remotion only)

Use them when the catalog has the right shape for the idea; `ide` stays the scene for code being written.

- **`data`**: a dict-like card on the left, rows entering one by one, with an optional terminal and a big number. Use it for "the problem" a lesson solves.
  - scene: `name` (the variable, up to 16 characters), optional `label` (a kicker, up to 28);
  - step: `rows` (each `key` up to 24 characters, `value` text up to 28, both together up to 40, optional `error: true`, drawn red), `note` (`text` up to 56), `terminal` (lines as in `terminal` below), `stat` (`value` up to 6 characters, `label` up to 28, optional `detail`; the three must fit the right column, so a long value needs a short label);
  - at most 8 rows in the scene; its terminal shows 5 rows of 60 characters, and a longer line takes more rows.
- **`terminal`**: a terminal alone. Scene: optional `cwd` (up to 16 characters). Step: `terminal` lines with exactly one of `cmd`, `out` or `err` (each up to 90 characters), and `clear_terminal`.
- **`board`**: isometric blocks for one class and its objects, with standing cards that carry the readable text.
  - scene: `blocks`, 2 to 4, each with a unique `id`, a `name` up to 12 characters and a `role`. Exactly one block is the `class`, with 1 to 5 `fields` of up to 14 characters. The others are `object` blocks with `from` (the class id) and `values`: `[field, value]` pairs in the class field order, each value up to 10 characters;
  - step: `show` (block ids, or `{"id", "at"}`; an object never before its class), `highlight` (`{"id", "field"}`), `chips` (`label` up to 14 characters, `text` up to 32, optional `code` up to 34; at most 4 in the scene).
- **`custom`**: a scene written for this lesson (below).
- **`clip`**: a fixed video shipped with the skill in `remotion/public/clips/` (a title sequence, a 3D concept clip), played muted from the scene start; it holds its last frame while the narration goes on. Scene: `clip`, a file name listed in `remotion/public/clips/clips.json`. Clips are rendered once, for example in Blender, by whoever maintains the skill; Blender never runs on the learner's machine. None ships today; see `remotion/public/clips/README.md`.

### The custom scene

Write one when a lesson needs a metaphor the catalog does not draw; check first that no catalog scene fits.

- Scene fields: `component`, the path of a `.tsx` file relative to the script folder (it must stay inside it); `style_version`, the style version it was written for (`version` in `remotion/package.json`); optional `props`, an object the component reads.
- The file does `export default function Scene({ scene, steps, stage }: CustomSceneProps)` and imports only from `react`, `remotion` and `../style`. It draws only inside the stage, from 0,0 to `stage.width` × `stage.height` (px of 1080p); the frame around it belongs to the skill. The contract (`StepTiming`, `CustomSceneProps`) is documented in `remotion/src/style/custom.ts`; `../style` also has the tokens, `StageWindow`, `Enter`, `useLabel` (the fixed texts in the lesson's language), the motion tokens and the isometric pieces. `require(`, `fetch(` and dynamic `import(` fail validation.
- `validate` checks the path, the extension and the imports, and warns when `style_version` is older than the current style. A scene of style 1.x was drawn for the older 1280×720 layout: it still renders, scaled down into the stage.
- Example: `tests/fixtures/video/cenas/exemplo.tsx`.

### The lesson frame

Every Remotion lesson is drawn inside a fixed computer frame, the same in every scene (px of 1080p):

- header (0, 0, 1920×88): `ai-tutor`, the `path`, the lesson title and the scene count (`Cena X de N`), with one dot per scene up to 12 scenes;
- chalkboard (40, 116, 440×808): the scene's label and headline, the lesson's `ideas` (done, current, next) and a box at the foot;
- stage: 1376×808 at (504, 116), or 1012×808 when the scene has the tools panel;
- tools panel (1540, 116, 340×808): variables, calls, and the output or the exception, in a `code` or `ide` scene where some step has `vars`, `stack` or `exception`; its size holds for the whole scene;
- bottom band (40, 952, 1840×100): the key sentence of the scene, never the narration word by word.

An older script with none of these fields still renders inside the frame: the chalkboard shows the scene title, and there is no band, ideas list or tools panel. A scene without `key` has no band, so the title is not repeated.

**Top of the script:**
- `path`: 1 to 3 texts of up to 12 characters, the breadcrumb (`["Python", "Fundamentos", "Aula 2"]`). Without it the header names no subject;
- `ideas`: 1 to 5 texts of up to 24 characters (one line each), the lesson's ideas in order.

The limits are set so that every field at its limit still fits beside all the others.

**Scene:**
- `chalkboard`: `label` (upper case, up to 18 characters, as `ERRO COMUM`), `headline` (up to 40, about three lines), `idea` (the number of the current idea, 1 to the length of `ideas`; the ideas before it are shown as done, and a scene without it keeps the last one), and `box` with `kind` (`question`, `analogy` or `think`) and `text` (up to 64);
- `key`: `text` (up to 90 characters), `mark` (a piece of it, drawn in bold) and `tone` (`here`, `ok`, `error`, `attention` or `interface`, the default).

**Step of a `code` or `ide` scene:**
- `run`: the execution state. `line` (the running line, amber), `skipped` (lines the run jumps over, dimmed), `conditions` (`{line, text up to 24 characters, value true|false}`, drawn as `7 >= 9 → False` beside the line, or `FALSE` in SQL and R and `false` in other languages), `error_line` (red) and `cause_line` (amber, the line that caused the error). A step with `error_line` is the error scene: there is no separate type.
- `vars`: up to 5 `{scope, name, value}` (scope up to 18 characters, name and value up to 10 each) in at most 2 scopes (the caller and the current call), grouped by scope in the panel; a value that changed since the step before enters with the emphasis token. Write values as the lesson's language prints them; in Python, with `repr` (`'30'` for text, `30` for a number).
- `stack`: 1 to 3 calls of up to 18 characters, the last one is the current call.
- `exception`: `type` (up to 18) and `message` (up to 60), exactly as the language printed them.
- `notes`: 1 to 3 annotations, each with `line`, `mark` (a piece of that line that appears in it exactly once), `shape` (`circle`, `underline`, `arrow` or `note`), an optional `text` (up to 28 characters, required for `note`) and an optional `at`.
- The editor shows 10 lines and scrolls to the lines a step marks (run state, conditions, skipped lines, highlight, notes). Those lines must fit in one window of 10, or validation fails: split the step. In an `ide` scene a marked line must already be typed (`type`/`show`).
- The output in the panel is not a new field: it is the step's `output` (`code`) or the `out` lines of the terminal (`ide`).

Fields of `code`/`ide` steps in any other scene fail validation. `validate` warns, without failing, about what may not fit: a code line longer than 48 characters in a scene with the tools panel (68 without), a condition that does not fit beside its line, code in a language Pygments does not know (it is drawn without colors), and the older `data` scenes whose rows or terminal no longer fit the stage. The Pillow renderer ignores the frame fields and draws as before, with one warning line. The text limits are those of the Remotion stage: Pillow does not wrap titles or the texts of `flow` and `compare`, so look at its frames when they are long.

### Style rules

They hold for the classroom look, in the catalog and in custom scenes; the explainer template has its own drawing (the full reasoning is in `docs/superpowers/specs/2026-12-17-video-sala-de-aula-design.md`).

- Flat navy backgrounds: `#070B16` behind, panels `#0D1424`, stage `#0B1120`, terminal `#080D19`, borders `#1C2741`. No gradient, grid, glow or vignette: they band in H.264.
- Colors only for meaning: purple `#8B5CF6` = where we are (the current idea), green `#34D399` = right / value delivered, red `#F87171` = error, amber `#FBBF24` = attention, question and the running line, blue `#3B82F6` = interface and analogy. Text `#E6EBF5`, muted `#AAB4C8`. Syntax colors are their own set and carry no meaning.
- **One strong highlight per screen.** Glow only on the active element.
- Two fonts, both from `@fontsource`: Geist for text (400, 700, 800) and Geist Mono for code, values and labels on code (400 to 700). Code at 30 px on 48 px rows; nothing smaller than 21 px, upper-case labels included.
- Movement has three tokens (`remotion/src/style/motion.ts`): `useEnterMotion` (a short slide of up to 24 px), `useEmphasis` (firmer, for the running line, an annotation being drawn, the current idea; it ends still, never pulses) and the 12-frame fade between scenes (`FADE_FRAMES`). Scenes never call `spring()` or `interpolate()` for movement directly.
- Every element **enters** and then **stays still**. Only the scene content fades; the frame never does. No virtual camera, sway, zoom, blur or running clock.
- 3D is isometric SVG; a block carries a short label on its side, and the readable text goes on a standing card linked to it.
- What moves in a step ends by 75% of its narration, and each step shows what its narration says.

Optional dependencies, imported only when used:
- `piper-tts` and a voice model, for speech;
- `pillow`, for its frames, and `pygments`, for the code colors of both renderers;
- `ffmpeg` and `ffprobe` on `PATH`, for assembly, loudness and the delivery check;
- `faster-whisper`, for the speech check;
- for the Remotion renderer: Node.js 18 or newer, and the pinned project installed once in the studio with `install-remotion --project <dir> --download-ok` (it downloads the packages in `remotion/package-lock.json` from npm and Chrome Headless Shell, the browser Remotion draws with, so ask the learner first). Set `AI_TUTOR_REMOTION_PROJECT` to that folder.
  - In the same question, tell the learner about the Remotion license: it is free for individuals, non-profits and companies of up to 3 people; using it inside a company of 4 or more people needs Remotion's paid Company License (<https://www.remotion.dev/license>). The skill's MIT license does not cover Remotion. Without the license, the Pillow renderer still works.

Without them, the workflow stops at a validated script, which is still a usable storyboard.

## Local audio reviews

An audio review is for screen-free review, made with `scripts/audio_review.py` and the same studio. By default it is retrieval first, not a replayed lesson; a narrated summary is the exception the learner may choose (below).

**Its own script, written for the ear.** Never reuse the video narration: a video narration points at the screen ("this line", "this block"), which the listener does not have. Describe code in words; do not read code symbol by symbol.

**Script format** (`schema_version: 1`, `kind: "audio"`):
- top level: `title`, `lesson_id`, `source_ids`, an optional `style` (`recall`, the default, or `summary`), an optional `pronunciation` map, an optional `language` (as in the video; it guides the speech check), optional `labels`, and `segments`;
- `labels` localizes the transcript markers: `question`, `answer`, `pause`, `final` and `think`;
- each segment is one of three types:
  - `say`, with `text`;
  - `recall`, with `question`, `pause_seconds` (1 to 30) and `answer`;
  - `questions`, the last segment, with an optional `intro`, `items` (asked without answers) and an optional `outro`;
- at least one `recall` is required.

**Shape:**
- a short opening that tells the learner to answer during the pause;
- 5 to 8 recall blocks: question, a short tone, a pause of about 6 seconds, then a short answer;
- one or two application questions without answers.

Aim for 4 to 6 minutes per part of a lesson. Each answer must come from the written theory or a registered source.

**Commands:**
1. Run `validate`. It fails on a structural error, and it prints a warning when a line points at a screen.
2. Run `render --out <review.mp3> --voice piper --model <voice.onnx>`. It writes the MP3 and a `.txt` transcript with times, tones and pauses. The cloud voice options below work here too.
3. Run `check <script.json> <review.mp3>` to compare the speech with the script.

**Registering:** register the item in `media-index.json` with `type: "audio"`, `provider: "local"`, the `.txt` as `transcript`, and `evidence_eligible: false`. Keep the MP3 out of version control.

**What it is not:** an audio review does not record retrieval attempts. Recall that must count still happens in cards or in a session.

**Narrated summary (`"style": "summary"`).** When the learner asks for a retelling instead of recall, because retrieval already happens in cards, set `style` to `summary` (the default is `recall`):
- the script has only `say` segments, plus an optional closing `questions` segment;
- `recall` segments are rejected, and no tone or pause is played;
- it is still written for the ear, from the written theory or a registered source, with the same commands, check and registration;
- aim for 4 to 6 minutes per part of a lesson.

Offer the recall style first; use the summary only when the learner chooses it. Neither style is evidence.

### Cloud voice (OpenRouter)

When the learner chooses a cloud voice, `speak` (video) and `render` (audio review) take `--voice openrouter`. Any OpenRouter speech model that returns WAV works, for example `google/gemini-2.5-pro-tts` with the voice `Charon`.

- **Consent, every time.** The lesson text leaves the computer: it goes to OpenRouter and to the model's provider. Before each render, show the learner what will be sent and ask. Pass `--external-ok` only after the learner says yes; without it, the command refuses. Consent for one lesson part does not cover the next.
- **Options:**
  - `--cloud-model` and `--cloud-voice`;
  - `--instructions`, an optional speaking style, such as "Brazilian Portuguese, calm teacher";
  - `--fallback-model`, the Piper `.onnx` file;
  - `--cache`, by default `~/.cache/ai-tutor/tts`.
- **Defaults** may come from environment variables, so a launcher can set them once: `AI_TUTOR_PIPER_MODEL` (for `--model` and `--fallback-model`), `AI_TUTOR_CLOUD_MODEL`, `AI_TUTOR_CLOUD_VOICE` and `AI_TUTOR_CLOUD_INSTRUCTIONS`.
- **Key:** the `OPENROUTER_API_KEY` environment variable. The learner stores it in the studio's `.env`, never in the study. The tutor never opens or prints that file.
- **One voice per lesson:** if any request fails (network, credit, model, or audio that is not 16-bit PCM WAV), every text is spoken again with Piper from `--fallback-model`, with a `WARNING`. Without a fallback, the command stops with `SPEECH: FAIL`. A missing key or missing consent always stops the command, even with a fallback, because the fallback only covers request failures.
- **Cache:** each generated line is cached by model, voice, instructions and text, so rendering again sends nothing and costs nothing. Lines fetched before a failure stay cached and are not paid twice. A broken cache file is discarded and fetched again. `--cache` has no environment default.
- **Pronunciation:** the cloud voice reads the original text. `pronunciation` stays for local voices. An optional `pronunciation_cloud` map fixes terms the cloud voice gets wrong.
- **Registering:** in `media-index.json`, use `provider: "openrouter"` and name the model and voice in the output note.

### Studio environment

Install the optional dependencies in one virtual environment of their own (the "studio"), outside the study and outside any synced folder (Google Drive, Dropbox, OneDrive), so the study stays free of binaries. The versions are pinned in `requirements-video.txt` at the skill root.

On Windows, keep the studio out of `AppData`. The Claude desktop app virtualizes `AppData\Local`: what it writes there lands in a private copy that the learner's own terminals do not see. A folder such as `C:\Users\<user>\ai-tutor-studio` avoids this.

```text
python -m venv <studio>/.venv
<studio>/.venv/Scripts/python -m pip install -r <skill_root>/requirements-video.txt   (bin/python on Linux and macOS)
<studio>/.venv/Scripts/python -m piper.download_voices --download-dir <studio>/voices <voice>
```

Then run `<studio>/.venv/Scripts/python -I <skill_root>/scripts/video_lesson.py ...`, passing `--model <studio>/voices/<voice>.onnx` to `speak`. A small launcher script in the studio folder may fill in the interpreter and the voice. The speech check downloads its recognition model (`small`, about 460 MB) to the user's cache on first use.

Before rendering in a new session, confirm the studio is ready:
- `validate` passes on the script;
- `ffmpeg -version` and `ffprobe -version` run.

## Capability order

1. Produce local sources, prompts, manifests, and fallbacks.
2. Determine whether an authenticated browser and the requested feature are available.
3. List the exact files and request consent immediately before upload.
4. If consented, use the existing authenticated session; never request, store, or type credentials.
5. Record generated URLs/downloads without publishing or changing sharing settings.
6. Verify the artifact against sources and preserve a transcript or accessible alternative.

## Provider split

NotebookLM is the grounded provider for Studio artifacts: cards, quizzes, mind maps, study guides, audio overviews, video overviews, infographics, and slide decks when available to the account.

Notebooks in Gemini may be used to chat with the synchronized notebook and use broader Gemini tools. Gemini chat can include web/tool context; it is not equivalent to NotebookLM's source-only grounding. Studio artifacts such as audio, video, infographics, and slide decks must be requested in NotebookLM.

Feature availability, quotas, language support, and account rules may change. Detect them at use time and fall back instead of claiming generation succeeded.

## Privacy gate

Do not upload credentials, personal identifiers, restricted coursework, proprietary material, or copyrighted content without clear rights and specific consent. Generating an artifact does not authorize public sharing. Sharing is a separate external action.

## Learning pack

`scripts/create_learning_pack.py` creates:

```text
media/<lesson-id>/notebooklm/
├── source-pack.md
├── prompts.md
├── manifest.json
└── exports/
```

The manifest begins with consent false. The manual fallback supplies the same source pack and prompts when browser automation is unavailable.

Official capability references:

- https://support.google.com/notebooklm/answer/16164461
- https://support.google.com/notebooklm/answer/16215270
- https://support.google.com/notebooklm/answer/17003757
- https://support.google.com/notebooklm/answer/16212820
- https://support.google.com/notebooklm/answer/16454555
