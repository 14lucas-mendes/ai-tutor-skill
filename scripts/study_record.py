"""Pure rules for recording study sessions and evidence.

Every function receives the content of ``state.json`` and returns a new one, or raises
:class:`Refused` with everything that is missing. Nothing here reads files or prints:
``scripts/tutor.py`` does that.
"""

from __future__ import annotations

import copy
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

try:
    from scripts.validate_study import (
        EVIDENCE_REFERENCE_COLLECTIONS,
        EVIDENCE_RESULTS,
        ID_FIELDS,
        MASTERY_LEVELS,
        MAX_AUTONOMOUS_HELP_STEP,
        OPEN_SESSION_STATUSES,
        RETENTION_LEVELS,
        STATUS_BY_MASTERY,
        moment,
    )
except ModuleNotFoundError:  # direct import from the scripts directory
    from validate_study import (
        EVIDENCE_REFERENCE_COLLECTIONS,
        EVIDENCE_RESULTS,
        ID_FIELDS,
        MASTERY_LEVELS,
        MAX_AUTONOMOUS_HELP_STEP,
        OPEN_SESSION_STATUSES,
        RETENTION_LEVELS,
        STATUS_BY_MASTERY,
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
SEALED_RECORDS = {"sessions": "session_id", "evidences": "evidence_id", "retrieval_attempts": "retrieval_id"}


class Refused(ValueError):
    """The facts given are not enough, or break a rule of the learning contract."""

    def __init__(self, *reasons: str):
        super().__init__("; ".join(reasons))
        self.reasons = list(reasons)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _records(state: dict, name: str) -> list[dict]:
    return [item for item in state.get(name) or [] if isinstance(item, dict)]


def _find(state: dict, name: str, record_id: object) -> dict | None:
    return next((item for item in _records(state, name) if item.get(ID_FIELDS[name]) == record_id), None)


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

    found = [item for item in _records(state, "sessions") if item.get("status") in OPEN_SESSION_STATUSES]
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


def mastery_limit(state: dict, topic_id: str, now: datetime) -> int:
    """Return the highest mastery that the recent evidence of a topic supports."""

    recent = [
        item for item in _records(state, "evidences") if item.get("topic_id") == topic_id and _is_recent(item, now)
    ]
    if not recent:
        return 0
    # evidence recorded before ``help_step`` existed may be guided work of any step: it can support 40
    if not any(
        item.get("result") in ("correct", "partial") and item.get("help_step", 0) <= MAX_HELP_STEP_FOR_40
        for item in recent
    ):
        return 20
    valid = [item for item in recent if item.get("autonomous") is True and item.get("result") == "correct"]
    if not {"feynman", "application"} <= {item.get("kind") for item in valid}:
        return 40
    if not any(item.get("kind") == "application" and item.get("transfer") is True for item in valid):
        return 60
    repeated = all(len({item.get(field) for item in valid}) >= 2 for field in ("session_id", "context"))
    return 100 if repeated and any(item.get("limit_or_self_correction") for item in valid) else 80


def _digest(record: dict) -> str:
    text = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _digests(state: dict) -> dict[str, dict[str, str]]:
    result = {
        name: {
            str(item.get(id_field)): _digest({key: value for key, value in item.items() if key != "practice_strategy"})
            for item in _records(state, name)
        }
        for name, id_field in SEALED_RECORDS.items()
    }
    # a topic nobody has worked on yet is still written by hand
    result["topics"] = {
        str(topic.get("topic_id")): _digest({field: topic.get(field) for field in SEALED_TOPIC_FIELDS})
        for topic in _records(state, "topics")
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


def _check_mastery_change(state: dict, topic: dict, target: int, now: datetime) -> None:
    current, topic_id = topic.get("mastery"), topic["topic_id"]
    if target > current:
        limit = mastery_limit(state, topic_id, now)
        if target > limit:
            raise Refused(f"mastery {target} is above the limit for {topic_id} ({limit})")
    elif target < current:
        failures = [
            item for item in _records(state, "evidences")
            if item.get("topic_id") == topic_id and item.get("autonomous") is True
            and item.get("result") != "correct" and _is_recent(item, now)
        ]
        if len(failures) < 2:
            raise Refused("lowering mastery needs two autonomous attempts that failed in the last 45 days")


def _link_session(state: dict, session: dict) -> None:
    """Write in the session the evidence and topics that the evidences themselves point to."""

    found = [item for item in _records(state, "evidences") if item.get("session_id") == session["session_id"]]
    session["evidence_ids"] = [item.get("evidence_id") for item in found]
    session["topic_ids"] = list(dict.fromkeys(item.get("topic_id") for item in found))
    if found:
        session.pop("no_evidence_reason", None)


def add_evidence(state: dict, facts: dict, now: datetime) -> tuple[dict, str]:
    """Record one attempt and everything that follows from it; return the new state and its ID."""

    topic_id, result, mastery = facts.get("topic"), facts.get("result"), facts.get("mastery")
    reasons = _one_of("--topic", topic_id, [item.get("topic_id") for item in _records(state, "topics")])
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
    for other in _records(updated, "evidences"):
        if all(other.get(field) == evidence.get(field) for field in IDENTITY_FIELDS):
            raise Refused(
                f"same evidence already recorded as {other.get('evidence_id')}; "
                "if this is another attempt, describe its own context"
            )

    updated["evidences"].append(evidence)
    topic = _find(updated, "topics", topic_id)
    if mastery != "keep" and mastery != topic.get("mastery"):
        _check_mastery_change(updated, topic, mastery, now)
        topic.update(mastery=mastery, status=STATUS_BY_MASTERY[mastery])
        topic.pop("legacy_mastery", None)
    topic["evidence_ids"].append(evidence["evidence_id"])
    if not topic.get("last_practice") or moment(topic["last_practice"]) < moment(evidence["recorded_at"]):
        topic["last_practice"] = evidence["recorded_at"]
    if facts.get("retention") is not None:
        topic["retention"] = facts["retention"]
    if session.get("status") not in OPEN_SESSION_STATUSES:
        _link_session(updated, session)
    return updated, evidence["evidence_id"]
