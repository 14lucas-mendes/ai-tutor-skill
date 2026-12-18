import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import editorial_scenes
from scripts.editorial_scenes import load_clips, needs_remotion
from scripts.remotion_render import build_props, render_remotion
from scripts.video_lesson import validate_video_script
from tests.test_remotion_render import FakeRunner, fake_project, step_seconds_for, write_all_wavs
from tests.test_video_lesson import SCRIPT

CLIP = {"type": "clip", "title": "Abertura", "clip": "vinheta.mp4", "steps": [{"say": "Bem-vindo."}]}


def with_clip(clip: dict = CLIP) -> dict:
    script = copy.deepcopy(SCRIPT)
    script["scenes"].insert(0, copy.deepcopy(clip))
    return script


class ClipTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.clips = Path(self.tmp.name) / "clips"
        self.clips.mkdir()
        (self.clips / "vinheta.mp4").write_bytes(b"mp4")
        manifest = {"clips": [{"file": "vinheta.mp4", "seconds": 4.0},
                              {"file": "../fora.mp4", "seconds": 2.0},
                              {"file": "sem-duracao.mp4"},
                              {"file": "listado.mp4", "seconds": 1.5}]}
        (self.clips / "clips.json").write_text(json.dumps(manifest), encoding="utf-8")
        patch = mock.patch.object(editorial_scenes, "CLIPS_DIR", self.clips)
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def test_manifest_keeps_only_safe_names_with_seconds(self):
        self.assertEqual(load_clips(), {"vinheta.mp4": 4.0, "listado.mp4": 1.5})

    def test_listed_clip_is_valid(self):
        self.assertEqual(validate_video_script(with_clip()), [])

    def test_unknown_clip_lists_the_available_ones(self):
        errors = validate_video_script(with_clip(dict(CLIP, clip="C:/Users/outro/x.mp4")))
        self.assertEqual(len(errors), 1)
        self.assertIn("listado.mp4, vinheta.mp4", errors[0])

    def test_listed_but_missing_file(self):
        errors = validate_video_script(with_clip(dict(CLIP, clip="listado.mp4")))
        self.assertIn("file is missing", errors[0])

    def test_only_remotion_draws_clips(self):
        self.assertEqual(needs_remotion(with_clip()), ["scene 1 (clip) needs the Remotion renderer"])

    def test_props_carry_clip_seconds(self):
        script = with_clip()
        props = build_props(script, step_seconds_for(script, [1.0] * 20), audio_file="a.wav")
        self.assertEqual(props["scenes"][0]["scene"]["clip_seconds"], 4.0)

    @mock.patch("scripts.remotion_render.shutil.which", lambda name: f"C:/tools/{name}.cmd")
    def test_render_copies_only_used_clips(self):
        script = with_clip()
        root = Path(self.tmp.name)
        project = fake_project(root)
        write_all_wavs(script, root / "audio")
        render_remotion(script, root / "roteiro.json", root / "audio", root / "aula.mp4", project,
                        runner=FakeRunner())
        self.assertEqual([p.name for p in (project / "public" / "clips").iterdir()], ["vinheta.mp4"])


class NoManifestTests(unittest.TestCase):
    def test_no_manifest_means_no_clips(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(editorial_scenes, "CLIPS_DIR", Path(tmp)):
            self.assertEqual(load_clips(), {})
            self.assertIn("none yet", validate_video_script(with_clip())[0])

    def test_shipped_manifest_is_valid_and_empty(self):
        self.assertEqual(load_clips(), {})


if __name__ == "__main__":
    unittest.main()
