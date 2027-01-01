---
name: verify-mastery-contract
description: Use when changing mastery, evidence, help-step caps, transfer, the 45-day evidence window, add_evidence, mastery_limit, or validate_study mastery checks, or when a topic's recorded level may exceed what the learner demonstrated.
---

# Verify the mastery contract

The AI Tutor promise is that progress rises only when the learner demonstrates the topic. `scripts/study_record.py` `mastery_limit` is the ceiling used by `add_evidence`. `scripts/validate_study.py` `validate_state` is the ceiling used by `tutor.py check`. If either ceiling is too high, the learner is marked as knowing something they did not show.

This skill re-runs a bounded check of those real functions against an oracle written from `references/learning-contract.md`. A pass covers the bound below. It does not cover the tutor's judgment of an answer.

## When to use

Use this skill when a change touches any of:

- `scripts/study_record.py`: `mastery_limit`, `_is_recent`, `_help_step`, `_change_topic`, `add_evidence`
- `scripts/validate_study.py`: `_valid_evidences`, `_validate_mastery`, `validate_state`
- `references/learning-contract.md` sections *Mastery matrix*, *Help ladder*, *Transfer*, and the 45-day rule
- `references/state-contract.md` recording commands that raise `mastery`

Do not use it for video, cards, diagnostics, or learner-profile changes.

## Property

For well-formed evidence of one topic:

1. `mastery_limit(state, topic_id, now)` equals the learning-contract ceiling, including the 45-day window.
2. `add_evidence` refuses a `--mastery` above that ceiling and never stores a higher level.
3. `validate_state` reports a mastery error when stored `mastery` is above the contract ceiling computed without the 45-day window. The learning contract says the validator cannot check the 45-day rule, because the state does not record when a level was raised.

Harm if broken: `/progress` and lesson completion treat a topic as learned, and a completed lesson stays closed, without the required autonomous demonstration.

## How to run

From the repository root:

```bash
python3 .cursor/skills/verify-mastery-contract/check.py
```

Python 3.11 or newer is enough. The checker uses only the standard library and the repository scripts.

`RESULT: PASS` means every generated state inside the bound satisfied the three checks.

`RESULT: FAIL` with `FINDINGS` and no `UNEXPECTED` line means the current code still has the standing findings listed below.

`RESULT: FAIL` with `UNEXPECTED` means `mastery_limit`, `add_evidence`, or `validate_state` diverged from the contract oracle on a new state, or the checker built an invalid study state.

## Coverage record

| File | Functions |
| --- | --- |
| `scripts/study_record.py` | `mastery_limit`, `_is_recent`, `_help_step`, `_change_topic`, `add_evidence` |
| `scripts/validate_study.py` | `_valid_evidences`, `_validate_mastery`, `validate_state` |
| `references/learning-contract.md` | mastery matrix, help ladder, transfer, 45-day validity, 100 requires a repeated application |

Sync commit: `ebc428526a3792e68eb64ee1256e42d361333065`

Move that sync commit forward only after you confirm that `check.py` still describes the functions above at the new commit. If a covered function changed and you did not re-run the checker, the verification is stale.

## Bounds

The checker enumerates well-formed evidence records. It does not sample.

- Clock: `2026-09-01T12:00:00+00:00`
- Topic under test: `topic_a`. `mastery_limit` is also asked for `topic_b`, which must stay 0
- One record: kind in `{feynman, application, supporting, transfer}`; result in `{correct, partial, incorrect, failed}`; `help_step` in `{0,1,2,3,4,5,6}` or missing; missing `help_step` with `autonomous` true and false; `transfer` true/false; `limit_or_self_correction` true/absent; `recorded_at` at now, now−45 days, now−45 days−1 second, and now−46 days; session in `{session_a, session_b}`; context in `{ctx_a, ctx_b}`
- Two records: kind in `{feynman, application, supporting}`; result in `{correct, partial, incorrect}`; `help_step` in `{0, 3, 5}` or missing; transfer true/false; limit true/absent; age now or 46 days; two sessions; two contexts. `mastery_limit` is checked on the full product. `validate_state` is checked on the sub-product with result `{correct, incorrect}` and `help_step` `{0, 5}`
- Three records: full product of kind `{feynman, application}`, result `{correct, incorrect}`, `help_step` `{0, 5}`, transfer, two sessions, two contexts, for `mastery_limit` and `validate_state`. Plus a Feynman, a transfer application, and a third record whose kind is `{feynman, application, supporting}`, with limit true/absent and a third context `ctx_c`
- `add_evidence`: four raise attempts, including help step 5 asking for 40, and a transfer application asking for 100 without a second session

A pass is exhaustive only inside these bounds.

## Assumptions

- Evidence written by `add_evidence` is well-formed: `autonomous` is true exactly when `help_step` is 0, 1, or 2.
- Missing `help_step` is legacy evidence. The contract comment in `mastery_limit` lets it support 40. For 60 and above, `autonomous` must be true.
- `kind: "transfer"` does not count as an application.
- `supporting` does not count toward 60.
- The validator 45-day exemption is part of the contract, so check 3 does not expire old evidence.
- The checker does not decide whether an `application` was really a standard application. That remains the tutor's judgment.

## Standing findings on the sync commit

`mastery_limit` and `add_evidence` matched the contract inside the bound. `validate_state` did not.

1. Mastery 40 is accepted when the only attempts used help step 5 or 6. Counterexample: one autonomous-false Feynman, `help_step` 5, result `correct`, topic mastery 40. `mastery_limit` returns 20. `validate_state` returns no mastery error. Harm: `check` treats a demonstrated-with-the-solution attempt as partial application.

2. Mastery 100 is accepted when the autonomous application was not repeated in another session and another context. Counterexample: two autonomous correct Feynman records and one autonomous correct transfer application, with `limit_or_self_correction` on the application, mastery 100. The applications occupy one session. `mastery_limit` returns 80. `validate_state` returns no error, because `_validate_mastery` counts sessions and contexts from every valid evidence, including Feynman. The learning contract says a Feynman or supporting record in the second session does not replace a repeated application. Harm: `check` can seal mastery 100 without the repeated application.

Do not weaken checks 1–3 to make the command pass. Do not change product code unless the user asks. Report these findings as findings.

## Bug or modeling error

- `UNEXPECTED` on `mastery_limit` or `add_evidence`: open `mastery_limit` and `_change_topic`. If the oracle and `references/learning-contract.md` disagree, the oracle is wrong. If the code and the contract disagree, the code is wrong.
- `UNEXPECTED` that the checker built an invalid state: fix `study_state` in `check.py`. That is a modeling error.
- A new `FINDINGS` title: `validate_state` accepted a mastery the contract forbids. Open `_validate_mastery`.
- Standing findings 1 and 2 on an unchanged `_validate_mastery`: expected until those functions change.

## After an intended change

1. Re-run the command above.
2. If a standing finding disappeared because `_validate_mastery` now rejects that state, delete that finding from this skill.
3. If the contract itself changed, update the oracle in `check.py` from `references/learning-contract.md`, then re-run.
4. Confirm the checker still names the covered functions, then set the sync commit to the commit you verified.

## What this does not cover

- Whether the tutor classified the learner's answer correctly
- Concurrent writers in `scripts/state_io.py`
- Card scheduling in `scripts/spaced_repetition.py`
- Diagnostic estimates, learner profile, retrieval attempts
- Malformed JSON, missing fields, or evidence whose `topic_id` disagrees with `evidence_ids`
- Hand-edited `legacy_mastery` states, except that the validator still applies its own mastery rules
- More than three evidence records, more than two sessions, or more than three contexts
