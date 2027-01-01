---
name: verify-ai-tutor
description: Drive the AI Tutor CLI the way a learner or agent does — initialize a study, record sessions, check progress, and capture evidence. Use when verifying ai-tutor-skill behavior after a change, or when a later agent needs a scripted proof of setup, session recording, study check, evidence, or flashcard review.
---

# Verify AI Tutor

O AI Tutor é uma Agent Skill (`SKILL.md` na raiz) mais scripts Python. A pessoa usuária conversa com um agente (`/ai-tutor`, `$ai-tutor`) ou pede em linguagem natural. O estado durável vive numa pasta de estudo e só muda pelos scripts. Esta skill verifica a superfície programável: os comandos de `scripts/init_study.py`, `scripts/tutor.py`, `scripts/validate_study.py` e `scripts/course_check.py`.

Não há servidor, porta nem UI. Duas execuções isolam-se por `study_root` distinto. Recuse dirigir um estudo que esta execução não criou.

Leia `features/README.md` antes de dirigir qualquer feature.

O harness é `.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor`. Torne-o executável se ainda não estiver: `chmod +x .cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor`.

Nas máquinas em que `python` não existe, use `python3`. O harness escolhe `python3` e cai para `python`. Os dois precisam ser 3.11 ou mais novo. A skill base usa só a biblioteca padrão.

## Launch

Não há processo para manter vivo. Launch prepara uma execução isolada e confirma que o pacote da skill está íntegro.

Na raiz do repositório:

```bash
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor launch
```

Pronto quando a saída termina com `READY` e mostra `STUDY_ROOT=` e `EVIDENCE_DIR=`. O harness também grava `/tmp/verify-ai-tutor/current.env`. `scripts/validate_skill.py .` precisa imprimir `VALIDATION: PASS`.

Launch **não** cria o estudo. A pasta `STUDY_ROOT` ainda não existe. Criar o estudo é a feature `setup-study`.

Estado gravado:

- execução: `/tmp/verify-ai-tutor/runs/<RUN_ID>/`
- estudo: `/tmp/verify-ai-tutor/runs/<RUN_ID>/estudo`
- evidência: `/tmp/verify-ai-tutor/evidence/<RUN_ID>/`

Se `current.env` já existir, launch recusa. Rode `doctor` ou `cleanup`. Não dirija duas vezes o mesmo `study_root`.

Teardown da execução: a seção Cleanup.

## Doctor

Checagem somente leitura. Rode sempre que algo parecer errado, e antes de dirigir uma feature:

```bash
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor doctor
```

`DOCTOR: PASS` exige:

- `current.env` da execução atual
- Python 3.11+
- `VALIDATION: PASS` de `scripts/validate_skill.py .`
- work dir e evidence dir presentes
- se o estudo já foi inicializado, `python3 scripts/tutor.py check "$STUDY_ROOT"` com `CHECK: PASS` e exit 0

Antes do setup, doctor aceita `STUDY: ainda não inicializado`. Isso ainda é dirigível para `setup-study`. Qualquer outra feature exige o estudo já criado.

## Drive

Carregue o estado e use o harness. Não invente flags.

```bash
source /tmp/verify-ai-tutor/current.env
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor doctor
```

Comandos reais do repositório, sempre com o `study_root` absoluto desta execução:

```bash
python3 scripts/init_study.py --study-root "$STUDY_ROOT" --config-json '<json>'
python3 scripts/tutor.py start "$STUDY_ROOT" --no-lesson
python3 scripts/tutor.py start "$STUDY_ROOT" --lesson lesson_funcoes
python3 scripts/tutor.py evidence "$STUDY_ROOT" --topic topic_funcoes --kind application --result correct --help-step 0 --context "media de tres notas" --mastery keep
python3 scripts/tutor.py recall "$STUDY_ROOT" --topic topic_funcoes --prompt "O que return faz?" --outcome correct --support-level 0
python3 scripts/tutor.py card "$STUDY_ROOT" --card card_funcoes --result correct --confidence 80
python3 scripts/tutor.py close "$STUDY_ROOT" --outcome completed --checkpoint "teoria pronta" --next-step "praticar media" --no-evidence "sessao so de teoria"
python3 scripts/tutor.py check "$STUDY_ROOT"
python3 scripts/validate_study.py "$STUDY_ROOT"
python3 scripts/course_check.py "$STUDY_ROOT"
```

Pelo harness, cada comando grava transcrição:

```bash
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor cli --feature check-study -- python3 scripts/tutor.py check "$STUDY_ROOT"
```

Atalhos do harness:

```bash
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor init-study
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor seed-lesson
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor seed-card
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor snapshot setup-study
```

Códigos de saída de `tutor.py`: `0` gravou ou passou, `1` erro, `2` recusou e não gravou nada (`REFUSED:` e `Nothing was saved.`).

Siga o arquivo da feature em `features/`. Uma prova que só inicializa o estudo fica incompleta quando o mapa lista sessão, check, evidência e flashcards.

A conversa com o agente (`/setup`, `/licao`, `/progress`) é a superfície da pessoa usuária. Sem um agente nesta verificação, dirija os mesmos scripts que o agente deve chamar. Não edite `sessions`, `evidences`, mastery ou o calendário de um cartão à mão.

## Evidence

Guarde a prova em `$EVIDENCE_DIR` (`/tmp/verify-ai-tutor/evidence/<RUN_ID>/`). Cleanup não apaga essa pasta.

Padrão de prova:

- exercite o caminho real (`init_study.py`, `tutor.py`, `validate_study.py`, `course_check.py`), não setters internos de teste
- capture o comando, stdout, stderr e exit code
- depois de uma mutação, leia de novo o estado (`check`, `validate_study.py`, o JSON canônico e a projeção Markdown)
- confirme efeito colateral em arquivo: `.ai-tutor/study-config.json`, `.ai-tutor/state.json`, `.ai-tutor/cards.json`, `session-log.md`, `flashcards.md`
- mock só existiria numa fronteira externa; estes comandos não falam com rede

O harness `cli`, `init-study`, `seed-lesson` e `seed-card` já gravam `*.cmd.txt`, `*.stdout.txt`, `*.stderr.txt` e `*.exit.txt` sob `$EVIDENCE_DIR/<feature>/`.

`snapshot` copia o `study_root` inteiro para a evidência, para a prova sobreviver ao cleanup.

Uma sessão `completed` sem evidência precisa de `--no-evidence "<motivo>"`. Sem lição pendente e sem tópicos, `close` aceita `next_focus` vazio e `check` imprime `WARNING: next_focus is empty after completed sessions` junto com `CHECK: PASS`.

## Cleanup

```bash
.cursor/skills/verify-ai-tutor/scripts/verify-ai-tutor cleanup
```

Cleanup apaga só `/tmp/verify-ai-tutor/runs/<RUN_ID>/` e `/tmp/verify-ai-tutor/current.env`. Não mata processo por nome: estes comandos terminam sozinhos. Não apaga `/tmp/verify-ai-tutor/evidence/<RUN_ID>/`.

Depois do cleanup, confirme que a evidência ainda existe:

```bash
ls /tmp/verify-ai-tutor/evidence/<RUN_ID>/
```

Se uma iteração falhar, rode cleanup mesmo assim antes de tentar de novo, para não deixar `current.env` preso.

## Helpers

Todos ficam em `.cursor/skills/verify-ai-tutor/scripts/` e são executáveis.

| Invocação | Função |
| --- | --- |
| `verify-ai-tutor launch` | valida o pacote e cria a execução isolada |
| `verify-ai-tutor doctor` | checagem somente leitura |
| `verify-ai-tutor cli --feature <id> -- <comando>` | roda o comando na raiz do repo e grava evidência em `$EVIDENCE_DIR/<id>/` |
| `verify-ai-tutor init-study [json]` | `init_study.py` no `STUDY_ROOT` desta execução |
| `verify-ai-tutor seed-lesson` | andaime: acrescenta `topic_funcoes` e `lesson_funcoes` ainda sem trabalho |
| `verify-ai-tutor seed-card` | andaime: acrescenta `card_funcoes` com `review_count` 0 |
| `verify-ai-tutor snapshot [feature]` | copia o estudo para a evidência |
| `verify-ai-tutor cleanup` | remove a execução; preserva a evidência |

`seed-lesson` e `seed-card` são andaime de verificação, não o caminho da pessoa usuária. O currículo e os cartões novos ainda são escritos no JSON canônico pelo workflow; mastery, sessões, evidências e a revisão do cartão continuam só em `tutor.py`. Tópicos com mastery 0 e cartões com `review_count` 0 não entram no `record_seal`.

Manutenção do mapa: `/maintain-verification-skill`.
