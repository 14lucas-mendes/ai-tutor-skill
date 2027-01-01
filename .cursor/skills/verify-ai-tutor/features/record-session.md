# Conduzir uma sessão

Conduzir uma sessão abre ou retoma o trabalho, registra o ponto de parada e fecha com o próximo passo. Sem lição no currículo, a sessão de verificação é só revisão (`--no-lesson`).

## Sub-features

- `session-start-review` cria uma sessão com `--no-lesson`.
- `session-continue` numa segunda chamada de `start` continua a mesma sessão.
- `session-close-refuses` recusa fechar sem evidência e sem `--no-evidence`.
- `session-close` completa a sessão com checkpoint e `next_step`.
- `session-log` atualiza `session-log.md` depois do close.

## How to get to it (user POV)

- Pedir "Continue meus estudos." ou começar a próxima lição.
- O agente registra com `python3 scripts/tutor.py start <pasta>` e `python3 scripts/tutor.py close <pasta> ...`.

## Driving it with verify-ai-tutor

Preconditions:

- `setup-study` já criou `$STUDY_ROOT`.
- Não há sessão aberta.
- `verify-ai-tutor doctor` imprime `DOCTOR: PASS`.

- **Start review session.** Run `verify-ai-tutor cli --feature record-session -- python3 scripts/tutor.py start "$STUDY_ROOT" --no-lesson`. Exit code `0`. stdout contém `SESSION:` , `created`, `LESSONS: none` e `WARM-UP: none`.
- **Continue session.** Run `verify-ai-tutor cli --feature record-session -- python3 scripts/tutor.py start "$STUDY_ROOT"`. Exit code `0` e stdout contém o mesmo `session_` da linha anterior e `continued`.
- **Refuse empty close.** Run `verify-ai-tutor cli --feature record-session -- python3 scripts/tutor.py close "$STUDY_ROOT" --outcome completed --checkpoint "setup conferido" --next-step "criar curriculo"`. Exit code `2`. stdout contém `REFUSED: no evidence in this session` e `Nothing was saved.`
- **Close session.** Run `verify-ai-tutor cli --feature record-session -- python3 scripts/tutor.py close "$STUDY_ROOT" --outcome completed --checkpoint "setup conferido" --next-step "criar curriculo" --no-evidence "sessao so de revisao do setup"`. Exit code `0`. stdout contém `completed`.
- **Confirm log.** Run `verify-ai-tutor cli --feature record-session -- cat "$STUDY_ROOT/session-log.md"`. O arquivo contém o `session_id`, `Status: \`completed\`` e `Checkpoint: setup conferido`.
- **Confirm check.** Run `verify-ai-tutor cli --feature record-session -- python3 scripts/tutor.py check "$STUDY_ROOT"`. Exit code `0`, stdout contém `CHECK: PASS` e pode conter `WARNING: next_focus is empty after completed sessions`.
- **Proof.** Run `verify-ai-tutor snapshot record-session`. A cópia de `state.json` mostra a sessão `completed` com o checkpoint.

## Gotchas

- `start` sem `--lesson` e sem `--no-lesson` recusa com `missing --lesson, or --no-lesson for a review session` e exit `2`.
- `--lesson` e `--no-lesson` juntos recusam.
- Um `--lesson` desconhecido recusa com `unknown lesson:`.
- `close` sem sessão aberta recusa com `no open session to close`.
- `session-log.md` só ganha o bloco gerado depois de `close`, não depois de `start`.
- Esta jornada não cria lição. Para sessão com lição, use `record-evidence`.
