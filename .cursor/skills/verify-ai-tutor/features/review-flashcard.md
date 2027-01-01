# Revisar um flashcard

Revisar um flashcard registra o resultado e a confiança, agenda a próxima data e atualiza `flashcards.md`. Criar o cartão ainda é escrita no registro canônico; a revisão em si passa por `tutor.py card`.

## Sub-features

- `card-seed` acrescenta `card_funcoes` com `status` `new` e `review_count` 0.
- `card-review` grava uma revisão correta.
- `card-schedule` imprime o passo e a próxima data.
- `card-projection` atualiza `flashcards.md`.
- `card-repeat-refuses` recusa o mesmo resultado no mesmo cartão dentro de 12 horas.

## How to get to it (user POV)

- Pedir `/flashcards` ou "Quero revisar os cartões."
- O agente mostra a frente, ouve a resposta, revela o verso e chama `python3 scripts/tutor.py card <pasta> --card <id> --result <resultado> --confidence <0-100|none>`.

## Driving it with verify-ai-tutor

Preconditions:

- `setup-study` já criou `$STUDY_ROOT`.
- `verify-ai-tutor doctor` imprime `DOCTOR: PASS`.
- Não é preciso sessão aberta: `card` não exige sessão.

- **Seed card.** O setup deixa `cards` vazio. Run `verify-ai-tutor seed-card`. Exit code `0` e stdout contém `SEED CARD: PASS card_funcoes`. Andaime: o workflow de flashcards ainda cria o cartão em `.ai-tutor/cards.json`.
- **Review card.** Run `verify-ai-tutor cli --feature review-flashcard -- python3 scripts/tutor.py card "$STUDY_ROOT" --card card_funcoes --result correct --confidence 80`. Exit code `0`. stdout contém `CARD: card_funcoes saved, step 1, next review`.
- **Confirm registry.** Run `verify-ai-tutor cli --feature review-flashcard -- python3 -c 'import json,os; c=json.load(open(os.environ["STUDY_ROOT"]+"/.ai-tutor/cards.json"))["cards"][0]; print(c["card_id"], c["status"], c["review_count"], c["last_result"], c["confidence"], c["interval_days"])'`. A linha é `card_funcoes learning 1 correct 80 1`.
- **Confirm projection.** Run `verify-ai-tutor cli --feature review-flashcard -- cat "$STUDY_ROOT/flashcards.md"`. O arquivo contém `card_funcoes`.
- **Refuse repeat.** Run de novo o mesmo `card`. Exit code `2` e stdout contém `REFUSED:` e `Nothing was saved.`
- **Proof.** Run `verify-ai-tutor snapshot review-flashcard`. A cópia de `cards.json` e `flashcards.md` mostra a revisão.

## Gotchas

- Sem `seed-card`, `card --card card_funcoes` recusa cartão desconhecido. Não invente o cartão no meio da revisão.
- `--confidence` aceita `0` a `100` ou `none`.
- Cartão com `review_count` 0 ainda pode ser escrito à mão. Depois da primeira revisão, mudar campos selados (`due_at`, `review_count`, `last_result`, …) vira outside edit e `card` para de gravar.
- A mesma revisão repetida em menos de 12 horas é recusa, não um segundo agendamento.
- `flashcards.md` gerado traz o marcador `<!-- Generated from .ai-tutor/cards.json`.
