# Criar um estudo

Criar um estudo grava a pasta inicial do programa: configuração, estado vazio, projeções Markdown e diretórios `lessons/`, `media/` e `projects/`. A pessoa usuária confirma o setup na conversa; o agente chama `init_study.py`.

## Sub-features

- `setup-init` cria um estudo novo a partir do JSON de configuração.
- `setup-files` deixa `.ai-tutor/*.json`, `curriculum.md`, `session-log.md` e `flashcards.md`.
- `setup-defaults` persiste `teaching_policy.approach` `theory_first` e `course_policy.video` false quando o JSON rápido omite esses campos.
- `setup-refuse-existing` recusa inicializar de novo a mesma pasta.

## How to get to it (user POV)

- Pedir `/setup` ou "Quero aprender Python do zero" e confirmar a pasta do estudo.
- No checkout de desenvolvimento, o agente (ou a pessoa) roda `python3 scripts/init_study.py --study-root <pasta> --config-json '<json>'`.

## Driving it with verify-ai-tutor

Preconditions:

- `verify-ai-tutor launch` imprimiu `READY`.
- `STUDY_ROOT` ainda não existe.
- `verify-ai-tutor doctor` imprime `DOCTOR: PASS` e `STUDY: ainda não inicializado`.

- **Create study.** Confirme o setup. Run `verify-ai-tutor init-study`. Exit code `0` e stdout `Initialized AI Tutor study at` seguido do `STUDY_ROOT` resolvido.
- **Confirm files.** Liste o estudo. Run `verify-ai-tutor cli --feature setup-study -- find "$STUDY_ROOT" -type f | sort`. A lista contém `.ai-tutor/study-config.json`, `.ai-tutor/state.json`, `.ai-tutor/cards.json`, `.ai-tutor/sources.json`, `.ai-tutor/learner-profile.json`, `.ai-tutor/media-index.json`, `curriculum.md`, `session-log.md` e `flashcards.md`.
- **Confirm config.** Run `verify-ai-tutor cli --feature setup-study -- python3 -c 'import json,os; c=json.load(open(os.environ["STUDY_ROOT"]+"/.ai-tutor/study-config.json")); print(c["topic"], c["goal"], c["weekly_hours"], c["teaching_policy"]["approach"], c["course_policy"]["video"])'`. A linha é `Python Escrever scripts pequenos para automatizar tarefas 3 theory_first False`.
- **Confirm empty state.** Run `verify-ai-tutor cli --feature setup-study -- python3 scripts/tutor.py check "$STUDY_ROOT"`. Exit code `0` e stdout contém `CHECK: PASS`.
- **Refuse overwrite.** Run de novo `verify-ai-tutor init-study`. Exit code `1` e stderr contém `study already exists`. Esse exit `1` é o resultado esperado; não trate como falha da jornada.
- **Proof.** Run `verify-ai-tutor snapshot setup-study`. A cópia em `$EVIDENCE_DIR/setup-study/` contém `study-config.json` com `topic` `Python` e `state.json` com `topics`, `sessions` e `lessons` vazios.

`init-study` já exporta o JSON rápido padrão se nenhum argumento for passado. Para outro JSON, passe-o como único argumento.

## Gotchas

- Launch não cria o estudo. Doctor antes do setup ainda passa.
- `init_study.py --force` existe no argparse, mas um `.ai-tutor/` já presente continua levantando `study already exists`.
- `weekly_hours` precisa ser positivo. O template em `assets/templates/study-config.json` traz `0` e não serve sozinho como `--config-json`.
- `source /tmp/verify-ai-tutor/current.env` antes de expandir `$STUDY_ROOT` fora do harness.
- A pasta `curso/` não nasce no setup. `course_check.py` imprime `NOTICE: no lesson has theory yet` e `COURSE CHECK: PASS`.
