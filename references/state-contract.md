# State Contract v2 (diagnostic extension)

Every productive JSON document has `schema_version: 2`. IDs are non-empty, globally unique strings with semantic prefixes such as `study_`, `topic_`, `session_`, `evidence_`, `lesson_`, `card_`, `weak_`, `project_`, and `media_`.

## Canonical files

`study-config.json` stores every setup answer: study ID, topic, goal, deadline, weekly hours, preferred times, initial level, language, accessibility needs, source policy, spacing policy, teaching policy, and revocable external consents.

`state.json` contains `revision`, `updated_at`, `topics`, `evidences`, `sessions`, `lessons`, `weak_points`, `projects`, `next_focus`, and `diagnostics`. Older valid V2 states may omit `diagnostics` until the idempotent upgrade migration runs.

`cards.json` is the canonical card registry. It contains `study_id` and `cards`; each card has a stable `card_id`, optional topic/lesson links, source IDs, front/back, difficulty, spaced-repetition step, due date, objective correctness, confidence, and status. The generated `flashcards.md` file is only a readable projection.

`study-config.json.spacing_policy` is optional for backward compatibility and defaults to `{ "mode": "fixed", "target_horizon_days": null }`. Existing studies keep the fixed interval ladder unless the learner explicitly selects `adaptive`. Adaptive scheduling never changes mastery or evidence requirements.

`study-config.json.teaching_policy` is optional and defaults to `{ "approach": "theory_first" }` when absent. `approach` is `theory_first` (a complete lesson from zero before project practice) or `practice_first` (lean theory, then practice, deepening theory on demand). The learner chooses it at setup and may change it later only by an explicit request confirmed by the learner. The approach changes delivery only; it never changes mastery, evidence, or help-ladder requirements.

`study-config.json.course_policy` is written at setup as `{ "path": "curso", "video": <bool> }`: `path` is a folder relative to the study root and outside `.ai-tutor` where the tutor writes the study's course, which every study has, one page per lesson born with its theory (`references/workflows/course.md`); `video` is the learner's choice of a video lesson per page, false when absent. It takes no other field: the course cannot be turned off. A study without `course_policy` predates this rule, and the tutor sets it up in its next session. The course is tutor-provided material: it is never evidence, never changes mastery, and must not contain personal state; `scripts/course_check.py` checks it.

`sources.json` is the canonical source registry. Every source records `source_id`, title, author or institution, direct URL or bibliographic identifier, publication date when available, access date, source type, linked lesson/topic IDs, and an authority reason. Learning packs may copy source snapshots, but the study registry remains the source of truth. A learning-pack source snapshot additionally requires non-empty `source_id`, `title`, `url`, and `content` (the pedagogical excerpt used to generate pack outputs).

## Recording commands

`python <skill_root>/scripts/tutor.py <command> <study_root>` is the only writer of `sessions`, `evidences`, `retrieval_attempts`, in a topic, `mastery`, `status`, `retention`, `last_practice`, and `evidence_ids`, and, in a reviewed card, `spaced_repetition_step`, `interval_days`, `review_count`, `last_result`, `objective_correctness`, `confidence`, and `due_at`. The exceptions are setup and migration, and `practice_strategy`, which is still written in the session by hand. Lessons, new topics, weak points, projects, diagnostics, new cards, the text and links of a card, its suspension, and the profile are not covered yet and follow the *Safe update protocol* in `references/architecture.md`.

| Command | Use it to | Required |
| --- | --- | --- |
| `start` | continue the open session, resume the interrupted one, or create a new one; it also records or removes a teaching approach for the current lesson. For a new session, `WARM-UP` names the lesson of the latest closed session, or `none` | a new session needs `--lesson <id>` (repeatable) or `--no-lesson` |
| `recall` | record a retrieval attempt made before the explanation | `--topic`, `--prompt`, `--outcome`, `--support-level` |
| `evidence` | record one attempt and what it changes in the topic | `--topic`, `--kind`, `--result`, `--help-step`, `--context`, `--mastery` (a level or `keep`), and `--error` unless the result is `correct` |
| `card` | record one review of a card and schedule the next; it needs no session | `--card`, `--result`, `--confidence` (0 to 100, or `none` when the learner was not asked) |
| `close` | complete or interrupt the session | `--outcome`, `--checkpoint`, `--next-step`, and `--no-evidence "<reason>"` when the session has no evidence |
| `check` | show errors, gaps, and outside edits | none |

Run a command with `--help` for its other options. Any option may come from a UTF-8 JSON file given with `--fields <file.json>`, using the same names; prefer it for long texts and for texts with quotes or backticks. Save it as UTF-8 (in Windows PowerShell, `-Encoding utf8`). Write that file outside `.ai-tutor` and delete it afterwards.

- **Exit codes:** 0 saved, 1 error, 2 refused. A refusal saves nothing and lists everything missing at once.
- **Forgotten evidence:** `evidence --session <id> --at <date>` adds a real attempt that was not recorded, with the facts confirmed by the learner.
- **Mastery decided later:** repeating an `evidence` command with a different `--mastery` changes only the topic, under the same limits, and does not create another attempt. Never reword the context to get past a refusal. Lowering a topic below 80 reopens its completed lessons.
- **Cards:** `card` applies the spacing policy of the study and updates `flashcards.md`. A card goes from `new` to `learning` at the first review, to `review` when its interval reaches 7 days, and back to `learning` after a wrong answer. The same result for the same card within 12 hours is refused as a repeated command. To suspend a card, set `status` to `suspended` by hand; a new card starts with `review_count` 0. A review is not evidence: when the answer also meets an evidence task, record it with `evidence` too.
- **One session, its own lessons:** a session keeps the lessons it was opened with. To work on another lesson, `close` it and `start --lesson <id>`.
- **Correcting a wrong record**, such as an evidence saved with the wrong result an old session without a checkpoint, or a card reviewed with the wrong result: agree on the right value with the learner, edit only the wrong fields by hand, run `check`, and then `check --accept "<what was corrected and why>"`. This is the only edit by hand allowed in these records.
- **Outside edits:** the commands keep in `record_seal` a digest of each record they control. When one of them changed by other means, writing stops. Run `check`, show the learner which records changed, and use `check --accept "<reason>"` only after they confirm; the reason stays in `outside_edits` of the file that changed. An edit in `cards.json` stops only `card`. Never edit `record_seal`. A Git conflict resolved by hand also ends here.
- **Gaps:** `check` and `scripts/validate_study.py` print `WARNING` for records that are valid but incomplete, such as a completed session without a checkpoint. Older studies may have some. Fill one only with what the learner confirms, as a correction; leave it otherwise.

## Record fields

Topics contain `topic_id`, `name`, `mastery`, `retention`, `status`, `last_practice`, and `evidence_ids`. Status is `not_started` for 0, `in_progress` for 20–60, and `mastered` for 80–100. Mastery 20 or 40 needs at least one recorded attempt in `evidence_ids`, which may be guided or partial. The one exception is `legacy_mastery: true`, which the migration writes on a level recorded before this rule (a v1 study, or an older v2 state). The level is kept as it was, and no evidence is invented for it; the next mastery change follows the normal rules.

Topics may contain a `diagnostic` projection with the latest estimate, confidence, and `diagnostic_id`. This projection is advisory and never changes mastery or evidence requirements.

`diagnostics` is an append-only list of diagnostic runs. Each run records `diagnostic_id`, `goal`, `scope_topic_ids`, `status`, `started_at`, `completed_at`, `observations`, `summary`, and optional `entry_topic_id`. Observations use `observation_id`, `prompt`, `response`, `topic_id`, `estimate`, `confidence`, `direction`, `prerequisite_gap`, `reason`, and `recorded_at`. The `summary` is a list of `{topic_id, estimate, confidence, observation_ids}`. See `references/diagnostic-contract.md` for allowed values and pedagogy.

`retrieval_attempts` is an optional append-only list of short learner-owned recall attempts. Each item records a stable `retrieval_id`, session and topic references, prompt, outcome (`correct`, `partial`, `incorrect`, or `not_attempted`), support level from 0 to 5, and timestamp. Retrieval attempts are not evidence unless the normal Learning Contract separately records qualifying evidence.

Weak points contain `weak_point_id`, optional `topic_id`, `category`, `cause`, `supporting_evidence_ids`, `entered_at`, `exit_condition`, and `status`. Categories are `conceptual`, `procedural`, `application`, `precision`, or `execution`; a v1 migration may temporarily use `category: "unclassified"` only with `migration_pending_classification: true`. An optional boolean `is_prerequisite` marks a weak point in something the other topics of the practice depend on; while it is active, `scripts/practice_strategy.py` keeps the practice blocked.

Evidences contain `evidence_id`, `topic_id`, `session_id`, `kind`, `autonomous`, `transfer`, `context`, `recorded_at`, `reference`, `result`, and `error`. `reference.type` cannot be `media`. `result` is `correct`, `partial`, `incorrect`, or `failed`, with the meanings of the classification in `references/learning-contract.md`. Common `kind` values are `feynman`, `application`, and `supporting` (narrower behaviors defined in `references/learning-contract.md`); only `feynman` and `application` count toward mastery 60. An evidence may also carry `limit_or_self_correction: true` when the learner detected a limit of the solution or corrected their own error without being shown it; mastery 100 needs at least one such evidence, and the field is a boolean when present. `help_step` (0 to 6) is the highest step of the help ladder used in the attempt, 0 for none; `autonomous` follows from it, true up to step 2. Evidence recorded before this field does not have it. The optional `help_note` names help that keeps autonomy, such as the self-verification prompt. Transfer is the `transfer: true` flag on an `application`, not a `kind`; older evidence with `kind: "transfer"` stays as recorded but does not count toward 80.

`media-index.json` contains artifact metadata: IDs, type, provider, source IDs, pedagogical objective, local path or URL, status, dates, verification, accessibility, and `evidence_eligible: false`.

`learner-profile.json` contains the dynamic learner profile and shares `schema_version: 2`, `study_id`, `revision`, and `updated_at` with the other canonical files. Its contract is defined in `references/learner-profile-contract.md`.

Canonical JSON updates must use the sibling lock/CAS helper (`scripts/state_io.py`) when more than one process may write. A successful update increments `revision`; a stale expected revision is rejected without changing the file.

## Sessions

Allowed transitions:

```text
in_progress → completed
in_progress → interrupted
interrupted → resumed
resumed → completed
resumed → interrupted
```

A `resumed` session is as open as an `in_progress` one, and only one session is open at a time. Resume the most recent open session; otherwise resume the most recent `interrupted` session with `resumable: true`. Completed sessions require `ended_at` and cannot resume.

`close` writes `checkpoint` (where the work stopped), `next_step` (the next action), `evidence_ids` and `topic_ids` (taken from the evidences), and, when they apply, `no_evidence_reason`, `difficulty`, and `files_changed`. Sessions recorded before these fields may not have them.

## Lessons

Lesson status is `planned`, `in_progress`, `blocked`, `completed`, or `archived`. A lesson is `blocked` when it cannot advance because a prerequisite is not consolidated; its theory and course page stay, and it returns to `in_progress` once that prerequisite is consolidated. A lesson is `archived` when a roadmap change removes it from the plan; it stays as history, with whatever evidence and course page it already had. Sessions and lessons have a many-to-many relationship. Advancing depends on lesson status and evidence, never only on session status.

Sessions may contain an optional `practice_strategy` object with `mode` (`blocked` or `interleaved`), selected topic IDs, `topic_label_visible`, and a rationale. This metadata describes delivery only and cannot create evidence or mastery.

Sessions may contain an optional `teaching_approach` (`theory_first` or `practice_first`). Record it when the learner asks for the other approach only for now; it overrides the configured approach for the current lesson, so a later session that continues the same lesson copies it from that lesson's previous session unless the learner asks to return to the configured approach. This override never changes `study-config.json.teaching_policy`; it is delivery metadata and cannot create evidence or mastery.

## Validation

Run `python <skill_root>/scripts/tutor.py check <study_root>` after changes; `scripts/validate_study.py` alone shows errors and gaps, without outside edits. Run `python -m scripts.projections <study_root>` only when you intentionally want to rewrite the Markdown projections from canonical JSON. Hand-maintained projections without a generated marker are preserved unless `--force` is passed. Never invent dates, evidence, IDs tied to nonexistent entities, or missing setup answers.
