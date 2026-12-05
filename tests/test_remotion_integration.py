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

from scripts.remotion_render import project_ready, render_remotion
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


@unittest.skipUnless(PROJECT, "set AI_TUTOR_REMOTION_PROJECT to an installed Remotion project")
class RemotionRenderIntegrationTests(unittest.TestCase):
    def render_and_probe(self, script: dict) -> tuple[float, float, dict]:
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
            total = render_remotion(script, Path(tmp) / "roteiro.json", audio, out, project)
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

    def test_renders_the_ide_scene(self):
        self.assert_full_hd_with_subtitles(*self.render_and_probe(copy.deepcopy(IDE_SCRIPT)))

    def test_renders_data_terminal_and_board(self):
        script = json.loads(EDITORIAL.read_text(encoding="utf-8"))
        script["scenes"] = [scene for scene in script["scenes"] if scene["type"] != "custom"]
        self.assert_full_hd_with_subtitles(*self.render_and_probe(script))


if __name__ == "__main__":
    unittest.main()
