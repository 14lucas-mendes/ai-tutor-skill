"""End-to-end render with the real Remotion project (needs Node, the studio install and ffmpeg).

Skipped unless ``AI_TUTOR_REMOTION_PROJECT`` names an installed project, so CI never runs it.
"""

import copy
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.remotion_render import project_ready, render_remotion, render_still
from scripts.video_lesson import build_timeline, join_speech, validate_video_script
from tests.test_remotion_render import IDE_SCRIPT, write_all_wavs

PROJECT = os.environ.get("AI_TUTOR_REMOTION_PROJECT")

SCRIPT = {
    "schema_version": 1,
    "title": "Classes e objetos",
    "lesson_id": "lesson_19-python-intermediario",
    "source_ids": ["source_python-classes"],
    "theme": "programacao",
    "scenes": [
        {"type": "title", "title": "Classes e objetos", "subtitle": "Parte 1",
         "steps": [{"say": "Uma classe é um molde."}]},
        {"type": "questions", "title": "Para lembrar", "items": ["O que é uma classe?", "O que é instanciar?"],
         "steps": [{"say": "Primeiro, o que é uma classe?", "show": 1}, {"say": "E o que é instanciar?"}]},
    ],
}


STILL_SCENES = Path(__file__).resolve().parent / "fixtures" / "video" / "still-scenes.json"
EDITORIAL = Path(__file__).resolve().parent / "fixtures" / "video" / "editorial.json"
MOLDURA = Path(__file__).resolve().parent / "fixtures" / "video" / "moldura.json"
OTHER_LESSONS = [Path(__file__).resolve().parent / "fixtures" / "video" / name
                 for name in ("aula-sql.json", "aula-estatistica-en.json")]
EXPLAINER = Path(__file__).resolve().parent / "fixtures" / "video" / "explicativa.json"
LIMITS = Path(__file__).resolve().parent / "fixtures" / "video" / "limites.json"

STAGE = (520, 180, 1864, 916)  # inside the wide stage, below its tab (left, top, right, bottom)
BAND = (60, 960, 1860, 1044)


@unittest.skipUnless(PROJECT, "set AI_TUTOR_REMOTION_PROJECT to an installed Remotion project")
class RemotionRenderIntegrationTests(unittest.TestCase):
    def render_and_probe(self, script: dict, script_path: Path | None = None) -> tuple[float, float, dict]:
        """Render ``script`` over 2 s silent steps; return (total, expected total, ffprobe output)."""

        project = Path(PROJECT)
        self.assertTrue(project_ready(project), f"not installed: {project}")
        ffprobe = shutil.which("ffprobe")
        if ffprobe is None:
            self.skipTest("ffprobe is not on PATH")
        self.assertEqual(validate_video_script(script), [])
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "audio"
            write_all_wavs(script, audio, seconds=2.0)
            out = Path(tmp) / "aula com espaço.mp4"
            total = render_remotion(script, script_path or Path(tmp) / "roteiro.json", audio, out, project)
            expected = build_timeline(join_speech(script, audio).seconds)[-1][2]
            probe = json.loads(subprocess.run(
                [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)],
                capture_output=True, text=True, check=True).stdout)
            self.assertTrue(out.with_suffix(".srt").is_file())
        return total, expected, probe

    def assert_full_hd_with_subtitles(self, total: float, expected: float, probe: dict) -> None:
        streams = {kind: [s for s in probe["streams"] if s["codec_type"] == kind]
                   for kind in ("video", "audio", "subtitle")}
        self.assertEqual((streams["video"][0]["width"], streams["video"][0]["height"]), (1920, 1080))
        self.assertEqual(len(streams["subtitle"]), 1)
        self.assertEqual(len(streams["audio"]), 1)
        self.assertAlmostEqual(total, expected, places=6)
        self.assertAlmostEqual(float(probe["format"]["duration"]), expected, delta=0.1)

    def test_renders_full_hd_with_a_subtitle_track_and_the_timeline_length(self):
        self.assert_full_hd_with_subtitles(*self.render_and_probe(SCRIPT))

    def test_renders_every_still_scene_type(self):
        script = json.loads(STILL_SCENES.read_text(encoding="utf-8"))
        self.assert_full_hd_with_subtitles(*self.render_and_probe(script))

    def test_renders_the_frame_fields(self):
        script = json.loads(MOLDURA.read_text(encoding="utf-8"))
        self.assert_full_hd_with_subtitles(*self.render_and_probe(script, MOLDURA))

    def test_renders_lessons_in_another_programming_language_and_in_english(self):
        for path in OTHER_LESSONS:
            with self.subTest(path.name):
                self.assert_full_hd_with_subtitles(
                    *self.render_and_probe(json.loads(path.read_text(encoding="utf-8")), path))

    def test_renders_the_explainer_template(self):
        script = json.loads(EXPLAINER.read_text(encoding="utf-8"))
        self.assert_full_hd_with_subtitles(*self.render_and_probe(script, EXPLAINER))

    def test_renders_the_ide_scene(self):
        self.assert_full_hd_with_subtitles(*self.render_and_probe(copy.deepcopy(IDE_SCRIPT)))

    def test_renders_the_whole_editorial_script_with_its_custom_scene(self):
        script = json.loads(EDITORIAL.read_text(encoding="utf-8"))
        self.assert_full_hd_with_subtitles(*self.render_and_probe(script, EDITORIAL))

    def test_custom_scene_with_a_syntax_error_stops_at_the_preflight(self):
        project = Path(PROJECT)
        script = json.loads(EDITORIAL.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "cenas").mkdir()
            broken = EDITORIAL.parent / "cenas" / "exemplo.tsx"
            (folder / "cenas" / "exemplo.tsx").write_text(
                broken.read_text(encoding="utf-8").replace("return (", "return ((", 1), encoding="utf-8")
            write_all_wavs(script, folder / "audio", seconds=2.0)
            out = folder / "aula.mp4"
            with self.assertRaises(RuntimeError) as caught:
                render_remotion(script, folder / "roteiro.json", folder / "audio", out, project)
            self.assertFalse(out.exists())
        self.assertIn("scene 5 (custom: cenas/exemplo.tsx) failed", str(caught.exception))


@unittest.skipUnless(PROJECT, "set AI_TUTOR_REMOTION_PROJECT to an installed Remotion project")
class RemotionLayoutTests(unittest.TestCase):
    """Where the content sits on the stage, read from the pixels of one still per scene."""

    def drawn_rows(self, path: Path, step: str, box: tuple[int, int, int, int]) -> list[int]:
        """Rows of ``box`` (counted from its top) with something drawn on the flat background."""

        left, top, right, bottom = box
        width, height = right - left, bottom - top
        script = json.loads(path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            write_all_wavs(script, Path(tmp) / "audio", seconds=2.0)
            still = render_still(script, path, Path(tmp) / "audio", Path(PROJECT), step, Path(tmp) / "still.png")
            pixels = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(still), "-vf", f"crop={width}:{height}:{left}:{top}",
                 "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        rows = [pixels[y * width:(y + 1) * width] for y in range(height)]
        return [y for y, row in enumerate(rows) if max(row) - min(row) > 8]

    def assert_centered(self, path: Path, step: str) -> None:
        rows = self.drawn_rows(path, step, STAGE)
        above, below = rows[0], STAGE[3] - STAGE[1] - 1 - rows[-1]
        self.assertLess(abs(above - below), 24, f"{step}: {above} px above the content, {below} px below")

    def test_few_items_are_centered(self):
        self.assert_centered(STILL_SCENES, "s02_p03")

    def test_few_questions_are_centered(self):
        self.assert_centered(STILL_SCENES, "s06_p02")

    def test_short_comparison_is_centered(self):
        self.assert_centered(STILL_SCENES, "s05_p03")

    def test_short_comparison_has_no_half_empty_cards(self):
        self.assertGreater(self.drawn_rows(STILL_SCENES, "s05_p03", STAGE)[0], 60)

    def test_items_do_not_move_when_the_next_one_enters(self):
        first = self.drawn_rows(STILL_SCENES, "s02_p01", STAGE)
        every = self.drawn_rows(STILL_SCENES, "s02_p03", STAGE)
        self.assertEqual(first[0], every[0])

    def test_scenes_at_the_limits_stay_inside_the_stage(self):
        for step in ("s01_p01", "s02_p01", "s03_p01", "s04_p01", "s05_p03", "s06_p01"):
            with self.subTest(step=step):
                rows = self.drawn_rows(LIMITS, step, STAGE)
                self.assertGreater(rows[0], 8)
                self.assertLess(rows[-1], STAGE[3] - STAGE[1] - 9)

    def test_band_is_empty_without_a_key(self):
        self.assertEqual([], self.drawn_rows(STILL_SCENES, "s02_p03", BAND))

    def test_band_shows_the_key(self):
        self.assertNotEqual([], self.drawn_rows(MOLDURA, "s02_p01", BAND))


if __name__ == "__main__":
    unittest.main()
