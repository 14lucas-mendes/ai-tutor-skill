# Conferir o estudo

Conferir o estudo mostra se o programa está íntegro: erros de validação, lacunas, edições feitas fora dos comandos, e o curso quando já existe pasta. A pessoa usuária pode pedir progresso na conversa ou rodar o check no terminal.

## Sub-features

- `check-pass` aceita um estudo recém-criado com `CHECK: PASS`.
- `check-validate` confirma `STUDY VALIDATION: PASS` em `validate_study.py`.
- `check-course-empty` aceita estudo novo sem pasta de curso, com notice.
- `check-missing` falha quando a pasta não é um estudo.

## How to get to it (user POV)

- Pedir `/progress` ou "Quero ver meu progresso."
- Rodar `python3 scripts/tutor.py check <pasta-do-estudo>` sem abrir um agente.
- Rodar `python3 -m scripts.validate_study <pasta-do-estudo>` ou `python3 scripts/validate_study.py <pasta-do-estudo>`.

## Driving it with verify-ai-tutor

Preconditions:

- `setup-study` já criou `$STUDY_ROOT`.
- `verify-ai-tutor doctor` imprime `DOCTOR: PASS`.

- **Tutor check.** Run `verify-ai-tutor cli --feature check-study -- python3 scripts/tutor.py check "$STUDY_ROOT"`. Exit code `0` e stdout contém `CHECK: PASS`.
- **Validate study.** Run `verify-ai-tutor cli --feature check-study -- python3 scripts/validate_study.py "$STUDY_ROOT"`. Exit code `0` e stdout contém `STUDY VALIDATION: PASS`.
- **Course check.** Run `verify-ai-tutor cli --feature check-study -- python3 scripts/course_check.py "$STUDY_ROOT"`. Exit code `0`, stdout contém `NOTICE: no lesson has theory yet: the course folder is created with the first page` e `COURSE CHECK: PASS`.
- **Missing study.** Run `verify-ai-tutor cli --feature check-study -- python3 scripts/tutor.py check /tmp/verify-ai-tutor-missing-study`. Exit code `1` e stdout contém `ERROR: not a study:`.
- **Proof.** Run `verify-ai-tutor snapshot check-study`. Guarde as quatro transcrições em `$EVIDENCE_DIR/check-study/`.

## Gotchas

- `check` pode imprimir `WARNING:` e ainda assim `CHECK: PASS` com exit 0. Warning de lacuna não é falha.
- Depois de uma sessão `completed` sem tópicos, o warning esperado é `next_focus is empty after completed sessions`.
- `check --accept "<motivo>"` sela edição externa. Não use isso para fazer um check passar numa verificação comum.
- `validate_study.py` não reporta outside edits; `tutor.py check` reporta.
- Não aponte o check para um estudo pessoal da máquina.
