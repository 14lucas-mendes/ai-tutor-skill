"""Pure rules for recording study sessions and evidence.

Every function receives the content of ``state.json`` and returns a new one, or raises
:class:`Refused` with everything that is missing. Nothing here reads files or prints:
``scripts/tutor.py`` does that.
"""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timedelta, timezone

try:
    from scripts.validate_study import moment
except ModuleNotFoundError:  # direct import from the scripts directory
    from validate_study import moment


EVIDENCE_VALIDITY = timedelta(days=45)  # older evidence stays as history but does not raise mastery
MAX_HELP_STEP_FOR_40 = 4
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
