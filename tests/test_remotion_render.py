import copy
import json
import tempfile
import unittest
import wave
from pathlib import Path

from scripts.remotion_render import build_props, cue_seconds, style_version
from scripts.video_lesson import PAUSE_SECONDS, build_timeline, join_speech
from tests.test_ide_scene import IDE_SCENE


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "video" / "editorial.json"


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


if __name__ == "__main__":
    unittest.main()
