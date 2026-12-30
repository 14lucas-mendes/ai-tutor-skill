"""Pure rules for recording study sessions and evidence.

Every function receives the content of ``state.json`` (``cards.json`` for a card review)
and returns a new one, or raises :class:`Refused` with everything that is missing. Nothing here reads files or prints:
``scripts/tutor.py`` does that.
"""

from __future__ import annotations

import copy
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

try:
    from scripts.retrieval import record_retrieval_attempt
    from scripts.spaced_repetition import schedule_card
    from scripts.validate_study import (
        CARD_RESULTS,
        EVIDENCE_REFERENCE_COLLECTIONS,
        EVIDENCE_RESULTS,
        ID_FIELDS,
        MASTERY_LEVELS,
        MAX_AUTONOMOUS_HELP_STEP,
        OPEN_SESSION_STATUSES,
        RETENTION_LEVELS,
        RETRIEVAL_OUTCOMES,
        STATUS_BY_MASTERY,
        TEACHING_APPROACHES,
        moment,
    )
except ModuleNotFoundError:  # direct import from the scripts directory
    from retrieval import record_retrieval_attempt
    from spaced_repetition import schedule_card
    from validate_study import (
        CARD_RESULTS,
        EVIDENCE_REFERENCE_COLLECTIONS,
        EVIDENCE_RESULTS,
        ID_FIELDS,
        MASTERY_LEVELS,
        MAX_AUTONOMOUS_HELP_STEP,
        OPEN_SESSION_STATUSES,
        RETENTION_LEVELS,
        RETRIEVAL_OUTCOMES,
        STATUS_BY_MASTERY,
        TEACHING_APPROACHES,
        moment,
    )


EVIDENCE_VALIDITY = timedelta(days=45)  # older evidence stays as history but does not raise mastery
MAX_HELP_STEP_FOR_40 = 4
EVIDENCE_KINDS = ("feynman", "application", "supporting")
# two evidences of one session that agree in all of these are the same command run twice
IDENTITY_FIELDS = (
    "topic_id", "session_id", "kind", "result", "context", "help_step", "error", "transfer", "limit_or_self_correction",
)
SEALED_TOPIC_FIELDS = ("mastery", "status", "retention", "last_practice", "evidence_ids")
# what a review writes in a card; its text, links, and suspension are still edited by hand
SEALED_CARD_FIELDS = (
    "spaced_repetition_step", "interval_days", "review_count", "last_result", "objective_correctness", "confidence", "due_at",
)
REVIEW_INTERVAL_DAYS = 7  # a card leaves "learning" when it waits this long
SAME_REVIEW = timedelta(hours=12)  # the shortest interval is one day, so an equal review sooner is the same command
SEALED_RECORDS = {"sessions": "session_id", "evidences": "evidence_id", "retrieval_attempts": "retrieval_id"}


class Refused(ValueError):
    """The facts given are not enough, or break a rule of the learning contract."""

    def __init__(self, *reasons: str):
        super().__init__("; ".join(reasons))
        self.reasons = list(reasons)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def records(state: dict, name: str) -> list[dict]:
    """Return the well-formed records of a collection; the validator reports the others."""

    values = state.get(name)
    return [item for item in values if isinstance(item, dict)] if isinstance(values, list) else []


def _find(state: dict, name: str, record_id: object) -> dict | None:
    return next((item for item in records(state, name) if item.get(ID_FIELDS[name]) == record_id), None)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _one_of(option: str, value: object, allowed: tuple | list) -> list[str]:
    """Return why the value of a required option is refused, if it is."""

    if value is None:
        return [f"missing {option}"]
    if isinstance(value, bool) or value not in allowed:
        return [f"{option} must be one of {', '.join(map(str, allowed))}: {value}"]
    return []


def _not_boolean(facts: dict, *names: str) -> list[str]:
    return [
        f"--{name.replace('_', '-')} must be true or false: {facts[name]}"
        for name in names if facts.get(name) is not None and not isinstance(facts[name], bool)
    ]


def open_sessions(state: dict) -> list[dict]:
    """Return the sessions still in progress or resumed, the latest first."""

    found = [item for item in records(state, "sessions") if item.get("status") in OPEN_SESSION_STATUSES]
    return sorted(reversed(found), key=_started, reverse=True)


def _started(session: dict) -> datetime:
    try:
        return moment(session["started_at"])
    except (KeyError, TypeError, ValueError, AttributeError):
        return datetime.min.replace(tzinfo=timezone.utc)


def _is_recent(evidence: dict, now: datetime) -> bool:
    try:
        return now - moment(evidence["recorded_at"]) <= EVIDENCE_VALIDITY
    except (KeyError, TypeError, ValueError, AttributeError):
        return False  # the validator already reports the bad date


def _help_step(evidence: dict) -> int:
    # evidence recorded before this field existed may be guided work of any step: it can support 40
    value = evidence.get("help_step")
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _level(topic: dict) -> int:
    value = topic.get("mastery")
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def mastery_limit(state: dict, topic_id: str, now: datetime) -> int:
    """Return the highest mastery that the recent evidence of a topic supports."""

    recent = [
        item for item in records(state, "evidences") if item.get("topic_id") == topic_id and _is_recent(item, now)
    ]
    if not recent:
        return 0
    if not any(
        item.get("result") in ("correct", "partial") and _help_step(item) <= MAX_HELP_STEP_FOR_40
        for item in recent
    ):
        return 20
    valid = [item for item in recent if item.get("autonomous") is True and item.get("result") == "correct"]
    if not {"feynman", "application"} <= {item.get("kind") for item in valid}:
        return 40
    applications = [item for item in valid if item.get("kind") == "application"]
    if not any(item.get("transfer") is True for item in applications):
        return 60
    # 100 asks for the application itself again, in another session and another context
    repeated = all(len({item.get(field) for item in applications}) >= 2 for field in ("session_id", "context"))
    return 100 if repeated and any(item.get("limit_or_self_correction") is True for item in valid) else 80


def _digest(record: dict) -> str:
    text = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _digests(state: dict) -> dict[str, dict[str, str]]:
    if "cards" in state:  # cards.json; a card nobody has reviewed yet is still written by hand
        return {"cards": {
            str(card.get("card_id")): _digest({field: card.get(field) for field in SEALED_CARD_FIELDS})
            for card in records(state, "cards")
            if card.get("review_count")
        }}
    result = {
        name: {
            str(item.get(id_field)): _digest({key: value for key, value in item.items() if key != "practice_strategy"})
            for item in records(state, name)
        }
        for name, id_field in SEALED_RECORDS.items()
    }
    # a topic nobody has worked on yet is still written by hand
    result["topics"] = {
        str(topic.get("topic_id")): _digest({field: topic.get(field) for field in SEALED_TOPIC_FIELDS})
        for topic in records(state, "topics")
        if topic.get("mastery") or topic.get("evidence_ids") or topic.get("last_practice")
    }
    return result


def seal(state: dict) -> dict:
    """Return a copy that remembers the digest of every record the commands control."""

    return copy.deepcopy(state) | {"record_seal": _digests(state)}


def outside_edits(state: dict) -> list[str]:
    """Name the sealed records that changed since the last command; empty without a seal."""

    sealed = state.get("record_seal")
    if not isinstance(sealed, dict):
        return []
    edits: list[str] = []
    for name, current in _digests(state).items():
        before = sealed.get(name) if isinstance(sealed.get(name), dict) else {}
        edits.extend(f"{key} added" for key in current.keys() - before.keys())
        edits.extend(f"{key} removed" for key in before.keys() - current.keys())
        edits.extend(f"{key} changed" for key in current.keys() & before.keys() if current[key] != before[key])
    return sorted(edits)


def accept_outside_edits(state: dict, reason: str, now: datetime) -> dict:
    """Seal the state as it is, keeping a record of what changed and why."""

    edits = outside_edits(state)
    if not edits:
        raise Refused("there is no outside edit to accept")
    if not isinstance(reason, str) or not reason.strip():
        raise Refused("--accept needs a reason")
    updated = copy.deepcopy(state)
    updated.setdefault("outside_edits", []).append(
        {"accepted_at": _stamp(now), "reason": reason.strip(), "records": edits}
    )
    return seal(updated)


def _target_session(state: dict, session_id: object) -> dict:
    if session_id is not None:
        session = _find(state, "sessions", session_id)
        if session is None:
            raise Refused(f"unknown session: {session_id}")
        return session
    current = open_sessions(state)
    if not current:
        raise Refused("no open session; run start first, or name one with --session")
    return current[0]


def _reference(state: dict, session: dict, topic_id: str, reference: object) -> dict:
    if reference is None:
        for lesson_id in session.get("lesson_ids") or []:
            lesson = _find(state, "lessons", lesson_id)
            if lesson is not None and lesson.get("topic_id") == topic_id:
                return {"type": "lesson", "id": lesson_id}
        return {"type": "session", "id": session["session_id"]}
    for kind, collection in EVIDENCE_REFERENCE_COLLECTIONS.items():
        if _find(state, collection, reference) is not None:
            return {"type": kind, "id": reference}
    raise Refused(f"unknown reference: {reference}")


def _recorded_at(value: object, now: datetime) -> str:
    if value is None:
        return _stamp(now)
    try:
        when = moment(value)
    except (TypeError, ValueError, AttributeError):
        raise Refused(f"--at must be an ISO date or date/time: {value}") from None
    if when > now:
        raise Refused(f"--at is in the future: {value}")
    return value


def _change_topic(state: dict, topic: dict, facts: dict, now: datetime) -> None:
    """Apply the mastery and retention of ``facts``, if the evidence already in ``state`` allows them."""

    target, current, topic_id = facts["mastery"], topic.get("mastery"), topic["topic_id"]
    if target not in ("keep", current):
        if target > _level(topic):
            limit = mastery_limit(state, topic_id, now)
            if target > limit:
                raise Refused(f"mastery {target} is above the limit for {topic_id} ({limit})")
        elif target < _level(topic):
            failures = [
                item for item in records(state, "evidences")
                if item.get("topic_id") == topic_id and item.get("autonomous") is True
                and item.get("result") != "correct" and _is_recent(item, now)
            ]
            if len(failures) < 2:
                raise Refused("lowering mastery needs two autonomous attempts that failed in the last 45 days")
        topic.update(mastery=target, status=STATUS_BY_MASTERY[target])
        topic.pop("legacy_mastery", None)
        for lesson in records(state, "lessons"):
            if target < 80 and lesson.get("topic_id") == topic_id and lesson.get("status") == "completed":
                lesson["status"] = "in_progress"  # a completed lesson needs mastery 80
    if facts.get("retention") is not None:
        topic["retention"] = facts["retention"]


def _link_session(state: dict, session: dict) -> None:
    """Write in the session the evidence and topics that the evidences themselves point to."""

    found = [item for item in records(state, "evidences") if item.get("session_id") == session["session_id"]]
    session["evidence_ids"] = [item.get("evidence_id") for item in found]
    session["topic_ids"] = list(dict.fromkeys(item.get("topic_id") for item in found))
    if found:
        session.pop("no_evidence_reason", None)


def add_evidence(state: dict, facts: dict, now: datetime) -> tuple[dict, str]:
    """Record one attempt and everything that follows from it; return the new state and its ID.

    When the same attempt is already recorded, only a change of mastery is applied to its topic.
    """

    topic_id, result, mastery = facts.get("topic"), facts.get("result"), facts.get("mastery")
    reasons = _one_of("--topic", topic_id, [item.get("topic_id") for item in records(state, "topics")])
    reasons += _one_of("--kind", facts.get("kind"), EVIDENCE_KINDS)
    reasons += _one_of("--result", result, sorted(EVIDENCE_RESULTS))
    reasons += _one_of("--help-step", facts.get("help_step"), range(7))
    if not _text(facts.get("context")):
        reasons.append("missing --context")
    reasons += _one_of("--mastery", mastery, ["keep", *sorted(MASTERY_LEVELS)])
    if facts.get("retention") is not None:
        reasons += _one_of("--retention", facts["retention"], sorted(RETENTION_LEVELS))
    reasons += _not_boolean(facts, "transfer", "limit_or_self_correction")
    if result in sorted(EVIDENCE_RESULTS - {"correct"}) and not _text(facts.get("error")):
        reasons.append("--error is required when the result is not correct")
    if reasons:
        raise Refused(*reasons)

    updated = copy.deepcopy(state)
    session = _target_session(updated, facts.get("session"))
    evidence = {
        "evidence_id": _new_id("evidence"),
        "topic_id": topic_id,
        "session_id": session["session_id"],
        "kind": facts["kind"],
        "autonomous": facts["help_step"] <= MAX_AUTONOMOUS_HELP_STEP,
        "help_step": facts["help_step"],
        "transfer": bool(facts.get("transfer")),
        "context": _text(facts["context"]),
        "recorded_at": _recorded_at(facts.get("at"), now),
        "reference": _reference(updated, session, topic_id, facts.get("reference")),
        "result": result,
        "error": _text(facts.get("error")) or None,
    }
    if facts.get("limit_or_self_correction"):
        evidence["limit_or_self_correction"] = True
    if _text(facts.get("help_note")):
        evidence["help_note"] = _text(facts["help_note"])
    topic = _find(updated, "topics", topic_id)
    for other in records(updated, "evidences"):
        if all(other.get(field) == evidence.get(field) for field in IDENTITY_FIELDS):
            if mastery not in ("keep", topic.get("mastery")):
                _change_topic(updated, topic, facts, now)
                return updated, other["evidence_id"]
            raise Refused(
                f"same evidence already recorded as {other.get('evidence_id')}; "
                "if this is another attempt, describe its own context"
            )

    updated["evidences"].append(evidence)
    topic["evidence_ids"] = [*(topic.get("evidence_ids") or []), evidence["evidence_id"]]
    _change_topic(updated, topic, facts, now)
    try:
        newer = moment(topic["last_practice"]) >= moment(evidence["recorded_at"])
    except (KeyError, TypeError, ValueError, AttributeError):
        newer = False  # empty or unreadable
    if not newer:
        topic["last_practice"] = evidence["recorded_at"]
    if session.get("status") not in OPEN_SESSION_STATUSES:
        _link_session(updated, session)
    return updated, evidence["evidence_id"]


def add_recall(state: dict, facts: dict, now: datetime) -> tuple[dict, str]:
    """Record what the learner recalled before the explanation; it is never evidence."""

    reasons = _one_of("--topic", facts.get("topic"), [item.get("topic_id") for item in records(state, "topics")])
    if not _text(facts.get("prompt")):
        reasons.append("missing --prompt")
    reasons += _one_of("--outcome", facts.get("outcome"), sorted(RETRIEVAL_OUTCOMES))
    reasons += _one_of("--support-level", facts.get("support_level"), range(6))
    if facts.get("retention") is not None:
        reasons += _one_of("--retention", facts["retention"], sorted(RETENTION_LEVELS))
    if reasons:
        raise Refused(*reasons)
    updated = record_retrieval_attempt(
        state,
        session_id=_target_session(state, None)["session_id"],
        topic_id=facts["topic"],
        prompt=facts["prompt"],
        outcome=facts["outcome"],
        support_level=facts["support_level"],
        recorded_at=_stamp(now),
    )
    if facts.get("retention") is not None:
        _find(updated, "topics", facts["topic"])["retention"] = facts["retention"]
    return updated, updated["retrieval_attempts"][-1]["retrieval_id"]


def _set_approach(session: dict, approach: str) -> None:
    if approach == "configured":
        session.pop("teaching_approach", None)
    else:
        session["teaching_approach"] = approach


def _transitions(session: dict) -> list[str]:
    """Return the transitions of a session; when they are missing, the ones its status implies."""

    known = {"interrupted": ["in_progress", "interrupted"], "resumed": ["in_progress", "interrupted", "resumed"]}
    return list(session.get("transitions") or known.get(session.get("status"), ["in_progress"]))


def _latest(sessions: list[dict]) -> dict | None:
    return max(reversed(sessions), key=_started, default=None)


def warm_up_lesson(state: dict) -> str | None:
    """Return the lesson of the latest closed session that had one, to recall when a new session opens."""

    session = _latest([
        item for item in records(state, "sessions")
        if item.get("status") in ("completed", "interrupted") and item.get("lesson_ids")
    ])
    return session["lesson_ids"][-1] if session else None


def start_session(state: dict, facts: dict, now: datetime) -> tuple[dict, str, str]:
    """Continue the open session, resume the interrupted one, or create a new one.

    Returns the new state, the session ID and ``continued``, ``resumed`` or ``created``.
    """

    approach = facts.get("approach")
    if approach is not None:
        reasons = _one_of("--approach", approach, ["configured", *sorted(TEACHING_APPROACHES)])
        if reasons:
            raise Refused(*reasons)
    updated = copy.deepcopy(state)
    pending = open_sessions(updated)
    session, action = (pending[0], "continued") if pending else (None, "")
    if session is None:
        session = _latest([
            item for item in records(updated, "sessions")
            if item.get("status") == "interrupted" and item.get("resumable") is True
        ])
        if session is not None:
            action = "resumed"
            session.update(transitions=[*_transitions(session), "resumed"], status="resumed", ended_at=None)
    if session is None:
        session, action = _new_session(updated, facts, now), "created"
    asked = facts.get("lesson") or []
    # the approach asked for one lesson must not reach a pending session of another
    if approach is not None and (not asked or set(asked) & set(session.get("lesson_ids") or [])):
        _set_approach(session, approach)
    return updated, session["session_id"], action


def _new_session(state: dict, facts: dict, now: datetime) -> dict:
    lesson_ids = facts.get("lesson") or []
    reasons = _not_boolean(facts, "no_lesson")
    if lesson_ids and facts.get("no_lesson"):
        reasons.append("--lesson and --no-lesson cannot be used together")
    elif not lesson_ids and not facts.get("no_lesson"):
        reasons.append("missing --lesson, or --no-lesson for a review session")
    lessons = {lesson_id: _find(state, "lessons", lesson_id) for lesson_id in lesson_ids}
    reasons += [f"unknown lesson: {lesson_id}" for lesson_id, lesson in lessons.items() if lesson is None]
    if reasons:
        raise Refused(*reasons)

    session = {
        "session_id": _new_id("session"),
        "status": "in_progress",
        "transitions": ["in_progress"],
        "lesson_ids": list(lessons),
        "started_at": _stamp(now),
        "ended_at": None,
        "checkpoint": None,
        "resumable": True,
    }
    previous = _latest([
        item for item in records(state, "sessions") if set(item.get("lesson_ids") or []) & lessons.keys()
    ])
    if previous is not None and previous.get("teaching_approach"):
        session["teaching_approach"] = previous["teaching_approach"]
    for lesson in lessons.values():
        lesson["session_ids"].append(session["session_id"])
        if lesson.get("status") == "planned":
            lesson["status"] = "in_progress"
    state["sessions"].append(session)
    return session


def close_session(state: dict, facts: dict, now: datetime) -> tuple[dict, str]:
    """Complete or interrupt a session; refuse while any step of the closing is missing."""

    updated = copy.deepcopy(state)
    if facts.get("session") is not None:
        session = _find(updated, "sessions", facts["session"])
        if session is None:
            raise Refused(f"unknown session: {facts['session']}")
        if session.get("status") not in OPEN_SESSION_STATUSES:
            raise Refused(f"session is not open: {facts['session']}")
    else:
        pending = open_sessions(updated)
        if not pending:
            raise Refused("no open session to close")
        if len(pending) > 1:
            names = ", ".join(str(item.get("session_id")) for item in pending)
            raise Refused(f"more than one open session; name one with --session: {names}")
        session = pending[0]

    outcome, reason = facts.get("outcome"), _text(facts.get("no_evidence"))
    reasons = _one_of("--outcome", outcome, ["completed", "interrupted"])
    reasons += [
        f"missing --{name.replace('_', '-')}" for name in ("checkpoint", "next_step") if not _text(facts.get(name))
    ]
    _link_session(updated, session)
    if session["evidence_ids"] and reason:
        reasons.append("this session has evidence; remove --no-evidence")
    elif not session["evidence_ids"] and not reason:
        reasons.append('no evidence in this session; record it or give --no-evidence "<reason>"')

    lessons = [_find(updated, "lessons", lesson_id) for lesson_id in session.get("lesson_ids") or []]
    done = facts.get("lesson_done")
    if done is not None:
        lesson = next((item for item in lessons if item is not None and item["lesson_id"] == done), None)
        if lesson is None:
            reasons.append(f"lesson is not part of this session: {done}")
        else:
            topic = _find(updated, "topics", lesson.get("topic_id")) or {}
            if _level(topic) < 80:
                reasons.append(
                    f"{done} needs mastery 80 to be completed ({topic.get('topic_id')} is at {topic.get('mastery')})"
                )
            lesson["status"] = "completed"

    focus = facts.get("next_focus")
    if focus is None:
        unfinished = [
            item["lesson_id"] for item in lessons
            if item is not None and item.get("status") not in ("completed", "archived")
        ]
        focus = next(iter(unfinished), None)
        if focus is None and (records(updated, "lessons") or records(updated, "topics")):
            reasons.append("missing --next-focus: this session has no unfinished lesson")
    elif _find(updated, "lessons", focus) is None and _find(updated, "topics", focus) is None:
        reasons.append(f"unknown --next-focus: {focus}")
    if reasons:
        raise Refused(*reasons)

    session.update(
        transitions=[*_transitions(session), outcome],
        status=outcome,
        ended_at=_stamp(now),
        resumable=outcome == "interrupted",
        checkpoint=_text(facts["checkpoint"]),
        next_step=_text(facts["next_step"]),
    )
    if reason:
        session["no_evidence_reason"] = reason
    if _text(facts.get("difficulty")):
        session["difficulty"] = _text(facts["difficulty"])
    if facts.get("file"):
        session["files_changed"] = list(facts["file"])
    updated["next_focus"] = focus
    return updated, session["session_id"]


def _last_review(card: dict) -> datetime | None:
    """Return when the card was last reviewed; ``updated_at`` also changes when its text is edited."""

    try:
        return moment(card["due_at"]) - timedelta(days=card["interval_days"]) if card.get("review_count") else None
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return None


def review_card(payload: dict, facts: dict, policy: dict, now: datetime) -> tuple[dict, str]:
    """Record one review of a card and schedule the next; return the new ``cards.json`` and the card ID."""

    reasons = [f"missing --{name}" for name in ("card", "result", "confidence") if facts.get(name) is None]
    card_id, result, confidence = facts.get("card"), facts.get("result"), facts.get("confidence")
    updated = copy.deepcopy(payload)
    card = next((item for item in records(updated, "cards") if item.get("card_id") == card_id), None)
    if card_id is not None and card is None:
        reasons.append(f"unknown card: {card_id}")
    elif card is not None and card.get("status") == "suspended":
        reasons.append(f"card is suspended: {card_id}")
    if result is not None and result not in CARD_RESULTS:
        reasons.append(f"--result must be one of {', '.join(sorted(CARD_RESULTS))}: {result}")
    if confidence not in (None, "none") and (
        isinstance(confidence, bool) or not isinstance(confidence, int) or not 0 <= confidence <= 100
    ):
        reasons.append(f"--confidence must be from 0 to 100, or none: {confidence}")
    if reasons:
        raise Refused(*reasons)

    last = _last_review(card)
    if last is not None and card.get("last_result") == result and abs(now - last) < SAME_REVIEW:
        raise Refused(f"{card_id} was already reviewed as {result} at {_stamp(last)}")
    count = card.get("review_count", 0)
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise Refused(f"{card_id}: review_count must be a non-negative integer")
    try:
        card.update(schedule_card(
            card, policy=policy, result=result, confidence=None if confidence == "none" else confidence,
            reviewed_at=now.replace(microsecond=0),
        ))
    except ValueError as exc:
        raise Refused(f"{card_id}: {exc}") from exc
    if result in ("incorrect", "failed"):
        card["status"] = "learning"
    elif card.get("status") != "review":
        card["status"] = "review" if card["interval_days"] >= REVIEW_INTERVAL_DAYS else "learning"
    return updated, card_id
