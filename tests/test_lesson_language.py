import contextlib
import copy
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import audio_review, video_lesson
from scripts.frame_fields import frame_warnings
from scripts.lesson_language import LABELS_FILE, label_language, language_warnings, lesson_language, subtitle_code
from scripts.remotion_render import build_props
from scripts.video_lesson import validate_video_script
from tests.test_audio_review import SCRIPT as AUDIO
from tests.test_remotion_render import step_seconds_for
from tests.test_video_lesson import SCRIPT

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "video"
SOURCE = Path(__file__).resolve().parents[1] / "remotion" / "src"


class LessonLanguageTests(unittest.TestCase):
    def test_language_of_the_labels_and_of_the_subtitle_track(self):
        for fields, language, labels, subtitles in (
            ({}, "pt", "pt", "por"),
            ({"language": "pt-BR"}, "pt", "pt", "por"),
            ({"language": "EN-us"}, "en", "en", "eng"),
            ({"language": "es"}, "es", "es", "spa"),
            ({"language": "fr"}, "fr", "en", "und"),
            ({"language": "fr", "subtitle_language": "fra"}, "fr", "en", "fra"),
            ({"subtitle_language": "eng"}, "en", "en", "eng"),  # scripts written before `language`
            ({"subtitle_language": "fra"}, "fra", "en", "fra"),
            ({"language": "en", "subtitle_language": "por"}, "en", "en", "por"),
        ):
            with self.subTest(fields):
                self.assertEqual((language, labels, subtitles),
                                 (lesson_language(fields), label_language(fields), subtitle_code(fields)))

    def test_invalid_language_fails_validation(self):
        for value in ("Português", "", 3, None, "en_US", "e"):
            with self.subTest(value=value):
                self.assertEqual(["language must be a code such as pt-BR, en or es"],
                                 validate_video_script({**SCRIPT, "language": value}))
        self.assertEqual([], validate_video_script({**SCRIPT, "language": "pt-BR"}))

    def test_invalid_language_of_an_audio_fails_validation(self):
        self.assertEqual([], audio_review.validate_audio_script({**AUDIO, "language": "en"}))
        self.assertEqual(["language must be a code such as pt-BR, en or es"],
                         audio_review.validate_audio_script({**AUDIO, "language": "inglês"}))

    def test_validate_prints_the_warnings_of_language_and_colors(self):
        script = copy.deepcopy(SCRIPT)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("sys.modules", {"pygments": None, "pygments.lexers": None}), \
                contextlib.redirect_stderr(io.StringIO()) as shown:
            path = Path(tmp) / "a.json"
            path.write_text(json.dumps({**script, "language": "fr"}), encoding="utf-8")
            video_lesson._load(path)
        self.assertIn("no labels in 'fr'", shown.getvalue())
        self.assertIn("pygments is not installed", shown.getvalue())

    def test_language_without_labels_warns(self):
        self.assertEqual([], language_warnings({"language": "es"}))
        self.assertEqual(["the frame has no labels in 'fr'; they are drawn in English"], language_warnings({"language": "fr"}))

    def test_props_carry_the_language_and_no_invented_path(self):
        props = build_props({**SCRIPT, "language": "en-US"}, step_seconds_for(SCRIPT, [2.0] * 20), audio_file="a.wav")
        self.assertEqual(("en", []), (props["language"], props["path"]))

    def test_transcription_follows_the_language(self):
        for module, name in ((video_lesson, "check_speech"), (audio_review, "check_audio")):
            for fields, heard in (({}, "pt"), ({"language": "pt-BR"}, "pt"), ({"language": "en"}, None)):
                with self.subTest(name, **fields):
                    whisper = mock.Mock()
                    whisper.WhisperModel.return_value.transcribe.return_value = ([], None)
                    script = {**SCRIPT, **fields}
                    with mock.patch.dict("sys.modules", {"faster_whisper": whisper}), \
                            mock.patch.object(audio_review, "spoken_texts", return_value=[]):
                        getattr(module, name)(script, Path("a.mp4"))
                    self.assertEqual(heard, whisper.WhisperModel.return_value.transcribe.call_args.kwargs["language"])


class OtherLessonsTests(unittest.TestCase):
    """The two lessons that show the video is not only for Python in Portuguese."""

    def test_they_are_valid_and_fit_the_stage(self):
        for name in ("aula-sql.json", "aula-estatistica-en.json"):
            script = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            with self.subTest(name):
                self.assertEqual([], validate_video_script(script))
                self.assertEqual([], frame_warnings(script) + language_warnings(script))


class LabelsTests(unittest.TestCase):
    def setUp(self):
        self.labels = json.loads(LABELS_FILE.read_text(encoding="utf-8"))

    def test_every_language_has_every_label_and_placeholder(self):
        reference = self.labels["pt"]
        for language, labels in self.labels.items():
            with self.subTest(language):
                self.assertEqual(reference.keys(), labels.keys())
                for key, value in labels.items():
                    self.assertTrue(value.strip(), key)
                    self.assertEqual(set(re.findall(r"\{\w+\}", reference[key])), set(re.findall(r"\{\w+\}", value)), key)

    def test_components_have_no_fixed_portuguese_text(self):
        fixed = {value.split("{")[0].strip() for key, value in self.labels["pt"].items() if key != "terminal"}
        for path in [*SOURCE.rglob("*.tsx"), SOURCE / "style" / "themes.ts"]:
            code = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8"), flags=re.S)
            shown = re.findall(r"[\"'`>]([^\"'`<>{}\n]+)", code)
            with self.subTest(path.name):
                self.assertEqual(set(), {text.strip() for text in shown} & (fixed | {"Python"}))


if __name__ == "__main__":
    unittest.main()
