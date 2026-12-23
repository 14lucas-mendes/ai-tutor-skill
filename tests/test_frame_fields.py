import copy
import json
import unittest
from pathlib import Path

from scripts.frame_fields import frame_warnings, uses_frame_fields
from scripts.remotion_render import build_props
from scripts.video_lesson import validate_video_script
from tests.test_remotion_render import IDE_SCRIPT, step_seconds_for
from tests.test_video_lesson import SCRIPT as OLD_SCRIPT


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "video"


def moldura() -> dict:
    return json.loads((FIXTURES / "moldura.json").read_text(encoding="utf-8"))


def editorial() -> dict:
    return json.loads((FIXTURES / "editorial.json").read_text(encoding="utf-8"))


def code_scene(script: dict) -> dict:
    return next(s for s in script["scenes"] if s["type"] == "code")


def with_code(script: dict, code: str, step: dict) -> dict:
    """The fixture with its code scene replaced by one step over ``code``."""

    scene = code_scene(script)
    scene["code"] = code
    scene["steps"] = [{"say": "Uma fala qualquer sobre o código.", **step}]
    return script


LIMITS = FIXTURES / "limites.json"


class StaticSceneLimitTests(unittest.TestCase):
    """Text that would be cut on the stage fails validation (tests/fixtures/video/limites.json is at every limit)."""

    def setUp(self):
        self.script = json.loads(LIMITS.read_text(encoding="utf-8"))
        self.title, self.short_list, self.list, self.flow, self.compare, self.questions = self.script["scenes"]

    def assert_refused(self, *pieces: str):
        errors = validate_video_script(self.script)
        self.assertEqual(1, len(errors), errors)
        for piece in pieces:
            self.assertIn(piece, errors[0])

    def test_script_at_every_limit_is_valid(self):
        self.assertEqual([], validate_video_script(self.script))

    def test_seventh_item_asks_to_split_the_scene(self):
        self.list["items"].append("Mais uma")
        self.assert_refused("scene 3", "at most 6 items", "split the scene")

    def test_long_item(self):
        self.questions["items"][1] += "x"
        self.assert_refused("scene 6", "item 2", "80")

    def test_backticks_do_not_count(self):
        self.list["items"][0] = f"`{'x' * 80}`"
        self.assertEqual([], validate_video_script(self.script))

    def test_long_title(self):
        self.title["title"] += "x"
        self.assert_refused("scene 1", "title", "60")

    def test_title_beside_the_ideas_has_the_headline_limit(self):
        self.script["ideas"] = ["Definir", "Chamar"]
        self.assert_refused("scene 3", "title", "40", "chalkboard.headline")

    def test_long_title_beside_the_ideas_is_fine_with_a_headline(self):
        self.script["ideas"] = ["Definir", "Chamar"]
        self.list["chalkboard"] = {"headline": "Seis ideias"}
        self.assertEqual([], validate_video_script(self.script))

    def test_long_subtitle(self):
        self.title["subtitle"] += "x"
        self.assert_refused("scene 1", "subtitle", "120")

    def test_long_flow_texts(self):
        for change, piece in (({"label": "x" * 25}, "label"), ({"detail": "a\nb\nc\nd\ne"}, "detail"),
                              ({"detail": "palavra " * 14}, "detail")):
            with self.subTest(change=change):
                self.setUp()
                self.flow["boxes"][1].update(change)
                self.assert_refused("scene 4", "box 2", piece)

    def test_long_flow_note(self):
        self.flow["note"] += "x"
        self.assert_refused("scene 4", "note", "110")

    def test_long_compare_texts(self):
        for change, piece in (({"head": "x" * 41}, "head"), ({"lines": ["a"] * 6}, "lines"),
                              ({"lines": ["palavra " * 9]}, "lines"), ({"lines": ["palavra " * 7] * 4}, "lines")):
            with self.subTest(change=change):
                self.setUp()
                self.compare["right"].update(change)
                self.assert_refused("scene 5", "right", piece)

    def test_long_compare_footer(self):
        self.compare["footer"] += "x"
        self.assert_refused("scene 5", "footer", "110")


class FrameFieldTests(unittest.TestCase):
    def assertErrorAbout(self, script: dict, *pieces: str):
        errors = validate_video_script(script)
        self.assertTrue(any(all(piece in error for piece in pieces) for error in errors),
                        f"no error mentions {pieces}: {errors}")

    def test_full_fixture_is_valid(self):
        self.assertEqual(validate_video_script(moldura()), [])
        self.assertTrue(uses_frame_fields(moldura()))
        self.assertEqual(frame_warnings(moldura()), [])

    def test_old_script_has_no_frame_errors(self):
        for script in (editorial(), copy.deepcopy(OLD_SCRIPT)):
            self.assertEqual(validate_video_script(script), [])
            self.assertFalse(uses_frame_fields(script))

    def test_each_limit_is_named(self):
        def scene_with(script, key, value):
            code_scene(script)[key] = value
            return script

        cases = [
            ("path", lambda s: s.update(path=["a", "b", "c", "d"])),
            ("path", lambda s: s.update(path=["x" * 13])),
            ("ideas", lambda s: s.update(ideas=["x" * 25, "b", "c"])),
            ("ideas", lambda s: s.update(ideas=[str(n) for n in range(6)])),
            ("headline", lambda s: code_scene(s)["chalkboard"].update(headline="x" * 41)),
            ("label", lambda s: code_scene(s)["chalkboard"].update(label="quadro")),
            ("key", lambda s: code_scene(s)["key"].update(text="x" * 91, mark="x")),
            ("mark", lambda s: code_scene(s)["key"].update(mark="ausente")),
            ("kind", lambda s: code_scene(s)["chalkboard"]["box"].update(kind="tip")),
            ("tone", lambda s: code_scene(s)["key"].update(tone="purple")),
            ("vars", lambda s: code_scene(s)["steps"][0].update(
                vars=[{"scope": "g", "name": f"v{n}", "value": "1"} for n in range(6)])),
            ("vars", lambda s: code_scene(s)["steps"][0].update(
                vars=[{"scope": "g", "name": "x" * 11, "value": "1"}])),
            ("vars", lambda s: code_scene(s)["steps"][0].update(
                vars=[{"scope": "g", "name": "n", "value": "x" * 11}])),
            ("scopes", lambda s: code_scene(s)["steps"][0].update(
                vars=[{"scope": f"f{n}", "name": "n", "value": "1"} for n in range(3)])),
            ("stack", lambda s: code_scene(s)["steps"][0].update(stack=["f" * 19])),
            ("exception", lambda s: code_scene(s)["steps"][0].update(exception={"type": "E" * 19, "message": "m"})),
            ("box", lambda s: code_scene(s)["chalkboard"]["box"].update(text="x" * 65)),
            ("stack", lambda s: code_scene(s)["steps"][0].update(stack=["f"] * 4)),
            ("exception", lambda s: code_scene(s)["steps"][0].update(exception={"type": "E", "message": "x" * 61})),
            ("notes", lambda s: code_scene(s)["steps"][1]["notes"][0].update(shape="star")),
            ("notes", lambda s: code_scene(s)["steps"][1]["notes"][0].update(shape="note", text="")),
        ]
        for field, change in cases:
            with self.subTest(field=field):
                script = moldura()
                change(script)
                self.assertErrorAbout(script, field)

    def test_idea_needs_ideas(self):
        script = moldura()
        del script["ideas"]
        self.assertErrorAbout(script, "idea", "ideas")
        script = moldura()
        code_scene(script)["chalkboard"]["idea"] = 4
        self.assertErrorAbout(script, "idea", "between 1 and 3")

    def test_mark_must_appear_once(self):
        note = {"line": 1, "shape": "circle"}
        twice = with_code(moldura(), "x = x + 1", {"notes": [{**note, "mark": "x"}]})
        self.assertErrorAbout(twice, "line 1", "'x'")
        once = with_code(moldura(), "x = x + 1", {"notes": [{**note, "mark": "x + 1"}]})
        self.assertEqual(validate_video_script(once), [])
        absent = with_code(moldura(), "x = x + 1", {"notes": [{**note, "mark": "y"}]})
        self.assertErrorAbout(absent, "line 1", "'y'")

    def test_lines_must_exist_and_be_visible(self):
        six = "\n".join(f"a{n} = {n}" for n in range(6))
        self.assertErrorAbout(with_code(moldura(), six, {"run": {"line": 9}}), "run", "line")
        hidden = with_code(moldura(), six, {"visible": 3, "notes": [{"line": 5, "mark": "a4", "shape": "circle"}]})
        self.assertErrorAbout(hidden, "notes", "line")
        ide = next(s for s in moldura()["scenes"] if s["type"] == "ide")
        script = moldura()
        bad = next(s for s in script["scenes"] if s["type"] == "ide")
        bad["steps"][1]["run"]["error_line"] = len(ide["files"][0]["code"].split("\n")) + 1
        self.assertErrorAbout(script, "error_line")

    def test_marked_lines_must_fit_one_editor_window(self):
        code = "\n".join(f"x{n} = {n}" for n in range(1, 15))
        far_note = with_code(moldura(), code, {"run": {"line": 13},
                                               "notes": [{"line": 2, "mark": "x2", "shape": "underline"}]})
        self.assertErrorAbout(far_note, "step 1", "10 lines", "2", "13")
        far_error = with_code(moldura(), code, {"run": {"line": 13, "error_line": 2}})
        self.assertErrorAbout(far_error, "step 1", "10 lines")
        near = with_code(moldura(), code, {"run": {"line": 13, "skipped": [5]},
                                           "notes": [{"line": 4, "mark": "x4", "shape": "underline"}]})
        self.assertEqual(validate_video_script(near), [])

    def test_ide_lines_count_only_what_was_typed(self):
        script = moldura()
        ide = next(s for s in script["scenes"] if s["type"] == "ide")
        ide["steps"] = [{"say": "Digitamos só a primeira linha do arquivo agora.", "type": 1,
                         "run": {"line": 3}, "notes": [{"line": 3, "mark": "print", "shape": "underline"}]}]
        self.assertErrorAbout(script, "run.line", "1 to 1")
        self.assertErrorAbout(script, "notes[1].line", "1 to 1")

    def test_run_only_in_code_scenes(self):
        script = moldura()
        next(s for s in script["scenes"] if s["type"] == "list")["steps"][0]["run"] = {"line": 1}
        self.assertErrorAbout(script, "run")

    def test_long_code_line_is_a_warning(self):
        long_line = "x = " + "1" * 46  # 50 characters
        with_tools = with_code(moldura(), long_line, {"vars": [{"scope": "g", "name": "x", "value": "1"}]})
        self.assertEqual(validate_video_script(with_tools), [])
        self.assertTrue(any("50" in w and "48" in w for w in frame_warnings(with_tools)), frame_warnings(with_tools))

        without = with_code(moldura(), long_line, {})
        self.assertEqual(frame_warnings(without), [])
        longer = with_code(moldura(), "x = " + "1" * 65, {})  # 69 characters
        self.assertTrue(any("69" in w and "68" in w for w in frame_warnings(longer)), frame_warnings(longer))

    def test_condition_that_does_not_fit_beside_its_line_warns(self):
        condition = {"line": 1, "text": "nota >= 0", "value": True}
        for code, conditions, warned in (
            ("x" * 34, [condition], False), ("x" * 35, [condition], True), ("x" * 25, [condition] * 2, True),
        ):
            with self.subTest(length=len(code), conditions=len(conditions)):
                step = {"run": {"line": 1, "conditions": conditions}, "vars": [{"scope": "f", "name": "a", "value": "1"}]}
                warnings = frame_warnings(with_code(moldura(), code, step))
                self.assertEqual(warned, any("step 1: the conditions beside line 1 do not fit" in w for w in warnings), warnings)

    def test_condition_is_measured_on_the_file_and_stage_of_its_step(self):
        script = copy.deepcopy(IDE_SCRIPT)
        scene = script["scenes"][0]
        scene["files"] = [{"name": "a.py", "language": "python", "code": "x"},
                          {"name": "b.py", "language": "python", "code": "x" * 50}]
        run = {"line": 1, "conditions": [{"line": 1, "text": "nota >= 0", "value": True}]}
        scene["steps"] = [{"say": "a", "show": 1, "run": run}, {"say": "b", "file": "b.py", "show": 1, "run": run}]
        self.assertEqual([], frame_warnings(script))  # 50 characters fit the wide stage
        scene["files"][1]["code"] = "x" * 55
        self.assertEqual(1, len(frame_warnings(script)))
        self.assertIn("scene 1 step 2: the conditions beside line 1", frame_warnings(script)[0])

    def test_props_carry_ideas_and_path(self):
        script = moldura()
        props = build_props(script, step_seconds_for(script, [2.0] * 20), audio_file="a.wav")
        self.assertEqual(props["ideas"], script["ideas"])
        self.assertEqual(props["path"], script["path"])
        note = props["scenes"][2]["steps"][1]["step"]["notes"][0]
        self.assertIn("at_s", note)
        old = editorial()
        props = build_props(old, step_seconds_for(old, [2.0] * 20), audio_file="a.wav")
        self.assertEqual((props["ideas"], props["path"]), ([], []))


if __name__ == "__main__":
    unittest.main()
