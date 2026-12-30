import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.init_study import initialize_study
from scripts.validate_study import validate_study


ROOT = Path(__file__).resolve().parents[1]
VALID_CONFIG = {
    "topic": "Sistemas distribuídos",
    "goal": "Projetar serviços resilientes",
    "deadline": None,
    "weekly_hours": 6,
    "preferred_times": ["noite"],
    "initial_level": "iniciante",
    "language": "pt-BR",
    "accessibility": [],
    "source_policy": {"prefer_primary": True, "prefer_pt_br": True},
}


class InitializeStudyTests(unittest.TestCase):
    def test_initializes_path_with_spaces_without_fake_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "meu estudo"
            created = initialize_study(ROOT, study, VALID_CONFIG)
            self.assertIn((study / ".ai-tutor" / "state.json").resolve(), created)
            state = json.loads((study / ".ai-tutor" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(2, state["schema_version"])
            self.assertEqual([], state["topics"])
            self.assertEqual([], state["sessions"])
            self.assertNotIn("exemplo_topico", json.dumps(state))
            for name in ("cards.json", "sources.json"):
                payload = json.loads((study / ".ai-tutor" / name).read_text(encoding="utf-8"))
                self.assertEqual(2, payload["schema_version"])
                self.assertEqual(state["study_id"], payload["study_id"])
                self.assertEqual([], payload[name.removesuffix(".json")])

    def test_persists_every_setup_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            config = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            for key, value in VALID_CONFIG.items():
                self.assertEqual(value, config[key])

    def test_quick_setup_defaults_are_accepted(self):
        template = json.loads((ROOT / "assets" / "templates" / "study-config.json").read_text(encoding="utf-8"))
        answers = {
            "topic": "Docker",
            "goal": "Entender contêineres e publicar uma API pequena",
            "weekly_hours": 3,
            "language": "pt-BR",
        }
        defaults = {
            "deadline": None,
            "preferred_times": [],
            "initial_level": "unknown",
            "accessibility": [],
            "source_policy": template["source_policy"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, answers | defaults)
            config = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual({"approach": "theory_first"}, config["teaching_policy"])
            self.assertIs(False, config["course_policy"]["video"])
            self.assertEqual("unknown", config["initial_level"])
            self.assertEqual([], validate_study(study))

    def test_defaults_spacing_policy_to_fixed(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            config = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual({"mode": "fixed", "target_horizon_days": None}, config["spacing_policy"])

    def test_persists_explicit_adaptive_spacing_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "adaptive study"
            config = dict(VALID_CONFIG)
            config["spacing_policy"] = {"mode": "adaptive", "target_horizon_days": 30}
            initialize_study(ROOT, study, config)
            persisted = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["spacing_policy"], persisted["spacing_policy"])

    def test_defaults_teaching_policy_to_theory_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            config = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual({"approach": "theory_first"}, config["teaching_policy"])

    def test_persists_explicit_practice_first_teaching_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "practice study"
            config = dict(VALID_CONFIG)
            config["teaching_policy"] = {"approach": "practice_first"}
            initialize_study(ROOT, study, config)
            persisted = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual({"approach": "practice_first"}, persisted["teaching_policy"])

    def test_every_study_has_a_course_without_video_unless_chosen(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            config = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual({"path": "curso", "video": False}, config["course_policy"])

    def test_persists_the_learners_choice_of_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "video study"
            config = dict(VALID_CONFIG)
            config["course_policy"] = {"path": "curso", "video": True}
            initialize_study(ROOT, study, config)
            persisted = json.loads((study / ".ai-tutor" / "study-config.json").read_text(encoding="utf-8"))
            self.assertEqual({"path": "curso", "video": True}, persisted["course_policy"])

    def test_rejects_invalid_course_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            for value in ({"path": "../x"}, {"path": "curso", "video": "sim"}, {"mode": "summary"}, {"video": True}, "curso"):
                with self.subTest(value=value):
                    config = dict(VALID_CONFIG)
                    config["course_policy"] = value
                    with self.assertRaises(ValueError):
                        initialize_study(ROOT, Path(tmp) / "invalid course", config)

    def test_refuses_to_overwrite_existing_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            with self.assertRaises(FileExistsError):
                initialize_study(ROOT, study, VALID_CONFIG)

    def test_preserves_existing_markdown_projections(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            study.mkdir()
            originals = {
                "curriculum.md": "# Existing curriculum\n",
                "session-log.md": "# Existing sessions\n",
                "flashcards.md": "# Existing cards\n",
            }
            for name, content in originals.items():
                (study / name).write_text(content, encoding="utf-8")

            initialize_study(ROOT, study, VALID_CONFIG)

            for name, content in originals.items():
                self.assertEqual(content, (study / name).read_text(encoding="utf-8"))

    def test_creates_migrations_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            self.assertTrue((study / ".ai-tutor" / "migrations").is_dir())

    def test_force_cannot_overwrite_existing_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            initialize_study(ROOT, study, VALID_CONFIG)
            with self.assertRaises(FileExistsError):
                initialize_study(ROOT, study, VALID_CONFIG, force=True)

    def test_conflicting_projection_fails_before_creating_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            study.mkdir()
            (study / "curriculum.md").mkdir()
            with self.assertRaises(FileExistsError):
                initialize_study(ROOT, study, VALID_CONFIG)
            self.assertFalse((study / ".ai-tutor").exists())

    def test_conflicting_study_directory_fails_before_creating_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            study.mkdir()
            lessons = study / "lessons"
            lessons.write_text("preserve me", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                initialize_study(ROOT, study, VALID_CONFIG)

            self.assertFalse((study / ".ai-tutor").exists())
            self.assertEqual("preserve me", lessons.read_text(encoding="utf-8"))

    def test_invalid_packaged_template_fails_before_creating_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            temporary = Path(tmp)
            skill = temporary / "skill"
            shutil.copytree(ROOT / "assets", skill / "assets")
            (skill / "assets" / "templates" / "state.json").write_text(
                "{broken",
                encoding="utf-8",
            )
            study = temporary / "study"

            with self.assertRaises(json.JSONDecodeError):
                initialize_study(skill, study, VALID_CONFIG)

            self.assertFalse((study / ".ai-tutor").exists())

    def test_rejects_non_object_or_boolean_setup_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key, value in (("topic", None), ("goal", 4), ("weekly_hours", True)):
                with self.subTest(key=key):
                    config = dict(VALID_CONFIG)
                    config[key] = value
                    with self.assertRaises(ValueError):
                        initialize_study(ROOT, Path(tmp) / key, config)

    def test_rejects_invalid_spacing_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = dict(VALID_CONFIG)
            config["spacing_policy"] = {"mode": "unknown", "target_horizon_days": 0}
            with self.assertRaises(ValueError):
                initialize_study(ROOT, Path(tmp) / "invalid spacing", config)

    def test_rejects_invalid_teaching_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            for value in ({"approach": "lecture_only"}, {}, "theory_first", {"approach": ["theory_first"]}):
                with self.subTest(value=value):
                    config = dict(VALID_CONFIG)
                    config["teaching_policy"] = value
                    with self.assertRaises(ValueError):
                        initialize_study(ROOT, Path(tmp) / "invalid teaching", config)


if __name__ == "__main__":
    unittest.main()
