"""End-to-end render with the real Remotion project (needs Node, the studio install and ffmpeg).

Skipped unless ``AI_TUTOR_REMOTION_PROJECT`` names an installed project, so CI never runs it.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.remotion_render import project_ready, render_remotion
from scripts.video_lesson import build_timeline, join_speech, validate_video_script
from tests.test_remotion_render import write_all_wavs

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


@unittest.skipUnless(PROJECT, "set AI_TUTOR_REMOTION_PROJECT to an installed Remotion project")
class RemotionRenderIntegrationTests(unittest.TestCase):
    def test_renders_full_hd_with_a_subtitle_track_and_the_timeline_length(self):
        project = Path(PROJECT)
        self.assertTrue(project_ready(project), f"not installed: {project}")
        ffprobe = shutil.which("ffprobe")
        if ffprobe is None:
            self.skipTest("ffprobe is not on PATH")
        self.assertEqual(validate_video_script(SCRIPT), [])
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "audio"
            write_all_wavs(SCRIPT, audio, seconds=2.0)
            out = Path(tmp) / "aula com espaço.mp4"
            total = render_remotion(SCRIPT, Path(tmp) / "roteiro.json", audio, out, project)
            expected = build_timeline(join_speech(SCRIPT, audio).seconds)[-1][2]
            probe = json.loads(subprocess.run(
                [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)],
                capture_output=True, text=True, check=True).stdout)
            self.assertTrue(out.with_suffix(".srt").is_file())
        video = [s for s in probe["streams"] if s["codec_type"] == "video"]
        subtitles = [s for s in probe["streams"] if s["codec_type"] == "subtitle"]
        audio_streams = [s for s in probe["streams"] if s["codec_type"] == "audio"]
        self.assertEqual((video[0]["width"], video[0]["height"]), (1920, 1080))
        self.assertEqual(len(subtitles), 1)
        self.assertEqual(len(audio_streams), 1)
        self.assertAlmostEqual(total, expected, places=6)
        self.assertAlmostEqual(float(probe["format"]["duration"]), expected, delta=0.1)


if __name__ == "__main__":
    unittest.main()
