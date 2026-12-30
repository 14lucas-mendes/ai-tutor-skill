# Session Workflow

Leia `references/learning-strategies.md` ao selecionar recuperação, espaçamento ou interleaving.

Record the session with the commands of `scripts/tutor.py` (`references/state-contract.md`, *Recording commands*), never by editing `state.json`. A refusal lists the step that is missing: complete it or ask the learner.

Read and validate canonical state before the first learning question: run `check`, and tell the learner about any error or outside edit before going on. When `study-config.json` has no `course_policy` (a study created before the course was required), set it up at the start and ask once whether the learner wants video lessons, as in `references/workflows/course.md`.

## Resume

Run `start`, with `--lesson <id>` for the lesson you intend to teach. It continues the open session, resumes the latest interrupted one, or creates a new one only when there is no pending work, and shows the checkpoint, next step, due cards, and active weak points. When it warns that your lesson is not in the pending session, finish or close that session before starting another. When the lesson's topic already counts as taught under `references/workflows/lesson.md` but its practice is still pending, continue that lesson with a short retrieval of the theory before practice; do not restart the theory.

### Warm-up

When `start` creates a new session (not when it continues or resumes one) and its `WARM-UP` line names a lesson, open with two short retrieval questions about that lesson, one at a time, before any new material. Take them from the lesson's understanding checks when it has them; otherwise write them from its theory. When a card of that lesson is due, use it as one of the two.

- Record each attempt with `recall`, or with `card` when the question is a due card; it is never evidence and never changes mastery.
- Keep each answer hidden until the learner replies, and give one sentence of feedback per answer. No score.
- When both answers miss, offer to review that lesson before advancing, and let the learner choose.
- When the new session continues that same lesson, the warm-up is the short retrieval of the theory asked for above; do not ask for another.
- Skip the warm-up when that lesson has no written theory yet, or when the learner asks to skip it.

## Conduct

1. Set one observable session objective, identify its cognitive core, and anchor it to the current project or concrete problem. Read each topic's phase from its mastery under `phase_aware_strategy` in `references/learning-strategies.md`, and state in one line the phase and the strategy chosen for it.
2. Apply the teaching approach from `SKILL.md`: read `study-config.json.teaching_policy.approach` (absent means `theory_first`). When the learner asks for the other approach only for now, run `start --approach <approach>`, which records it on the open session as an override for the current lesson. A new session copies it from the lesson's previous session; `start --approach configured` returns to the configured approach when the learner asks. Leave the study configuration unchanged. A topic not yet taught in this study starts from zero: teach its theory before practice — complete in `theory_first`, lean in `practice_first` with every new term defined before use — and write it in the lesson file.
3. Use one low-stakes prerequisite question or probe only when the objective depends on locating prior ability. Do this after the learner knows what they are trying to accomplish; in `theory_first`, probe a new topic only after its theory. A probe or diagnostic estimate never shortens the theory of a new topic.
4. Select the mode for the current cognitive-core segment under `references/delegation-contract.md`. A session may transition between `learning`, `assessment`, and `performance` when different behaviors have different demonstrated readiness:
   - `learning`: teach from concrete to abstract without performing the undemonstrated cognitive core; request an observable attempt; when it is partial or incorrect, ask for self-verification under `references/learning-contract.md` before any feedback, then apply the help ladder. Guided work is not independent evidence.
   - `assessment`: present the task and collect the learner's response before teaching or revealing the cognitive core. Judge it under the normative contracts; when it is partial or incorrect, ask for self-verification before any feedback, then offer assisted review when useful.
   - `performance`: verify that existing evidence covers the delegated capability and that the learner can evaluate the result. Permit immediate generative acceleration for demonstrated parts, retain verification and final judgment with the learner, and route any new cognitive core to `learning` or `assessment`.
5. When review is relevant, apply `retrieval_first`: record one short attempt with `recall` before revealing the explanation. Record each attempt of the learner with `evidence` in the turn it happens, not at the end: state the help step really used and decide the mastery, or `keep` it. `--retention` in either command changes retention. Then update weak points and cards under the normative contracts. When the session produces a relevant signal, append one factual Learner Profile observation; do not record every message or infer a learning style. Do not record completion of a phase as evidence; record only observable learner behavior.

When the learner asks for a visual during the session, follow *Explanation visuals* in `references/output-contract.md`: create it only on request, validate understanding with short questions, and save it only when asked.

When a practice set has at least two related topics, use `conditional_interleaving` only after the readiness gate returns `interleaved`: `choose_practice_strategy(state, topic_ids)` in `scripts/practice_strategy.py`, with the content of `state.json`. It requires mastery of at least 40 and one correct autonomous application in every topic, and no active weak point marked `is_prerequisite`. Record the selected mode and rationale in the session; do not use Learner Profile in this decision yet.

For an individual programming session, apply the adaptive lesson protocol in `references/programming.md`: activation and a clear objective, a low-stakes probe (after the theory for a new topic in `theory_first`), theory that is complete in `theory_first` and lean in `practice_first`, guided practice with receding scaffolding, independent project work, verification plus Feynman explanation, and a small next step. The phase order is a reliable default, not a rigid timetable: enter, repeat, combine, reorder, shorten, or omit a phase when the learner's performance makes that useful, except that the theory of a new topic is never omitted. Never omit the learner-owned cognitive-core attempt, appropriate verification, or closing checkpoint merely to fit the clock. In `theory_first`, when the time cannot fit both theory and practice, split the lesson: close this session after the theory and its understanding checks, with a checkpoint naming the pending practice, and move the cognitive-core attempt to the next session of the same lesson. In any subject, when the theory itself does not fit one session, stop at the end of a complete part of it, with a checkpoint naming where the theory resumes; the next session retrieves the part already seen, then continues the theory before any practice.

## Close

On completion or interruption, run `close` with the outcome, checkpoint, and next step, plus difficulty and files changed when relevant; it takes the topics and evidence IDs from the evidences. When the session has no evidence, say why with `--no-evidence`; never create evidence just to close. In the checkpoint, for programming, preserve the current project slice, the last learner-owned behavior demonstrated, the support level most recently used, any unresolved blocker, and the next smallest delivery when available, and whether the lesson's theory is written but its practice still pending; a phase label is optional and never evidence. Use `--lesson-done <id>` when the lesson meets its completion rule, and `--next-focus` when the session leaves no unfinished lesson. If a relevant profile observation was collected, update `learner-profile.json` with the expected revision using `scripts.learner_profile.update_profile_file`; run `check` after the updates, and end the session only when it passes.

After `close` and `check` pass, end the session for the learner in two lines and nothing more:

1. What the learner can now do, stated as an observable behavior that this session's evidence supports. When the session has no evidence, say what was covered instead (for example, the theory of a topic), never that it was learned.
2. The title of the next lesson or next step, as a short hook that makes it concrete.

The checkpoint, gaps, and validation details stay in the files; repeat them only when the learner asks or when something needs their action.
