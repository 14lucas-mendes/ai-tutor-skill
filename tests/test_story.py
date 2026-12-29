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
from scripts.story import AREAS, LOOSE_SPOTS, TONES, schedule
from scripts.story_sound import SOUNDS, write_sounds
from scripts.video_lesson import validate_video_script
from tests.test_code_colors import HAS_PYGMENTS
from tests.test_remotion_render import FakeRunner, fake_project, step_seconds_for, write_all_wavs
from tests.test_video_lesson import SCRIPT as CLASSIC

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "video" / "explicativa.json"


def lesson() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def story(*actions: dict, say="um dois três") -> dict:
    """A lesson of one story step with ``actions``, then the questions."""

    return {"schema_version": 1, "template": "explainer", "title": "T", "lesson_id": "l", "source_ids": ["s"],
            "scenes": [{"type": "story", "title": "Uma ideia", "steps": [{"say": say, "actions": list(actions)}]},
                       {"type": "questions", "title": "Q", "items": ["Por quê?"], "steps": [{"say": "Por quê?"}]}]}


def enter(piece="a", to="left", kind="chip", text="120", **more) -> dict:
    return {"do": "enter", "piece": piece, "kind": kind, "text": text, "to": to, **more}


def code(piece="c", to="below", text="x = 1", **more) -> dict:
    return enter(piece, to, "code", text, language="python", **more)


def act(do: str, piece, **more) -> dict:
    return {"do": do, "piece": piece, **more}


BLOCK = enter("somar", "center", "block", "somar", symbol="+")
OPEN = act("open", "somar", text="def somar(x):\n    return x", language="python")


def props_of(script: dict, speech: float = 6.0) -> dict:
    return build_props(script, step_seconds_for(script, [speech] * 40), audio_file="a.wav")


def at_rest(piece: dict, t: float) -> dict:
    """Where the piece is once every movement that started before ``t`` is over."""

    state = piece["from"] if t >= piece["t"] else {**piece["from"], "o": 0}
    for stop in piece["stops"]:
        if stop["t"] <= t:
            state = stop
    return state


def overlaps(props: dict, t: float) -> list[tuple[str, str]]:
    """Pairs of visible pieces (parts of the same block aside) whose boxes touch when everything is at rest."""

    boxes = []
    for piece in props["pieces"]:
        p = at_rest(piece, t)
        if p["o"] > 0 and not piece.get("of"):
            boxes.append((piece["id"], p["x"], p["y"], p["w"] * p["s"] / 2, p["h"] * p["s"] / 2))
    return [(a[0], b[0]) for i, a in enumerate(boxes) for b in boxes[i + 1:]
            if abs(a[1] - b[1]) < a[3] + b[3] and abs(a[2] - b[2]) < a[4] + b[4]]


class StoryScriptTests(unittest.TestCase):
    def assert_error(self, script: dict, expected: str) -> None:
        errors = validate_video_script(script)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(expected, errors[0])

    def assert_valid(self, *actions: dict) -> None:
        self.assertEqual(validate_video_script(story(*actions)), [])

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

    def test_music_is_a_switch(self):
        self.assertEqual(validate_video_script({**story(), "music": False}), [])
        self.assert_error({**story(), "music": "off"}, "music must be true or false")

    def test_title_has_a_limit(self):
        script = story()
        script["scenes"][0]["title"] = "x" * 45
        self.assert_error(script, "title has at most 44 characters")

    def test_action_shape(self):
        for action, expected in (
            ("enter", "each action is an object"),
            ({"do": "fly", "piece": "a"}, "do must be one of"),
            ({"do": "enter", "piece": "a", "kind": "chip", "to": "left"}, "enter needs text"),
            (enter(speed=2), "enter does not take speed"),
            (enter(kind="robot"), "kind must be one of"),
            (enter(tone="pink"), "tone must be one of"),
            (enter(text=3), "text must be text"),
            (enter(piece=["a", "b"]), "enter takes one piece"),
        ):
            with self.subTest(expected):
                self.assert_error(story(action), f"scene 1 step 1 action 1: {expected}")

    def test_malformed_values_are_reported_and_never_crash(self):
        for field in ("do", "piece", "kind", "text", "to", "from", "out_of", "tone", "symbol", "language"):
            for value in (None, 3, [], {}, [[]], True):
                with self.subTest(field=field, value=value):
                    self.assertTrue(validate_video_script(story({**enter(), field: value})))
        for field in ("piece", "line", "text", "mono", "tone"):
            for value in (None, [], {}, [[]], [None]):
                with self.subTest(change=field, value=value):
                    self.assertTrue(validate_video_script(story(enter(), {**act("change", "a", text="b"), field: value})))
        for scenes in ([None], [{"type": "story"}], [{"type": "story", "title": "T", "steps": [None]}]):
            script = story()
            script["scenes"][:1] = scenes
            self.assertTrue(validate_video_script(script))

    def test_text_must_fit_its_piece(self):
        self.assert_error(story(enter(text="12345678901")), "a chip has at most 10 characters")
        self.assert_error(story(enter(kind="sign", to="row_1", text="===")), "a sign has at most 2 characters")
        self.assert_error(story(code(text="x" * 51)), "below takes 1 line of up to 50 characters")
        self.assert_error(story(code(text="a\nb")), "below takes 1 line of up to 50 characters")
        self.assert_error(story(BLOCK, {**OPEN, "text": "x" * 45}), "a block takes 8 lines of up to 44 characters")

    def test_code_names_its_language(self):
        self.assert_error(story(enter(kind="code", text="x = 1", to="below")), "code needs its language")

    @unittest.skipUnless(HAS_PYGMENTS, "pygments is optional")
    def test_an_unknown_programming_language_gives_a_warning(self):
        script = story({**code(), "language": "klingon"})
        self.assertEqual(color_warnings(script), ["scene 1: no colors for the language 'klingon'"])
        self.assertEqual(color_warnings(lesson()), [])

    def test_areas(self):
        self.assert_error(story(enter(to="desk")), "to must be one of loose")
        self.assert_error(story(enter(to="below")), "below takes word, code, not chip")
        self.assert_error(story(code(), code("d")), "below has no room for d")
        self.assert_error(story(*(enter(f"p{n}", "loose") for n in range(9))), "loose has no room for p8")
        self.assert_error(story(*(enter(f"p{n}", "left", text="8" * 9) for n in range(4))), "left has no room for p3")
        self.assert_error(story(BLOCK, code(to="center")), "center has no room for c")

    def test_room_is_free_after_a_piece_leaves_or_moves(self):
        self.assert_valid(code(), act("leave", "c"), code("d"))
        self.assert_valid(*(enter(f"p{n}", "loose", text="12") for n in range(8)),
                          act("move", [f"p{n}" for n in range(8)], to="row_1"))

    def test_two_arrangements_do_not_share_the_screen(self):
        self.assert_error(story(enter(to="loose"), enter("b", "row_1")),
                          "scene 1 step 1: loose and rows share the screen when the step ends")
        self.assert_valid(enter(to="loose"), enter("b", "row_1"), act("move", "a", to="row_1"))

    def test_pieces_must_exist_and_have_one_name_each(self):
        self.assert_error(story(act("leave", "x")), "no piece named 'x' is on screen")
        self.assert_error(story(enter(), enter()), "a is already on screen")
        self.assert_error(story(enter(), act("leave", ["a", "a"])), "piece names a twice")

    def test_change(self):
        self.assert_valid(enter(), act("change", "a", text="130", tone="cyan"))
        self.assert_valid(code(), act("change", "c", line=1), act("change", "c", line=0))
        self.assert_error(story(code(), act("change", "c", line=2)), "line must be between 0 and 1")
        self.assert_error(story(code(), act("change", "c", text="y")), "code changes only its line")
        self.assert_error(story(enter(), act("change", "a", line=1)), "line is only for code")
        self.assert_error(story(enter(), act("change", "a")), "change needs text, tone, mono or line")
        self.assert_error(story(BLOCK, act("change", "somar", text="x")), "a block keeps its name")
        self.assert_error(story(BLOCK, act("change", "somar", line=1)), "somar is closed")

    def test_send_and_out_of_need_a_closed_block(self):
        self.assert_valid(BLOCK, enter(), act("send", "a", to="somar"), enter("t", "right", out_of="somar"))
        self.assert_error(story(enter(), enter("b"), act("send", "a", to="b")), "b is a chip, not a block")
        self.assert_error(story(enter(), act("send", "a", to="z")), "no piece named 'z' is on screen")
        self.assert_error(story(BLOCK, act("send", "somar", to="somar")), "somar cannot be sent")
        self.assert_error(story(enter("t", "right", out_of="somar")), "no piece named 'somar' is on screen")

    def test_a_link_joins_two_pieces_on_screen(self):
        self.assert_valid(BLOCK, enter(), act("link", "a", to="somar"))
        self.assert_error(story(enter(), act("link", "a", to="a")), "a link needs two pieces")
        self.assert_error(story(enter(), act("link", "a", to="z")), "no piece named 'z' is on screen")
        self.assert_error(story(enter(), enter("b"), act("link", "a", to="b"), act("link", "b", to="a")),
                          "b and a are already linked")

    def test_an_open_block_has_the_screen_for_itself(self):
        self.assert_valid(BLOCK, enter(), OPEN, code(), act("change", "somar", line=2), act("close", "somar"),
                          act("leave", "a"))
        self.assert_error(story(BLOCK, enter(), OPEN, act("leave", "a")), "somar is open; close it first")
        self.assert_error(story(BLOCK, OPEN, enter()), "somar is open; close it first")
        self.assert_error(story(BLOCK, OPEN, OPEN), "somar is already open")
        self.assert_error(story(BLOCK, act("close", "somar")), "somar is not open")
        self.assert_error(story({**BLOCK, "to": "left"}, OPEN), "only a block in center opens")
        self.assert_error(story(code(to="center"), enter()), "c is on screen to be read; let it leave first")

    def test_only_blocks_take_a_symbol(self):
        self.assert_error(story(enter(symbol="+")), "only a block takes symbol")
        self.assert_error(story({**BLOCK, "symbol": "++++"}), "symbol has at most 3 characters")

    def test_code_is_born_from_words_that_are_in_it(self):
        def script(text, names=("l", "somar")):
            return story(BLOCK, enter("l", "over_left", "word", "gastos"), code(text=text, **{"from": list(names)}))
        self.assertEqual(validate_video_script(script("somar(gastos)")), [])
        self.assert_error(script("somar(x)"), "the code does not contain the word 'gastos'")
        self.assert_error(script("somar(gastosos)"), "the code does not contain the word 'gastos'")
        self.assert_error(script("somar(gastos)", ("z",)), "no piece named 'z' is on screen")
        self.assert_error(story(enter(), code(text="120", **{"from": ["a"]})), "code is born from words and blocks")

    def test_pieces_become_another_piece(self):
        self.assert_valid(enter(), enter("b"), enter("t", "center", text="400", **{"from": ["a", "b"]}),
                          enter("a"))
        self.assert_error(story(BLOCK, enter("t", "right", **{"from": ["somar"]})), "somar is a block; it stays")

    def test_a_cue_must_be_in_the_narration(self):
        self.assert_error(story(enter(at="quatro")), "at 'quatro' is not in the narration")


class ScheduleTests(unittest.TestCase):
    def props(self, script: dict, speech: float = 6.0) -> dict:
        self.assertEqual(validate_video_script(script), [])
        return props_of(script, speech)

    def pieces(self, *actions: dict, speech: float = 6.0) -> dict[str, dict]:
        return {piece["name"]: piece for piece in self.props(story(*actions), speech)["pieces"] if not piece.get("of")}

    def test_an_action_starts_with_its_words(self):
        a = self.pieces(enter(at="dois"))["a"]
        self.assertAlmostEqual(a["t"], "um dois três".index("dois") / len("um dois três") * 6.0, places=3)

    def test_actions_without_a_cue_follow_each_other(self):
        p = self.pieces(enter(), enter("b"))
        self.assertGreater(p["b"]["t"], p["a"]["t"])
        self.assertLess(p["b"]["t"], p["a"]["t"] + 0.5)

    def test_a_piece_finishes_one_action_before_the_next(self):
        a = self.pieces(enter(at="um"), act("move", "a", to="right", at="um"))["a"]
        self.assertGreaterEqual(a["stops"][1]["t"], a["stops"][0]["t"] + a["stops"][0]["d"])

    def test_pieces_go_straight_to_the_place_they_will_have(self):
        p = self.pieces(enter("a", "row_1"), enter("b", "row_1"), enter("c", "row_1"))
        self.assertEqual([len(p[n]["stops"]) for n in "abc"], [2, 2, 2])  # in, and out at the questions
        self.assertLess(p["a"]["stops"][0]["x"], p["b"]["stops"][0]["x"])
        self.assertAlmostEqual(p["b"]["stops"][0]["x"], 960, delta=1)

    def test_the_others_make_room(self):
        script = story(enter("a", "row_1"))
        script["scenes"][0]["steps"].append({"say": "quatro", "actions": [enter("b", "row_1")]})
        a = next(p for p in self.props(script)["pieces"] if p["name"] == "a")
        self.assertEqual(a["stops"][0]["x"], 960)
        self.assertLess(a["stops"][1]["x"], 960)
        self.assertEqual(a["stops"][1]["o"], 1)

    def test_rows_share_their_columns(self):
        p = self.pieces(enter("a", "row_1", text="1"), enter("b", "row_1"), enter("c", "row_2", text="123456"),
                        enter("d", "row_2"))
        self.assertEqual(p["a"]["stops"][-2]["x"], p["c"]["stops"][-2]["x"])
        self.assertEqual(p["b"]["stops"][-2]["x"], p["d"]["stops"][-2]["x"])

    def test_nothing_overlaps_at_rest(self):
        props = self.props(lesson())
        for step in (step for scene in props["scenes"] for step in scene["steps"]):
            self.assertEqual(overlaps(props, step["end"] - 0.01), [], step["id"])
        for area in ("left", "center", "right"):
            wide = story(*(enter(f"p{n}", area, text="8" * 5) for n in range(3)), enter("w", f"over_{area}", "word", "x" * 16))
            self.assertEqual(overlaps(self.props(wide), 6), [], area)

    def test_loose_pieces_never_touch_even_floating(self):
        width, height, drift = 410, 92, 40
        for i, (x, y) in enumerate(LOOSE_SPOTS):
            self.assertTrue(205 + 20 <= x <= 1695 and 200 <= y <= 780, (x, y))
            for u, v in LOOSE_SPOTS[i + 1:]:
                self.assertTrue(abs(x - u) >= width + drift or abs(y - v) >= height + drift, ((x, y), (u, v)))

    def test_only_loose_pieces_drift_far(self):
        a = self.pieces(enter(to="loose"), act("move", "a", to="row_1"))["a"]
        self.assertEqual([stop["f"] for stop in a["stops"][:2]], [16, 6])

    def test_the_piece_next_to_the_block_goes_in_first(self):
        p = self.pieces(BLOCK, *(enter(n, text="12") for n in "abcd"), act("send", ["a", "b"], to="somar"))
        self.assertLess(p["b"]["stops"][-1]["t"], p["a"]["stops"][-1]["t"])

    def test_a_block_swallows_what_is_sent_and_then_gives(self):
        p = self.pieces(BLOCK, enter(), enter("b"), act("send", ["a", "b"], to="somar"), enter("t", "right", out_of="somar"))
        gone = p["b"]["stops"][-1]
        self.assertEqual(gone["o"], 0)
        self.assertEqual((gone["x"], gone["y"]), (p["somar"]["stops"][0]["x"], p["somar"]["stops"][0]["y"]))
        self.assertGreaterEqual(p["t"]["t"], gone["t"])
        self.assertEqual((p["t"]["from"]["x"], p["t"]["from"]["y"]), (gone["x"], gone["y"]))
        self.assertEqual(len(p["somar"]["pulses"]), 2)

    def test_a_block_shows_its_name_below_and_a_symbol_inside(self):
        for symbol, expected in (({"symbol": "DB"}, "DB"), ({}, "B")):
            script = story(enter("b", "left", "block", "banco_dados1", **symbol))
            name, sign = (p for p in self.props(script)["pieces"] if p.get("of"))
            block = next(p for p in self.props(script)["pieces"] if not p.get("of"))
            self.assertEqual(sign["looks"][0]["text"], expected)
            for part in (name, sign):
                self.assertGreaterEqual(part["size"] * part["stops"][0]["s"], 24)
            rest = block["stops"][0]
            self.assertGreater(name["stops"][0]["y"] - 30 * rest["s"], rest["y"] + rest["h"] * rest["s"] / 2)

    def test_signs_become_a_block(self):
        p = self.pieces(enter("m", "row_1", "sign", "+"), enter("n", "row_2", "sign", "+"), {**BLOCK, "from": ["m", "n"]})
        for name in "mn":
            travel = p[name]["stops"][-2]
            self.assertEqual((travel["x"], travel["y"]), (p["somar"]["from"]["x"], p["somar"]["from"]["y"]))
            self.assertEqual(p[name]["stops"][-1]["o"], 0)

    def test_the_words_travel_to_their_place_in_the_code(self):
        props = self.props(story(BLOCK, enter("l", "over_left", "word", "gastos", mono=True, tone="amber"),
                                 code(text="somar(gastos)", **{"from": ["l", "somar"]})))
        pieces = {p["name"]: p for p in props["pieces"] if not p.get("of")}
        travel, line = pieces["l"]["stops"][-2], pieces["c"]
        middle = line["stops"][0]["x"] + ("somar(gastos)".index("gastos") + 3 - 13 / 2) * 0.6 * line["size"]
        self.assertAlmostEqual(travel["x"], middle, places=2)
        self.assertEqual(at_rest(pieces["somar"], 6)["o"], 1)  # the block only lends its name
        self.assertIn(["tone:amber", "gastos"], [list(token) for token in line["tokens"][0]])
        self.assertIn(["tone:cyan", "somar"], [list(token) for token in line["tokens"][0]])

    def test_an_open_block_hides_the_rest_and_closing_brings_it_back(self):
        script = story(BLOCK, enter(), OPEN)
        script["scenes"][0]["steps"].append({"say": "quatro", "actions": [act("close", "somar")]})
        props = self.props(script)
        a, block = (next(p for p in props["pieces"] if p["name"] == name and not p.get("of")) for name in ("a", "somar"))
        self.assertEqual([at_rest(a, t)["o"] for t in (0.5, 6.5, 12)], [1, 0, 1])
        self.assertGreater(at_rest(block, 6.5)["w"], 236)
        self.assertEqual(at_rest(block, 12)["w"], 236)
        inside = next(p for p in props["pieces"] if p.get("of") and p["kind"] == "code")
        self.assertEqual(at_rest(inside, 6.5)["o"], 1)
        self.assertEqual(at_rest(inside, 12)["o"], 0)

    def test_everything_is_still_while_there_is_code_to_read(self):
        props = self.props(story(code(), act("leave", "c", at="três")))
        (start, end), = props["still"]
        line = props["pieces"][0]
        self.assertEqual((start, end), (line["t"], line["stops"][-1]["t"] + line["stops"][-1]["d"]))
        self.assertEqual(self.props(story(enter()))["still"], [])

    def test_the_questions_start_with_an_empty_screen(self):
        props = self.props(lesson())
        end = props["duration_frames"] / props["fps"]
        self.assertTrue(props["pieces"])
        for piece in props["pieces"]:
            self.assertEqual(at_rest(piece, end)["o"], 0, piece["id"])

    def test_links_follow_two_pieces_and_end_with_the_first_to_leave(self):
        props = self.props(story(BLOCK, enter(), act("link", "a", to="somar"), act("send", "a", to="somar")))
        ids = {piece["id"]: piece for piece in props["pieces"]}
        link, = props["links"]
        self.assertEqual((ids[link["a"]]["name"], ids[link["b"]]["name"]), ("a", "somar"))

    def test_movements_and_sounds_are_in_order_and_inside_the_lesson(self):
        props = self.props(lesson())
        end = props["duration_frames"] / props["fps"]
        self.assertEqual(len({p["id"] for p in props["pieces"]}), len(props["pieces"]))
        for piece in props["pieces"]:
            times = [stop["t"] for stop in piece["stops"]]
            self.assertEqual(times, sorted(times), piece["id"])
            self.assertLess(times[-1], end)
        self.assertLessEqual({e["name"] for e in props["effects"]}, set(SOUNDS) - {"music"})
        self.assertTrue(props["effects"])

    def test_a_crowded_step_warns_which_action_is_late(self):
        script = story(BLOCK, enter(), act("send", "a", to="somar"), enter("t", "right", out_of="somar"), OPEN)
        self.assertTrue(any(w.startswith("s01_p01 action 5 (open)") for w in schedule(props_of(script, 1.0)["scenes"])[1]))
        self.assertEqual(schedule(props_of(script, 12.0)["scenes"])[1], [])
        self.assertEqual(schedule(props_of(lesson(), 9.0)["scenes"])[1], [])

    def test_the_classic_props_do_not_change(self):
        props = props_of(CLASSIC)
        for key in ("template", "pieces", "links", "effects", "still", "music"):
            self.assertNotIn(key, props)
        self.assertEqual(props_of(lesson())["template"], "explainer")

    def test_the_drawing_knows_every_tone(self):
        palette = (ROOT / "remotion" / "src" / "explainer" / "palette.ts").read_text(encoding="utf-8")
        tones = palette[palette.index("TONES"):]
        for tone in TONES:
            self.assertIn(f"{tone}:", tones)
        self.assertEqual(len(AREAS), 11)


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
