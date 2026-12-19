import json
import tempfile
import unittest
from pathlib import Path

from scripts.course_check import check_course, course_path_error
from scripts.init_study import initialize_study


ROOT = Path(__file__).resolve().parents[1]
CONFIG = {
    "topic": "Python",
    "goal": "Aprender",
    "deadline": None,
    "weekly_hours": 2,
    "preferred_times": ["flexível"],
    "initial_level": "básico",
    "language": "pt-BR",
    "accessibility": [],
    "source_policy": {},
}

GOOD_PAGE = """# Aula 1: decompor

> origem: `lesson_a` · situação: `completed` · tempo sugerido: 2 h

## Exercícios

Cada evidência tem `evidence_id` e `topic_id`, com dados fictícios como `evidence_x1`.

<details><summary>Gabarito</summary>

resposta

</details>

Veja a [Aula 2](02.md).
"""


STUDYING_PAGE = """# Aula 1: decompor

> origem: `lesson_a` · situação: `studying` · tempo sugerido: 2 h

## Teoria

Uma explicação com dados fictícios.

Veja a [Aula 2](02.md).
"""


class CourseCheckTests(unittest.TestCase):
    def make_study(self, tmp, *, policy={"path": "curso"}, lesson_status="completed"):
        study = Path(tmp) / "study"
        initialize_study(ROOT, study, CONFIG)
        metadata = study / ".ai-tutor"
        config_path = metadata / "study-config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if policy is None:
            config.pop("course_policy", None)  # a study created before the course became the default
        else:
            config["course_policy"] = policy
        config_path.write_text(json.dumps(config), encoding="utf-8")
        state_path = metadata / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["lessons"] = [
            {"lesson_id": "lesson_a", "status": lesson_status},
            {"lesson_id": "lesson_b", "status": "completed"},
        ]
        state["evidences"] = [{"evidence_id": "evidence_real_01"}]
        state["sessions"] = [{"session_id": "session_2026-11-20-real"}]
        state["weak_points"] = [{"weak_point_id": "weak_real_01"}]
        state["diagnostics"] = [
            {"diagnostic_id": "diagnostic_real_01", "observations": [{"observation_id": "observation_real_01"}]}
        ]
        state_path.write_text(json.dumps(state), encoding="utf-8")
        course = study / "curso"
        course.mkdir()
        (course / "README.md").write_text("# Curso\n\n[Aula 1](01.md)\n", encoding="utf-8")
        (course / "01.md").write_text(GOOD_PAGE, encoding="utf-8")
        (course / "02.md").write_text(GOOD_PAGE.replace("`lesson_a`", "`lesson_b`"), encoding="utf-8")
        return study

    def test_valid_course_passes_and_field_names_are_not_private(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors, notice = check_course(self.make_study(tmp))
            self.assertEqual([], errors)
            self.assertIsNone(notice)

    def test_without_course_policy_there_is_nothing_to_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors, notice = check_course(self.make_study(tmp, policy=None))
            self.assertEqual([], errors)
            self.assertIn("no course_policy", notice)

    def test_completed_page_needs_a_completed_lesson(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors, _ = check_course(self.make_study(tmp, lesson_status="in_progress"))
            self.assertTrue(any("01.md: marked completed but its source lesson is not: lesson_a" in error for error in errors), errors)

    def test_studying_page_follows_a_lesson_in_progress_without_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp, lesson_status="in_progress")
            (study / "curso" / "01.md").write_text(STUDYING_PAGE, encoding="utf-8")
            self.assertEqual(([], None), check_course(study))

    def test_studying_page_must_be_closed_when_the_lesson_completes(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            (study / "curso" / "01.md").write_text(STUDYING_PAGE, encoding="utf-8")
            errors, _ = check_course(study)
            self.assertTrue(any("01.md: source lesson is completed but the page is still studying" in e for e in errors), errors)

    def test_planned_lesson_has_no_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp, lesson_status="planned")
            (study / "curso" / "01.md").write_text(STUDYING_PAGE, encoding="utf-8")
            errors, _ = check_course(study)
            self.assertTrue(any("01.md: source lesson has no theory yet: lesson_a (planned)" in e for e in errors), errors)

    def test_new_study_without_course_folder_only_gets_a_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, CONFIG)
            errors, notice = check_course(study)
            self.assertEqual([], errors)
            self.assertIn("no lesson has theory yet", notice)

    def test_missing_course_folder_fails_once_a_lesson_has_theory(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp, lesson_status="in_progress")
            for page in (study / "curso").iterdir():
                page.unlink()
            (study / "curso").rmdir()
            errors, _ = check_course(study)
            self.assertEqual(["course folder not found: curso"], errors)

    def test_blocked_lesson_keeps_its_studying_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp, lesson_status="blocked")
            (study / "curso" / "01.md").write_text(STUDYING_PAGE, encoding="utf-8")
            self.assertEqual(([], None), check_course(study))

    def test_blocked_lesson_cannot_have_a_completed_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors, _ = check_course(self.make_study(tmp, lesson_status="blocked"))
            self.assertTrue(any("01.md: marked completed but its source lesson is not: lesson_a (blocked)" in e for e in errors), errors)

    def test_archived_lesson_keeps_its_page_in_either_status(self):
        for page in (STUDYING_PAGE, GOOD_PAGE):
            with self.subTest(page=page.split("situação: ")[1][:11]), tempfile.TemporaryDirectory() as tmp:
                study = self.make_study(tmp, lesson_status="archived")
                (study / "curso" / "01.md").write_text(page, encoding="utf-8")
                self.assertEqual(([], None), check_course(study))

    def test_page_needs_a_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            (study / "curso" / "01.md").write_text(GOOD_PAGE.replace(" · situação: `completed`", ""), encoding="utf-8")
            errors, _ = check_course(study)
            self.assertTrue(any("01.md: no status (`studying` or `completed`)" in e for e in errors), errors)

    def test_the_course_cannot_be_turned_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors, _ = check_course(self.make_study(tmp, policy={"mode": "summary"}))
            self.assertTrue(any("course_policy" in error for error in errors), errors)

    def test_page_without_source_lesson_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            (study / "curso" / "01.md").write_text(GOOD_PAGE.replace("`lesson_a`", "a lição 15"), encoding="utf-8")
            errors, _ = check_course(study)
            self.assertTrue(any("01.md: no source lesson ID" in error for error in errors), errors)

    def test_real_study_ids_are_rejected_everywhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            page = GOOD_PAGE + "\nVer evidence_real_01 e session_2026-11-20-real.\n"
            (study / "curso" / "01.md").write_text(page, encoding="utf-8")
            (study / "curso" / "README.md").write_text("# Curso\n\nobservation_real_01\n", encoding="utf-8")
            errors, _ = check_course(study)
            joined = "\n".join(errors)
            self.assertIn("evidence_real_01", joined)
            self.assertIn("session_2026-11-20-real", joined)
            self.assertIn("README.md: contains a private study ID: observation_real_01", joined)

    def test_details_blocks_must_be_balanced(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            (study / "curso" / "01.md").write_text(GOOD_PAGE.replace("</details>", ""), encoding="utf-8")
            errors, _ = check_course(study)
            self.assertTrue(any("01.md: unbalanced <details>" in error for error in errors), errors)

    def test_completed_page_publishes_exercises_without_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            page = (
                "# Aula 2\n\n> origem: `lesson_b` · situação: `completed`\n\n## Exercícios\n\n"
                "1. Escreva `soma_pares(numeros)`. Confira com os [testes](02/test_exercicio_1.py).\n"
            )
            (study / "curso" / "02.md").write_text(page, encoding="utf-8")
            (study / "curso" / "02").mkdir()
            (study / "curso" / "02" / "test_exercicio_1.py").write_text("def test_soma():\n    pass\n", encoding="utf-8")
            self.assertEqual(([], None), check_course(study))

    def test_exercise_test_files_cannot_carry_private_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            (study / "curso" / "02").mkdir()
            (study / "curso" / "02" / "test_exercicio_1.py").write_text("# feito em session_2026-11-20-real\n", encoding="utf-8")
            errors, _ = check_course(study)
            self.assertIn("02/test_exercicio_1.py: contains a private study ID: session_2026-11-20-real", errors)

    def test_broken_relative_link_fails_and_external_links_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = self.make_study(tmp)
            page = GOOD_PAGE + "\n[externo](https://example.com) [âncora](#x) [falta](03.md#parte)\n"
            (study / "curso" / "01.md").write_text(page, encoding="utf-8")
            errors, _ = check_course(study)
            self.assertEqual(["01.md: broken link: 03.md#parte"], errors)

    def test_course_path_must_be_relative_and_inside_the_study(self):
        for value, valid in (
            ("curso", True),
            ("docs/curso", True),
            ("", False),
            ("../curso", False),
            ("/tmp/curso", False),
            ("C:\\curso", False),
            (".ai-tutor/curso", False),
            (["curso"], False),
        ):
            with self.subTest(value=value):
                self.assertEqual(valid, course_path_error(value) is None)


if __name__ == "__main__":
    unittest.main()
