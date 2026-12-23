# CLI de registro do estudo, PR 1: plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** o agente registra sessão, evidência e recuperação por comandos que recusam registro incompleto, em vez de editar `state.json` à mão.

**Architecture:** `scripts/study_record.py` tem funções puras: recebem o estado e devolvem uma cópia nova, ou levantam `Refused`. `scripts/tutor.py` lê as opções, chama essas funções dentro de `atomic_update_json` e imprime. As lacunas ficam em `scripts/validate_study.py`, junto das outras regras do estado.

**Tech Stack:** Python 3.11+, só biblioteca padrão, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-23-cli-registro-design.md`. Este plano cobre o PR 1 da seção 11; `card` e o resumo do `cards.json` ficam para o PR 2.

## Global Constraints

- Só biblioteca padrão; Python 3.11+; CI em Ubuntu, Windows e macOS.
- `schema_version` continua 2; nenhuma migração; campos novos são opcionais.
- Cada comando grava um arquivo canônico, por `atomic_update_json`.
- Recusa lista tudo o que falta (`REFUSED: ...`), termina com `Nothing was saved.` e sai com 2. Erro de leitura ou trava: `ERROR: ...`, sai com 1. Sucesso: 0.
- Recusa só por erro **novo**; erro que já existia vira `WARNING: ...`.
- Datas do relógio em UTC, no formato `2026-12-23T18:00:00Z`.
- Código, docstrings e mensagens em inglês; README e decisão em português. Nenhum dado pessoal em testes ou documentos.
- Teste primeiro, visto falhar pelo motivo certo. Commits em português com `feat:`, `fix:` ou `docs:`.

## Review Focus

1. `--fields` gravado pelo PowerShell, com BOM, acentos, crases e aspas: o texto chega igual ao estado (tarefa 5).
2. O agente repete um comando que já tinha gravado: a segunda evidência idêntica é recusada, citando a primeira (tarefa 3).
3. O estudo já tem erros ou várias sessões abertas: os comandos funcionam e avisam (tarefas 4 e 5).
4. Sobrou um `state.json.lock`: a mensagem mostra o caminho, e o arquivo não é apagado (tarefa 5).
5. A pasta não é um estudo, ou o JSON está quebrado: `ERROR` com o caminho, sem traceback (tarefa 5).

## Arquivos

| Arquivo | Responsabilidade |
| --- | --- |
| `scripts/study_record.py` (novo) | Regras de sessão, evidência, limite de domínio e resumo |
| `scripts/tutor.py` (novo) | Opções, gravação e mensagens |
| `scripts/validate_study.py` | `study_gaps`, `WARNING` na saída, validação de `help_step` |
| `tests/test_study_record.py`, `tests/test_tutor_cli.py` (novos) | Funções puras; comandos em estudos temporários |

---

### Task 1: lacunas e `help_step` no validador

**Files:**
- Modify: `scripts/validate_study.py`
- Test: `tests/test_validate_study.py`

**Interfaces:**
- Produces: `study_gaps(state: dict) -> list[str]`, ordenada, sem levantar erro com estado malformado; `_validate_evidences` confere `help_step` quando presente.

- [ ] **Step 1: testes que falham**, em `ValidateStudyTests`, a partir de `base_state()`:

```python
def test_gaps_of_a_completed_session(self):
    gaps = study_gaps(base_state())
    self.assertIn("session without checkpoint: session_a", gaps)
    self.assertIn("completed session without evidence or reason: session_a", gaps)
    self.assertIn("next_focus is empty after completed sessions", gaps)

def test_complete_session_has_no_gaps(self):
    state = base_state()
    state["sessions"][0].update(checkpoint="Parou no return", no_evidence_reason="Só teoria")
    state["next_focus"] = "lesson_a"
    self.assertEqual([], study_gaps(state))

def test_more_than_one_open_session_is_a_gap(self):
    # duas cópias da sessão: session_b em in_progress e session_c em resumed
    self.assertIn("more than one open session: session_b, session_c", study_gaps(state))

def test_mastery_with_stale_last_practice_is_a_gap(self):
    # mastery 40, evidência de 2026-08-29; subTest com last_practice None e "2026-08-01"
    self.assertIn("last_practice is missing or older than the latest evidence: topic_a", study_gaps(state))

def test_help_step_must_match_autonomy(self):
    # help_step 3 com autonomous True
    self.assertIn("autonomous evidence cannot use help step 3 or higher: evidence_x", validate_state(state))
    # subTest com 7, -1, True e "2"
    self.assertIn("evidence help_step must be an integer from 0 to 6: evidence_x", validate_state(state))

def test_gaps_are_warnings_and_keep_exit_code_zero(self):
    # estudo de initialize_study + base_state gravado com o study_id do estudo; roda main() pelo subprocess
    self.assertEqual(0, result.returncode)
    self.assertIn("WARNING: session without checkpoint: session_a", result.stdout)
    self.assertIn("STUDY VALIDATION: PASS", result.stdout)
```

- [ ] **Step 2:** `python -m unittest tests.test_validate_study` falha com `ImportError: study_gaps`.
- [ ] **Step 3:** implemente `study_gaps`, as duas mensagens de `help_step` e a impressão de `WARNING:` em `main` (o retorno de `validate_study` não muda). `interrupted` sem checkpoint também é lacuna. Aberta quer dizer `in_progress` ou `resumed`. Datas sem hora contam como 00:00 UTC.
- [ ] **Step 4:** o mesmo comando e a suíte inteira passam.
- [ ] **Step 5:** commit `feat: acusar lacunas de registro na validação do estudo`.

---

### Task 2: limite de domínio e resumo

**Files:**
- Create: `scripts/study_record.py`
- Test: `tests/test_study_record.py`

**Interfaces:**
- Produces:
  - `class Refused(ValueError)`, com `reasons: list[str]`
  - `moment(value: str) -> datetime`: ISO para UTC; sem fuso conta como UTC
  - `mastery_limit(state: dict, topic_id: str, now: datetime) -> int`
  - `seal(state: dict) -> dict`: cópia com `record_seal = {"sessions": {id: hash}, "evidences": ..., "retrieval_attempts": ..., "topics": ...}`
  - `outside_edits(state: dict) -> list[str]`: `[]` se não houver `record_seal`
  - `accept_outside_edits(state: dict, reason: str, now: datetime) -> dict`

O hash são os 12 primeiros caracteres do SHA-256 de `json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`. `sessions` ignora `practice_strategy`. `topics` só inclui tópico com `mastery` acima de 0, evidência ou `last_practice`, e só os cinco campos da seção 8 da spec.

- [ ] **Step 1: testes que falham.** `NOW = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)`; as evidências vêm de `evidence()` de `tests.test_validate_study`.

```python
def test_limit_follows_the_mastery_table(self):
    # cada caso: lista de evidências do topic_a -> limite
    cases = {
        "none": ([], 0),
        "help step 6": ([ev("application", help_step=6)], 20),
        "help step 5": ([ev("application", help_step=5)], 20),
        "help step 4": ([ev("application", help_step=4)], 40),
        "incorrect alone": ([ev("application", help_step=0, result="incorrect")], 20),
        "partial alone": ([ev("application", help_step=0, result="partial")], 40),
        "guided, recorded before help_step": ([ev("application", autonomous=False)], 40),
        "feynman only": ([ev("feynman", help_step=0)], 40),
        "supporting does not replace application": ([ev("feynman"), ev("supporting")], 40),
        "feynman and application": ([ev("feynman"), ev("application")], 60),
        "transfer": ([ev("feynman"), ev("application", transfer=True)], 80),
        "one session is not enough for 100": (
            [ev("feynman"), ev("application", transfer=True, limit_or_self_correction=True)], 80),
        "two sessions and contexts": (
            [ev("feynman"), ev("application", transfer=True, limit_or_self_correction=True, session_id="session_b")], 100),
    }

def test_evidence_older_than_45_days_does_not_raise(self):
    # feynman de 46 dias antes de NOW + application de NOW -> 40; com 45 dias -> 60

def test_seal_ignores_what_is_still_edited_by_hand(self):
    # após seal(): lição nova, tópico novo com mastery 0, ponto fraco, nome do tópico,
    # practice_strategy e chaves em outra ordem -> outside_edits == []

def test_outside_edits_name_each_changed_record(self):
    # mastery alterado, session_b acrescentada, evidence_x removida
    self.assertEqual(["evidence_x removed", "session_b added", "topic_a changed"], outside_edits(state))

def test_accepting_an_edit_records_the_reason(self):
    accepted = accept_outside_edits(state, "Conflito do Git resolvido", NOW)
    self.assertEqual([], outside_edits(accepted))
    self.assertEqual({"accepted_at": "2026-09-01T12:00:00Z", "reason": "Conflito do Git resolvido",
                      "records": ["topic_a changed"]}, accepted["outside_edits"][-1])
```

- [ ] **Step 2:** `python -m unittest tests.test_study_record` falha com `ModuleNotFoundError`.
- [ ] **Step 3:** implemente. Motivo vazio em `accept_outside_edits` levanta `Refused`; sem edição por fora, também.
- [ ] **Step 4:** o mesmo comando passa.
- [ ] **Step 5:** commit `feat: calcular o limite de domínio e o resumo dos registros`.

---

### Task 3: registrar evidência

**Files:**
- Modify: `scripts/study_record.py`
- Test: `tests/test_study_record.py`

**Interfaces:**
- Consumes: `Refused`, `moment`, `mastery_limit`.
- Produces:
  - `open_sessions(state: dict) -> list[dict]`: `in_progress` e `resumed`, a mais recente primeiro
  - `add_evidence(state: dict, facts: dict, now: datetime) -> tuple[dict, str]`. Chaves de `facts`, com `None` para ausente: `topic, kind, result, help_step, context, mastery, error, transfer, limit_or_self_correction, help_note, retention, reference, session, at`

- [ ] **Step 1: testes que falham:**

```python
def test_evidence_updates_everything_at_once(self):
    new, evidence_id = add_evidence(open_state(), FACTS | {"help_step": 3, "mastery": 40}, NOW)
    # evidência: autonomous False, help_step 3, reference {"type": "lesson", "id": "lesson_a"}
    # tópico: evidence_ids [evidence_id], mastery 40, status in_progress, last_practice de NOW
    self.assertEqual([], validate_state(new))

def test_missing_facts_are_listed_together(self):
    # facts vazio -> reasons cita --topic, --kind, --result, --help-step, --context e --mastery

def test_error_is_required_unless_correct(self): ...           # "--error is required when the result is not correct"
def test_mastery_above_the_limit_is_refused(self): ...         # "mastery 40 is above the limit for topic_a (20)"
def test_keep_leaves_mastery_and_legacy_mark_alone(self): ...
def test_lowering_needs_two_recent_autonomous_failures(self): ...  # uma -> Refused; duas em 45 dias -> aceita
def test_repeated_evidence_is_refused(self): ...               # "same evidence already recorded as evidence_..."
def test_same_task_after_self_check_is_accepted(self): ...     # partial e depois correct, mesmo contexto
def test_needs_an_open_session_or_an_explicit_one(self): ...
def test_late_evidence_repairs_a_closed_session(self):
    # session="session_a", at="2026-08-29": evidence_ids e topic_ids da sessão incluem a nova,
    # no_evidence_reason some e um last_practice mais novo não volta
def test_future_date_is_refused(self): ...
def test_input_state_is_not_changed(self): ...
```

- [ ] **Step 2:** `python -m unittest tests.test_study_record` falha com `ImportError: add_evidence`.
- [ ] **Step 3:** implemente. `autonomous = help_step <= 2`. Repetida quer dizer iguais em `topic_id`, `session_id`, `kind`, `result`, `context`, `help_step`, `error`, `transfer` e `limit_or_self_correction`. `--reference` acha o tipo pelo prefixo do ID (`lesson_`, `session_`, `project_`). IDs são o prefixo mais `uuid4().hex[:12]`. Subir de nível remove `legacy_mastery`.
- [ ] **Step 4:** o mesmo comando passa.
- [ ] **Step 5:** commit `feat: registrar evidência com todas as ligações`.

---

### Task 4: abrir e fechar sessão

**Files:**
- Modify: `scripts/study_record.py`
- Test: `tests/test_study_record.py`

**Interfaces:**
- Consumes: `Refused`, `moment`, `open_sessions`.
- Produces:
  - `start_session(state: dict, facts: dict, now: datetime) -> tuple[dict, str, str]`: estado, ID e ação (`"continued"`, `"resumed"` ou `"created"`). Chaves: `lesson` (lista), `no_lesson`, `approach`
  - `close_session(state: dict, facts: dict, now: datetime) -> tuple[dict, str]`. Chaves: `outcome, checkpoint, next_step, no_evidence, lesson_done, next_focus, difficulty, file, session`

- [ ] **Step 1: testes que falham:**

```python
# start
def test_open_session_continues_unchanged(self): ...       # estado igual ao de entrada, "continued"
def test_approach_is_recorded_on_an_open_session(self): ...
def test_interrupted_session_is_resumed(self): ...         # transitions termina em resumed, ended_at None
def test_not_resumable_session_is_left_alone(self): ...
def test_new_session_links_both_sides(self): ...           # lesson.session_ids, planned -> in_progress, validate_state == []
def test_new_session_needs_lesson_or_no_lesson(self): ...
def test_approach_is_copied_from_the_previous_session_of_the_lesson(self): ...
def test_configured_removes_the_copied_approach(self): ...
def test_latest_of_several_open_sessions_wins(self): ...
# close
def test_close_lists_everything_missing(self):
    # facts vazio, sessão sem evidência
    # reasons: --outcome, --checkpoint, --next-step e "no evidence in this session; record it or give --no-evidence"
def test_no_evidence_is_refused_when_there_is_evidence(self): ...
def test_close_derives_evidence_and_topics(self):
    # evidence_ids e topic_ids da sessão; validate_state == [] e study_gaps == []
def test_interrupted_is_resumable_and_completed_is_not(self): ...
def test_unfinished_lesson_becomes_next_focus(self): ...
def test_next_focus_is_required_without_an_unfinished_lesson(self): ...  # --no-lesson e lição concluída
def test_lesson_done_requires_mastery_80(self): ...
def test_interrupt_resume_and_complete_leaves_no_gaps(self): ...
```

- [ ] **Step 2:** `python -m unittest tests.test_study_record` falha com `ImportError: start_session`.
- [ ] **Step 3:** implemente. Textos só com espaços contam como ausentes. `resumable` é `True` enquanto a sessão não está `completed`. A sessão guarda `checkpoint`, `next_step`, `evidence_ids`, `topic_ids` e, quando houver, `no_evidence_reason`, `difficulty` e `files_changed`.
- [ ] **Step 4:** o mesmo comando passa.
- [ ] **Step 5:** commit `feat: abrir e fechar sessão sem etapa faltando`.

---

### Task 5: o comando `tutor.py`

**Files:**
- Create: `scripts/tutor.py`
- Modify: `scripts/validate_skill.py` (os dois scripts novos em `REQUIRED_FILES`)
- Test: `tests/test_tutor_cli.py`

**Interfaces:**
- Consumes: tudo das tarefas 1 a 4; `record_retrieval_attempt`, `atomic_update_json`, `sync_projections`, `validate_state`, `validate_study`.
- Produces: `main(argv: list[str] | None = None) -> int`, com `start`, `evidence`, `recall`, `close` e `check`, todos com `study_root` como primeiro argumento.

- [ ] **Step 1: testes que falham.** Cada um cria o estudo com `initialize_study` e acrescenta um tópico e uma lição. Os testes chamam `main` capturando a saída; os dois marcados usam `subprocess`.

```python
def test_whole_session_leaves_a_clean_study(self):         # subprocess; start, recall, evidence, close, check
    # todos saem com 0; validate_study == []; study_gaps == []; session-log.md cita a sessão
def test_refusal_leaves_the_file_byte_identical(self):     # evidence sem opções: sai com 2, "Nothing was saved."
def test_fields_file_keeps_accents_backticks_and_bom(self):  # subprocess; arquivo em utf-8-sig
    # context = 'média com `return` e "aspas"' chega igual ao state.json
def test_command_line_wins_over_fields(self): ...
def test_unknown_field_is_refused(self): ...               # "unknown field: contexto"
def test_outside_edit_blocks_writing_until_accepted(self):
    # mastery mudado à mão: evidence sai com 2 e cita topic_a; check sai com 1;
    # check --accept "motivo" sai com 0; evidence volta a gravar
def test_start_shows_where_to_continue(self): ...          # CHECKPOINT, NEXT STEP, DUE CARDS, ACTIVE WEAK POINTS, GAPS
def test_start_warns_about_another_lesson_and_other_open_sessions(self): ...
def test_existing_errors_warn_but_do_not_block(self): ...  # erro anterior em weak_points; evidence grava
def test_new_error_is_refused(self): ...                   # add_evidence trocada por uma que grava status inválido: sai com 2, arquivo intacto
def test_leftover_lock_is_reported_and_kept(self): ...     # sai com 1, cita o caminho do .lock
def test_not_a_study_and_broken_json_are_clean_errors(self): ...  # sai com 1, sem "Traceback"
def test_hand_written_session_log_is_preserved(self): ...
def test_check_with_only_gaps_exits_zero(self): ...
```

- [ ] **Step 2:** `python -m unittest tests.test_tutor_cli` falha com `ModuleNotFoundError`.
- [ ] **Step 3:** implemente. Decisões que os testes não mostram:
  - `argparse` só com `default=None` e sem `required`; quem recusa são as funções puras, para listar tudo de uma vez. Inteiros da linha de comando são convertidos antes; valor inválido é recusa.
  - `recall` lista junto as opções que faltam (`--topic`, `--prompt`, `--outcome`, `--support-level`), exige sessão aberta e transforma o `ValueError` de `record_retrieval_attempt` em recusa.
  - `--fields` lê com `utf-8-sig`; aceita `help-step` e `help_step`.
  - Uma função `_save(study_root, change)` concentra a gravação: dentro da trava, recusa se houver `outside_edits`, aplica `change`, compara `validate_state` antes e depois, atualiza `updated_at` e aplica `seal`. `check --accept` é a única que pula a primeira conferência.
  - `start` que só continua a sessão não chama `_save`, mas mostra a edição por fora como `WARNING`.
  - Espera pela trava: 5 s; o teste usa a constante `LOCK_TIMEOUT` reduzida.
  - `sys.stdout.reconfigure(encoding="utf-8")` quando existir.
  - Importações no padrão dos outros scripts, para rodar direto e por `python -m`.
- [ ] **Step 4:** o mesmo comando, a suíte inteira e `python scripts/validate_skill.py .` passam.
- [ ] **Step 5:** commit `feat: CLI para registrar sessão, evidência e recuperação`.

---

### Task 6: instruções, decisão e README

**Files:**
- Create: `docs/decisions/2026-12-23-cli-de-registro.md`
- Modify: `SKILL.md`, `references/state-contract.md`, `references/architecture.md`, `references/learning-contract.md`, `references/workflows/session.md`, `references/workflows/review.md`, `references/workflows/feynman.md`, `README.md`, `tests/scenarios/behavioral.json`
- Test: `tests/test_validate_skill.py`

- [ ] **Step 1: testes que falham.** Acrescente ao conjunto de `test_behavioral_scenario_catalog_covers_risky_flows` os IDs `record_through_cli`, `refusal_asks_learner` e `outside_edit_shown_to_learner`. Novo teste:

```python
def test_session_instructions_use_the_recording_commands(self):
    for name in ("SKILL.md", "references/state-contract.md", "references/workflows/session.md"):
        self.assertIn("scripts/tutor.py", (ROOT / name).read_text(encoding="utf-8"), name)
    session = (ROOT / "references/workflows/session.md").read_text(encoding="utf-8")
    for command in ("start", "recall", "evidence", "close"):
        self.assertIn(f"`{command}`", session)
```

- [ ] **Step 2:** `python -m unittest tests.test_validate_skill` falha pelos IDs e pelo texto.
- [ ] **Step 3:** escreva:
  - **`SKILL.md`:** um invariante novo: sessões, evidências, recuperações e domínio são gravados só por `scripts/tutor.py`, nunca à mão; diante de uma recusa, pergunte ao aluno o que falta e não invente nem contorne.
  - **`session.md`:** `start` no lugar da retomada manual, `recall` e `evidence` em *Conduct*, `close` em *Close*. As regras pedagógicas ficam.
  - **`review.md` e `feynman.md`:** `recall` e `evidence`. Cartões continuam como hoje até o PR 2.
  - **`state-contract.md`:** campos novos (`help_step`, `help_note`, `next_step`, `no_evidence_reason`, `topic_ids`, `evidence_ids`, `difficulty`, `files_changed`, `record_seal`, `outside_edits`), sessão `resumed` conta como aberta, lacunas e `check --accept` só com confirmação do aluno.
  - **`architecture.md`:** o protocolo manual passa a valer só para o que a CLI não cobre.
  - **`learning-contract.md`:** `help_step` na escada de ajuda. A matriz não muda.
  - **Decisão nova:** o gatilho que ocorreu, o que foi feito, o que ficou de fora e por que é um script da skill e não um pacote. O README aponta para ela.
  - **README:** seção curta com os cinco comandos, uma linha sobre recusas e outra sobre `check` depois de resolver um conflito do Git.
- [ ] **Step 4:** a suíte inteira e `validate_skill` passam.
- [ ] **Step 5:** commit `docs: mandar registrar o estudo pela CLI`.

---

### Task 7: conferência final

- [ ] `python -m unittest discover -s tests -p 'test_*.py'`, `python scripts/validate_skill.py .` e `python -m compileall -q scripts` sem erro.
- [ ] Ensaio à mão, num estudo temporário: sessão interrompida, retomada e concluída, uma recusa de cada comando e um conflito do Git resolvido à mão. Leia as mensagens como quem não conhece o código.
- [ ] Copie `tests/fixtures/v1-study`, migre com `scripts/migrate_state.py` e rode `start`, `evidence` e `close` nele. Repita com um estado v2 com lacunas, sem migrar.
- [ ] Abra o PR para a `main`, dizendo que o critério de três sessões reais ainda depende do uso.
