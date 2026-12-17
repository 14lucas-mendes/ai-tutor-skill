import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import video_lesson
from scripts.video_lesson import main, missing_audio
from tests.test_remotion_render import write_all_wavs
from tests.test_video_lesson import SCRIPT


class BuildTests(unittest.TestCase):
    """``build`` chains the stages; every tool is replaced by a fake that records its stage."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.script_path = self.root / "roteiro.json"
        self.script_path.write_text(json.dumps(SCRIPT), encoding="utf-8")
        self.out = self.root / "aula"
        self.stages: list[str] = []
        remotion = mock.Mock()
        remotion.choose_renderer.return_value = "remotion"
        remotion.render_remotion.side_effect = self._render
        remotion.contact_sheet.side_effect = lambda video, out: self.stages.append("sheet")
        patches = [
            mock.patch.object(video_lesson, "synthesize", side_effect=self._speak),
            mock.patch.object(video_lesson, "_remotion", return_value=remotion),
            mock.patch.object(video_lesson, "make_thumbnail", side_effect=lambda *a: self.stages.append("thumbnail")),
            mock.patch.object(video_lesson, "verify_delivery", side_effect=self._verify),
            mock.patch.object(video_lesson, "check_speech", side_effect=self._check),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.remotion = remotion
        self.problems: list[str] = []

    def tearDown(self):
        self.tmp.cleanup()

    def _speak(self, script, out_dir, **kwargs):
        self.stages.append("speak")
        write_all_wavs(script, out_dir)
        return [], kwargs["voice"]

    def _render(self, script, script_path, audio, out, project, concurrency=None):
        self.stages.append("render")
        self.concurrency = concurrency
        return 12.0

    def _verify(self, video, total):
        self.stages.append("verify")
        return self.problems

    def _check(self, script, video, model):
        self.stages.append("check")
        return 0.98, []

    def run_build(self, *extra: str) -> str:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main(["build", str(self.script_path), "--out-dir", str(self.out), "--voice", "sapi", *extra])
        return output.getvalue()

    def test_stages_run_in_order_and_pass(self):
        printed = self.run_build("--concurrency", "4")
        self.assertEqual(self.stages, ["speak", "render", "thumbnail", "verify", "sheet", "check"])
        self.assertEqual(self.concurrency, "4")
        self.assertIn("BUILD: PASS", printed)
        self.assertIn("aula.thumb.jpg", printed)

    def test_skip_check(self):
        printed = self.run_build("--skip-check")
        self.assertNotIn("check", self.stages)
        self.assertIn("skipped", printed)

    def test_verify_problems_stop_the_build(self):
        self.problems = ["loudness is -30.0 LUFS, the target is -16 LUFS"]
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            main(["build", str(self.script_path), "--out-dir", str(self.out), "--voice", "sapi"])
        self.assertIn("BUILD: FAIL at verify", str(caught.exception))
        self.assertIn("-30.0 LUFS", str(caught.exception))
        self.assertNotIn("sheet", self.stages)

    def test_reuse_audio_names_missing_files(self):
        write_all_wavs(SCRIPT, self.out / "audio")
        (self.out / "audio" / "s02_p02.wav").unlink()
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            main(["build", str(self.script_path), "--out-dir", str(self.out), "--reuse-audio"])
        message = str(caught.exception)
        self.assertTrue(message.startswith("BUILD: FAIL at speak"), message)
        self.assertIn("s02_p02.wav", message)
        self.assertEqual(self.stages, [])

    def test_reuse_audio_skips_speech(self):
        write_all_wavs(SCRIPT, self.out / "audio")
        self.run_build("--reuse-audio")
        self.assertEqual(self.stages[0], "render")

    def test_render_failure_names_the_stage(self):
        self.remotion.render_remotion.side_effect = RuntimeError("npx was not found on PATH")
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            main(["build", str(self.script_path), "--out-dir", str(self.out), "--voice", "sapi"])
        self.assertEqual(str(caught.exception), "BUILD: FAIL at render - npx was not found on PATH")

    def test_cloud_voice_without_consent_is_refused(self):
        with mock.patch.object(video_lesson, "synthesize",
                               side_effect=ValueError("pass --external-ok only after the learner consents")):
            with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
                main(["build", str(self.script_path), "--out-dir", str(self.out), "--voice", "openrouter",
                      "--cloud-model", "m", "--cloud-voice", "v"])
        self.assertIn("BUILD: FAIL at speak", str(caught.exception))
        self.assertIn("--external-ok", str(caught.exception))

    def test_missing_checker_suggests_skip(self):
        video_lesson.check_speech.side_effect = ModuleNotFoundError("No module named 'faster_whisper'")
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            main(["build", str(self.script_path), "--out-dir", str(self.out), "--voice", "sapi"])
        self.assertIn("BUILD: FAIL at check", str(caught.exception))
        self.assertIn("--skip-check", str(caught.exception))


class MissingAudioTests(unittest.TestCase):
    def test_lists_only_missing(self):
        script = copy.deepcopy(SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            write_all_wavs(script, Path(tmp))
            (Path(tmp) / "s01_p01.wav").unlink()
            self.assertEqual(missing_audio(script, Path(tmp)), ["s01_p01.wav"])


if __name__ == "__main__":
    unittest.main()
