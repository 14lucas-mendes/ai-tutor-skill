import copy
import json
import unittest
from pathlib import Path

from scripts.editorial_scenes import needs_remotion
from scripts.video_lesson import validate_video_script
from tests.test_video_lesson import SCRIPT as OLD_SCRIPT


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "video" / "editorial.json"


def editorial() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def scene(script: dict, kind: str) -> dict:
    return next(s for s in script["scenes"] if s["type"] == kind)


class EditorialValidationTests(unittest.TestCase):
    def test_fixture_script_is_valid(self):
        self.assertEqual(validate_video_script(editorial()), [])

    def test_old_scripts_still_validate(self):
        self.assertEqual(validate_video_script(copy.deepcopy(OLD_SCRIPT)), [])

    def test_unknown_theme_is_rejected(self):
        script = editorial()
        script["theme"] = "culinaria"
        errors = validate_video_script(script)
        self.assertTrue(any("theme" in e for e in errors), errors)

    def test_cue_must_be_in_say(self):
        script = editorial()
        script["scenes"][1]["steps"][0]["rows"][0]["at"] = "inexistente"
        errors = validate_video_script(script)
        self.assertTrue(any("scene 2 step 1" in e and "at" in e for e in errors), errors)

    def test_cue_inside_custom_step_is_checked(self):
        script = editorial()
        scene(script, "custom")["steps"][0]["mark"]["at"] = "nada disso"
        errors = validate_video_script(script)
        self.assertTrue(any("scene 5 step 1" in e for e in errors), errors)

    def test_data_value_too_long(self):
        script = editorial()
        script["scenes"][1]["steps"][0]["rows"][0]["value"] = "x" * 29
        self.assertTrue(any("value" in e for e in validate_video_script(script)))

    def test_stat_value_too_long(self):
        script = editorial()
        script["scenes"][1]["steps"][2]["stat"]["value"] = "1234567"
        self.assertTrue(any("stat" in e for e in validate_video_script(script)))

    def test_data_rows_are_limited_to_eight(self):
        script = editorial()
        rows = [{"key": f"k{i}", "value": str(i)} for i in range(6)]
        script["scenes"][1]["steps"][0]["rows"] += rows
        self.assertTrue(any("rows" in e for e in validate_video_script(script)))

    def test_terminal_line_too_long(self):
        script = editorial()
        scene(script, "terminal")["steps"][0]["terminal"][0]["cmd"] = "x" * 91
        self.assertTrue(any("terminal" in e for e in validate_video_script(script)))

    def test_terminal_line_needs_one_kind(self):
        script = editorial()
        scene(script, "terminal")["steps"][0]["terminal"][0] = {"cmd": "a", "out": "b"}
        self.assertTrue(any("terminal" in e for e in validate_video_script(script)))

    def test_board_needs_exactly_one_class(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["role"] = "class"
        scene(script, "board")["blocks"][1]["fields"] = ["linha"]
        self.assertTrue(any("class" in e for e in validate_video_script(script)))

    def test_board_from_must_be_known(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["from"] = "fantasma"
        self.assertTrue(any("from" in e for e in validate_video_script(script)))

    def test_board_object_shown_before_class(self):
        script = editorial()
        scene(script, "board")["steps"][0]["show"] = ["manha", "molde"]
        self.assertTrue(any("before" in e for e in validate_video_script(script)))

    def test_board_object_fields_match_class(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["values"][0][0] = "rota"
        self.assertTrue(any("fields" in e for e in validate_video_script(script)))

    def test_board_highlight_needs_known_field(self):
        script = editorial()
        scene(script, "board")["steps"][1]["highlight"]["field"] = "cor"
        self.assertTrue(any("highlight" in e for e in validate_video_script(script)))

    def test_board_name_too_long(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["name"] = "manha_de_domingo"
        self.assertTrue(any("name" in e for e in validate_video_script(script)))

    def test_custom_needs_component_and_style_version(self):
        script = editorial()
        del scene(script, "custom")["style_version"]
        scene(script, "custom")["component"] = "cenas/exemplo.js"
        errors = validate_video_script(script)
        self.assertTrue(any("style_version" in e for e in errors), errors)
        self.assertTrue(any(".tsx" in e for e in errors), errors)

    def test_needs_remotion_lists_new_types(self):
        self.assertEqual(needs_remotion(editorial()), [
            "scene 2 (data) needs the Remotion renderer",
            "scene 3 (terminal) needs the Remotion renderer",
            "scene 4 (board) needs the Remotion renderer",
            "scene 5 (custom) needs the Remotion renderer",
        ])
        self.assertEqual(needs_remotion(copy.deepcopy(OLD_SCRIPT)), [])


if __name__ == "__main__":
    unittest.main()
