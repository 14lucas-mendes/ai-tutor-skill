# Course Workflow

Every study is followed as a course: the learner studies through it, lesson by lesson, does its exercises, and finishes each discipline or module as in a normal course. It is a readable projection of the study, one lesson page per lesson (or part of one), written for any reader. `study-config.json.course_policy` is `{"path": "<folder>", "video": <true|false>}`: the course folder, relative to the study root, and the learner's choice of a video lesson for each page. The course itself cannot be turned off; only the videos are optional, and without `video` they are off.

- The video lessons are the learner's choice because they cost: they need the local studio and, when the tutor runs on a paid plan or an API, the tokens to write and check each video. The learner chooses at setup and may turn them on or off at any time by asking; record the change in `study-config.json` and confirm it in one line.
- No `course_policy` at all: a study created before the course was required. In its next session, set it to `{"path": "curso", "video": ...}` (the folder name follows the study language) after asking once whether the learner wants the video lessons. Pages start with the current lesson; earlier completed lessons get pages when the learner asks (`/course`).

The course is tutor-provided material. It is never evidence, never changes mastery, and never replaces the lesson file, which stays the source of truth.

## When to write a lesson page

A page has two states, named in its header by a status in backticks: `studying` or `completed`.

- **When the lesson's theory is written** (the lesson is `in_progress`), write its page in the same turn, marked `studying`. When the theory takes more than one session, the page is born with the first part and gets each next part in the session that writes it: header, objectives, theory, the understanding checks (their answers may go in `<details>` blocks, since they are not evidence), and the bridge to the project. Leave out the practice that counts as evidence and the independent task: a page that showed them before the attempt would hand the learner the answer. Link the page from the lesson file, and from the page say where the practice happens (in the study sessions).
- **When the lesson becomes `completed`**, in the same closing turn, add the exercises, the one-page summary and the supporting material, and change the status to `completed`. The exercises carry no answers, so they stay usable as practice and evidence (`references/learning-contract.md`).
- A `planned` lesson has no page: its theory is not written yet. The course folder and its index are created with the first page, so a new study has neither. One lesson may become more than one page when its theory has independent parts.
- **When a later session deepens or corrects the theory**, update the page in the same turn. When the change alters what the video teaches (a correction or a new part, not one more example), remake the video when it is on; until it is remade, note at the top of the page which part the video does not cover yet.
- A `blocked` lesson keeps its `studying` page while its prerequisite is consolidated. An `archived` lesson keeps its page as it was, `studying` or `completed`; update the course index to say it left the plan.
- `/course` may also be used to write a missing page, to fix a page, or to run the checker.

## Video lessons

While `course_policy.video` is true, every page has a video lesson of its theory, following *Local video lessons* in `references/media-providers.md`, and linked at the top of the page. Write the page first, so the learner can study it at once, and start the video right after it in the same turn. A render takes minutes: run it in the background when the tool allows, one at a time per studio (a second one is refused until the first ends), keep teaching meanwhile, and link the video when it is ready, in that turn or the next. A cloud voice still asks for the learner's consent before each render, as that reference says; while the answer is pending or the learner declines, use the local voice. The video teaches the theory and ends with retrieval questions without answers; like the page, it never shows the solution of the practice. Register it in `media-index.json`.

When the studio is not ready (no Remotion project, voice, or `ffmpeg`), ask once, with the download and license notice of that reference, whether to install it. While it is missing or the learner declines, write the page without the video, note at its top that the video is pending, and make it when the studio exists. A learner who no longer wants the videos turns them off with `"video": false`; the pages stay.

## Structure of a lesson page

Write in the study language. Keep this order; headings follow the language:

1. **Header:** title, then in the first 10 lines the source lesson ID in backticks (for example, ``origin: `lesson_15-logic` ``), the status in backticks (``status: `studying` `` or ``status: `completed` ``), suggested time, prerequisites with links to earlier pages, and the link to the video lesson.
2. **Objectives:** what the reader can do at the end, as observable actions.
3. **Theory:** rewritten from the lesson's `## Theory` section for any reader, in the theory format of `SKILL.md` (seen first, named later), with every example checked by running it, and its understanding checks.
4. **Exercises** (added at completion): the suitable practice turned into exercises, without answers. A programming exercise links a test file next to the page (for example `<page>/test_exercise_1.py`) that the reader runs to check the solution; its tests cover the rules and examples of the statement, never the edge cases the reader must find. Other exercises say that the tutor corrects them in a session. The answers of the theory's understanding checks may still go in `<details>` blocks, since those checks are not evidence.
5. **One-page summary** (added at completion): for later review.
6. **Supporting material:** links only (official documentation, sources registered in `sources.json`, and other materials the study already lists).
7. **Bridge to the project:** where this appears in the study's project, described for any reader.

Then update the course index (`README.md` in the course folder): the page link, its source lesson, its status, and its video.

## Rules

- **Nothing personal:** no evidence, mastery, weak points, session names or IDs, learner errors, dates of the learner's sessions, or phrases such as "you got X wrong". The page speaks to any reader.
- **Fictional data only** in examples and exercises.
- **Third-party material as links:** do not copy courses, videos, or books; cite them.
- **Check before closing:** run `python -m scripts.course_check <study_root>` from the skill root and fix every error before closing the turn. The checker confirms that each page cites its source lesson and a status that matches it (`studying` for a lesson in progress or blocked, `completed` once the lesson is; an archived lesson's page is left as it was), that every page keeps its `<details>` blocks balanced, that no real study ID appears in any course file (exercise tests included), and that relative links work, so a linked test file must exist. It does not detect a published answer: leaving answers out is the tutor's job. It does not judge the writing; the rules above still apply.
