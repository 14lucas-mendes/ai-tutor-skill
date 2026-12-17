import json
import math
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import video_finish
from scripts.video_finish import (TARGET_LUFS, check_loudness, check_streams, make_thumbnail, normalize_speech,
                                  parse_loudnorm, verify_delivery)

LOUDNORM_OUTPUT = """[Parsed_loudnorm_0 @ 000001]
{
\t"input_i" : "-27.31",
\t"input_tp" : "-9.02",
\t"input_lra" : "4.10",
\t"input_thresh" : "-37.60",
\t"output_i" : "-16.02",
\t"output_tp" : "-1.50",
\t"output_lra" : "3.20",
\t"output_thresh" : "-26.30",
\t"normalization_type" : "dynamic",
\t"target_offset" : "0.02"
}
"""

SILENT_OUTPUT = LOUDNORM_OUTPUT.replace('"-27.31"', '"-inf"')


class Runner:
    """Answers the loudnorm measurement and ffprobe; records every command."""

    def __init__(self, measure=LOUDNORM_OUTPUT, probe=None):
        self.calls: list[list[str]] = []
        self.measure = measure
        self.probe = probe or {}

    def __call__(self, args, **kwargs):
        self.calls.append(list(args))
        if args[0] == "ffprobe":
            return mock.Mock(returncode=0, stdout=json.dumps(self.probe), stderr="")
        if any("print_format=json" in str(a) for a in args):
            return mock.Mock(returncode=0, stdout="", stderr=self.measure)
        return mock.Mock(returncode=0, stdout="", stderr="")


GOOD_PROBE = {
    "streams": [
        {"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080, "r_frame_rate": "30/1",
         "pix_fmt": "yuv420p"},
        {"codec_type": "audio", "codec_name": "aac"},
        {"codec_type": "subtitle", "codec_name": "mov_text"},
    ],
    "format": {"duration": "12.033"},
}


class LoudnormTests(unittest.TestCase):
    def test_parse_reads_last_block_as_floats(self):
        values = parse_loudnorm("noise {\"input_i\": \"-1\"}\n" + LOUDNORM_OUTPUT)
        self.assertEqual(values["input_i"], -27.31)
        self.assertEqual(values["target_offset"], 0.02)
        self.assertNotIn("normalization_type", values)

    def test_parse_keeps_minus_inf(self):
        self.assertTrue(math.isinf(parse_loudnorm(SILENT_OUTPUT)["input_i"]))

    def test_parse_without_json_is_a_clear_error(self):
        with self.assertRaises(RuntimeError):
            parse_loudnorm("ffmpeg said nothing useful")

    def test_normalize_runs_two_passes_with_measured_values(self):
        runner = Runner()
        with tempfile.TemporaryDirectory() as tmp:
            level = normalize_speech(Path(tmp) / "in.wav", Path(tmp) / "out" / "fala.wav", runner=runner)
        self.assertEqual(level, -27.31)
        measure, apply = runner.calls
        self.assertNotIn("-v", measure)  # the JSON is printed at the info level
        self.assertIn("print_format=json", measure[measure.index("-af") + 1])
        chain = apply[apply.index("-af") + 1]
        self.assertIn("I=-16", chain)
        self.assertIn("measured_I=-27.31", chain)
        self.assertIn("measured_thresh=-37.60", chain)
        self.assertIn("linear=true", chain)
        self.assertEqual(apply[apply.index("-ar") + 1], "48000")
        self.assertTrue(apply[-1].endswith("fala.wav"))

    def test_silence_is_only_resampled(self):
        runner = Runner(measure=SILENT_OUTPUT)
        with tempfile.TemporaryDirectory() as tmp:
            normalize_speech(Path(tmp) / "in.wav", Path(tmp) / "out.wav", runner=runner)
        apply = runner.calls[-1]
        self.assertNotIn("-af", apply)
        self.assertIn("48000", apply)

    def test_loudness_check(self):
        self.assertEqual(check_loudness({"input_i": -16.4}), [])
        self.assertIn("-20.0 LUFS", check_loudness({"input_i": -20.0})[0])
        self.assertEqual(check_loudness({"input_i": float("-inf")}), ["the audio is silent"])


class ThumbnailTests(unittest.TestCase):
    def test_thumbnail_command(self):
        runner = Runner()
        make_thumbnail(Path("aula.mp4"), 3.25, Path(tempfile.gettempdir()) / "thumb.jpg", runner=runner)
        args = runner.calls[0]
        self.assertEqual(args[args.index("-ss") + 1], "3.250")
        self.assertIn("scale=1280:720", args)
        self.assertEqual(args[args.index("-frames:v") + 1], "1")


class StreamTests(unittest.TestCase):
    def test_good_video_has_no_problems(self):
        self.assertEqual(check_streams(GOOD_PROBE, 12.0), [])

    def test_each_problem_is_named(self):
        bad = json.loads(json.dumps(GOOD_PROBE))
        bad["streams"][0].update(codec_name="hevc", width=1280, height=720, r_frame_rate="25/1", pix_fmt="yuv444p")
        bad["streams"][1]["codec_name"] = "mp3"
        bad["streams"].pop()
        bad["format"]["duration"] = "15"
        problems = "\n".join(check_streams(bad, 12.0))
        for expected in ("hevc", "1280x720", "25/1", "yuv444p", "mp3", "mov_text", "15.00 s"):
            self.assertIn(expected, problems)

    def test_subtitles_optional(self):
        no_subs = json.loads(json.dumps(GOOD_PROBE))
        no_subs["streams"].pop()
        self.assertEqual(check_streams(no_subs, 12.0, subtitles=False), [])

    def test_verify_joins_streams_and_loudness(self):
        runner = Runner(probe=GOOD_PROBE)
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "aula.mp4"
            video.write_bytes(b"")
            problems = verify_delivery(video, 12.0, runner=runner)
        self.assertEqual(problems, ["loudness is -27.3 LUFS, the target is -16 LUFS"])

    def test_verify_missing_file(self):
        self.assertIn("does not exist", verify_delivery(Path("nao-existe.mp4"), 1.0, runner=Runner())[0])


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class RealFfmpegTests(unittest.TestCase):
    def test_quiet_tone_reaches_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            quiet = Path(tmp) / "quiet.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                            "-af", "volume=0.05", "-ar", "22050", "-ac", "1", str(quiet)], check=True)
            out = Path(tmp) / "loud.wav"
            normalize_speech(quiet, out)
            measured = video_finish.measure_loudness(out)
            self.assertLess(abs(measured["input_i"] - TARGET_LUFS), 1.0)
            info = video_finish.probe(out)
            self.assertEqual(info["streams"][0]["sample_rate"], "48000")
            self.assertAlmostEqual(float(info["format"]["duration"]), 4.0, delta=0.05)


if __name__ == "__main__":
    unittest.main()
