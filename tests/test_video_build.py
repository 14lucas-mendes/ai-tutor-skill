import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import video_lesson
from scripts.video_lesson import main, missing_audio, stale_audio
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
        self.match = 0.98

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
        return self.match, [("import", "importa")]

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
        warnings = io.StringIO()
        with contextlib.redirect_stderr(warnings):
            self.run_build("--reuse-audio")
        self.assertEqual(self.stages[0], "render")
        self.assertIn("no manifest.json", warnings.getvalue())

    def test_low_speech_match_fails_the_build(self):
        self.match = 0.41
        output = io.StringIO()
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(output):
            main(["build", str(self.script_path), "--out-dir", str(self.out), "--voice", "sapi"])
        self.assertIn("BUILD: FAIL at check", str(caught.exception))
        self.assertIn("41.0%", str(caught.exception))
        self.assertIn("importa", output.getvalue())

    def test_min_match_can_be_lowered(self):
        self.match = 0.41
        self.assertIn("BUILD: PASS", self.run_build("--min-match", "0.4"))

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


class StaleAudioTests(unittest.TestCase):
    """The audio folder remembers what was spoken, so audio of an older script is not reused."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.audio = Path(self.tmp.name) / "audio"
        self.script = {**copy.deepcopy(SCRIPT), "pronunciation": {}}
        self.speak()

    def speak(self):
        with mock.patch.object(video_lesson, "speak_texts",
                               side_effect=lambda jobs, **kwargs: [path.write_bytes(b"wav") for path, _ in jobs]):
            video_lesson.synthesize(self.script, self.audio, voice="piper", model=Path("voz.onnx"))

    def test_same_script_is_fresh(self):
        self.assertEqual([], stale_audio(self.script, self.audio))

    def test_changed_text_is_stale(self):
        self.script["scenes"][0]["steps"][0]["say"] = "Outra fala."
        self.assertEqual(["s01_p01"], stale_audio(self.script, self.audio))

    def test_inserted_scene_makes_the_moved_steps_stale(self):
        self.script["scenes"].insert(0, {"type": "title", "title": "Nova", "subtitle": "x",
                                         "steps": [{"say": "Cena nova no começo."}]})
        self.assertIn("s01_p01", stale_audio(self.script, self.audio))

    def test_changed_pronunciation_is_stale(self):
        word = self.script["scenes"][0]["steps"][0]["say"].split()[0]
        self.script["pronunciation"] = {word: "outra coisa"}
        self.assertIn("s01_p01", stale_audio(self.script, self.audio))

    def test_audio_without_a_record_is_unknown(self):
        (self.audio / "manifest.json").unlink()
        self.assertIsNone(stale_audio(self.script, self.audio))

    def test_interrupted_speech_leaves_no_old_record(self):
        with mock.patch.object(video_lesson, "speak_texts", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                video_lesson.synthesize(self.script, self.audio, voice="piper", model=Path("voz.onnx"))
        self.assertIsNone(stale_audio(self.script, self.audio))

    def run_stale(self, *command):
        self.script["scenes"][0]["steps"][0]["say"] = "Outra fala."
        path = Path(self.tmp.name) / "roteiro.json"
        path.write_text(json.dumps(self.script), encoding="utf-8")
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            main([command[0], str(path), *command[1:]])
        return str(caught.exception)

    def test_build_refuses_stale_audio(self):
        message = self.run_stale("build", "--out-dir", self.tmp.name, "--reuse-audio")
        self.assertTrue(message.startswith("BUILD: FAIL at speak"), message)
        self.assertIn("s01_p01", message)

    def test_render_refuses_stale_audio(self):
        message = self.run_stale("render", "--audio", str(self.audio), "--out", str(Path(self.tmp.name) / "a.mp4"))
        self.assertIn("VIDEO: FAIL", message)
        self.assertIn("s01_p01", message)


class CheckLanguageTests(unittest.TestCase):
    """The transcription follows the script language, so a lesson in English can pass the check."""

    def heard_language(self, **fields):
        whisper = mock.Mock()
        whisper.WhisperModel.return_value.transcribe.return_value = ([], None)
        with mock.patch.dict("sys.modules", {"faster_whisper": whisper}):
            video_lesson.check_speech({**SCRIPT, **fields}, Path("aula.mp4"))
        return whisper.WhisperModel.return_value.transcribe.call_args.kwargs["language"]

    def test_portuguese_is_the_default(self):
        self.assertEqual("pt", self.heard_language())

    def test_another_subtitle_language_is_detected(self):
        self.assertIsNone(self.heard_language(subtitle_language="eng"))


if __name__ == "__main__":
    unittest.main()
