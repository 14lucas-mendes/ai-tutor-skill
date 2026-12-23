# Architecture and Roots

## Root contract

`skill_root` is the directory containing the installed `SKILL.md`. Treat it as read-only. Resolve packaged files from it, never from the current shell directory.

`study_root` is the absolute directory explicitly selected by the user. One `study_root` contains one learning program. Do not guess it when more than one plausible directory exists.

Initialize with `python <skill_root>/scripts/init_study.py --study-root <study_root> --config-json <json>`.

## Study layout

```text
<study_root>/
├── .ai-tutor/
│   ├── study-config.json
│   ├── state.json
│   ├── media-index.json
│   ├── cards.json
│   ├── sources.json
│   ├── learner-profile.json
│   └── migrations/
├── curriculum.md
├── session-log.md
├── flashcards.md
├── lessons/
├── media/
│   ├── visuals/                 (explanation visuals the learner asked to save)
│   └── <lesson-id>/notebooklm/  (learning packs)
├── projects/
└── <course_policy.path>/        (the course; every study has one)
```

Structured files are canonical. Markdown is a readable projection and carries stable IDs from structured state. The course (`references/workflows/course.md`) is also a readable projection, for any reader, and never holds personal state.

`learner-profile.json` is a per-study canonical file for declared preferences, factual observations, and provenance-backed inferences. It is not a mastery store.

## Safe update protocol

Sessions, evidence, recall attempts, mastery, retention, and card reviews are saved by `scripts/tutor.py`, which applies this protocol by itself (`references/state-contract.md`, *Recording commands*). Follow the steps below by hand only for what those commands do not cover.

1. Read and validate all canonical JSON.
2. Prepare the complete next revision in memory.
3. Check IDs, references, transitions, and learning invariants.
4. Write a temporary file beside each destination.
5. Replace canonical files atomically.
6. For concurrent writers, acquire the sibling `.lock` through the `scripts/state_io.py` helpers with an expected `revision` (CAS); abort on `RevisionConflict`.
7. Update Markdown projections explicitly.
8. Run `python -m scripts.validate_study <study_root>` (or `python <skill_root>/scripts/validate_study.py <study_root>`).

Markdown projections are deliberately explicit: run `python -m scripts.projections <study_root>` after a canonical update when the readable `flashcards.md` or `session-log.md` should change. Initialization never overwrites an existing projection. The projection script only rewrites a file that is missing or still carries a generated marker (the `<!-- Generated from .ai-tutor/... -->` header or an init-template header). A projection the learner or tutor maintains by hand has no marker and is skipped and reported; `--force` overwrites it deliberately.

Do not leave a partially updated state. If validation fails, report the exact invariant and retain the last valid revision.

## Portability

Scripts require Python 3.11+ and the standard library. The only exception is the optional rendering in `scripts/video_lesson.py` and `scripts/audio_review.py`: frames, speech, and the speech check use the studio dependencies pinned in `requirements-video.txt` (plus `ffmpeg` on `PATH`), imported only when used; their validation commands still run on the standard library alone (`references/media-providers.md`). Describe operations independently of shell; command examples may be adapted to PowerShell or POSIX shells.
