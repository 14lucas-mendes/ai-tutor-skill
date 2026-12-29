import copy
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from array import array
from pathlib import Path
from unittest import mock

from scripts.code_colors import color_warnings
from scripts.editorial_scenes import needs_remotion
from scripts.remotion_render import build_props, render_remotion
from scripts.story import CHAPTERS, KINDS, PLACES, schedule
from scripts.story_sound import SOUNDS, write_sounds
from scripts.video_lesson import validate_video_script
from tests.test_code_colors import HAS_PYGMENTS
from tests.test_remotion_render import FakeRunner, fake_project, step_seconds_for, write_all_wavs
from tests.test_video_lesson import SCRIPT as CLASSIC

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "video" / "explicativa.json"
LABELS = json.loads((ROOT / "remotion" / "src" / "style" / "labels.json").read_text(encoding="utf-8"))


def lesson() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def story(*actions: dict, places=("desk", "factory", "open", "board"), say="um dois três") -> dict:
    """A lesson of one story step with ``actions``, then the questions."""

    return {"schema_version": 1, "template": "explainer", "title": "T", "lesson_id": "l", "source_ids": ["s"],
            "places": list(places),
            "scenes": [{"type": "story", "title": "Uma ideia", "chapter": "question",
                        "steps": [{"say": say, "actions": list(actions)}]},
                       {"type": "questions", "title": "Q", "items": ["Por quê?"], "steps": [{"say": "Por quê?"}]}]}


def enter(piece="a", to="desk_1", kind="paper", text="120", **more) -> dict:
    return {"do": "enter", "piece": piece, "kind": kind, "text": text, "to": to, **more}


def props_of(script: dict, speech: float = 6.0) -> dict:
    return build_props(script, step_seconds_for(script, [speech] * 40), audio_file="a.wav")


GO = {"do": "go", "to": "factory"}
FEED = {"do": "feed", "text": "120", "show": "120"}


class StoryScriptTests(unittest.TestCase):
    def assert_error(self, script: dict, expected: str) -> None:
        errors = validate_video_script(script)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(expected, errors[0])

    def test_the_example_lesson_is_valid_and_needs_remotion(self):
        self.assertEqual(validate_video_script(lesson()), [])
        self.assertIn("scene 1 (story) needs the Remotion renderer", needs_remotion(lesson()))

    def test_a_script_without_template_does_not_take_story_scenes(self):
        script = lesson()
        del script["template"]
        self.assertTrue(any('story scenes need "template": "explainer"' in e for e in validate_video_script(script)))
        self.assertEqual(validate_video_script(CLASSIC), [])

    def test_unknown_template(self):
        self.assert_error({**CLASSIC, "template": "cinema"}, "template must be explainer")

    def test_the_explainer_takes_only_story_scenes_and_the_final_questions(self):
        script = story()
        script["scenes"].insert(1, {"type": "title", "title": "T", "subtitle": "S", "steps": [{"say": "x"}]})
        self.assert_error(script, "scene 2: the explainer takes story scenes and the final questions")

    def test_fields_that_the_explainer_does_not_draw_are_refused(self):
        script = story()
        script["ideas"] = ["Uma"]
        self.assert_error(script, "the explainer does not draw ideas")
        script = story()
        script["scenes"][0]["key"] = {"text": "Frase"}
        self.assert_error(script, "scene 1: the explainer does not draw key")
        script = story()
        script["scenes"][0]["steps"][0]["highlight"] = [1]
        self.assert_error(script, "scene 1 step 1: the explainer does not draw highlight")

    def test_places(self):
        for places in ([], ["desk", "desk"], ["moon"], "desk"):
            with self.subTest(places=places):
                script = story()
                script["places"] = places
                self.assert_error(script, "places must list")

    def test_music_is_a_switch(self):
        self.assertEqual(validate_video_script({**story(), "music": False}), [])
        self.assert_error({**story(), "music": "off"}, "music must be true or false")

    def test_chapters_never_go_back(self):
        script = lesson()
        script["scenes"][3]["chapter"] = "question"
        self.assert_error(script, "scene 4: chapter question comes after how")
        script = story()
        script["scenes"][0]["chapter"] = "intro"
        self.assert_error(script, "chapter must be one of")

    def test_title_has_a_limit(self):
        script = story()
        script["scenes"][0]["title"] = "x" * 45
        self.assert_error(script, "title has at most 44 characters")

    def test_action_shape(self):
        for action, expected in (
            ("enter", "each action is an object"),
            ({"do": "fly", "piece": "a"}, "do must be one of"),
            ({"do": "enter", "piece": "a", "kind": "paper", "to": "desk_1"}, "enter needs text"),
            (enter(speed=2), "enter does not take speed"),
            (enter(kind="car"), "kind must be one of"),
            ({"do": "mood", "to": "angry"}, "mood must be one of"),
            (enter(text=3), "text must be text"),
        ):
            with self.subTest(expected):
                self.assert_error(story(action), f"scene 1 step 1 action 1: {expected}")

    def test_malformed_values_are_reported_and_never_crash(self):
        for field in ("do", "piece", "kind", "text", "to", "from", "line", "language"):
            for value in (None, 3, [], {}, [[]], True):
                with self.subTest(field=field, value=value):
                    self.assertTrue(validate_video_script(story({**enter(), field: value})))
        for scenes in ([None], [{"type": "story"}], [{"type": "story", "title": "T", "chapter": [], "steps": [None]}]):
            script = story()
            script["scenes"][:1] = scenes
            self.assertTrue(validate_video_script(script))
        script = story()
        script["places"] = [[]]
        self.assertTrue(validate_video_script(script))

    def test_text_must_fit_its_piece(self):
        self.assert_error(story(enter(text="123456")), "a paper has at most 5 characters")
        long = enter(kind="code", language="python", text="x" * 51, to="strip")
        self.assert_error(story(long), "strip takes 1 line of up to 50 characters")
        self.assert_error(story({**long, "text": "a\nb"}), "strip takes 1 line of up to 50 characters")

    def test_code_names_its_language(self):
        self.assert_error(story(enter(kind="code", text="x = 1", to="strip")), "code needs its language")

    @unittest.skipUnless(HAS_PYGMENTS, "pygments is optional")
    def test_an_unknown_programming_language_gives_a_warning(self):
        script = story(enter(kind="code", text="x = 1", to="strip", language="klingon"))
        self.assertEqual(color_warnings(script), ["scene 1: no colors for the language 'klingon'"])
        self.assertEqual(color_warnings(lesson()), [])

    def test_slots(self):
        self.assert_error(story(enter(to="desk_9")), "desk has no slot 'desk_9'")
        self.assert_error(story(enter(to="shelf_1", kind="box")), "desk has no slot 'shelf_1'")
        self.assert_error(story(enter(to="wall")), "wall takes calendar, not paper")
        self.assert_error(story(enter(), enter("b")), "desk_1 already holds a")
        self.assert_error(story(GO, enter("c", "shelf_3", "box")), "shelf_3 needs shelf_1 and shelf_2 first")

    def test_a_slot_is_free_after_its_piece_leaves_or_moves(self):
        self.assertEqual(validate_video_script(story(enter(), {"do": "leave", "piece": "a"}, enter("b"))), [])
        self.assertEqual(validate_video_script(story(enter(), {"do": "move", "piece": "a", "to": "pile"}, enter("b"),
                                                     {"do": "move", "piece": "b", "to": "pile"})), [])

    def test_pieces_must_exist_and_have_one_name_each(self):
        self.assert_error(story({"do": "leave", "piece": "x"}), "no piece named 'x' is on screen")
        self.assert_error(story(enter(), enter(to="desk_2")), "a is already on screen")

    def test_pieces_stay_in_their_place(self):
        self.assert_error(story(enter(), GO, {"do": "leave", "piece": "a"}), "a stayed in desk")
        self.assertEqual(validate_video_script(
            story(enter("c", "strip", "code", "x = 1", language="python"), GO, {"do": "leave", "piece": "c"})), [])

    def test_change_is_text_or_a_line_of_code(self):
        code = enter("c", "strip", "code", "x = 1", language="python")
        self.assertEqual(validate_video_script(story(code, {"do": "change", "piece": "c", "line": 1})), [])
        self.assert_error(story(code, {"do": "change", "piece": "c", "line": 2}), "line must be between 0 and 1")
        self.assert_error(story(code, {"do": "change", "piece": "c", "text": "y"}), "code changes only its line")
        self.assert_error(story(enter(), {"do": "change", "piece": "a", "line": 1}), "change needs text")

    def test_the_machine(self):
        out = {"do": "deliver", "piece": "t", "text": "400", "to": "shelf_1"}
        self.assertEqual(validate_video_script(story(GO, FEED, out)), [])
        self.assert_error(story(FEED), "feed happens in the factory")
        self.assert_error(story(GO, out), "deliver needs a feed before it")

    def test_go_needs_another_place_of_the_script(self):
        self.assert_error(story({"do": "go", "to": "desk"}), "the robot is already in desk")
        self.assert_error(story(GO, places=["desk"]), "places does not list 'factory'")

    def test_code_is_born_from_labels_that_are_in_it(self):
        def script(text, names=("l",)):
            return story(GO, enter("l", "tag_in", "label", "gastos"),
                         enter("c", "strip", "code", text, language="python", **{"from": list(names)}))
        self.assertEqual(validate_video_script(script("somar(gastos)")), [])
        self.assert_error(script("somar(x)"), "the code does not contain 'gastos'")
        self.assert_error(script("somar(gastos)", ("z",)), "no piece named 'z' is on screen")

    def test_a_cue_must_be_in_the_narration(self):
        self.assert_error(story(enter(at="quatro")), "at 'quatro' is not in the narration")

    def test_every_chapter_has_a_label_in_every_language(self):
        for language, labels in LABELS.items():
            for chapter in CHAPTERS:
                self.assertIn(f"chapter_{chapter}", labels, language)

    def test_every_slot_takes_known_kinds(self):
        for place, slots in PLACES.items():
            for name, slot in slots.items():
                self.assertLessEqual(set(slot["kinds"]), set(KINDS), f"{place}.{name}")


class ScheduleTests(unittest.TestCase):
    def events(self, script: dict, speech: float = 6.0) -> list[dict]:
        self.assertEqual(validate_video_script(script), [])
        return props_of(script, speech)["events"]

    def test_an_action_starts_with_its_words(self):
        first = self.events(story(enter(at="dois")))[0]
        self.assertAlmostEqual(first["t"], "um dois três".index("dois") / len("um dois três") * 6.0, places=3)

    def test_actions_without_a_cue_follow_each_other(self):
        a, b = self.events(story(enter(), enter("b", "desk_2")))[:2]
        self.assertGreater(b["t"], a["t"])
        self.assertLess(b["t"], a["t"] + 0.5)

    def test_a_piece_finishes_one_action_before_the_next(self):
        a, b = self.events(story(enter(at="um"), {"do": "move", "piece": "a", "to": "pile", "at": "um"}))[:2]
        self.assertGreaterEqual(b["t"], a["t"] + a["d"])

    def test_a_piece_waits_for_its_slot_to_be_free(self):
        _, move, b = self.events(story(enter(at="um"), {"do": "move", "piece": "a", "to": "pile", "at": "um"},
                                       enter("b", at="um")))[:3]
        self.assertGreaterEqual(b["t"], move["t"] + move["d"] / 2)

    def test_walking_waits_for_everything_and_everything_waits_for_walking(self):
        a, go, feed = self.events(story(enter(at="um"), {**GO, "at": "um"}, {**FEED, "at": "um"}))[:3]
        self.assertGreaterEqual(go["t"], a["t"] + a["d"])
        self.assertGreaterEqual(feed["t"], go["t"] + go["d"])

    def test_a_longer_walk_takes_longer(self):
        near, home = self.events(story(GO, places=["desk", "factory"]))
        self.assertEqual((near["d"], home["d"]), (2.0, 2.0))
        far, home = self.events(story(GO, places=["desk", "open", "board", "factory"]))
        self.assertEqual((far["d"], home["d"]), (4.0, 2.0))

    def test_the_box_leaves_after_the_last_paper_is_inside(self):
        out = {"do": "deliver", "piece": "t", "text": "2", "to": "shelf_1", "at": "um"}
        _, one, two, box = self.events(story(GO, FEED, FEED, out))[:4]
        self.assertGreaterEqual(two["t"], one["t"] + 0.9)
        self.assertGreaterEqual(box["t"], two["t"] + two["d"])

    def test_the_story_ends_walking_to_the_questions_without_the_strip(self):
        script = story(enter("c", "strip", "code", "x = 1", language="python"))
        props = props_of(script)
        go, leave = props["events"][-2:]
        self.assertEqual((go["do"], go["place"]), ("go", len(script["places"])))
        self.assertGreaterEqual(go["t"], props["scenes"][-1]["start"])
        self.assertEqual((leave["do"], leave["piece"]), ("leave", "c"))

    def test_events_are_in_order_and_know_slot_place_and_colors(self):
        events = self.events(lesson(), 8.0)
        self.assertEqual([e["t"] for e in events], sorted(e["t"] for e in events))
        box = next(e for e in events if e["do"] == "deliver")
        self.assertEqual((box["slot"], box["place"], box["kind"]), ("shelf_1", 1, "box"))
        code = next(e for e in events if e.get("slot") == "board")
        self.assertEqual("".join(piece for _, piece in code["tokens"][0]) if "tokens" in code else "def somar(gastos):",
                         "def somar(gastos):")

    def test_a_crowded_step_warns_which_action_is_late(self):
        script = story(GO, FEED, FEED, FEED)
        scenes = props_of(script, 1.0)["scenes"]
        _, warnings = schedule(scenes, script["places"])
        self.assertTrue(any(w.startswith("s01_p01 action 4 (feed)") for w in warnings), warnings)
        self.assertEqual(schedule(props_of(script, 12.0)["scenes"], script["places"])[1], [])

    def test_the_classic_props_do_not_change(self):
        props = props_of(CLASSIC)
        for key in ("template", "events", "places", "music"):
            self.assertNotIn(key, props)
        self.assertEqual(props_of(lesson())["template"], "explainer")


class SoundTests(unittest.TestCase):
    def test_every_sound_is_a_clean_wav_and_the_same_each_time(self):
        with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
            write_sounds(Path(one))
            write_sounds(Path(two))
            for name in SOUNDS:
                with self.subTest(name), wave.open(str(Path(one) / f"{name}.wav")) as handle:
                    samples = array("h", handle.readframes(handle.getnframes()))
                    self.assertGreater(max(samples), 3000)
                    self.assertLess(max(abs(s) for s in samples), 32700)
                    if name != "music":  # its last notes ring over the start of the loop
                        self.assertLess(abs(samples[0]), 1500)
                        self.assertLess(abs(samples[-1]), 500)
                self.assertEqual((Path(one) / f"{name}.wav").read_bytes(), (Path(two) / f"{name}.wav").read_bytes())

    def test_the_music_loops_without_a_click(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_sounds(Path(tmp))
            with wave.open(str(Path(tmp) / "music.wav")) as handle:
                samples = array("h", handle.readframes(handle.getnframes()))
        jumps = [abs(a - b) for a, b in zip(samples, samples[1:])]
        self.assertLessEqual(abs(samples[0] - samples[-1]), max(jumps))

    @mock.patch("scripts.remotion_render.shutil.which", lambda name: f"C:/tools/{name}.cmd")
    def test_only_the_explainer_gets_the_sounds(self):
        for script, expected in ((story(enter()), True), (copy.deepcopy(CLASSIC), False)):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                project = fake_project(root)
                write_all_wavs(script, root / "audio")
                render_remotion(script, root / "r.json", root / "audio", root / "a.mp4", project, runner=FakeRunner())
                self.assertEqual((project / "public" / "sounds" / "music.wav").is_file(), expected)


class DirectRunTests(unittest.TestCase):
    def test_validate_runs_as_an_isolated_script(self):
        result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "video_lesson.py"), "validate", str(FIXTURE)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
