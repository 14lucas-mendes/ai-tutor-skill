# Mapa de verificação do AI Tutor

Este diretório é a fonte mantida para verificar o comportamento visível do AI Tutor. Leia o índice antes de dirigir, depois use o arquivo da feature como receita.

A superfície primária de verificação é a CLI Python. A pessoa usuária chega nela pela conversa com o agente (`/ai-tutor`, `/setup`, `/progress`) ou, no check, com `python3 scripts/tutor.py check <pasta-do-estudo>`.

## Baseline preconditions

- Rode `verify-ai-tutor launch` na raiz do repositório e exija `READY`.
- `STUDY_ROOT` é `/tmp/verify-ai-tutor/runs/<RUN_ID>/estudo`, uma pasta que ainda não existe.
- Evidência vai para `/tmp/verify-ai-tutor/evidence/<RUN_ID>/`.
- Python 3.11+ (`python3` ou `python`). Sem pacote extra para estes comandos.
- `verify-ai-tutor doctor` precisa imprimir `DOCTOR: PASS`.
- Nunca dirija um estudo que esta execução não criou. Não reutilize `~/estudos/...` da pessoa usuária.

## Driving conventions

- Comece cada receita no baseline, salvo precondição própria.
- Trate cada comando como literal. Mantenha flags e IDs entre aspas como estão.
- Rode ações pelo harness `verify-ai-tutor cli --feature <id> -- ...` ou pelos atalhos `init-study`, `seed-lesson` e `seed-card`.
- Depois de mutação, leia o estado de novo com `tutor.py check` e o JSON canônico.
- Cleanup restaura só a execução descartável. Não remova artefatos de prova.

## Proof and skip reporting

- Capture a ação e o estado resultante, não só a última linha.
- Prova de CLI inclui comando, stdout, stderr e exit code.
- Prova de mutação inclui uma segunda leitura somente leitura do valor gravado.
- Registre o ID da feature e o ponto de entrada em cada artefato.
- Caminho inalcançável: reporte o comando tentado e a precondição que faltou.
- Não declare um ponto de entrada verificado só porque outro caminho passou.

## Feature entry contract

Cada arquivo começa com H1 e um parágrafo do comportamento visível. Depois vêm exatamente quatro H2, nesta ordem: `Sub-features`, `How to get to it (user POV)`, `Driving it with verify-ai-tutor`, `Gotchas`.

## Features

- [Criar um estudo](./setup-study.md) cobre o setup: pasta nova, arquivos canônicos e recusa de sobrescrever.
- [Conferir o estudo](./check-study.md) cobre `tutor.py check`, `validate_study.py` e `course_check.py`.
- [Conduzir uma sessão](./record-session.md) cobre `start --no-lesson`, recusa de `close` sem motivo e fechamento com checkpoint.
- [Registrar evidência](./record-evidence.md) cobre `start --lesson`, `evidence` e a leitura do mastery.
- [Revisar um flashcard](./review-flashcard.md) cobre `tutor.py card` e a projeção `flashcards.md`.
