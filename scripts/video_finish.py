"""Finishing layer for tutor-made media: loudness, thumbnail and the delivery check.

Standard library only; every tool runs as an argument list through ``runner``
(``subprocess.run`` by default), never a shell line. Needs ``ffmpeg`` and
``ffprobe`` on ``PATH``.

- ``normalize_speech``: two-pass ``loudnorm`` to -16 LUFS (the usual target for
  video on the web and on phones), 48 kHz. A silent file is only resampled.
- ``make_thumbnail``: one frame as a 1280x720 JPG.
- ``verify_delivery``: ``ffprobe`` checks codec, size, frame rate, audio,
  subtitle track and duration, and the final loudness is measured again.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

TARGET_LUFS = -16.0
TARGET_TRUE_PEAK = -1.5
TARGET_LRA = 11.0
LOUDNESS_TOLERANCE = 1.0  # LU around the target that verify accepts
SILENCE_LUFS = -70.0  # quieter than this is treated as silence: nothing to normalize
SAMPLE_RATE = 48000  # loudnorm works at 192 kHz inside; the output is set back to this
CRF = 18  # H.264 quality used by both renderers
WIDTH, HEIGHT, FPS = 1920, 1080, 30
THUMB_SIZE = (1280, 720)
DURATION_TOLERANCE = 0.1

_LOUDNORM = f"loudnorm=I={TARGET_LUFS:g}:TP={TARGET_TRUE_PEAK:g}:LRA={TARGET_LRA:g}"


def _measure_command(path: Path) -> list[str]:
    # No ``-v error``: loudnorm prints its JSON at the info level, on stderr.
    return ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
            "-af", f"{_LOUDNORM}:print_format=json", "-f", "null", "-"]


def parse_loudnorm(output: str) -> dict[str, float]:
    """The last JSON block that ``loudnorm`` printed, with its values as floats (``-inf`` included)."""

    blocks = re.findall(r"\{[^{}]*\}", output or "")
    if not blocks:
        raise RuntimeError("ffmpeg loudnorm printed no measurement")
    raw = json.loads(blocks[-1])
    values = {}
    for key, value in raw.items():
        try:
            values[key] = float(value)
        except (TypeError, ValueError):
            continue
    if "input_i" not in values:
        raise RuntimeError("ffmpeg loudnorm measurement has no input_i")
    return values


def measure_loudness(path: Path, runner=subprocess.run) -> dict[str, float]:
    """Integrated loudness, true peak, range and threshold of the audio in ``path``."""

    result = runner(_measure_command(path), capture_output=True, text=True, encoding="utf-8", errors="replace",
                    check=True)
    return parse_loudnorm(result.stderr)


def is_silent(measured: dict[str, float]) -> bool:
    level = measured["input_i"]
    return not math.isfinite(level) or level < SILENCE_LUFS


def normalize_speech(wav_in: Path, wav_out: Path, runner=subprocess.run) -> float:
    """Write ``wav_out`` at -16 LUFS and 48 kHz (16-bit PCM). Returns the measured input loudness.

    Linear mode keeps the voice's dynamics and the length; the timeline and subtitles still match.
    """

    measured = measure_loudness(wav_in, runner)
    wav_out.parent.mkdir(parents=True, exist_ok=True)
    head = ["ffmpeg", "-v", "error", "-y", "-i", str(wav_in)]
    tail = ["-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(wav_out)]
    if is_silent(measured):
        runner(head + tail, check=True)
        return measured["input_i"]
    apply = (f"{_LOUDNORM}:measured_I={measured['input_i']:.2f}:measured_TP={measured['input_tp']:.2f}"
             f":measured_LRA={measured['input_lra']:.2f}:measured_thresh={measured['input_thresh']:.2f}"
             f":offset={measured.get('target_offset', 0.0):.2f}:linear=true")
    runner(head + ["-af", apply] + tail, check=True)
    return measured["input_i"]


def make_thumbnail(video: Path, seconds: float, out: Path, runner=subprocess.run) -> Path:
    """The frame at ``seconds`` as a 1280x720 JPG."""

    out.parent.mkdir(parents=True, exist_ok=True)
    width, height = THUMB_SIZE
    runner(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(seconds, 0.0):.3f}", "-i", str(video),
            "-frames:v", "1", "-vf", f"scale={width}:{height}", "-q:v", "2", str(out)], check=True)
    return out


def probe(video: Path, runner=subprocess.run) -> dict:
    result = runner(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    return json.loads(result.stdout)


def _rate(value: str) -> float:
    top, _, bottom = (value or "0/1").partition("/")
    return float(top) / float(bottom or 1) if float(bottom or 1) else 0.0


def check_streams(info: dict, expected_seconds: float, *, subtitles: bool = True) -> list[str]:
    """Problems in an ``ffprobe`` result for a lesson video; an empty list means it is fine."""

    problems = []
    streams = info.get("streams") or []
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    texts = [s for s in streams if s.get("codec_type") == "subtitle"]
    if len(videos) != 1:
        problems.append(f"expected one video stream, found {len(videos)}")
    else:
        video = videos[0]
        if video.get("codec_name") != "h264":
            problems.append(f"video codec is {video.get('codec_name')}, not h264")
        if (video.get("width"), video.get("height")) != (WIDTH, HEIGHT):
            problems.append(f"video is {video.get('width')}x{video.get('height')}, not {WIDTH}x{HEIGHT}")
        if abs(_rate(video.get("r_frame_rate", "")) - FPS) > 0.01:
            problems.append(f"frame rate is {video.get('r_frame_rate')}, not {FPS}")
        if video.get("pix_fmt") != "yuv420p":
            problems.append(f"pixel format is {video.get('pix_fmt')}, not yuv420p (some players fail)")
    if len(audios) != 1:
        problems.append(f"expected one audio stream, found {len(audios)}")
    elif audios[0].get("codec_name") != "aac":
        problems.append(f"audio codec is {audios[0].get('codec_name')}, not aac")
    if subtitles and not any(s.get("codec_name") == "mov_text" for s in texts):
        problems.append("no mov_text subtitle track")
    duration = float((info.get("format") or {}).get("duration") or 0.0)
    if abs(duration - expected_seconds) > DURATION_TOLERANCE:
        problems.append(f"duration is {duration:.2f} s, the timeline says {expected_seconds:.2f} s")
    return problems


def check_loudness(measured: dict[str, float]) -> list[str]:
    if is_silent(measured):
        return ["the audio is silent"]
    level = measured["input_i"]
    if abs(level - TARGET_LUFS) > LOUDNESS_TOLERANCE:
        return [f"loudness is {level:.1f} LUFS, the target is {TARGET_LUFS:g} LUFS"]
    return []


def verify_delivery(video: Path, expected_seconds: float, runner=subprocess.run, *, subtitles: bool = True) -> list[str]:
    """Everything wrong with a finished lesson video, checked with ``ffprobe`` and ``loudnorm``."""

    if not Path(video).is_file():
        return [f"{video} does not exist"]
    problems = check_streams(probe(video, runner), expected_seconds, subtitles=subtitles)
    problems += check_loudness(measure_loudness(video, runner))
    return problems
