# Setup Workflow

Read `references/architecture.md`, `references/state-contract.md`, and `references/learning-contract.md`.

Collect only persisted fields: topic, concrete goal, initial level, weekly hours, preferred times, deadline, language, accessibility needs, source preferences, teaching approach, video lessons, and explicit study root.

## Quick setup

Unless the learner also gives other fields, such as a deadline or preferred times, or asks for the full setup, ask only three questions, one at a time, and skip what the learner already answered:

1. What do you want to learn, and why? (fills `topic` and `goal`)
2. About how many hours per week? (fills `weekly_hours`)
3. What do you want to be able to build or do at the end? (added to `goal`)

Fill every other field with its default: `deadline` null, `preferred_times` empty, `initial_level` "unknown", `language` from the conversation, `accessibility` empty, `source_policy` from the template, `teaching_policy.approach` `theory_first`, and `course_policy.video` false (the folder name follows the study language).

The explicit study root is still required: ask for it, or confirm the one the learner named, before writing. In the summary before confirmation, list which fields kept their default and say that the learner can change any of them now or later. Name the two that change the study most: theory first, and no video lessons.

## Full setup

Accept one complete answer or ask one missing field at a time.

Ask for the teaching approach with one line per option, and persist it as `teaching_policy.approach`:

- `theory_first` (default): each new topic starts with a complete lesson from zero, seen first and named later — the idea in one sentence, short steps that show it working before naming it, a glossary at the end — and practice in the project comes after.
- `practice_first`: lean theory with every term defined, then practice soon; the theory deepens on demand or when conceptual errors appear.

When the learner does not choose, use `theory_first`.

Ask whether each page of the course should also have a video lesson, saying what it costs: a local studio to install and, on a paid plan or an API, the tokens to make each video. Persist `course_policy` as `{"path": "curso", "video": true}` or `{"path": "curso", "video": false}` (the folder name follows the study language). When the learner does not choose, keep the videos off. The studio's installation is asked separately, with its own download and license notice, the first time a video is due.

## Confirm and create

In both setups, tell the learner in one or two lines that the study is followed as a course: one page per lesson, written as each lesson's theory is written and finished with exercises when the lesson is done (`references/workflows/course.md`). The course always exists.

Summarize the proposed configuration and obtain confirmation before writing. Run `scripts/init_study.py` using the absolute study root and structured JSON. Never overwrite an existing `.ai-tutor/`; use migration when v1 state exists.

After initialization, offer `/diagnostic` as an optional next step. If accepted, run the diagnostic workflow before finalizing the starting order; if declined, create the initial curriculum with observable outcomes as before. In both cases, do not mark evidence or mastery from setup or diagnosis. Validate the study and show created paths.
