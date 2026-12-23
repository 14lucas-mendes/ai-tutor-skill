import copy
import unittest
from datetime import datetime, timedelta, timezone

from scripts.study_record import (
    Refused,
    accept_outside_edits,
    add_evidence,
    add_recall,
    close_session,
    mastery_limit,
    open_sessions,
    outside_edits,
    review_card,
    seal,
    start_session,
)
from scripts.validate_study import study_gaps, validate_state
from tests.test_validate_study import base_state, evidence


NOW = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)


def ev(kind, **fields):
    """An evidence of topic_a, autonomous and correct unless told otherwise."""

    ev.count += 1
    if (fields.get("help_step") or 0) > 2:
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
                [ev("feynman"), ev("application", context="c", **advanced),
                 ev("application", context="c", session_id="session_b")], 80),
            "an application is not repeated by a feynman of another session": (
                [ev("feynman"), ev("application", session_id="session_b", **advanced)], 80),
            "an application is not repeated by supporting evidence": (
                [ev("feynman"), ev("application", **advanced), ev("supporting", session_id="session_b")], 80),
            "repeated without a limit or self-correction": (
                [ev("feynman"), ev("application", transfer=True), ev("application", session_id="session_b")], 80),
            "repeated in two sessions and contexts": (
                [ev("feynman"), ev("application", **advanced), ev("application", session_id="session_b")], 100),
            "help step written as null": ([ev("application", help_step=None)], 40),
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

    def test_every_controlled_topic_field_is_sealed(self):
        for field, value in (
            ("mastery", 60), ("status", "mastered"), ("retention", "low"), ("last_practice", "2026-08-30"), ("evidence_ids", []),
        ):
            with self.subTest(field):
                state = self.sealed()
                state["topics"][0][field] = value

                self.assertEqual(["topic_a changed"], outside_edits(state))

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


FACTS = {
    "topic": "topic_a", "kind": "application", "result": "correct", "help_step": 0,
    "context": "média de notas", "mastery": "keep",
}


def open_state(*evidences, mastery=0):
    """A state with the closed session_a and session_b still open on lesson_a."""

    state = with_evidences(*evidences, mastery=mastery)
    state["sessions"][0].update(checkpoint="Parou no return", no_evidence_reason="Só teoria")
    state["sessions"].append({
        "session_id": "session_b", "status": "in_progress", "transitions": ["in_progress"],
        "lesson_ids": ["lesson_a"], "started_at": "2026-09-01T11:00:00Z", "ended_at": None,
        "checkpoint": None, "resumable": True,
    })
    state["lessons"][0]["session_ids"].append("session_b")
    return state


class AddEvidenceTests(unittest.TestCase):
    def refused(self, state, facts):
        with self.assertRaises(Refused) as caught:
            add_evidence(state, facts, NOW)
        return caught.exception.reasons

    def test_evidence_updates_everything_at_once(self):
        new, evidence_id = add_evidence(open_state(), FACTS | {"help_step": 3, "mastery": 40}, NOW)

        self.assertEqual({
            "evidence_id": evidence_id, "topic_id": "topic_a", "session_id": "session_b",
            "kind": "application", "autonomous": False, "help_step": 3, "transfer": False,
            "context": "média de notas", "recorded_at": "2026-09-01T12:00:00Z",
            "reference": {"type": "lesson", "id": "lesson_a"}, "result": "correct", "error": None,
        }, new["evidences"][-1])
        topic = new["topics"][0]
        self.assertEqual([evidence_id], topic["evidence_ids"])
        self.assertEqual((40, "in_progress", "2026-09-01T12:00:00Z", "unknown"), (
            topic["mastery"], topic["status"], topic["last_practice"], topic["retention"]))
        self.assertEqual([], validate_state(new))

    def test_optional_facts_are_recorded(self):
        new, _ = add_evidence(open_state(), FACTS | {
            "result": "partial", "error": "faltou o caso vazio", "transfer": True,
            "limit_or_self_correction": True, "help_note": "pedi autoconferência", "retention": "medium",
            "reference": "session_b",
        }, NOW)

        recorded = new["evidences"][-1]
        self.assertEqual("faltou o caso vazio", recorded["error"])
        self.assertIs(True, recorded["transfer"])
        self.assertIs(True, recorded["limit_or_self_correction"])
        self.assertEqual("pedi autoconferência", recorded["help_note"])
        self.assertEqual({"type": "session", "id": "session_b"}, recorded["reference"])
        self.assertEqual("medium", new["topics"][0]["retention"])
        self.assertEqual([], validate_state(new))

    def test_missing_facts_are_listed_together(self):
        self.assertEqual([
            "missing --topic", "missing --kind", "missing --result",
            "missing --help-step", "missing --context", "missing --mastery",
        ], self.refused(open_state(), {}))

    def test_invalid_values_are_listed_together(self):
        reasons = self.refused(open_state(), {
            "topic": "topic_z", "kind": "transfer", "result": ["ok"], "help_step": 7,
            "context": " ", "mastery": [50], "retention": "good", "transfer": "yes",
        })

        for text in ("topic_z", "--kind", "--result", "--help-step", "--context", "--mastery", "--retention", "--transfer"):
            self.assertTrue(any(text in reason for reason in reasons), (text, reasons))

    def test_error_is_required_unless_correct(self):
        for result in ("partial", "incorrect", "failed"):
            with self.subTest(result=result):
                self.assertEqual(
                    ["--error is required when the result is not correct"],
                    self.refused(open_state(), FACTS | {"result": result}),
                )

    def test_mastery_above_the_limit_is_refused(self):
        self.assertEqual(
            ["mastery 40 is above the limit for topic_a (20)"],
            self.refused(open_state(), FACTS | {"help_step": 5, "mastery": 40}),
        )

    def test_keep_leaves_mastery_and_legacy_mark_alone(self):
        for mastery in ("keep", 40):
            with self.subTest(mastery=mastery):
                state = open_state(mastery=40)
                state["topics"][0]["legacy_mastery"] = True

                new, _ = add_evidence(state, FACTS | {"help_step": 6, "mastery": mastery}, NOW)

                self.assertEqual(40, new["topics"][0]["mastery"])
                self.assertIs(True, new["topics"][0]["legacy_mastery"])

    def test_raising_removes_the_legacy_mark(self):
        state = open_state(mastery=20)
        state["topics"][0]["legacy_mastery"] = True

        new, _ = add_evidence(state, FACTS | {"mastery": 40}, NOW)

        self.assertNotIn("legacy_mastery", new["topics"][0])

    def test_lowering_needs_two_recent_autonomous_failures(self):
        failure = FACTS | {"result": "incorrect", "error": "trocou return por print", "mastery": 40}
        base = [ev("feynman"), ev("application")]
        self.assertEqual(
            ["lowering mastery needs two autonomous attempts that failed in the last 45 days"],
            self.refused(open_state(*base, mastery=60), failure),
        )

        earlier = ev("application", result="incorrect", error="x")
        new, _ = add_evidence(open_state(*base, earlier, mastery=60), failure, NOW)

        self.assertEqual(40, new["topics"][0]["mastery"])

    def test_repeated_evidence_is_refused(self):
        new, evidence_id = add_evidence(open_state(), FACTS, NOW)

        self.assertEqual(
            [f"same evidence already recorded as {evidence_id}; if this is another attempt, describe its own context"],
            self.refused(new, FACTS),
        )

    def test_repeated_evidence_can_still_change_mastery(self):
        first, _ = add_evidence(open_state(), FACTS | {"kind": "feynman"}, NOW)
        kept, evidence_id = add_evidence(first, FACTS, NOW)

        raised, same_id = add_evidence(kept, FACTS | {"mastery": 60}, NOW)

        self.assertEqual(evidence_id, same_id)
        self.assertEqual((2, 60, "in_progress"), (
            len(raised["evidences"]), raised["topics"][0]["mastery"], raised["topics"][0]["status"]))
        self.assertEqual(["mastery 80 is above the limit for topic_a (60)"], self.refused(kept, FACTS | {"mastery": 80}))
        self.assertIn("same evidence already recorded", self.refused(raised, FACTS | {"mastery": 60})[0])

    def test_lowering_below_80_reopens_the_completed_lesson(self):
        failed = ev("application", result="incorrect", error="x")
        state = open_state(ev("feynman"), ev("application", transfer=True), failed, mastery=80)
        state["lessons"][0]["status"] = "completed"

        new, _ = add_evidence(state, FACTS | {"result": "incorrect", "error": "y", "mastery": 60}, NOW)

        self.assertEqual((60, "in_progress"), (new["topics"][0]["mastery"], new["lessons"][0]["status"]))
        self.assertEqual([], validate_state(new))

    def test_records_that_were_already_broken_do_not_block(self):
        for field, value in (("last_practice", "ontem"), ("evidence_ids", None), ("mastery", None)):
            with self.subTest(field):
                state = open_state()
                state["topics"][0][field] = value

                new, evidence_id = add_evidence(state, FACTS, NOW)

                self.assertEqual([evidence_id], new["topics"][0]["evidence_ids"])
                self.assertEqual("2026-09-01T12:00:00Z", new["topics"][0]["last_practice"])

    def test_same_task_after_self_check_is_accepted(self):
        first, _ = add_evidence(open_state(), FACTS | {"result": "partial", "error": "faltou o caso vazio"}, NOW)
        second, _ = add_evidence(first, FACTS | {"help_note": "autoconferência"}, NOW)

        self.assertEqual(2, len(second["evidences"]))

    def test_needs_an_open_session_or_an_explicit_one(self):
        state = open_state()
        state["sessions"].pop()
        state["lessons"][0]["session_ids"].pop()

        self.assertEqual(["no open session; run start first, or name one with --session"], self.refused(state, FACTS))
        self.assertEqual(["unknown session: session_z"], self.refused(state, FACTS | {"session": "session_z"}))
        new, _ = add_evidence(state, FACTS | {"session": "session_a"}, NOW)
        self.assertEqual("session_a", new["evidences"][-1]["session_id"])

    def test_late_evidence_repairs_a_closed_session(self):
        state = open_state()
        state["topics"][0]["last_practice"] = "2026-08-31"

        new, evidence_id = add_evidence(state, FACTS | {"session": "session_a", "at": "2026-08-29"}, NOW)

        session = new["sessions"][0]
        self.assertEqual([evidence_id], session["evidence_ids"])
        self.assertEqual(["topic_a"], session["topic_ids"])
        self.assertNotIn("no_evidence_reason", session)
        self.assertEqual("2026-08-31", new["topics"][0]["last_practice"])
        self.assertEqual("2026-08-29", new["evidences"][-1]["recorded_at"])

    def test_future_or_invalid_date_is_refused(self):
        self.assertEqual(["--at is in the future: 2026-09-02"], self.refused(open_state(), FACTS | {"at": "2026-09-02"}))
        self.assertEqual(["--at must be an ISO date or date/time: ontem"], self.refused(open_state(), FACTS | {"at": "ontem"}))

    def test_reference_falls_back_to_the_session(self):
        state = open_state()
        state["sessions"][-1]["lesson_ids"] = []
        new, _ = add_evidence(state, FACTS, NOW)
        self.assertEqual({"type": "session", "id": "session_b"}, new["evidences"][-1]["reference"])

        self.assertEqual(["unknown reference: media_a"], self.refused(state, FACTS | {"reference": "media_a"}))

    def test_input_state_is_not_changed(self):
        state = open_state()
        before = copy.deepcopy(state)
        add_evidence(state, FACTS | {"mastery": 40}, NOW)

        self.assertEqual(before, state)


class AddRecallTests(unittest.TestCase):
    RECALL = {"topic": "topic_a", "prompt": "O que é return?", "outcome": "incorrect", "support_level": 0}

    def test_recall_can_change_retention_but_never_mastery(self):
        new, recall_id = add_recall(open_state(), self.RECALL | {"retention": "low"}, NOW)

        self.assertEqual((recall_id, "session_b"), (
            new["retrieval_attempts"][-1]["retrieval_id"], new["retrieval_attempts"][-1]["session_id"]))
        self.assertEqual(("low", 0, []), tuple(new["topics"][0][key] for key in ("retention", "mastery", "evidence_ids")))
        self.assertEqual([], validate_state(new))
        self.assertEqual("unknown", add_recall(open_state(), self.RECALL, NOW)[0]["topics"][0]["retention"])

    def test_invalid_recall_is_refused(self):
        for facts, message in (
            (self.RECALL | {"retention": "good"}, "--retention must be one of"),
            (self.RECALL | {"support_level": 6}, "--support-level must be one of"),
        ):
            with self.subTest(facts=facts), self.assertRaises(Refused) as caught:
                add_recall(open_state(), facts, NOW)
            self.assertIn(message, str(caught.exception))
        with self.assertRaises(Refused):
            add_recall(base_state(), self.RECALL, NOW)


class OpenSessionTests(unittest.TestCase):
    def test_latest_open_session_comes_first(self):
        state = open_state()
        state["sessions"].append(state["sessions"][1] | {"session_id": "session_c", "started_at": "2026-08-31"})

        self.assertEqual(["session_b", "session_c"], [item["session_id"] for item in open_sessions(state)])


class StartSessionTests(unittest.TestCase):
    def refused(self, state, facts):
        with self.assertRaises(Refused) as caught:
            start_session(state, facts, NOW)
        return caught.exception.reasons

    def interrupted_state(self, **fields):
        state = open_state()
        state["sessions"][1].update({
            "status": "interrupted", "transitions": ["in_progress", "interrupted"],
            "ended_at": "2026-09-01T11:30:00Z", "checkpoint": "c", "resumable": True,
        } | fields)
        return state

    def test_open_session_continues_unchanged(self):
        state = open_state()

        self.assertEqual((state, "session_b", "continued"), start_session(state, {"lesson": ["lesson_a"]}, NOW))

    def test_approach_is_recorded_on_an_open_session(self):
        new, session_id, action = start_session(open_state(), {"approach": "practice_first"}, NOW)

        self.assertEqual(("session_b", "continued"), (session_id, action))
        self.assertEqual("practice_first", new["sessions"][1]["teaching_approach"])
        back, _, _ = start_session(new, {"approach": "configured"}, NOW)
        self.assertNotIn("teaching_approach", back["sessions"][1])

    def test_approach_for_another_lesson_is_not_written_on_the_pending_session(self):
        facts = {"lesson": ["lesson_b"], "approach": "practice_first"}
        for state in (open_state(), self.interrupted_state()):
            with self.subTest(status=state["sessions"][1]["status"]):
                self.assertNotIn("teaching_approach", start_session(state, facts, NOW)[0]["sessions"][1])
        new, _, _ = start_session(open_state(), facts | {"lesson": ["lesson_a"]}, NOW)
        self.assertEqual("practice_first", new["sessions"][1]["teaching_approach"])

    def test_session_without_transitions_can_be_resumed(self):
        state = self.interrupted_state()
        del state["sessions"][1]["transitions"]

        new, _, _ = start_session(state, {}, NOW)

        self.assertEqual(["in_progress", "interrupted", "resumed"], new["sessions"][1]["transitions"])

    def test_interrupted_session_is_resumed(self):
        new, session_id, action = start_session(self.interrupted_state(), {}, NOW)

        session = new["sessions"][1]
        self.assertEqual(("session_b", "resumed"), (session_id, action))
        self.assertEqual(["in_progress", "interrupted", "resumed"], session["transitions"])
        self.assertEqual(("resumed", None, "c"), (session["status"], session["ended_at"], session["checkpoint"]))
        self.assertEqual([], validate_state(new))

    def test_latest_interrupted_session_is_resumed(self):
        state = self.interrupted_state()
        state["sessions"].append(state["sessions"][1] | {"session_id": "session_c", "started_at": "2026-08-31"})

        self.assertEqual("session_b", start_session(state, {}, NOW)[1])

    def test_not_resumable_session_is_left_alone(self):
        state = self.interrupted_state(resumable=False)

        new, session_id, action = start_session(state, {"lesson": ["lesson_a"]}, NOW)

        self.assertEqual("created", action)
        self.assertEqual(state["sessions"][1], new["sessions"][1])

    def test_new_session_links_both_sides(self):
        new, session_id, action = start_session(base_state(), {"lesson": ["lesson_a"]}, NOW)

        self.assertEqual("created", action)
        self.assertEqual({
            "session_id": session_id, "status": "in_progress", "transitions": ["in_progress"],
            "lesson_ids": ["lesson_a"], "started_at": "2026-09-01T12:00:00Z", "ended_at": None,
            "checkpoint": None, "resumable": True,
        }, new["sessions"][-1])
        self.assertEqual(["session_a", session_id], new["lessons"][0]["session_ids"])
        self.assertEqual("in_progress", new["lessons"][0]["status"])
        self.assertEqual([], validate_state(new))

    def test_only_a_planned_lesson_changes_status(self):
        state = base_state()
        state["lessons"][0]["status"] = "blocked"

        self.assertEqual("blocked", start_session(state, {"lesson": ["lesson_a"]}, NOW)[0]["lessons"][0]["status"])

    def test_new_session_needs_lesson_or_no_lesson(self):
        self.assertEqual(["missing --lesson, or --no-lesson for a review session"], self.refused(base_state(), {}))
        self.assertEqual(["unknown lesson: lesson_z"], self.refused(base_state(), {"lesson": ["lesson_a", "lesson_z"]}))
        self.assertEqual(
            ["--lesson and --no-lesson cannot be used together"],
            self.refused(base_state(), {"lesson": ["lesson_a"], "no_lesson": True}),
        )
        new, _, _ = start_session(base_state(), {"no_lesson": True}, NOW)
        self.assertEqual([], new["sessions"][-1]["lesson_ids"])

    def test_approach_is_copied_from_the_previous_session_of_the_lesson(self):
        state = base_state()
        state["sessions"][0]["teaching_approach"] = "practice_first"

        new, _, _ = start_session(state, {"lesson": ["lesson_a"]}, NOW)

        self.assertEqual("practice_first", new["sessions"][-1]["teaching_approach"])

    def test_configured_removes_the_copied_approach(self):
        state = base_state()
        state["sessions"][0]["teaching_approach"] = "practice_first"

        new, _, _ = start_session(state, {"lesson": ["lesson_a"], "approach": "configured"}, NOW)

        self.assertNotIn("teaching_approach", new["sessions"][-1])
        self.assertTrue(self.refused(state, {"lesson": ["lesson_a"], "approach": "fast"})[0].startswith("--approach"))

    def test_input_state_is_not_changed(self):
        state = base_state()
        start_session(state, {"lesson": ["lesson_a"]}, NOW)

        self.assertEqual(base_state(), state)


CLOSE = {"outcome": "completed", "checkpoint": "Teoria pronta", "next_step": "Escrever media()"}


class CloseSessionTests(unittest.TestCase):
    def refused(self, state, facts):
        with self.assertRaises(Refused) as caught:
            close_session(state, facts, NOW)
        return caught.exception.reasons

    def practiced(self, **facts):
        return add_evidence(open_state(), FACTS | facts, NOW)

    def test_close_lists_everything_missing(self):
        self.assertEqual([
            "missing --outcome", "missing --checkpoint", "missing --next-step",
            "no evidence in this session; record it or give --no-evidence \"<reason>\"",
        ], self.refused(open_state(), {"checkpoint": "  "}))

    def test_close_derives_evidence_and_topics(self):
        state, evidence_id = self.practiced(mastery=40)

        new, session_id = close_session(state, CLOSE | {"difficulty": "média", "file": ["media.py"]}, NOW)

        self.assertEqual("session_b", session_id)
        session = new["sessions"][1]
        expected = {
            "status": "completed", "transitions": ["in_progress", "completed"], "ended_at": "2026-09-01T12:00:00Z",
            "resumable": False, "checkpoint": "Teoria pronta", "next_step": "Escrever media()",
            "evidence_ids": [evidence_id], "topic_ids": ["topic_a"], "difficulty": "média", "files_changed": ["media.py"],
        }
        self.assertEqual(expected, {key: session.get(key) for key in expected})
        self.assertNotIn("no_evidence_reason", session)
        self.assertEqual(([], []), (validate_state(new), study_gaps(new)))

    def test_reason_replaces_missing_evidence(self):
        new, _ = close_session(open_state(), CLOSE | {"no_evidence": "Só teoria"}, NOW)

        self.assertEqual("Só teoria", new["sessions"][1]["no_evidence_reason"])
        self.assertEqual([], study_gaps(new))

    def test_no_evidence_is_refused_when_there_is_evidence(self):
        state, _ = self.practiced()

        self.assertEqual(
            ["this session has evidence; remove --no-evidence"],
            self.refused(state, CLOSE | {"no_evidence": "Só teoria"}),
        )

    def test_interrupted_is_resumable_and_completed_is_not(self):
        for outcome, resumable in (("interrupted", True), ("completed", False)):
            with self.subTest(outcome=outcome):
                new, _ = close_session(open_state(), CLOSE | {"outcome": outcome, "no_evidence": "Só teoria"}, NOW)

                self.assertEqual((outcome, resumable), (new["sessions"][1]["status"], new["sessions"][1]["resumable"]))

    def test_unfinished_lesson_becomes_next_focus(self):
        state, _ = self.practiced()

        self.assertEqual("lesson_a", close_session(state, CLOSE, NOW)[0]["next_focus"])
        self.assertEqual("topic_a", close_session(state, CLOSE | {"next_focus": "topic_a"}, NOW)[0]["next_focus"])
        self.assertEqual(["unknown --next-focus: lesson_z"], self.refused(state, CLOSE | {"next_focus": "lesson_z"}))

    def test_next_focus_is_required_without_an_unfinished_lesson(self):
        message = ["missing --next-focus: this session has no unfinished lesson"]
        state, _ = self.practiced()
        state["sessions"][1]["lesson_ids"] = []
        self.assertEqual(message, self.refused(state, CLOSE))

        done = open_state(ev("feynman"), ev("application", transfer=True, session_id="session_b"), mastery=80)
        self.assertEqual(message, self.refused(done, CLOSE | {"lesson_done": "lesson_a"}))
        new, _ = close_session(done, CLOSE | {"lesson_done": "lesson_a", "next_focus": "topic_a"}, NOW)
        self.assertEqual("completed", new["lessons"][0]["status"])
        self.assertEqual([], validate_state(new))

    def test_lesson_done_requires_mastery_80(self):
        state, _ = self.practiced()

        self.assertEqual(
            ["lesson_a needs mastery 80 to be completed (topic_a is at 0)"],
            self.refused(state, CLOSE | {"lesson_done": "lesson_a", "next_focus": "topic_a"}),
        )
        self.assertEqual(
            ["lesson is not part of this session: lesson_z"],
            self.refused(state, CLOSE | {"lesson_done": "lesson_z", "next_focus": "topic_a"}),
        )

    def test_only_an_open_session_can_be_closed(self):
        closed = base_state()
        self.assertEqual(["no open session to close"], self.refused(closed, CLOSE))
        self.assertEqual(["session is not open: session_a"], self.refused(open_state(), CLOSE | {"session": "session_a"}))
        self.assertEqual(["unknown session: session_z"], self.refused(open_state(), CLOSE | {"session": "session_z"}))

    def test_several_open_sessions_need_a_name(self):
        state = open_state()
        state["sessions"].append(copy.deepcopy(state["sessions"][1]) | {"session_id": "session_c", "started_at": "2026-08-31"})
        state["lessons"][0]["session_ids"].append("session_c")
        facts = CLOSE | {"no_evidence": "Só teoria"}

        self.assertEqual(
            ["more than one open session; name one with --session: session_b, session_c"], self.refused(state, facts))
        self.assertEqual("session_c", close_session(state, facts | {"session": "session_c"}, NOW)[1])

    def test_study_without_lessons_or_topics_can_close(self):
        state = base_state() | {"topics": [], "lessons": [], "sessions": []}
        state, _, _ = start_session(state, {"no_lesson": True}, NOW)

        new, _ = close_session(state, CLOSE | {"outcome": "interrupted", "no_evidence": "Só conversa"}, NOW)

        self.assertIsNone(new["next_focus"])

    def test_interrupt_resume_and_complete_leaves_no_gaps(self):
        state, _ = self.practiced(mastery=40)
        state, _ = close_session(state, CLOSE | {"outcome": "interrupted"}, NOW)
        state, _, action = start_session(state, {}, NOW)
        state, session_id = close_session(state, CLOSE | {"checkpoint": "Prática pronta"}, NOW)

        self.assertEqual("resumed", action)
        self.assertEqual(
            ["in_progress", "interrupted", "resumed", "completed"], state["sessions"][1]["transitions"])
        self.assertEqual("Prática pronta", state["sessions"][1]["checkpoint"])
        self.assertEqual(([], []), (validate_state(state), study_gaps(state)))


FIXED = {"mode": "fixed", "target_horizon_days": None}


def deck(**fields):
    return {"schema_version": 2, "study_id": "study_a", "revision": 0, "cards": [{
        "card_id": "card_a", "topic_id": None, "lesson_id": None, "source_ids": [], "front": "f", "back": "b",
        "created_at": "2026-08-01", "updated_at": "2026-08-01", "due_at": None, "difficulty": "medium",
        "spaced_repetition_step": 0, "interval_days": 0, "review_count": 0, "objective_correctness": None,
        "last_result": None, "confidence": None, "status": "new",
    } | fields]}


REVIEW = {"card": "card_a", "result": "correct", "confidence": 80}


class ReviewCardTests(unittest.TestCase):
    def refused(self, cards, facts, now=NOW):
        with self.assertRaises(Refused) as caught:
            review_card(cards, facts, FIXED, now)
        return caught.exception.reasons

    def test_review_schedules_the_card(self):
        cards = deck()

        new, card_id = review_card(cards, REVIEW, FIXED, NOW)

        expected = {
            "spaced_repetition_step": 1, "interval_days": 1, "review_count": 1, "last_result": "correct",
            "objective_correctness": True, "confidence": 80, "due_at": "2026-09-02T12:00:00Z", "status": "learning",
        }
        self.assertEqual("card_a", card_id)
        self.assertEqual(expected, {key: new["cards"][0][key] for key in expected})
        self.assertEqual(deck(), cards)

    def test_status_follows_the_interval_and_the_result(self):
        for before, result, after in (
            (("new", 0, 0), "incorrect", "learning"),
            (("learning", 1, 1), "correct", "learning"),
            (("learning", 2, 3), "correct", "review"),
            (("review", 3, 7), "partial", "review"),
            (("review", 4, 16), "failed", "learning"),
        ):
            with self.subTest(before=before, result=result):
                status, step, interval = before
                cards = deck(status=status, spaced_repetition_step=step, interval_days=interval)

                new, _ = review_card(cards, REVIEW | {"result": result}, FIXED, NOW)

                self.assertEqual(after, new["cards"][0]["status"])

    def test_a_shorter_adaptive_interval_keeps_the_card_in_review(self):
        cards = deck(status="review", spaced_repetition_step=3, interval_days=7)

        new, _ = review_card(cards, REVIEW | {"result": "partial"}, FIXED | {"mode": "adaptive"}, NOW)

        self.assertEqual((5, "review"), (new["cards"][0]["interval_days"], new["cards"][0]["status"]))

    def test_missing_facts_are_listed_together(self):
        self.assertEqual(["missing --card", "missing --result", "missing --confidence"], self.refused(deck(), {}))

    def test_invalid_facts_are_refused(self):
        self.assertEqual(["unknown card: card_z"], self.refused(deck(), REVIEW | {"card": "card_z"}))
        self.assertTrue(self.refused(deck(), REVIEW | {"result": "ok"})[0].startswith("--result must be one of"))
        for value in (101, -1, True, "alta"):
            with self.subTest(value=value):
                self.assertEqual(
                    [f"--confidence must be from 0 to 100, or none: {value}"],
                    self.refused(deck(), REVIEW | {"confidence": value}),
                )
        self.assertIsNone(review_card(deck(), REVIEW | {"confidence": "none"}, FIXED, NOW)[0]["cards"][0]["confidence"])

    def test_suspended_card_is_refused(self):
        self.assertEqual(["card is suspended: card_a"], self.refused(deck(status="suspended"), REVIEW))

    def test_malformed_schedule_names_the_card(self):
        self.assertEqual(
            ["card_a: spaced_repetition_step must be a non-negative integer"],
            self.refused(deck(spaced_repetition_step="2"), REVIEW),
        )
        for value in (None, "3", -1):
            with self.subTest(review_count=value):
                self.assertEqual(
                    ["card_a: review_count must be a non-negative integer"], self.refused(deck(review_count=value), REVIEW))

    def test_repeated_review_does_not_advance_twice(self):
        new, _ = review_card(deck(), REVIEW, FIXED, NOW)

        self.assertEqual(
            ["card_a was already reviewed as correct at 2026-09-01T12:00:00Z"],
            self.refused(new, REVIEW, NOW + timedelta(hours=11)),
        )
        for facts, later in ((REVIEW | {"result": "incorrect"}, 1), (REVIEW, 13)):
            with self.subTest(facts=facts):
                again, _ = review_card(new, facts, FIXED, NOW + timedelta(hours=later))
                self.assertEqual(2, again["cards"][0]["review_count"])

    def test_seal_covers_the_schedule_of_reviewed_cards(self):
        sealed = seal(review_card(deck(), REVIEW, FIXED, NOW)[0])
        for field, value in (
            ("due_at", "2026-12-01"), ("interval_days", 60), ("spaced_repetition_step", 6), ("review_count", 9),
            ("last_result", "partial"), ("objective_correctness", None), ("confidence", 1),
        ):
            with self.subTest(field):
                edited = copy.deepcopy(sealed)
                edited["cards"][0][field] = value
                self.assertEqual(["card_a changed"], outside_edits(edited))

    def test_seal_leaves_text_suspension_and_new_cards_free(self):
        sealed = seal(review_card(deck(), REVIEW, FIXED, NOW)[0])
        sealed["cards"][0].update(front="Outra pergunta", difficulty="hard", status="suspended", updated_at="2026-09-02")
        sealed["cards"].append(deck(card_id="card_b", due_at="2026-09-01")["cards"][0])

        self.assertEqual([], outside_edits(sealed))


if __name__ == "__main__":
    unittest.main()
