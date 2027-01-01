#!/usr/bin/env python3
"""Check that recorded mastery never exceeds the learning-contract ceiling.

The oracle in this file is written from references/learning-contract.md.
It calls the real mastery_limit, add_evidence, and validate_state functions.
"""

from __future__ import annotations

import argparse
import copy
import itertools
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.study_record import Refused, add_evidence, mastery_limit  # noqa: E402
from scripts.validate_study import STATUS_BY_MASTERY, validate_state  # noqa: E402

NOW = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)
TOPIC = "topic_a"
LEVELS = (0, 20, 40, 60, 80, 100)
FINDING_40 = "validate_state accepts mastery 40 when every attempt is capped at 20"
FINDING_100 = "validate_state accepts mastery 100 without a repeated autonomous application"


def parse_when(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def help_step_of(item: dict) -> int:
    value = item.get("help_step")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return 0


def recent_evidences(evidences: list[dict], topic_id: str, now: datetime, *, expire: bool) -> list[dict]:
    found: list[dict] = []
    for item in evidences:
        if not isinstance(item, dict) or item.get("topic_id") != topic_id:
            continue
        if expire:
            try:
                if now - parse_when(item["recorded_at"]) > timedelta(days=45):
                    continue
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
        found.append(item)
    return found


def counts_toward_60(item: dict) -> bool:
    if item.get("result") != "correct" or item.get("autonomous") is not True:
        return False
    if "help_step" in item and help_step_of(item) > 2:
        return False
    return True


def contract_ceiling(
    evidences: list[dict],
    topic_id: str,
    now: datetime,
    *,
    expire: bool,
) -> int:
    """Highest mastery the learning contract allows for this evidence."""

    items = recent_evidences(evidences, topic_id, now, expire=expire)
    if not items:
        return 0
    if not any(
        item.get("result") in ("correct", "partial") and help_step_of(item) <= 4
        for item in items
    ):
        return 20
    valid = [item for item in items if counts_toward_60(item)]
    kinds = {item.get("kind") for item in valid}
    if "feynman" not in kinds or "application" not in kinds:
        return 40
    applications = [item for item in valid if item.get("kind") == "application"]
    if not any(item.get("transfer") is True for item in applications):
        return 60
    sessions = {item.get("session_id") for item in applications}
    contexts = {item.get("context") for item in applications}
    repeated = len(sessions) >= 2 and len(contexts) >= 2
    advanced = any(item.get("limit_or_self_correction") is True for item in valid)
    return 100 if repeated and advanced else 80


def make_evidence(
    evidence_id: str,
    kind: str,
    *,
    result: str = "correct",
    help_step: int | None = 0,
    autonomous: bool | None = None,
    transfer: bool = False,
    limit: bool = False,
    session_id: str = "session_a",
    context: str = "ctx_a",
    recorded_at: str | None = None,
    topic_id: str = TOPIC,
) -> dict:
    if autonomous is None:
        autonomous = True if help_step is None else help_step <= 2
    item = {
        "evidence_id": evidence_id,
        "topic_id": topic_id,
        "session_id": session_id,
        "kind": kind,
        "autonomous": autonomous,
        "transfer": transfer,
        "context": context,
        "recorded_at": recorded_at or NOW.isoformat(),
        "reference": {"type": "lesson", "id": "lesson_a"},
        "result": result,
        "error": None if result == "correct" else "gap",
    }
    if help_step is not None:
        item["help_step"] = help_step
    if limit:
        item["limit_or_self_correction"] = True
    return item


def study_state(evidences: list[dict], mastery: int) -> dict:
    sessions = [{
        "session_id": "session_a",
        "status": "completed",
        "transitions": ["in_progress", "completed"],
        "lesson_ids": ["lesson_a"],
        "started_at": "2026-08-29T12:00:00Z",
        "ended_at": "2026-08-29T13:00:00Z",
        "checkpoint": "stopped",
        "next_step": "continue",
        "resumable": False,
    }]
    lesson_sessions = ["session_a"]
    if any(item.get("session_id") == "session_b" for item in evidences):
        sessions.append({
            "session_id": "session_b",
            "status": "completed",
            "transitions": ["in_progress", "completed"],
            "lesson_ids": ["lesson_a"],
            "started_at": "2026-08-30T12:00:00Z",
            "ended_at": "2026-08-30T13:00:00Z",
            "checkpoint": "stopped",
            "next_step": "continue",
            "resumable": False,
        })
        lesson_sessions.append("session_b")
    evidence_ids = [item["evidence_id"] for item in evidences if item.get("topic_id") == TOPIC]
    last_practice = evidences[-1]["recorded_at"] if evidences else None
    return {
        "schema_version": 2,
        "study_id": "study_a",
        "revision": 1,
        "updated_at": "2026-09-01T12:00:00Z",
        "topics": [{
            "topic_id": TOPIC,
            "name": "Consistency",
            "mastery": mastery,
            "retention": "unknown",
            "status": STATUS_BY_MASTERY[mastery],
            "last_practice": last_practice,
            "evidence_ids": evidence_ids,
        }],
        "evidences": evidences,
        "sessions": sessions,
        "lessons": [{
            "lesson_id": "lesson_a",
            "topic_id": TOPIC,
            "status": "planned",
            "session_ids": lesson_sessions,
        }],
        "weak_points": [],
        "projects": [],
        "next_focus": None,
    }


def open_state(evidences: list[dict], mastery: int) -> dict:
    state = study_state(evidences, mastery)
    state["sessions"].append({
        "session_id": "session_open",
        "status": "in_progress",
        "transitions": ["in_progress"],
        "lesson_ids": ["lesson_a"],
        "started_at": "2026-09-01T11:00:00Z",
        "ended_at": None,
        "checkpoint": None,
        "resumable": True,
    })
    state["lessons"][0]["session_ids"].append("session_open")
    return state


def describe(evidences: list[dict]) -> str:
    parts = []
    for item in evidences:
        parts.append(
            "{kind} {result} help={help} auto={auto} transfer={transfer} "
            "limit={limit} {session} {context} at={when}".format(
                kind=item.get("kind"),
                result=item.get("result"),
                help=item.get("help_step", "missing"),
                auto=item.get("autonomous"),
                transfer=item.get("transfer"),
                limit=item.get("limit_or_self_correction", False),
                session=item.get("session_id"),
                context=item.get("context"),
                when=item.get("recorded_at"),
            )
        )
    return " | ".join(parts)


def stamp(days: int = 0, seconds: int = 0) -> str:
    return (NOW - timedelta(days=days, seconds=seconds)).isoformat()


def check_limit(evidences: list[dict], failures: list[str]) -> None:
    state = {"evidences": evidences}
    got = mastery_limit(state, TOPIC, NOW)
    expected = contract_ceiling(evidences, TOPIC, NOW, expire=True)
    if got != expected:
        failures.append(
            "mastery_limit returned {got}, contract ceiling is {expected}: {desc}".format(
                got=got, expected=expected, desc=describe(evidences)
            )
        )
    other = mastery_limit(state, "topic_b", NOW)
    if other != 0:
        failures.append(
            "mastery_limit counted another topic as {other}: {desc}".format(
                other=other, desc=describe(evidences)
            )
        )


def mastery_errors(errors: list[str]) -> list[str]:
    return [error for error in errors if "mastery" in error]


def check_validator(evidences: list[dict], findings: list[str], failures: list[str]) -> None:
    ceiling = contract_ceiling(evidences, TOPIC, NOW, expire=False)
    for mastery in LEVELS:
        if mastery <= ceiling:
            continue
        state = study_state(evidences, mastery)
        errors = validate_state(state)
        other = [error for error in errors if "mastery" not in error]
        if other:
            failures.append(
                "checker built an invalid state for mastery {mastery}: {errors}".format(
                    mastery=mastery, errors=other
                )
            )
            return
        if mastery_errors(errors):
            continue
        if mastery in (20, 40) and ceiling < 40 and mastery == 40:
            findings.append(
                "{title}: {desc}".format(title=FINDING_40, desc=describe(evidences))
            )
        elif mastery >= 60:
            findings.append(
                "{title}: stored {mastery}, contract ceiling {ceiling}: {desc}".format(
                    title=FINDING_100 if mastery == 100 else
                    "validate_state accepts mastery {mastery} above the contract ceiling".format(
                        mastery=mastery
                    ),
                    mastery=mastery,
                    ceiling=ceiling,
                    desc=describe(evidences),
                )
            )
        else:
            findings.append(
                "validate_state accepts mastery {mastery} above ceiling {ceiling}: {desc}".format(
                    mastery=mastery, ceiling=ceiling, desc=describe(evidences)
                )
            )


def enumerate_one() -> list[list[dict]]:
    rows = []
    ages = (stamp(0), stamp(45), stamp(45, 1), stamp(46))
    for index, combo in enumerate(itertools.product(
        ("feynman", "application", "supporting", "transfer"),
        ("correct", "partial", "incorrect", "failed"),
        (0, 1, 2, 3, 4, 5, 6, None),
        (False, True),
        (False, True),
        ages,
        ("session_a", "session_b"),
        ("ctx_a", "ctx_b"),
    )):
        kind, result, help_step, transfer, limit, recorded_at, session_id, context = combo
        rows.append([make_evidence(
            f"evidence_{index}", kind, result=result, help_step=help_step,
            transfer=transfer, limit=limit, session_id=session_id, context=context,
            recorded_at=recorded_at,
        )])
        if help_step is None:
            rows.append([make_evidence(
                f"evidence_{index}_guided", kind, result=result, help_step=None,
                autonomous=False, transfer=transfer, limit=limit, session_id=session_id,
                context=context, recorded_at=recorded_at,
            )])
    return rows


def alphabet_two() -> list[tuple]:
    return list(itertools.product(
        ("feynman", "application", "supporting"),
        ("correct", "partial", "incorrect"),
        (0, 3, 5, None),
        (False, True),
        (False, True),
        (stamp(0), stamp(46)),
        ("session_a", "session_b"),
        ("ctx_a", "ctx_b"),
    ))


def build_combo(index: int, combo: tuple) -> dict:
    kind, result, help_step, transfer, limit, recorded_at, session_id, context = combo
    autonomous = None if help_step is not None else True
    return make_evidence(
        f"evidence_{index}", kind, result=result, help_step=help_step,
        autonomous=autonomous, transfer=transfer, limit=limit,
        session_id=session_id, context=context, recorded_at=recorded_at,
    )


def enumerate_three() -> list[list[dict]]:
    alphabet = list(itertools.product(
        ("feynman", "application"),
        ("correct", "incorrect"),
        (0, 5),
        (False, True),
        ("session_a", "session_b"),
        ("ctx_a", "ctx_b"),
    ))
    rows = []
    for a, b, c in itertools.product(alphabet, repeat=3):
        evidences = []
        for index, spec in enumerate((a, b, c), start=1):
            kind, result, help_step, transfer, session_id, context = spec
            evidences.append(make_evidence(
                f"evidence_{index}", kind, result=result, help_step=help_step,
                transfer=transfer, session_id=session_id, context=context,
            ))
        rows.append(evidences)
    # 100 asks for a repeated application; vary the third record around that shape.
    base = [
        make_evidence("evidence_f", "feynman", context="ctx_a", limit=True),
        make_evidence("evidence_a", "application", transfer=True, context="ctx_b"),
    ]
    for spec in itertools.product(
        ("feynman", "application", "supporting"),
        ("correct", "incorrect"),
        (0, 5),
        (False, True),
        (False, True),
        ("session_a", "session_b"),
        ("ctx_a", "ctx_b", "ctx_c"),
    ):
        kind, result, help_step, transfer, limit, session_id, context = spec
        third = make_evidence(
            "evidence_3", kind, result=result, help_step=help_step,
            transfer=transfer, limit=limit, session_id=session_id, context=context,
        )
        rows.append(base + [third])
    return rows


def check_add_evidence(failures: list[str]) -> None:
    cases = [
        ([], "application", 0, False, 20),
        ([], "application", 5, False, 40),
        ([make_evidence("evidence_f", "feynman")], "application", 0, False, 80),
        ([
            make_evidence("evidence_f", "feynman"),
            make_evidence("evidence_a", "application"),
        ], "application", 0, True, 100),
    ]
    for prior, kind, help_step, transfer, asked in cases:
        state = open_state(copy.deepcopy(prior), 0 if not prior else contract_ceiling(prior, TOPIC, NOW, expire=True))
        if prior:
            state["topics"][0]["mastery"] = contract_ceiling(prior, TOPIC, NOW, expire=True)
            state["topics"][0]["status"] = STATUS_BY_MASTERY[state["topics"][0]["mastery"]]
            state["topics"][0]["evidence_ids"] = [item["evidence_id"] for item in prior]
            state["topics"][0]["last_practice"] = NOW.isoformat()
        facts = {
            "topic": TOPIC,
            "kind": kind,
            "result": "correct",
            "help_step": help_step,
            "context": "raise-check",
            "mastery": asked,
            "transfer": transfer,
        }
        try:
            updated, _ = add_evidence(state, facts, NOW)
        except Refused as exc:
            ceiling = contract_ceiling(
                prior + [make_evidence(
                    "evidence_new", kind, help_step=help_step, transfer=transfer, context="raise-check",
                    session_id="session_open",
                )],
                TOPIC,
                NOW,
                expire=True,
            )
            if asked <= ceiling:
                failures.append(
                    "add_evidence refused mastery {asked} that the contract allows ({ceiling}): {reasons}".format(
                        asked=asked, ceiling=ceiling, reasons=exc.reasons
                    )
                )
            continue
        stored = updated["topics"][0]["mastery"]
        ceiling = contract_ceiling(updated["evidences"], TOPIC, NOW, expire=True)
        if stored > ceiling:
            failures.append(
                "add_evidence stored mastery {stored} above contract ceiling {ceiling}".format(
                    stored=stored, ceiling=ceiling
                )
            )
        if asked > ceiling:
            failures.append(
                "add_evidence accepted mastery {asked} above contract ceiling {ceiling}".format(
                    asked=asked, ceiling=ceiling
                )
            )


def unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        key = item.split(": ", 1)[0]
        if key in seen:
            continue
        seen.add(key)
        ordered.append(item)
    return ordered


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)

    limit_failures: list[str] = []
    write_failures: list[str] = []
    validator_failures: list[str] = []
    findings: list[str] = []

    one = enumerate_one()
    for evidences in one:
        check_limit(evidences, limit_failures)
        check_validator(evidences, findings, validator_failures)

    two_alphabet = alphabet_two()
    two_count = 0
    for left, right in itertools.product(two_alphabet, repeat=2):
        evidences = [build_combo(1, left), build_combo(2, right)]
        check_limit(evidences, limit_failures)
        two_count += 1

    three = enumerate_three()
    for evidences in three:
        check_limit(evidences, limit_failures)
        check_validator(evidences, findings, validator_failures)

    # Validator covering set for two records, smaller than the mastery_limit product.
    validator_two = list(itertools.product(
        ("feynman", "application", "supporting"),
        ("correct", "incorrect"),
        (0, 5),
        (False, True),
        (False, True),
        ("session_a", "session_b"),
        ("ctx_a", "ctx_b"),
    ))
    validator_two_count = 0
    for left, right in itertools.product(validator_two, repeat=2):
        evidences = []
        for index, spec in enumerate((left, right), start=1):
            kind, result, help_step, transfer, limit, session_id, context = spec
            evidences.append(make_evidence(
                f"evidence_{index}", kind, result=result, help_step=help_step,
                transfer=transfer, limit=limit, session_id=session_id, context=context,
            ))
        check_validator(evidences, findings, validator_failures)
        validator_two_count += 1

    check_add_evidence(write_failures)

    print("checked mastery_limit on {one} one-record, {two} two-record, {three} three-record states".format(
        one=len(one), two=two_count, three=len(three)
    ))
    print("checked validate_state on {one} one-record, {two} two-record, {three} three-record states".format(
        one=len(one), two=validator_two_count, three=len(three)
    ))

    unexpected = limit_failures + write_failures + validator_failures
    standing = unique(findings)
    if unexpected:
        print("UNEXPECTED: {count}".format(count=len(unexpected)))
        for item in unexpected[:20]:
            print("  " + item)
    if standing:
        print("FINDINGS: {count} distinct".format(count=len(standing)))
        for item in standing:
            print("  " + item)
        extras = len(findings) - len(standing)
        if extras:
            print("  ({extras} further states hit the same findings)".format(extras=extras))
    if unexpected or standing:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
