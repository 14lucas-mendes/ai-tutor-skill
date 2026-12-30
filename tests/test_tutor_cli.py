import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import tutor
from scripts.init_study import initialize_study
from scripts.validate_study import study_gaps, validate_study
from tests.test_study_record import deck
from tests.test_validate_study import CONFIG, ROOT


EVIDENCE = (
    "--topic", "topic_a", "--kind", "application", "--result", "correct",
    "--help-step", "0", "--context", "média", "--mastery", "keep",
)
CARD = ("--card", "card_a", "--result", "correct", "--confidence", "80")
CLOSE = ("--outcome", "completed", "--checkpoint", "Teoria pronta", "--next-step", "Escrever media()")


class TutorCliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.study = Path(folder.name) / "estudo"
        initialize_study(ROOT, self.study, CONFIG)
        self.path = self.study / ".ai-tutor" / "state.json"

        def add_lesson(state):
            state["topics"].append({
                "topic_id": "topic_a", "name": "Funções", "mastery": 0, "retention": "unknown",
                "status": "not_started", "last_practice": None, "evidence_ids": [],
            })
            for name in "ab":
                state["lessons"].append(
                    {"lesson_id": f"lesson_{name}", "topic_id": "topic_a", "status": "planned", "session_ids": []})
            state["updated_at"] = "2026-08-29"

        self.edit(add_lesson)

    def state(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def edit(self, change):
        """Change state.json by hand, as an agent that ignores the commands would."""

        state = self.state()
        change(state)
        self.path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")

    def add_card(self, **fields):
        path = self.study / ".ai-tutor" / "cards.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.pop("record_seal", None)
        payload["cards"] = deck(**({"topic_id": "topic_a"} | fields))["cards"]
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def run_cli(self, command, *options):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = tutor.main([command, str(self.study), *options])
        return code, output.getvalue()

    def run_process(self, command, *options):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "tutor.py"), command, str(self.study), *options],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual("", result.stderr)
        return result.returncode, result.stdout

    def start(self):
        code, output = self.run_cli("start", "--lesson", "lesson_a")
        self.assertEqual(0, code, output)

    def test_whole_session_leaves_a_clean_study(self):
        for command, *options in (
            ("start", "--lesson", "lesson_a"),
            ("recall", "--topic", "topic_a", "--prompt", "O que é return?", "--outcome", "partial", "--support-level", "1"),
            ("evidence", *EVIDENCE[:-1], "40"),
            ("close", *CLOSE),
            ("check",),
        ):
            code, output = self.run_process(command, *options)
            self.assertEqual(0, code, output)

        state = self.state()
        self.assertEqual([], validate_study(self.study))
        self.assertEqual([], study_gaps(state))
        self.assertEqual(4, state["revision"])
        self.assertEqual(40, state["topics"][0]["mastery"])
        self.assertEqual("O que é return?", state["retrieval_attempts"][0]["prompt"])
        self.assertNotEqual("2026-08-29", state["updated_at"])
        self.assertIn(state["sessions"][0]["session_id"], (self.study / "session-log.md").read_text(encoding="utf-8"))

    def test_refusal_leaves_the_file_byte_identical(self):
        self.start()
        before = self.path.read_bytes()

        for command in ("evidence", "recall", "close"):
            with self.subTest(command):
                code, output = self.run_cli(command)

                self.assertEqual(2, code)
                self.assertGreaterEqual(output.count("REFUSED: missing --"), 3)
                self.assertTrue(output.endswith("Nothing was saved.\n"), output)
        self.assertEqual(before, self.path.read_bytes())

    def test_fields_file_keeps_accents_backticks_and_bom(self):
        self.start()
        context = 'média com `return` e "aspas"\nem duas linhas'
        fields = self.study / "campos.json"
        fields.write_text(json.dumps({"context": context, "help-step": 3, "mastery": 40}, ensure_ascii=False), encoding="utf-8-sig")

        code, output = self.run_process(
            "evidence", "--topic", "topic_a", "--kind", "application", "--result", "correct", "--fields", str(fields))

        self.assertEqual(0, code, output)
        self.assertEqual((context, 3), (self.state()["evidences"][0]["context"], self.state()["evidences"][0]["help_step"]))

    def test_command_line_wins_over_fields(self):
        self.start()
        fields = self.study / "campos.json"
        fields.write_text(json.dumps({"context": "do arquivo", "error": "do arquivo"}), encoding="utf-8")

        self.assertEqual(0, self.run_cli("evidence", *EVIDENCE, "--fields", str(fields))[0])
        self.assertEqual("média", self.state()["evidences"][0]["context"])
        self.assertEqual("do arquivo", self.state()["evidences"][0]["error"])

    def test_bad_fields_are_refused(self):
        fields = self.study / "campos.json"
        for content, message in (
            ({"contexto": "x"}, "unknown field: contexto"),
            ({"context": 3}, "--context must be text: 3"),
            ({"transfer": "sim"}, "--transfer must be true or false: sim"),
            ([], "--fields must hold a JSON object"),
        ):
            with self.subTest(content=content):
                fields.write_text(json.dumps(content), encoding="utf-8")
                code, output = self.run_cli("evidence", *EVIDENCE[:-4], "--fields", str(fields))

                self.assertEqual(2, code)
                self.assertIn(message, output)

    def test_text_where_a_number_belongs_is_refused(self):
        self.start()
        code, output = self.run_cli("evidence", *EVIDENCE[:6], "--help-step", "nenhum", "--context", "c", "--mastery", "alta")

        self.assertEqual(2, code)
        self.assertIn("--help-step must be one of", output)
        self.assertIn("--mastery must be one of", output)

    def test_outside_edit_blocks_writing_until_accepted(self):
        self.start()
        self.edit(lambda state: state["topics"][0].update(mastery=20, status="in_progress", legacy_mastery=True))

        code, output = self.run_cli("evidence", *EVIDENCE)
        self.assertEqual(2, code)
        self.assertIn("topic_a added", output)
        code, output = self.run_cli("check")
        self.assertEqual(1, code)
        self.assertIn("OUTSIDE EDIT: topic_a added", output)
        self.assertIn("WARNING: records were edited outside", self.run_cli("start")[1])

        self.assertEqual(2, self.run_cli("check", "--accept", " ")[0])
        self.assertEqual(0, self.run_cli("check", "--accept", "Conflito do Git")[0])
        self.assertEqual("Conflito do Git", self.state()["outside_edits"][0]["reason"])
        self.assertEqual(0, self.run_cli("evidence", *EVIDENCE)[0])

    def test_check_does_not_write(self):
        self.start()
        before = self.path.read_bytes()
        self.run_cli("check")

        self.assertEqual(before, self.path.read_bytes())

    def test_start_shows_where_to_continue(self):
        self.start()
        self.run_cli("close", "--outcome", "interrupted", *CLOSE[2:], "--no-evidence", "Só teoria")
        cards = self.study / ".ai-tutor" / "cards.json"
        payload = json.loads(cards.read_text(encoding="utf-8"))
        payload["cards"] = [
            {"card_id": "card_due", "due_at": "2026-08-30", "status": "review"},
            {"card_id": "card_later", "due_at": "2999-01-01", "status": "review"},
            {"card_id": "card_new", "due_at": None, "status": "new"},
            {"card_id": "card_off", "due_at": "2026-08-30", "status": "suspended"},
        ]
        cards.write_text(json.dumps(payload), encoding="utf-8")
        self.edit(lambda state: state["weak_points"].append({"weak_point_id": "weak_a", "status": "active"}))

        code, output = self.run_cli("start")

        self.assertEqual(0, code, output)
        for line in (
            "resumed\n", "LESSONS: lesson_a\n", "CHECKPOINT: Teoria pronta\n", "NEXT STEP: Escrever media()\n",
            "DUE CARDS: 1 (card_due)\n", "ACTIVE WEAK POINTS: 1 (weak_a)\n", "GAPS: 0\n",
        ):
            self.assertIn(line, output)

    def test_new_session_shows_the_last_checkpoint(self):
        self.start()
        self.run_cli("close", *CLOSE, "--no-evidence", "Só teoria")

        code, output = self.run_cli("start", "--lesson", "lesson_a")

        self.assertEqual(0, code, output)
        self.assertIn(" created\n", output)
        self.assertIn("NEXT STEP: Escrever media()\n", output)

    def test_new_session_shows_the_lesson_to_warm_up_with(self):
        code, output = self.run_cli("start", "--lesson", "lesson_a")
        self.assertEqual(0, code, output)
        self.assertIn("WARM-UP: none\n", output)

        code, output = self.run_cli("start")
        self.assertIn(" continued\n", output)
        self.assertNotIn("WARM-UP", output)

        self.run_cli("close", *CLOSE, "--no-evidence", "Só teoria")
        code, output = self.run_cli("start", "--lesson", "lesson_b")
        self.assertEqual(0, code, output)
        self.assertIn("WARM-UP: lesson_a\n", output)

    def test_warm_up_skips_sessions_without_a_lesson(self):
        self.start()
        self.run_cli("close", *CLOSE, "--no-evidence", "Só teoria")
        self.run_cli("start", "--no-lesson")
        self.run_cli("close", *CLOSE, "--no-evidence", "Só revisão", "--next-focus", "lesson_b")

        self.assertIn("WARM-UP: lesson_a\n", self.run_cli("start", "--lesson", "lesson_b")[1])

    def test_resumed_session_has_no_warm_up(self):
        self.start()
        self.run_cli("close", "--outcome", "interrupted", *CLOSE[2:], "--no-evidence", "Faltou tempo")

        output = self.run_cli("start")[1]

        self.assertIn(" resumed\n", output)
        self.assertNotIn("WARM-UP", output)

    def test_warm_up_uses_the_latest_session_and_its_last_lesson(self):
        self.start()
        self.run_cli("close", *CLOSE, "--no-evidence", "Só teoria")

        def older(state):
            state["sessions"][0]["lesson_ids"] = ["lesson_a", "lesson_b"]
            state["lessons"][1]["session_ids"].append(state["sessions"][0]["session_id"])
            state["sessions"].append(copy.deepcopy(state["sessions"][0]) | {
                "session_id": "session_old", "lesson_ids": ["lesson_a"], "started_at": "2026-08-01"})
            state["lessons"][0]["session_ids"].append("session_old")
            state.pop("record_seal", None)

        self.edit(older)

        self.assertIn("WARM-UP: lesson_b\n", self.run_cli("start", "--lesson", "lesson_a")[1])

    def test_start_warns_about_another_lesson_and_other_open_sessions(self):
        self.start()

        def second(state):
            session = copy.deepcopy(state["sessions"][0]) | {"session_id": "session_old", "started_at": "2026-08-01"}
            state["sessions"].append(session)
            state["lessons"][0]["session_ids"].append("session_old")

        self.edit(second)
        before = self.path.read_bytes()

        code, output = self.run_cli("start", "--lesson", "lesson_b")

        self.assertEqual(0, code, output)
        self.assertIn("WARNING: lesson_b is not in this session; close it before starting another lesson\n", output)
        self.assertIn("WARNING: other open sessions: session_old", output)
        self.assertEqual(before, self.path.read_bytes())

    def test_approach_can_change_during_the_session(self):
        self.start()

        self.assertEqual(0, self.run_cli("start", "--approach", "practice_first")[0])
        self.assertEqual("practice_first", self.state()["sessions"][0]["teaching_approach"])

    def test_existing_errors_warn_but_do_not_block(self):
        self.start()
        self.edit(lambda state: state["weak_points"].append({"weak_point_id": "weak_a", "status": "active"}))

        code, output = self.run_cli("evidence", *EVIDENCE)

        self.assertEqual(0, code, output)
        self.assertIn("WARNING: weak_points[0] missing field: cause", output)
        self.assertEqual(1, len(self.state()["evidences"]))

    def test_broken_records_never_fail_after_saving(self):
        self.edit(lambda state: state.pop("weak_points"))
        self.edit(lambda state: state["sessions"].append("x"))
        self.edit(lambda state: state["topics"][0].update(mastery=None))

        code, output = self.run_cli("start", "--lesson", "lesson_a")
        self.assertEqual(0, code, output)
        code, output = self.run_cli("evidence", *EVIDENCE)
        self.assertEqual(0, code, output)
        self.assertIn("MASTERY: topic_a at None, evidence supports up to 40\n", output)

    def test_new_error_is_refused(self):
        self.start()
        before = self.path.read_bytes()

        def broken(state, facts, now):
            return state | {"next_focus": 3}, "evidence_x"

        with mock.patch.object(tutor, "add_evidence", broken):
            code, output = self.run_cli("evidence", *EVIDENCE)

        self.assertEqual(2, code)
        self.assertIn("REFUSED: next_focus must be a string, object, or null", output)
        self.assertEqual(before, self.path.read_bytes())

    def test_leftover_lock_is_reported_and_kept(self):
        lock = self.path.with_name("state.json.lock")
        lock.write_text("pid=1\n", encoding="utf-8")

        with mock.patch.object(tutor, "LOCK_TIMEOUT", 0.05):
            code, output = self.run_cli("start", "--lesson", "lesson_a")

        self.assertEqual(1, code)
        self.assertIn("ERROR: ", output)
        self.assertIn(str(lock), output)
        self.assertTrue(lock.is_file())

    def test_not_a_study_and_broken_json_are_clean_errors(self):
        self.path.write_text("{", encoding="utf-8")
        for command in ("start", "evidence", "close", "check"):
            with self.subTest(command):
                code, output = self.run_cli(command)
                self.assertEqual(1, code)
                self.assertIn(f"ERROR: {self.path} is not valid JSON", output)

        self.study = self.study / "outra"
        code, output = self.run_cli("start", "--lesson", "lesson_a")
        self.assertEqual(1, code)
        self.assertIn("ERROR: not a study: ", output)

    def test_malformed_record_is_a_clean_error(self):
        self.edit(lambda state: state["lessons"][0].update(session_ids=None))
        before = self.path.read_bytes()

        code, output = self.run_cli("start", "--lesson", "lesson_a")

        self.assertEqual(1, code)
        self.assertIn("malformed record", output)
        self.assertEqual(before, self.path.read_bytes())

    def test_hand_written_session_log_is_preserved(self):
        self.start()
        log = self.study / "session-log.md"
        log.write_text("# Meu diário\n", encoding="utf-8")

        code, output = self.run_cli("close", *CLOSE, "--no-evidence", "Só teoria")

        self.assertEqual(0, code, output)
        self.assertEqual("# Meu diário\n", log.read_text(encoding="utf-8"))
        self.assertIn("SKIPPED: session-log.md", output)

    def test_card_review_is_saved_without_a_session(self):
        path = self.add_card()
        before = self.path.read_bytes()

        code, output = self.run_process("card", *CARD)

        payload = json.loads(path.read_text(encoding="utf-8"))
        card = payload["cards"][0]
        self.assertEqual(0, code, output)
        self.assertEqual((1, 1, "learning"), (payload["revision"], card["review_count"], card["status"]))
        self.assertIn(f"CARD: card_a saved, step 1, next review {card['due_at']}\n", output)
        self.assertIn(card["due_at"], (self.study / "flashcards.md").read_text(encoding="utf-8"))
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual([], validate_study(self.study))

    def test_card_uses_the_spacing_policy_of_the_study(self):
        path = self.add_card(status="review", spaced_repetition_step=3, interval_days=7)
        config = self.study / ".ai-tutor" / "study-config.json"
        payload = json.loads(config.read_text(encoding="utf-8"))
        for policy, days in (({"mode": "adaptive", "target_horizon_days": 9}, 9), (None, 16)):
            with self.subTest(policy=policy):
                self.add_card(status="review", spaced_repetition_step=3, interval_days=7)
                payload["spacing_policy"] = policy
                if policy is None:
                    del payload["spacing_policy"]
                config.write_text(json.dumps(payload), encoding="utf-8")

                code, output = self.run_cli("card", *CARD)

                self.assertEqual(0, code, output)
                self.assertEqual(days, json.loads(path.read_text(encoding="utf-8"))["cards"][0]["interval_days"])

    def test_card_review_only_mentions_its_own_readable_file(self):
        self.add_card()
        for name in ("flashcards.md", "session-log.md"):
            (self.study / name).write_text("# À mão\n", encoding="utf-8")

        output = self.run_cli("card", *CARD)[1]

        self.assertIn("SKIPPED: flashcards.md is maintained by hand", output)
        self.assertNotIn("session-log.md", output)

    def test_card_refusal_leaves_the_file_byte_identical(self):
        path = self.add_card()
        self.run_cli("card", *CARD)
        before = path.read_bytes()

        code, output = self.run_cli("card", *CARD)

        self.assertEqual(2, code)
        self.assertIn("REFUSED: card_a was already reviewed as correct", output)
        self.assertEqual(before, path.read_bytes())

    def test_card_edited_outside_blocks_only_the_cards(self):
        path = self.add_card()
        self.run_cli("card", *CARD)
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["cards"][0]["due_at"] = "2026-01-01"
        path.write_text(json.dumps(payload), encoding="utf-8")

        code, output = self.run_cli("card", "--card", "card_a", "--result", "incorrect", "--confidence", "none")
        self.assertEqual(2, code)
        self.assertIn("card_a changed", output)
        self.assertIn("WARNING: records were edited outside these commands; run check: card_a changed", self.run_cli("start", "--lesson", "lesson_a")[1])
        code, output = self.run_cli("check")
        self.assertEqual(1, code)
        self.assertIn("OUTSIDE EDIT: card_a changed", output)

        code, output = self.run_cli("check", "--accept", "Conflito do Git")
        self.assertEqual(0, code, output)
        self.assertIn("ACCEPTED: card_a changed", output)
        self.assertEqual("Conflito do Git", json.loads(path.read_text(encoding="utf-8"))["outside_edits"][0]["reason"])
        self.assertNotIn("outside_edits", self.state())

    def test_accept_covers_both_files_at_once(self):
        path = self.add_card()
        self.run_cli("card", *CARD)
        self.start()
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["cards"][0]["due_at"] = "2026-01-01"
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.edit(lambda state: state["sessions"][0].update(checkpoint="à mão"))

        self.assertEqual(2, self.run_cli("check", "--accept", " ")[0])
        code, output = self.run_cli("check", "--accept", "Conflito do Git")

        self.assertEqual(0, code, output)
        self.assertEqual(2, output.count("ACCEPTED: "))

    def test_accept_without_an_outside_edit_is_refused(self):
        self.assertEqual(2, self.run_cli("check", "--accept", "motivo")[0])

    def test_existing_card_errors_warn_but_do_not_block(self):
        self.add_card(topic_id="topic_a", difficulty="impossível")

        code, output = self.run_cli("card", *CARD)

        self.assertEqual(0, code, output)
        self.assertIn("WARNING: invalid card difficulty: card_a", output)

    def test_check_with_only_gaps_exits_zero(self):
        self.start()
        self.run_cli("close", *CLOSE, "--no-evidence", "Só teoria")
        self.edit(lambda state: state.update(next_focus=None))

        code, output = self.run_cli("check")

        self.assertEqual(0, code, output)
        self.assertIn("WARNING: next_focus is empty after completed sessions", output)
        self.assertIn("CHECK: PASS", output)

    def test_check_reports_validation_errors(self):
        self.edit(lambda state: state.update(next_focus=3))

        code, output = self.run_cli("check")

        self.assertEqual(1, code)
        self.assertIn("ERROR: next_focus must be", output)

    def test_evidence_shows_mastery_and_limit(self):
        self.start()

        self.assertIn("MASTERY: topic_a at 0, evidence supports up to 40\n", self.run_cli("evidence", *EVIDENCE)[1])
        output = self.run_cli("evidence", *EVIDENCE[:-3], "outra tarefa", "--mastery", "40")[1]
        self.assertIn("MASTERY: topic_a at 40\n", output)

    def test_help_explains_every_option(self):
        self.enterContext(mock.patch.dict(os.environ, COLUMNS="400"))  # argparse breaks lines at hyphens
        for command, options in tutor.OPTIONS.items():
            output = io.StringIO()
            with self.subTest(command), contextlib.redirect_stdout(output), self.assertRaises(SystemExit):
                tutor.main([command, "--help"])
            text = " ".join(output.getvalue().split())
            for name in options:
                self.assertIn(tutor.HELP[name], text)

    def test_repeated_evidence_only_changes_mastery(self):
        self.start()
        self.run_cli("evidence", *EVIDENCE)

        code, output = self.run_cli("evidence", *EVIDENCE[:-1], "40")

        self.assertEqual(0, code, output)
        self.assertIn("was already saved; only the topic changed\n", output)
        self.assertEqual(1, len(self.state()["evidences"]))

    def test_reopened_lesson_is_reported(self):
        self.start()
        for kind, *extra in (("feynman",), ("application", "--transfer", "--mastery", "80")):
            self.run_cli("evidence", *EVIDENCE[:-2], "--mastery", "keep", "--kind", kind, *extra)
        self.edit(lambda state: state["lessons"][0].update(status="completed"))
        failure = ("--topic", "topic_a", "--kind", "application", "--result", "incorrect", "--error", "x", "--help-step", "0")
        self.run_cli("evidence", *failure, "--context", "um", "--mastery", "keep")

        code, output = self.run_cli("evidence", *failure, "--context", "dois", "--mastery", "60")

        self.assertEqual(0, code, output)
        self.assertIn("REOPENED: lesson_a\n", output)

    def test_fields_in_another_encoding_say_so(self):
        fields = self.study / "campos.json"
        fields.write_text(json.dumps({"context": "média"}, ensure_ascii=False), encoding="utf-16")

        code, output = self.run_cli("evidence", "--fields", str(fields))

        self.assertEqual(1, code)
        self.assertIn(f"ERROR: {fields} is not UTF-8", output)

    def test_line_endings_changed_by_git_are_not_an_outside_edit(self):
        self.start()
        self.path.write_bytes(self.path.read_bytes().replace(os.linesep.encode(), b"\n").replace(b"\n", b"\r\n"))

        self.assertEqual(0, self.run_cli("check")[0])


if __name__ == "__main__":
    unittest.main()
