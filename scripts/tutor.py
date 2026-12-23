#!/usr/bin/env python3
"""Record study sessions and evidence without editing state.json by hand.

The agent states what happened; these commands check, link, validate, and save it.
A refusal saves nothing and lists everything that is missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

try:
    from scripts.projections import sync_projections
    from scripts.state_io import atomic_update_json
    from scripts.study_record import (
        Refused,
        accept_outside_edits,
        add_evidence,
        add_recall,
        close_session,
        mastery_limit,
        open_sessions,
        outside_edits,
        records,
        seal,
        start_session,
    )
    from scripts.validate_study import moment, study_gaps, validate_state, validate_study
except ModuleNotFoundError:  # direct execution: ``python scripts/tutor.py``
    from projections import sync_projections
    from state_io import atomic_update_json
    from study_record import (
        Refused,
        accept_outside_edits,
        add_evidence,
        add_recall,
        close_session,
        mastery_limit,
        open_sessions,
        outside_edits,
        records,
        seal,
        start_session,
    )
    from validate_study import moment, study_gaps, validate_state, validate_study


LOCK_TIMEOUT = 5.0
SHOWN_IDS = 10
# kind of value each option takes: text, number (or a word such as "keep"), flag, or list
OPTIONS = {
    "start": {"lesson": "list", "no_lesson": "flag", "approach": "text"},
    "evidence": {
        "topic": "text", "kind": "text", "result": "text", "help_step": "number", "context": "text",
        "mastery": "number", "error": "text", "transfer": "flag", "limit_or_self_correction": "flag",
        "help_note": "text", "retention": "text", "reference": "text", "session": "text", "at": "text",
    },
    "recall": {"topic": "text", "prompt": "text", "outcome": "text", "support_level": "number", "retention": "text"},
    "close": {
        "outcome": "text", "checkpoint": "text", "next_step": "text", "no_evidence": "text", "lesson_done": "text",
        "next_focus": "text", "difficulty": "text", "file": "list", "session": "text",
    },
    "check": {"accept": "text"},
}
HELP = {
    "accept": "seal the outside edits, with the reason the learner confirmed",
    "approach": "theory_first, practice_first, or configured to return to the study configuration",
    "at": "ISO date of an attempt that was not recorded when it happened",
    "checkpoint": "where the work stopped",
    "context": "the task, data set, or project of the attempt",
    "difficulty": "how hard the session was for the learner",
    "error": "what was wrong or missing; required unless the result is correct",
    "file": "file changed in the session; repeatable",
    "help_note": "help that keeps autonomy, such as the self-verification prompt",
    "help_step": "highest step of the help ladder used, 0 to 6; 0 is none",
    "kind": "feynman, application, or supporting",
    "lesson": "lesson of a new session; repeatable",
    "lesson_done": "lesson of this session that is now completed; needs mastery 80",
    "limit_or_self_correction": "the learner found a limit or corrected their own error",
    "mastery": "new level of the topic (0, 20, 40, 60, 80, 100), or keep",
    "next_focus": "lesson or topic to work on next; required without an unfinished lesson",
    "next_step": "the next action",
    "no_evidence": "why the session has no evidence",
    "no_lesson": "open a new session that is only review",
    "outcome": "recall: correct, partial, incorrect, not_attempted; close: completed, interrupted",
    "prompt": "what the learner was asked to recall",
    "reference": "lesson, session, or project the attempt belongs to; the lesson of the session by default",
    "result": "correct, partial, incorrect, or failed",
    "retention": "new retention of the topic: unknown, low, medium, or high",
    "session": "session ID, when it is not the open one",
    "support_level": "help given in the recall, 0 to 5",
    "topic": "topic ID",
    "transfer": "a standard application in a context where the topic was not demonstrated yet",
}
SUMMARIES = {
    "start": "continue the open session, resume the interrupted one, or create a new one",
    "evidence": "record one attempt of the learner and what it changes in the topic",
    "recall": "record what the learner recalled before the explanation",
    "close": "complete or interrupt the session with its checkpoint",
    "check": "show errors, gaps, and records edited outside these commands",
}


def _option(name: str) -> str:
    return "--" + name.replace("_", "-")


def _parser() -> argparse.ArgumentParser:
    # nothing is required here: the rules refuse, so that everything missing is listed at once
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, options in OPTIONS.items():
        sub = commands.add_parser(command, help=SUMMARIES[command], description=SUMMARIES[command], allow_abbrev=False)
        sub.add_argument("study_root", type=Path)
        for name, kind in options.items():
            action = {"flag": "store_true", "list": "append"}.get(kind, "store")
            sub.add_argument(_option(name), dest=name, action=action, default=None, help=HELP[name])
        sub.add_argument("--fields", type=Path, help="UTF-8 JSON file with any of these options")
    return parser


def _facts(args: argparse.Namespace) -> dict:
    """Join the command line with ``--fields``; the command line wins."""

    options = OPTIONS[args.command]
    facts: dict = {}
    if args.fields is not None:
        payload = _load(args.fields)
        if not isinstance(payload, dict):
            raise Refused("--fields must hold a JSON object")
        facts = {key.replace("-", "_"): value for key, value in payload.items() if value is not None}
    facts.update({name: getattr(args, name) for name in options if getattr(args, name) is not None})
    reasons: list[str] = []
    for name, value in facts.items():
        kind = options.get(name)
        if kind is None:
            reasons.append(f"unknown field: {name}")
        elif kind == "text" and not isinstance(value, str):
            reasons.append(f"{_option(name)} must be text: {value}")
        elif kind == "flag" and not isinstance(value, bool):
            reasons.append(f"{_option(name)} must be true or false: {value}")
        elif kind == "list":
            facts[name] = [value] if isinstance(value, str) else value
            if not isinstance(facts[name], list) or not all(isinstance(item, str) for item in facts[name]):
                reasons.append(f"{_option(name)} must be a list of texts: {value}")
        elif kind == "number" and isinstance(value, str) and value.isdecimal():
            facts[name] = int(value)
    if reasons:
        raise Refused(*reasons)
    return facts


def _load(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as exc:
        raise OSError(f"{path} is not UTF-8; save it with that encoding: {exc}") from exc
    except ValueError as exc:
        raise OSError(f"{path} is not valid JSON: {exc}") from exc


def _load_study(study_root: Path, name: str) -> dict:
    path = study_root / ".ai-tutor" / name
    if not path.is_file():
        raise OSError(f"not a study: {path} was not found")
    payload = _load(path)
    if not isinstance(payload, dict):
        raise OSError(f"{path} must contain a JSON object")
    return payload


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _save(study_root: Path, change: Callable[[dict], dict], *, accepting: bool = False) -> dict:
    """Apply one change to state.json; anything that raises leaves the file as it was."""

    _load_study(study_root, "state.json")

    def apply(state: dict) -> dict:
        edits = outside_edits(state)
        if edits and not accepting:
            raise Refused(
                f"records were edited outside these commands: {', '.join(edits)}",
                'run check, show the learner what changed, and then use check --accept "<reason>"',
            )
        known = set(validate_state(state))
        updated = change(state)
        created = [error for error in validate_state(updated) if error not in known]
        if created:
            raise Refused(*created)
        updated["updated_at"] = _now().isoformat(timespec="seconds").replace("+00:00", "Z")
        return seal(updated)

    saved = atomic_update_json(study_root / ".ai-tutor" / "state.json", apply, timeout=LOCK_TIMEOUT)
    for error in validate_state(saved):
        print(f"WARNING: {error}")
    return saved


def _ids(values: list[str]) -> str:
    if not values:
        return "0"
    more = ", ..." if len(values) > SHOWN_IDS else ""
    return f"{len(values)} ({', '.join(values[:SHOWN_IDS])}{more})"


def _due_cards(payload: dict, now: datetime) -> list[str]:
    due: list[str] = []
    for card in payload.get("cards") or []:
        try:
            if card.get("status") != "suspended" and card.get("due_at") and moment(card["due_at"]) <= now:
                due.append(str(card.get("card_id")))
        except (AttributeError, TypeError, ValueError):
            continue  # check reports the malformed card
    return due


def _start(study_root: Path, facts: dict) -> int:
    cards = _load_study(study_root, "cards.json")
    state = _load_study(study_root, "state.json")
    now = _now()
    result: dict[str, str] = {}

    def change(current: dict) -> dict:
        updated, result["session_id"], result["action"] = start_session(current, facts, now)
        return updated

    if change(state) == state:  # continuing changes nothing, so nothing is saved
        edits = outside_edits(state)
        if edits:
            print(f"WARNING: records were edited outside these commands; run check: {', '.join(edits)}")
    else:
        state = _save(study_root, change)

    session = next(item for item in records(state, "sessions") if item.get("session_id") == result["session_id"])
    print(f"SESSION: {session['session_id']} {result['action']}")
    print(f"LESSONS: {', '.join(session.get('lesson_ids') or []) or 'none'}")
    if session.get("teaching_approach"):
        print(f"APPROACH: {session['teaching_approach']} (only for this lesson)")
    # a new session has no checkpoint yet: show where the last one stopped
    source = next((item for item in (session, *reversed(records(state, "sessions"))) if item.get("checkpoint")), {})
    print(f"CHECKPOINT: {source.get('checkpoint') or 'none'}")
    print(f"NEXT STEP: {source.get('next_step') or state.get('next_focus') or 'none'}")
    print(f"DUE CARDS: {_ids(_due_cards(cards, now))}")
    weak = [str(item.get("weak_point_id")) for item in records(state, "weak_points") if item.get("status") == "active"]
    print(f"ACTIVE WEAK POINTS: {_ids(weak)}")
    print(f"GAPS: {len(study_gaps(state))}")
    for lesson_id in facts.get("lesson") or []:
        if lesson_id not in (session.get("lesson_ids") or []):
            print(f"WARNING: {lesson_id} is not in this session; close it before starting another lesson")
            if facts.get("approach") is not None:
                print(f"WARNING: --approach was not recorded, because it was asked for {lesson_id}")
    others = [str(item.get("session_id")) for item in open_sessions(state) if item is not session]
    if others:
        print(f"WARNING: other open sessions: {', '.join(others)}; end each one with close --session <id>")
    return 0


def _evidence(study_root: Path, facts: dict) -> int:
    now = _now()
    result: dict = {}

    def change(state: dict) -> dict:
        updated, result["id"] = add_evidence(state, facts, now)
        result["new"] = len(updated["evidences"]) > len(state["evidences"])
        result["reopened"] = [
            after["lesson_id"] for before, after in zip(records(state, "lessons"), records(updated, "lessons"))
            if before.get("status") != after.get("status")
        ]
        return updated

    state = _save(study_root, change)
    topic = next(item for item in records(state, "topics") if item.get("topic_id") == facts["topic"])
    print(f"EVIDENCE: {result['id']} {'saved' if result['new'] else 'was already saved; only the topic changed'}")
    limit, mastery = mastery_limit(state, facts["topic"], now), topic.get("mastery")
    higher = f", evidence supports up to {limit}" if not isinstance(mastery, int) or limit > mastery else ""
    print(f"MASTERY: {facts['topic']} at {mastery}{higher}")
    for lesson_id in result["reopened"]:
        print(f"REOPENED: {lesson_id}")
    return 0


def _recall(study_root: Path, facts: dict) -> int:
    result: dict[str, str] = {}

    def change(state: dict) -> dict:
        updated, result["id"] = add_recall(state, facts, _now())
        return updated

    _save(study_root, change)
    print(f"RECALL: {result['id']} saved")
    return 0


def _close(study_root: Path, facts: dict) -> int:
    result: dict[str, str] = {}

    def change(state: dict) -> dict:
        updated, result["id"] = close_session(state, facts, _now())
        return updated

    state = _save(study_root, change)
    print(f"SESSION: {result['id']} {facts['outcome']}")
    print(f"NEXT FOCUS: {state['next_focus']}")
    # the JSON is already right and the readable files can be made again, so a failure here is a warning
    skipped: list[str] = []
    for error in sync_projections(study_root, skipped=skipped):
        print(f"WARNING: readable files were not updated: {error}")
    for name in skipped:
        print(f"SKIPPED: {name} is maintained by hand")
    return 0


def _check(study_root: Path, facts: dict) -> int:
    state = _load_study(study_root, "state.json")
    if facts.get("accept") is not None:
        state = _save(study_root, lambda current: accept_outside_edits(current, facts["accept"], _now()), accepting=True)
        print(f"ACCEPTED: {', '.join(state['outside_edits'][-1]['records'])}")
    errors, edits = validate_study(study_root), outside_edits(state)
    for error in errors:
        print(f"ERROR: {error}")
    for edit in edits:
        print(f"OUTSIDE EDIT: {edit}")
    for gap in study_gaps(state):
        print(f"WARNING: {gap}")
    if errors or edits:
        return 1
    print("CHECK: PASS")
    return 0


COMMANDS = {"start": _start, "evidence": _evidence, "recall": _recall, "close": _close, "check": _check}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # the Windows console may use another encoding
    args = _parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args.study_root, _facts(args))
    except Refused as refusal:
        for reason in refusal.reasons:
            print(f"REFUSED: {reason}")
        print("Nothing was saved.")
        return 2
    except TimeoutError as exc:
        print(f"ERROR: {exc}. If no other session is recording, that file is a leftover and the learner may delete it.")
        return 1
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1
    except (KeyError, TypeError, AttributeError) as exc:
        print(f"ERROR: the study has a malformed record; run check to find it ({type(exc).__name__}: {exc})")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
