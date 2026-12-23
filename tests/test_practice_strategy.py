import unittest

from scripts.practice_strategy import choose_practice_strategy
from scripts.validate_study import validate_state
from tests.test_validate_study import base_state, evidence


BOTH = ["topic_a", "topic_b"]


def study(*, mastery=60, **changes):
    """A state with two topics, each backed by its own evidence; ``changes`` edits topic_a's application."""

    state = base_state()
    state["topics"], state["evidences"] = [], []
    for topic_id in BOTH:
        items = [evidence(f"evidence_{topic_id}_{kind}", kind) for kind in ("feynman", "application")]
        for item in items:
            item["topic_id"] = topic_id
        state["evidences"] += items
        state["topics"].append({
            "topic_id": topic_id, "name": topic_id, "mastery": mastery, "retention": "medium",
            "status": "in_progress", "last_practice": "2026-08-29",
            "evidence_ids": [item["evidence_id"] for item in items],
        })
    state["evidences"][1].update(changes)
    return state


def weak_point(**changes):
    return {
        "weak_point_id": "weak_a", "topic_id": "topic_a", "category": "conceptual", "cause": "confunde os laços",
        "supporting_evidence_ids": [], "entered_at": "2026-08-29", "exit_condition": "duas corretas",
        "status": "active", **changes,
    }


class PracticeStrategyTests(unittest.TestCase):
    def test_valid_state_with_independent_applications_is_interleaved(self):
        state = study()
        self.assertEqual([], validate_state(state))

        strategy = choose_practice_strategy(state, BOTH)

        self.assertEqual("interleaved", strategy["mode"], strategy["reason"])
        self.assertEqual(BOTH, strategy["topic_ids"])
        self.assertFalse(strategy["topic_label_visible"])

    def test_immature_topic_forces_blocked_practice(self):
        strategy = choose_practice_strategy(study(mastery=20), BOTH)

        self.assertEqual("blocked", strategy["mode"])
        self.assertTrue(strategy["topic_label_visible"])
        self.assertIn("mastery", strategy["reason"])

    def test_only_autonomous_correct_applications_count(self):
        for changes in ({"autonomous": False}, {"result": "partial"}, {"kind": "supporting"}):
            with self.subTest(changes=changes):
                strategy = choose_practice_strategy(study(mastery=40, **changes), BOTH)
                self.assertEqual("blocked", strategy["mode"])
                self.assertIn("application", strategy["reason"])

    def test_active_prerequisite_weak_point_blocks_interleaving(self):
        state = study()
        state["weak_points"] = [weak_point(is_prerequisite=True)]
        self.assertEqual([], validate_state(state))

        strategy = choose_practice_strategy(state, BOTH)

        self.assertEqual("blocked", strategy["mode"])
        self.assertIn("prerequisite", strategy["reason"])

    def test_resolved_or_ordinary_weak_point_does_not_block(self):
        for changes in ({}, {"is_prerequisite": True, "status": "resolved"}):
            with self.subTest(changes=changes):
                state = study()
                state["weak_points"] = [weak_point(**changes)]
                self.assertEqual("interleaved", choose_practice_strategy(state, BOTH)["mode"])

    def test_one_topic_never_interleaves(self):
        strategy = choose_practice_strategy(study(), ["topic_a"])

        self.assertEqual("blocked", strategy["mode"])
        self.assertEqual(["topic_a"], strategy["topic_ids"])

    def test_unknown_required_topic_is_safe_blocked_fallback(self):
        strategy = choose_practice_strategy(study(), ["topic_missing", "topic_a"])

        self.assertEqual("blocked", strategy["mode"])
        self.assertIn("unknown", strategy["reason"])

    def test_validator_rejects_a_non_boolean_prerequisite_flag(self):
        state = study()
        state["weak_points"] = [weak_point(is_prerequisite="yes")]
        self.assertIn("weak point is_prerequisite must be boolean: weak_a", validate_state(state))


if __name__ == "__main__":
    unittest.main()
