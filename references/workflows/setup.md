# Setup Workflow

Read `references/architecture.md`, `references/state-contract.md`, and `references/learning-contract.md`.

Collect only persisted fields: topic, concrete goal, initial level, weekly hours, preferred times, deadline, language, accessibility needs, source preferences, teaching approach, video lessons, and explicit study root. Accept one complete answer or ask one missing field at a time.

Ask for the teaching approach with one line per option, and persist it as `teaching_policy.approach`:

- `theory_first` (default): each new topic starts with a complete lesson from zero, seen first and named later — the idea in one sentence, short steps that show it working before naming it, a glossary at the end — and practice in the project comes after.
- `practice_first`: lean theory with every term defined, then practice soon; the theory deepens on demand or when conceptual errors appear.

When the learner does not choose, use `theory_first`.

Tell the learner in one or two lines that the study is followed as a course: one page per lesson, written as each lesson's theory is written and finished with exercises when the lesson is done (`references/workflows/course.md`). The course always exists. Then ask whether each page should also have a video lesson, saying what it costs: a local studio to install and, on a paid plan or an API, the tokens to make each video. Persist `course_policy` as `{"path": "curso", "video": true}` or `{"path": "curso", "video": false}` (the folder name follows the study language). When the learner does not choose, keep the videos off. The studio's installation is asked separately, with its own download and license notice, the first time a video is due.

Summarize the proposed configuration and obtain confirmation before writing. Run `scripts/init_study.py` using the absolute study root and structured JSON. Never overwrite an existing `.ai-tutor/`; use migration when v1 state exists.

After initialization, offer `/diagnostic` as an optional next step. If accepted, run the diagnostic workflow before finalizing the starting order; if declined, create the initial curriculum with observable outcomes as before. In both cases, do not mark evidence or mastery from setup or diagnosis. Validate the study and show created paths.
