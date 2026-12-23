import copy
import unittest
from datetime import datetime, timedelta, timezone

from scripts.study_record import (
    Refused,
    accept_outside_edits,
    mastery_limit,
    outside_edits,
    seal,
)
from scripts.validate_study import validate_state
from tests.test_validate_study import base_state, evidence


NOW = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)


def ev(kind, **fields):
    """An evidence of topic_a, autonomous and correct unless told otherwise."""

    ev.count += 1
    if fields.get("help_step", 0) > 2:
        fields.setdefault("autonomous", False)
    return evidence(f"evidence_{ev.count}", kind) | fields


ev.count = 0


def with_evidences(*evidences, mastery=0):
    state = base_state()
    state["evidences"] = list(evidences)
    status = "not_started" if mastery == 0 else "mastered" if mastery >= 80 else "in_progress"
    state["topics"][0].update(
        mastery=mastery, status=status, evidence_ids=[item["evidence_id"] for item in evidences],
        last_practice="2026-08-29" if evidences else None,
    )
    return state


class MasteryLimitTests(unittest.TestCase):
    def test_limit_follows_the_mastery_table(self):
        advanced = {"transfer": True, "limit_or_self_correction": True}
        cases = {
            "none": ([], 0),
            "help step 6": ([ev("application", help_step=6)], 20),
            "help step 5": ([ev("application", help_step=5)], 20),
            "help step 4": ([ev("application", help_step=4)], 40),
            "incorrect alone": ([ev("application", help_step=0, result="incorrect")], 20),
            "failed alone": ([ev("application", help_step=0, result="failed")], 20),
            "partial alone": ([ev("application", help_step=0, result="partial")], 40),
            "guided, recorded before help_step": ([ev("application", autonomous=False)], 40),
            "feynman only": ([ev("feynman", help_step=0)], 40),
            "supporting does not replace application": ([ev("feynman"), ev("supporting")], 40),
            "guided application": ([ev("feynman"), ev("application", help_step=3)], 40),
            "feynman and application": ([ev("feynman"), ev("application")], 60),
            "transfer": ([ev("feynman"), ev("application", transfer=True)], 80),
            "transfer of a feynman does not count": ([ev("feynman", transfer=True), ev("application")], 60),
            "one session is not enough for 100": ([ev("feynman"), ev("application", **advanced)], 80),
            "one context is not enough for 100": (
                [ev("feynman", context="c"), ev("application", context="c", session_id="session_b", **advanced)], 80),
            "two sessions and contexts": (
                [ev("feynman"), ev("application", session_id="session_b", **advanced)], 100),
        }
        for name, (evidences, limit) in cases.items():
            with self.subTest(name):
                self.assertEqual(limit, mastery_limit(with_evidences(*evidences), "topic_a", NOW))

    def test_evidence_older_than_45_days_does_not_raise(self):
        for days, limit in ((46, 40), (45, 60)):
            with self.subTest(days=days):
                old = ev("feynman", recorded_at=(NOW - timedelta(days=days)).isoformat())
                state = with_evidences(old, ev("application", recorded_at=NOW.isoformat()))

                self.assertEqual(limit, mastery_limit(state, "topic_a", NOW))

    def test_evidence_of_another_topic_does_not_count(self):
        state = with_evidences(ev("feynman"), ev("application"))
        state["topics"].append(copy.deepcopy(state["topics"][0]) | {"topic_id": "topic_b", "evidence_ids": []})

        self.assertEqual(0, mastery_limit(state, "topic_b", NOW))


    def test_malformed_evidence_is_ignored(self):
        broken = ev("application")
        del broken["recorded_at"]
        partly = {"evidence_id": "evidence_p", "topic_id": "topic_a", "recorded_at": "2026-08-30"}

        self.assertEqual(20, mastery_limit(with_evidences(broken, partly), "topic_a", NOW))


class SealTests(unittest.TestCase):
    def sealed(self):
        return seal(with_evidences(ev("application", evidence_id="evidence_x"), mastery=40))

    def test_a_study_without_a_seal_has_no_outside_edits(self):
        self.assertEqual([], outside_edits(base_state()))

    def test_seal_ignores_what_is_still_edited_by_hand(self):
        state = self.sealed()
        state["lessons"].append({"lesson_id": "lesson_b", "topic_id": "topic_a", "status": "planned", "session_ids": []})
        state["topics"].append({
            "topic_id": "topic_b", "name": "New", "mastery": 0, "retention": "unknown",
            "status": "not_started", "last_practice": None, "evidence_ids": [],
        })
        state["weak_points"].append({"weak_point_id": "weak_a"})
        state["topics"][0]["name"] = "Renamed"
        state["sessions"][0]["practice_strategy"] = {"mode": "blocked"}
        state["sessions"][0] = dict(reversed(state["sessions"][0].items()))

        self.assertEqual([], outside_edits(state))

    def test_outside_edits_name_each_changed_record(self):
        state = self.sealed()
        state["topics"][0]["mastery"] = 60
        state["sessions"].append(copy.deepcopy(state["sessions"][0]) | {"session_id": "session_b"})
        state["evidences"] = []

        self.assertEqual(["evidence_x removed", "session_b added", "topic_a changed"], outside_edits(state))

    def test_mastery_written_by_hand_on_a_new_topic_is_an_outside_edit(self):
        state = seal(base_state())
        state["topics"][0].update(mastery=20, status="in_progress")

        self.assertEqual(["topic_a added"], outside_edits(state))

    def test_sealing_does_not_change_the_input(self):
        state = base_state()
        seal(state)

        self.assertEqual(base_state(), state)

    def test_accepting_an_edit_records_the_reason(self):
        state = self.sealed()
        state["topics"][0]["mastery"] = 60

        accepted = accept_outside_edits(state, " Conflito do Git resolvido ", NOW)

        self.assertEqual([], outside_edits(accepted))
        self.assertEqual({
            "accepted_at": "2026-09-01T12:00:00Z",
            "reason": "Conflito do Git resolvido",
            "records": ["topic_a changed"],
        }, accepted["outside_edits"][-1])

    def test_accepting_needs_a_reason_and_an_edit(self):
        state = self.sealed()
        with self.assertRaises(Refused):
            accept_outside_edits(state, "motivo", NOW)
        state["topics"][0]["mastery"] = 60
        with self.assertRaises(Refused):
            accept_outside_edits(state, " ", NOW)


if __name__ == "__main__":
    unittest.main()
