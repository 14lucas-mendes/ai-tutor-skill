import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

from scripts import remotion_render
from scripts.remotion_render import (build_props, choose_renderer, cue_seconds, install_project, render_remotion,
                                     studio_lock, style_version, sync_project)
from scripts.video_lesson import PAUSE_SECONDS, build_timeline, join_speech, main
from tests.test_ide_scene import IDE_SCENE
from tests.test_video_finish import LOUDNORM_OUTPUT
from tests.test_video_lesson import SCRIPT as OLD_SCRIPT


class FakeRunner:
    """Records commands instead of running npm, npx or ffmpeg.

    The loudness measurement gets a loudnorm report, and an ffmpeg run that writes a WAV
    copies its input there, so the normalized speech exists like after a real run.
    """

    def __init__(self):
        self.calls: list[tuple[list[str], object]] = []
        self.props: dict | None = None

    def __call__(self, args, cwd=None, check=False, **kwargs):
        self.calls.append((list(args), cwd))
        for arg in args:
            if isinstance(arg, str) and arg.startswith("--props="):
                self.props = json.loads(Path(arg[len("--props="):]).read_text(encoding="utf-8"))
        if args and args[0] == "ffmpeg":
            if any("print_format=json" in str(arg) for arg in args):
                return mock.Mock(returncode=0, stdout="", stderr=LOUDNORM_OUTPUT)
            if str(args[-1]).endswith(".wav"):
                shutil.copyfile(args[args.index("-i") + 1], args[-1])
        return mock.Mock(returncode=0, stdout="", stderr="")

    def remotion_calls(self) -> list[tuple[list[str], object]]:
        return [(args, cwd) for args, cwd in self.calls if len(args) > 1 and args[1] == "remotion"]


def write_all_wavs(script: dict, folder: Path, seconds: float = 1.0) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for n, scene in enumerate(script["scenes"], 1):
        for m, _ in enumerate(scene["steps"], 1):
            write_wav(folder / f"s{n:02d}_p{m:02d}.wav", seconds)


def fake_project(root: Path) -> Path:
    project = root / "meu projeto"
    (project / "node_modules" / "remotion").mkdir(parents=True)
    (project / "node_modules" / "remotion" / "package.json").write_text("{}", encoding="utf-8")
    return project


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "video" / "editorial.json"
STILL_SCRIPT_PATH = ROOT / "tests" / "fixtures" / "video" / "still-scenes.json"  # Pillow-only scene types


def editorial() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def step_seconds_for(script: dict, speech: list[float]) -> dict[str, tuple[float, float]]:
    ids = [f"s{n:02d}_p{m:02d}" for n, scene in enumerate(script["scenes"], 1)
           for m, _ in enumerate(scene["steps"], 1)]
    return {step_id: (s, s + PAUSE_SECONDS) for step_id, s in zip(ids, speech)}


def write_wav(path: Path, seconds: float, rate: int = 16000, channels: int = 1) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * channels * int(seconds * rate))


IDE_SCRIPT = {
    "schema_version": 1, "title": "Ide", "lesson_id": "lesson_01", "source_ids": ["s"],
    "scenes": [copy.deepcopy(IDE_SCENE),
               {"type": "questions", "title": "Q", "items": ["Why?"], "steps": [{"say": "Why?"}]}],
}


class CueTests(unittest.TestCase):
    def test_cue_seconds_share_and_cap(self):
        self.assertAlmostEqual(cue_seconds("abcd efgh", "efgh", 4.0), 5 / 9 * 4.0)
        self.assertAlmostEqual(cue_seconds("abcdefghijkl fim", "fim", 4.0), 0.75 * 4.0)
        self.assertEqual(cue_seconds("abc", "abc", 4.0), 0.0)

    def test_cue_uses_first_occurrence(self):
        self.assertAlmostEqual(cue_seconds("ab xy ab xy", "xy", 11.0), 3.0)


class PropsTests(unittest.TestCase):
    def test_props_timeline_matches_build_timeline(self):
        script = editorial()
        count = sum(len(scene["steps"]) for scene in script["scenes"])
        speech = [2.0 + k for k in range(count)]
        props = build_props(script, step_seconds_for(script, speech), audio_file="lesson-audio.wav")
        steps = [step for scene in props["scenes"] for step in scene["steps"]]
        for step, (start, speech_end, end) in zip(steps, build_timeline(speech)):
            self.assertAlmostEqual(step["start"], start)
            self.assertAlmostEqual(step["start"] + step["speech"], speech_end)
            self.assertAlmostEqual(step["end"], end)
        first = props["scenes"][1]
        self.assertEqual(first["start"], first["steps"][0]["start"])
        self.assertEqual(first["end"], first["steps"][-1]["end"])

    def test_props_header(self):
        script = editorial()
        props = build_props(script, step_seconds_for(script, [1.0] * 20), audio_file="lesson-audio.wav")
        self.assertEqual((props["fps"], props["width"], props["height"]), (30, 1920, 1080))
        self.assertEqual(props["audio"], "lesson-audio.wav")
        self.assertEqual(props["theme"], "programacao")
        self.assertEqual(props["style_version"], style_version())
        self.assertEqual(props["scenes"][1]["type"], "data")
        self.assertNotIn("steps", props["scenes"][1]["scene"])

    def test_style_version_is_2(self):
        self.assertEqual(style_version(), "2.0.0")

    def test_theme_defaults_to_programacao(self):
        script = editorial()
        del script["theme"]
        props = build_props(script, step_seconds_for(script, [1.0] * 20), audio_file="a.wav")
        self.assertEqual(props["theme"], "programacao")

    def test_props_add_at_s_without_touching_script(self):
        script = editorial()
        before = copy.deepcopy(script)
        props = build_props(script, step_seconds_for(script, [4.0] * 20), audio_file="a.wav")
        self.assertEqual(script, before)
        row = props["scenes"][1]["steps"][0]["step"]["rows"][1]
        say = script["scenes"][1]["steps"][0]["say"]
        self.assertAlmostEqual(row["at_s"], cue_seconds(say, "passageiros", 4.0), places=3)
        mark = props["scenes"][4]["steps"][0]["step"]["mark"]
        self.assertIn("at_s", mark)

    def test_duration_frames_rounds_up(self):
        script = editorial()
        count = sum(len(scene["steps"]) for scene in script["scenes"])
        speech = [1.01] * count
        props = build_props(script, step_seconds_for(script, speech), audio_file="a.wav")
        end = build_timeline(speech)[-1][2]
        self.assertEqual(props["duration_frames"], int(-(-end * 30 // 1)))
        self.assertGreaterEqual(props["duration_frames"] / 30, end)

    def test_ide_scene_gets_shots(self):
        script = copy.deepcopy(IDE_SCRIPT)
        count = sum(len(scene["steps"]) for scene in script["scenes"])
        props = build_props(script, step_seconds_for(script, [3.0] * count), audio_file="a.wav")
        for step in props["scenes"][0]["steps"]:
            shots = step["shots"]
            self.assertEqual(shots[0]["t"], 0.0)
            self.assertTrue(all(a["t"] < b["t"] for a, b in zip(shots, shots[1:])))
            self.assertLess(shots[-1]["t"], step["end"] - step["start"])
            self.assertIn("chars", shots[-1]["screen"])
            self.assertIn("terminal", shots[-1]["screen"])
        self.assertNotIn("shots", props["scenes"][1]["steps"][0])


class JoinSpeechTests(unittest.TestCase):
    def test_join_speech_reads_steps_in_order(self):
        script = copy.deepcopy(IDE_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp)
            ids = [f"s{n:02d}_p{m:02d}" for n, scene in enumerate(script["scenes"], 1)
                   for m, _ in enumerate(scene["steps"], 1)]
            for k, step_id in enumerate(ids):
                write_wav(audio / f"{step_id}.wav", 1.0 + k)
            speech = join_speech(script, audio)
        self.assertEqual(speech.seconds, [1.0 + k for k in range(len(ids))])
        self.assertAlmostEqual(speech.step_seconds[ids[0]][1], 1.0 + PAUSE_SECONDS)

    def test_join_speech_rejects_mixed_formats(self):
        script = copy.deepcopy(IDE_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp)
            ids = [f"s{n:02d}_p{m:02d}" for n, scene in enumerate(script["scenes"], 1)
                   for m, _ in enumerate(scene["steps"], 1)]
            for k, step_id in enumerate(ids):
                write_wav(audio / f"{step_id}.wav", 1.0, rate=16000 if k == 0 else 22050)
            with self.assertRaises(ValueError):
                join_speech(script, audio)


@mock.patch("scripts.remotion_render.shutil.which", lambda name: f"C:/tools/{name}.cmd")
class ProjectTests(unittest.TestCase):
    def test_install_needs_download_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = FakeRunner()
            with self.assertRaises(ValueError) as caught:
                install_project(Path(tmp), download_ok=False, runner=runner)
            self.assertIn("--download-ok", str(caught.exception))
            self.assertEqual(runner.calls, [])

    def test_install_copies_lock_and_runs_npm_ci(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "estudio" / "video-remotion"
            runner = FakeRunner()
            install_project(project, download_ok=True, runner=runner)
            self.assertTrue((project / "package.json").is_file())
            self.assertTrue((project / "package-lock.json").is_file())
            self.assertTrue((project / "src" / "index.ts").is_file())
            self.assertEqual(runner.calls[0], (["C:/tools/npm.cmd", "ci"], project))

    def test_install_also_downloads_the_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = FakeRunner()
            install_project(Path(tmp) / "projeto", download_ok=True, runner=runner)
            self.assertEqual(runner.calls[1][0], ["C:/tools/npx.cmd", "remotion", "browser", "ensure"])

    def test_browser_download_failure_is_explained(self):
        def runner(args, **kwargs):
            if "browser" in args:
                raise subprocess.CalledProcessError(1, args)

        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(RuntimeError) as caught:
            install_project(Path(tmp) / "projeto", download_ok=True, runner=runner)
        self.assertIn("Chrome Headless Shell", str(caught.exception))

    def test_install_consent_message_names_the_browser(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError) as caught:
            install_project(Path(tmp), download_ok=False, runner=FakeRunner())
        self.assertIn("Chrome", str(caught.exception))

    def test_second_render_in_the_same_studio_is_refused(self):
        script = copy.deepcopy(OLD_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            write_all_wavs(script, root / "audio")
            runner = FakeRunner()
            with studio_lock(project):
                with self.assertRaises(RuntimeError) as caught:
                    render_remotion(script, root / "roteiro.json", root / "audio", root / "aula.mp4", project, runner)
            self.assertIn("another render", str(caught.exception))
            self.assertEqual(runner.calls, [])
            self.assertFalse((project / "src").exists())

    def test_studio_is_free_after_a_failed_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = fake_project(Path(tmp))
            with self.assertRaises(ValueError):
                with studio_lock(project):
                    raise ValueError("render failed")
            with studio_lock(project):
                pass

    def test_lock_file_left_by_a_killed_render_does_not_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = fake_project(Path(tmp))
            (project / ".render.lock").write_text("", encoding="utf-8")
            with studio_lock(project):
                pass

    def test_sync_keeps_node_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = fake_project(Path(tmp))
            (project / "src").mkdir()
            (project / "src" / "velho.tsx").write_text("old", encoding="utf-8")
            sync_project(project)
            self.assertTrue((project / "node_modules" / "remotion" / "package.json").is_file())
            self.assertFalse((project / "src" / "velho.tsx").exists())
            self.assertTrue((project / "src" / "Root.tsx").is_file())

    def test_render_command_has_props_and_no_shell(self):
        script = copy.deepcopy(OLD_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            lesson = root / "Faculdade AI" / "video"
            write_all_wavs(script, lesson / "audio")
            runner = FakeRunner()
            total = render_remotion(script, lesson / "roteiro.json", lesson / "audio", lesson / "aula.mp4",
                                    project, runner=runner)
            self.assertTrue((project / "public" / "lesson-audio.wav").is_file())
            self.assertTrue((lesson / "aula.srt").is_file())
        self.assertIn("loudnorm", " ".join(runner.calls[0][0]), "the speech is normalized before drawing")
        args, cwd = runner.remotion_calls()[0]
        self.assertEqual(args[:5], ["C:/tools/npx.cmd", "remotion", "render", "src/index.ts", "Lesson"])
        self.assertIn("--codec=h264", args)
        self.assertIn("--crf=18", args)
        self.assertIn("--pixel-format=yuv420p", args)
        self.assertIn("--color-space=bt709", args)
        self.assertFalse(any(arg.startswith("--concurrency") for arg in args))
        self.assertEqual(cwd, project)
        self.assertEqual(runner.props["duration_frames"], round(total * 30 + 0.4999))
        self.assertEqual(runner.calls[-1][0][0], "ffmpeg")
        self.assertTrue(runner.calls[-1][0][-1].endswith("aula.mp4"))

    def test_concurrency_faststart_and_subtitle_language(self):
        script = {**copy.deepcopy(OLD_SCRIPT), "language": "en-US"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            write_all_wavs(script, root / "audio")
            runner = FakeRunner()
            render_remotion(script, root / "roteiro.json", root / "audio", root / "aula.mp4", project,
                            runner=runner, concurrency="50%")
        self.assertIn("--concurrency=50%", runner.remotion_calls()[0][0])
        self.assertIn("+faststart", runner.calls[-1][0])
        self.assertIn("language=eng", runner.calls[-1][0])
        self.assertEqual("en", runner.props["language"])

    def test_still_skips_normalization(self):
        script = copy.deepcopy(OLD_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            write_all_wavs(script, root / "audio")
            runner = FakeRunner()
            remotion_render.render_still(script, root / "roteiro.json", root / "audio", project, "s01_p01",
                                         root / "q.png", runner=runner)
        self.assertFalse(any("loudnorm" in " ".join(args) for args, _ in runner.calls))

    def test_outdated_studio_project_asks_to_reinstall(self):
        script = copy.deepcopy(OLD_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            old = json.loads((ROOT / "remotion" / "package.json").read_text(encoding="utf-8"))
            del old["dependencies"]["@fontsource/geist"]
            (project / "package.json").write_text(json.dumps(old), encoding="utf-8")
            write_all_wavs(script, root / "audio")
            runner = FakeRunner()
            with self.assertRaises(RuntimeError) as caught:
                render_remotion(script, root / "roteiro.json", root / "audio", root / "aula.mp4", project,
                                runner=runner)
        self.assertIn("@fontsource/geist", str(caught.exception))
        self.assertIn("install-remotion", str(caught.exception))
        self.assertEqual(runner.remotion_calls(), [])

    def test_missing_npx_is_a_clear_error(self):
        with mock.patch("scripts.remotion_render.shutil.which", lambda name: None):
            with self.assertRaises(RuntimeError) as caught:
                remotion_render.remotion_command(Path("."), "render")
        self.assertIn("npx", str(caught.exception))


class RendererChoiceTests(unittest.TestCase):
    def test_isolated_cli_reaches_the_remotion_module(self):
        # Under ``python -I`` another installed package may also be called ``scripts``.
        video_lesson = Path(__file__).resolve().parents[1] / "scripts" / "video_lesson.py"
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, "-I", str(video_lesson), "install-remotion", "--project", tmp],
                                    capture_output=True, text=True, encoding="utf-8")
        self.assertIn("INSTALL: FAIL - installing downloads packages from npm", result.stderr)

    def test_auto_falls_back_to_pillow_when_project_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(choose_renderer("auto", None), "pillow")
            self.assertEqual(choose_renderer("auto", Path(tmp)), "pillow")

    def test_auto_uses_remotion_when_ready(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("scripts.remotion_render.shutil.which", lambda name: "npx"):
            self.assertEqual(choose_renderer("auto", fake_project(Path(tmp))), "remotion")

    def test_remotion_requested_but_missing_points_to_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit) as caught:
                choose_renderer("remotion", Path(tmp))
        self.assertIn("install-remotion", str(caught.exception))

    def test_cli_reports_render_failures_without_traceback(self):
        failures = [FileNotFoundError("audio/s01_p01.wav"), subprocess.CalledProcessError(1, ["npx", "remotion"]),
                    ValueError("mixed audio formats")]
        with tempfile.TemporaryDirectory() as tmp:
            project = fake_project(Path(tmp))
            for failure in failures:
                for command in (["render", str(FIXTURE), "--audio", tmp, "--out", str(Path(tmp) / "a.mp4")],
                                ["still", str(FIXTURE), "--audio", tmp, "--step", "s01_p01", "--out", str(Path(tmp) / "a.png")]):
                    with mock.patch("scripts.remotion_render.shutil.which", lambda name: "npx"), \
                            mock.patch("scripts.remotion_render.render_remotion", side_effect=failure), \
                            mock.patch("scripts.remotion_render.render_still", side_effect=failure):
                        with self.assertRaises(SystemExit) as caught:
                            main(command + ["--remotion-project", str(project)])
                    self.assertRegex(str(caught.exception), r"^(VIDEO|STILL): FAIL - ", (command[0], failure))

    def test_cli_reports_sheet_and_install_failures(self):
        failure = FileNotFoundError("ffprobe")
        with mock.patch("scripts.remotion_render.contact_sheet", side_effect=failure):
            with self.assertRaises(SystemExit) as caught:
                main(["sheet", "a.mp4", "--out", "f.png"])
        self.assertIn("SHEET: FAIL - ", str(caught.exception))
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("scripts.remotion_render.install_project",
                           side_effect=subprocess.CalledProcessError(1, ["npm", "ci"])):
            with self.assertRaises(SystemExit) as caught:
                main(["install-remotion", "--project", tmp, "--download-ok"])
        self.assertIn("INSTALL: FAIL - ", str(caught.exception))

    def test_cli_reports_pillow_render_failure_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("scripts.video_lesson.render_video", side_effect=FileNotFoundError("ffmpeg")):
            with self.assertRaises(SystemExit) as caught:
                main(["render", str(STILL_SCRIPT_PATH), "--audio", tmp, "--out", str(Path(tmp) / "a.mp4"),
                      "--frames", tmp, "--renderer", "pillow"])
        self.assertIn("VIDEO: FAIL - ", str(caught.exception))

    def test_pillow_refuses_editorial_scenes(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit) as caught:
                main(["render", str(FIXTURE), "--audio", tmp, "--out", str(Path(tmp) / "a.mp4"),
                      "--frames", tmp, "--renderer", "pillow"])
        self.assertIn("needs the Remotion renderer", str(caught.exception))
        self.assertIn("install-remotion", str(caught.exception))

    def test_frames_required_only_for_pillow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "roteiro.json"
            path.write_text(json.dumps(OLD_SCRIPT), encoding="utf-8")
            with self.assertRaises(SystemExit) as caught:
                main(["render", str(path), "--audio", tmp, "--out", str(Path(tmp) / "a.mp4"), "--renderer", "pillow"])
        self.assertIn("--frames", str(caught.exception))


if __name__ == "__main__":
    unittest.main()


class SheetRunner(FakeRunner):
    """Answers ffprobe with a fixed duration."""

    def __call__(self, args, cwd=None, check=False, **kwargs):
        super().__call__(args, cwd=cwd, check=check, **kwargs)
        return mock.Mock(returncode=0, stdout="10.0\n" if "ffprobe" in str(args[0]) else "", stderr="")


@mock.patch("scripts.remotion_render.shutil.which", lambda name: f"C:/tools/{name}.cmd")
class DirectorToolsTests(unittest.TestCase):
    def props(self):
        script = editorial()
        return build_props(script, step_seconds_for(script, [2.0] * 20), audio_file="a.wav")

    def test_step_frame_start_and_end(self):
        props = self.props()
        # each step lasts 2.0 s of speech + 0.6 s of pause = 78 frames
        self.assertEqual(remotion_render.step_frame(props, "s01_p01", "start"), 12)
        self.assertEqual(remotion_render.step_frame(props, "s01_p01", "end"), 77)
        self.assertEqual(remotion_render.step_frame(props, "s02_p01", "start"), 78 + 12)
        self.assertEqual(remotion_render.step_frame(props, "s02_p01"), 155)

    def test_step_frame_unknown_step_lists_ids(self):
        with self.assertRaises(ValueError) as caught:
            remotion_render.step_frame(self.props(), "s99_p01")
        self.assertIn("s99_p01", str(caught.exception))
        self.assertIn("s01_p01", str(caught.exception))
        self.assertIn("s06_p01", str(caught.exception))

    def test_still_command_has_frame(self):
        script = editorial()
        runner = FakeRunner()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            write_all_wavs(script, root / "audio", seconds=2.0)
            out = remotion_render.render_still(script, FIXTURE, root / "audio", project, "s01_p01",
                                               root / "quadro solto.png", at="start", runner=runner)
        args, cwd = runner.calls[0]
        self.assertEqual(args[:5], ["C:/tools/npx.cmd", "remotion", "still", "src/index.ts", "Lesson"])
        self.assertIn(str(out), args)
        self.assertIn("--frame=12", args)
        self.assertEqual(cwd, project)
        self.assertEqual(len(runner.props["scenes"]), len(script["scenes"]))

    def test_sheet_command_uses_fps_mode(self):
        runner = SheetRunner()
        out = remotion_render.contact_sheet(Path("aula com espaço.mp4"), Path("folha.png"), runner=runner)
        self.assertEqual(out, Path("folha.png"))
        probe, sheet = runner.calls[0][0], runner.calls[1][0]
        self.assertEqual(probe[0], "ffprobe")
        self.assertIn("aula com espaço.mp4", probe)
        self.assertEqual(sheet[0], "ffmpeg")
        self.assertIn("-fps_mode", sheet)
        self.assertEqual(sheet[sheet.index("-fps_mode") + 1], "passthrough")
        self.assertNotIn("-vsync", sheet)
        graph = sheet[sheet.index("-vf") + 1]
        self.assertIn("select=", graph)
        self.assertIn("scale=640:-1", graph)
        self.assertIn("tile=3x3", graph)
        self.assertEqual(sheet[-1], "folha.png")


class FailingStillRunner(FakeRunner):
    """``remotion still`` fails, as a custom scene with a syntax error would."""

    def __call__(self, args, cwd=None, check=False, **kwargs):
        result = super().__call__(args, cwd=cwd, check=check, **kwargs)
        if "still" in args:
            lines = [f"bundling line {n}" for n in range(30)] + ["SyntaxError: Unexpected token (3:7)"]
            return mock.Mock(returncode=1, stdout="", stderr="\n".join(lines))
        return result


EXAMPLE_SCENE = ROOT / "tests" / "fixtures" / "video" / "cenas" / "exemplo.tsx"


@mock.patch("scripts.remotion_render.shutil.which", lambda name: f"C:/tools/{name}.cmd")
class CustomSceneTests(unittest.TestCase):
    def test_sync_clears_old_custom_scenes(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = fake_project(Path(tmp))
            sync_project(project, [("scene_09", EXAMPLE_SCENE)])
            self.assertTrue((project / "src" / "custom" / "scene_09.tsx").is_file())
            sync_project(project, [("scene_05", EXAMPLE_SCENE)])
            self.assertFalse((project / "src" / "custom" / "scene_09.tsx").exists())
            self.assertTrue((project / "src" / "custom" / "scene_05.tsx").is_file())
            sync_project(project)
            self.assertEqual(sorted(p.name for p in (project / "src" / "custom").iterdir()), ["registry.ts"])

    def test_registry_lists_scene_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = fake_project(Path(tmp))
            sync_project(project, [("scene_02", EXAMPLE_SCENE), ("scene_05", EXAMPLE_SCENE)])
            registry = (project / "src" / "custom" / "registry.ts").read_text(encoding="utf-8")
            sync_project(project)
            empty = (project / "src" / "custom" / "registry.ts").read_text(encoding="utf-8")
        self.assertIn('import Scene02 from "./scene_02";', registry)
        self.assertIn('"scene_05": Scene05', registry)
        self.assertIn("export const custom", empty)
        self.assertNotIn("import Scene", empty)

    def test_custom_files_resolve_from_script_folder(self):
        files = remotion_render.custom_files(editorial(), FIXTURE)
        self.assertEqual(files, [("scene_05", FIXTURE.parent / "cenas" / "exemplo.tsx")])

    def test_custom_files_refuse_paths_outside_the_script_folder(self):
        for component in ("../../scripts/remotion_render.tsx", "C:/Users/outro/cena.tsx", "cenas/exemplo.ts"):
            script = editorial()
            script["scenes"][4]["component"] = component
            with self.assertRaises(ValueError) as caught:
                remotion_render.custom_files(script, FIXTURE)
            self.assertIn("scene 5", str(caught.exception))

    def test_preflight_names_failing_scene(self):
        script = editorial()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = fake_project(root)
            write_all_wavs(script, root / "audio", seconds=2.0)
            runner = FailingStillRunner()
            with self.assertRaises(RuntimeError) as caught:
                render_remotion(script, FIXTURE, root / "audio", root / "aula.mp4", project, runner=runner)
        message = str(caught.exception)
        self.assertIn("scene 5 (custom: cenas/exemplo.tsx) failed", message)
        self.assertIn("SyntaxError", message)
        self.assertNotIn("bundling line 5", message)
        self.assertFalse(any("render" in args for args, _ in runner.calls), "the long render must not start")
        still = next(args for args, _ in runner.calls if "still" in args)
        self.assertIn("--frame=" + str(remotion_render.step_frame(runner.props, "s05_p01")), still)
