# Registrar evidência

Registrar evidência grava uma tentativa da pessoa que estuda e o mastery que ela permite. Teoria, mídia e diagnóstico não entram. Sem tópico e lição no estado, a jornada falha.

## Sub-features

- `evidence-seed` coloca um tópico e uma lição ainda sem trabalho.
- `evidence-start-lesson` abre a sessão com `--lesson lesson_funcoes`.
- `evidence-record` grava uma aplicação correta com `--mastery keep`.
- `evidence-mastery-line` imprime `EVIDENCE:` e `MASTERY: topic_funcoes`.
- `evidence-close` fecha a sessão agora que há evidência, sem `--no-evidence`.

## How to get to it (user POV)

- Resolver a prática da lição e explicar o resultado. O agente chama `tutor.py evidence` no mesmo turno.
- Pedir `/feynman` ou `/licao` e completar a tentativa.

## Driving it with verify-ai-tutor

Preconditions:

- `setup-study` já criou `$STUDY_ROOT`.
- Não há sessão aberta.
- `verify-ai-tutor doctor` imprime `DOCTOR: PASS`.

- **Seed curriculum.** O setup deixa `topics` e `lessons` vazios. Run `verify-ai-tutor seed-lesson`. Exit code `0` e stdout contém `SEED LESSON: PASS topic_funcoes lesson_funcoes`. Isso é andaime: o workflow de currículo ainda escreve esses registros no JSON canônico.
- **Start lesson session.** Run `verify-ai-tutor cli --feature record-evidence -- python3 scripts/tutor.py start "$STUDY_ROOT" --lesson lesson_funcoes`. Exit code `0`. stdout contém `created` e `LESSONS: lesson_funcoes`.
- **Record attempt.** Run `verify-ai-tutor cli --feature record-evidence -- python3 scripts/tutor.py evidence "$STUDY_ROOT" --topic topic_funcoes --kind application --result correct --help-step 0 --context "media de tres notas" --mastery keep`. Exit code `0`. stdout contém `EVIDENCE:` , `saved` e `MASTERY: topic_funcoes at 0`.
- **Confirm state.** Run `verify-ai-tutor cli --feature record-evidence -- python3 -c 'import json,os; s=json.load(open(os.environ["STUDY_ROOT"]+"/.ai-tutor/state.json")); print(len(s["evidences"]), s["evidences"][0]["topic_id"], s["evidences"][0]["kind"], s["topics"][0]["mastery"])'`. A linha é `1 topic_funcoes application 0`.
- **Close with evidence.** Run `verify-ai-tutor cli --feature record-evidence -- python3 scripts/tutor.py close "$STUDY_ROOT" --outcome completed --checkpoint "aplicacao registrada" --next-step "explicar com as proprias palavras" --next-focus lesson_funcoes`. Exit code `0` e stdout contém `completed`. `--no-evidence` aqui recusaria, porque a sessão tem evidência.
- **Confirm check.** Run `verify-ai-tutor cli --feature record-evidence -- python3 scripts/tutor.py check "$STUDY_ROOT"`. Exit code `0` e `CHECK: PASS`.
- **Proof.** Run `verify-ai-tutor snapshot record-evidence`. A cópia mostra a evidência e a sessão fechada.

## Gotchas

- Sem `seed-lesson`, `start --lesson lesson_funcoes` recusa com `unknown lesson: lesson_funcoes`. Não enfraqueça a jornada para `--no-lesson`.
- `--error` é obrigatório quando `--result` não é `correct`.
- `--mastery` acima do que a evidência recente sustenta recusa. `keep` evita subir o nível nesta prova.
- Editar mastery ou `evidence_ids` à mão depois de um comando faz `check` mostrar `OUTSIDE EDIT` e exit `1`.
- `seed-lesson` usa `atomic_update_json` e deixa mastery 0, então não dispara o selo. Não copie mastery 20 no andaime.
