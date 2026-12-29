"""Music and effects of the ``explainer`` template, made by code: nothing recorded, nothing licensed.

Standard library only. ``write_sounds`` writes the same small WAVs every time; Remotion plays the
effects with the events of the story and loops the music under the voice.
"""

from __future__ import annotations

import math
import random
import wave
from array import array
from pathlib import Path

RATE = 24000
PEAK = 0.8
BEAT = 60 / 96
CHORDS = ((196.0, 246.9, 293.7, 392.0), (164.8, 196.0, 246.9, 329.6), (130.8, 196.0, 261.6, 329.6),
          (146.8, 220.0, 293.7, 370.0))
ARPEGGIO = (0, 2, 1, 3, 2, 1, 3, 2)


def _tone(seconds: float, wave_at) -> list[float]:
    return [wave_at(n / RATE) for n in range(int(seconds * RATE))]


def _sine(frequency: float, t: float) -> float:
    return math.sin(2 * math.pi * frequency * t)


def _pop(frequency: float) -> list[float]:
    """A short soft drop, falling a little in pitch."""

    return _tone(0.16, lambda t: _sine(1, frequency * (t + 0.35 * (1 - math.exp(-30 * t)) / 30))
                 * math.exp(-38 * t) * min(1.0, t * 600))


def _bell() -> list[float]:
    return _tone(1.6, lambda t: (_sine(784, t) + 0.35 * _sine(1576, t) * math.exp(-5 * t) + 0.5 * _sine(1175, t))
                 * math.exp(-4.5 * t) * min(1.0, t * 400))


def _whoosh() -> list[float]:
    """Filtered noise that rises and falls, for the walk to another place."""

    noise, low, seconds = random.Random(3), 0.0, 1.9
    samples = []
    for n in range(int(seconds * RATE)):
        rise = math.sin(math.pi * n / (seconds * RATE)) ** 2
        low += (0.02 + 0.10 * rise) * (noise.uniform(-1, 1) - low)
        samples.append(low * rise)
    return samples


def _music() -> list[float]:
    """Four chords in a loop: a slow pad and a light arpeggio. Each tail wraps to the start, so it never clicks."""

    total = round(16 * BEAT * RATE)
    out = [0.0] * total

    def add(start: float, seconds: float, volume: float, wave_at) -> None:
        first = round(start * RATE)
        for n, sample in enumerate(_tone(seconds, wave_at)):
            out[(first + n) % total] += volume * sample

    for bar, chord in enumerate(CHORDS):
        long = 4 * BEAT + 0.4
        add(bar * 4 * BEAT, long, 0.030, lambda t: sum(_sine(f / 2, t) for f in chord[:3])
            * min(1.0, 2 * t, 2.5 * (long - t)))
        for k, note in enumerate(ARPEGGIO):
            frequency = chord[note]
            add((bar * 8 + k) * BEAT / 2, 0.9, 0.05 if k % 2 else 0.065,
                lambda t: (_sine(frequency, t) + 0.25 * _sine(2 * frequency, t)) * math.exp(-5.5 * t)
                * min(1.0, 250 * t, 20 * (0.9 - t)))
    return out


SOUNDS = {"pop": lambda: _pop(450), "tick": lambda: _pop(760), "land": lambda: _pop(190), "bell": _bell,
          "whoosh": _whoosh, "music": _music}


def write_sounds(folder: Path) -> None:
    """One mono 16-bit WAV per sound in ``folder``, all with the same peak; the volumes are the drawing's."""

    folder.mkdir(parents=True, exist_ok=True)
    for name, make in SOUNDS.items():
        samples = make()
        scale = PEAK * 32767 / max(abs(sample) for sample in samples)
        data = array("h", (round(sample * scale) for sample in samples))
        if array("H", [1]).tobytes() != b"\x01\x00":  # WAV is little-endian
            data.byteswap()
        with wave.open(str(folder / f"{name}.wav"), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(RATE)
            handle.writeframes(data.tobytes())
