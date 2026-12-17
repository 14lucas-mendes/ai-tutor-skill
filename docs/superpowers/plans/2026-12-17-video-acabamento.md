# Videoaula: acabamento, orquestração e assets fixos: plano de construção

**Goal:** dar ao estúdio de vídeo a camada que faltava entre "renderizou" e "pode entregar": volume normalizado, conferência automática do arquivo final, thumbnail, um comando só para a aula inteira, render em paralelo, um encaixe para clipes fixos e a licença do Remotion dita com todas as letras.

**Decisão do aluno (2026-12-17):** duas etapas. Esta é a primeira, sobre a `main`, e melhora as aulas de hoje. A moldura "sala de aula num PC" (spec da PR #24) vem depois, com plano próprio; os tokens de movimento entram naquela spec. Blender: só o encaixe e a regra, nenhum asset agora.

**Tech Stack:** Python 3.11+ só com biblioteca padrão, `ffmpeg`/`ffprobe`, Remotion 4.0.548 (sem pacote novo).

## Global Constraints

- Scripts Python só com a biblioteca padrão. Todo teste que chamaria `ffmpeg`, `ffprobe` ou `npx` usa um `runner` falso; os testes com `ffmpeg` de verdade são pulados quando ele não está no `PATH`.
- Toda ferramenta roda como lista de argumentos, nunca linha de shell.
- A normalização não muda a duração: a linha do tempo e o `.srt` continuam valendo.
- O consentimento da voz na nuvem continua por envio: `build` não passa `--external-ok` sozinho.
- Blender nunca roda na máquina do aluno.

## Tarefas

- [ ] **1. `scripts/video_finish.py`** (novo): `normalize_speech` (loudnorm em duas passadas, −16 LUFS, TP −1,5, LRA 11, linear, 48 kHz; silêncio só reamostra), `make_thumbnail` (1280×720 JPG), `verify_delivery` (`ffprobe`: h264 1920×1080 a 30 qps em `yuv420p`, um áudio AAC, legenda `mov_text`, duração ±0,1 s; loudness final ±1 LU). Testes em `tests/test_video_finish.py`.
- [ ] **2. Ligar nos renders.** `remotion_render._prepare` normaliza o áudio antes de pôr em `public/` (o `still` pula, não precisa de som). O `render_video` do Pillow e o MP3 do `audio_review.py` também normalizam. `add_subtitles` ganha `-movflags +faststart`. O CRF vira a constante `CRF` de `video_finish`.
- [ ] **3. `--concurrency`** em `render` e `build`, repassado ao `npx remotion render`. Sem a flag, vale o padrão do Remotion.
- [ ] **4. Comando `build`**: `validate → speak → render → thumbnail → verify → sheet → check`, numa pasta (`audio/`, `aula.mp4`, `aula.srt`, `aula.thumb.jpg`, `aula.sheet.png`). Para na primeira falha com o nome da etapa. `--reuse-audio` pula a fala se os WAVs existem (e falha nomeando o que falta); `--skip-check` pula a transcrição.
- [ ] **5. Cena `clip`**: toca um vídeo fixo de `remotion/public/clips/`, listado no manifesto `clips.json` (arquivo e segundos), mudo, segurando o último quadro se a fala for mais longa. Só Remotion. A pasta tem um `README.md` com a regra do Blender.
- [ ] **6. Licença e documentação**: `README.md`, `remotion/README.md`, `references/media-providers.md`.

## Verificação

1. `python -m unittest discover tests`
2. `python scripts/validate_skill.py`
3. Com o estúdio instalado: `build tests/fixtures/video/editorial.json --out-dir <pasta> --voice piper --model <voz.onnx>` termina em `BUILD: PASS`; o thumbnail e o sheet abrem; a loudness medida fica perto de −16 LUFS.
