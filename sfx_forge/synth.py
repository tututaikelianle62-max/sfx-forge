"""Core synthesis primitives for sfx-forge.

Everything here is pure standard-library Python. Sounds are built from
oscillators (square / triangle / sawtooth / sine), filtered noise,
frequency sweeps, note sequences and amplitude envelopes, then peak
normalised and faded at both ends so generated files never clip or click.
"""

from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path
from typing import Callable, Iterable, List, Sequence, Tuple

Waveform = str  # "square" | "triangle" | "sawtooth" | "sine"

MAX_PEAK = 0.95


def osc(phase: float, waveform: Waveform) -> float:
    """Return one oscillator sample for a phase in cycles (0.0-1.0 wraps)."""
    p = phase - math.floor(phase)
    if waveform == "sine":
        return math.sin(2.0 * math.pi * p)
    if waveform == "square":
        return 1.0 if p < 0.5 else -1.0
    if waveform == "triangle":
        return 4.0 * abs(p - 0.5) - 1.0
    if waveform == "sawtooth":
        return 2.0 * p - 1.0
    raise ValueError(f"unknown waveform: {waveform!r}")


def _n(duration: float, sample_rate: int) -> int:
    return max(1, int(round(duration * sample_rate)))


def tone(
    freq: float,
    duration: float,
    sample_rate: int,
    waveform: Waveform = "square",
    *,
    freq_end: float | None = None,
    vibrato_hz: float = 0.0,
    vibrato_depth: float = 0.0,
) -> List[float]:
    """A single oscillator tone, optionally sweeping freq -> freq_end.

    The sweep is exponential (constant pitch change per unit time), which is
    how classic arcade pitch drops/rises sound.
    """
    count = _n(duration, sample_rate)
    out: List[float] = []
    phase = 0.0
    for i in range(count):
        t = i / sample_rate
        frac = i / max(1, count - 1)
        if freq_end is None:
            f = freq
        else:
            f = freq * ((freq_end / freq) ** frac)
        if vibrato_hz:
            f *= 1.0 + vibrato_depth * math.sin(2.0 * math.pi * vibrato_hz * t)
        phase += f / sample_rate
        out.append(osc(phase, waveform))
    return out


def notes(
    sequence: Sequence[Tuple[float, float]],
    sample_rate: int,
    waveform: Waveform = "square",
    *,
    gap: float = 0.0,
    glide: bool = False,
) -> List[float]:
    """Render a sequence of (frequency, duration) notes back to back.

    With glide=True the pitch slides exponentially between notes instead of
    stepping, which suits power-up arpeggios.
    """
    out: List[float] = []
    phase = 0.0
    for idx, (freq, duration) in enumerate(sequence):
        count = _n(duration, sample_rate)
        next_freq = sequence[idx + 1][0] if idx + 1 < len(sequence) else freq
        for i in range(count):
            frac = i / max(1, count - 1)
            f = freq * ((next_freq / freq) ** frac) if glide else freq
            phase += f / sample_rate
            out.append(osc(phase, waveform))
        if gap:
            out.extend([0.0] * _n(gap, sample_rate))
    return out


def noise(
    duration: float,
    sample_rate: int,
    rng: random.Random,
    *,
    lowpass_start: float = 1.0,
    lowpass_end: float | None = None,
) -> List[float]:
    """White noise through a one-pole low-pass filter.

    lowpass coefficients are the filter's alpha (0..1): 1.0 is unfiltered,
    smaller values are darker. Sweeping alpha down over time approximates a
    closing filter, the classic explosion/laser noise shape.
    """
    count = _n(duration, sample_rate)
    end = lowpass_start if lowpass_end is None else lowpass_end
    out: List[float] = []
    state = 0.0
    for i in range(count):
        frac = i / max(1, count - 1)
        alpha = lowpass_start * ((end / lowpass_start) ** frac) if lowpass_start > 0 else 0.0
        alpha = min(1.0, max(0.0, alpha))
        state += alpha * (rng.uniform(-1.0, 1.0) - state)
        out.append(state)
    return out


def lowpass(
    samples: Sequence[float],
    alpha_start: float,
    alpha_end: float | None = None,
) -> List[float]:
    """One-pole low-pass over existing samples, alpha optionally sweeping."""
    end = alpha_start if alpha_end is None else alpha_end
    out: List[float] = []
    state = 0.0
    count = len(samples)
    for i, s in enumerate(samples):
        frac = i / max(1, count - 1)
        alpha = alpha_start * ((end / alpha_start) ** frac) if alpha_start > 0 else 0.0
        alpha = min(1.0, max(0.0, alpha))
        state += alpha * (s - state)
        out.append(state)
    return out


def envelope(
    samples: Sequence[float],
    sample_rate: int,
    *,
    attack: float = 0.003,
    decay_power: float = 1.5,
    sustain: float = 0.0,
    release: float = 0.01,
) -> List[float]:
    """Apply an attack + exponential-decay amplitude envelope.

    sustain is the floor the decay settles to before the final release fade.
    """
    count = len(samples)
    attack_n = max(1, _n(attack, sample_rate))
    release_n = max(1, _n(release, sample_rate))
    out: List[float] = []
    for i, s in enumerate(samples):
        if i < attack_n:
            gain = i / attack_n
        else:
            frac = (i - attack_n) / max(1, count - attack_n)
            gain = sustain + (1.0 - sustain) * ((1.0 - frac) ** decay_power)
        if i >= count - release_n:
            gain *= (count - i) / release_n
        out.append(s * gain)
    return out


def mix(layers: Iterable[Tuple[Sequence[float], float]]) -> List[float]:
    """Mix (samples, gain) layers, zero-padding shorter layers."""
    layers = list(layers)
    if not layers:
        return []
    count = max(len(s) for s, _ in layers)
    out = [0.0] * count
    for samples, gain in layers:
        for i, s in enumerate(samples):
            out[i] += s * gain
    return out


def delay(samples: Sequence[float], seconds: float, sample_rate: int) -> List[float]:
    """Prepend silence, for layering offset hits."""
    return [0.0] * _n(seconds, sample_rate) + list(samples)


def fade_edges(
    samples: Sequence[float],
    sample_rate: int,
    *,
    fade_in: float = 0.004,
    fade_out: float = 0.012,
) -> List[float]:
    """Short linear fades at both ends so files start/end at zero (no clicks)."""
    out = list(samples)
    count = len(out)
    in_n = min(count, _n(fade_in, sample_rate))
    out_n = min(count, _n(fade_out, sample_rate))
    for i in range(in_n):
        out[i] *= i / max(1, in_n)
    for i in range(out_n):
        out[count - 1 - i] *= i / max(1, out_n)
    return out


def peak(samples: Sequence[float]) -> float:
    return max((abs(s) for s in samples), default=0.0)


def normalize(samples: Sequence[float], target_peak: float = MAX_PEAK) -> List[float]:
    """Scale so the absolute peak equals target_peak (never above 0.95)."""
    if not (0.0 < target_peak <= MAX_PEAK):
        raise ValueError(f"target_peak must be in (0, {MAX_PEAK}], got {target_peak}")
    p = peak(samples)
    if p == 0.0:
        return list(samples)
    scale = target_peak / p
    # Clamp to guard against float rounding landing a hair above target.
    return [max(-target_peak, min(target_peak, s * scale)) for s in samples]


def finalize(
    samples: Sequence[float],
    sample_rate: int,
    target_peak: float = MAX_PEAK,
) -> List[float]:
    """Fade edges, then peak-normalise. Every generated file goes through this."""
    return normalize(fade_edges(samples, sample_rate), target_peak)


def write_wav(path: str | Path, samples: Sequence[float], sample_rate: int) -> None:
    """Write mono 16-bit PCM WAV. Samples are clamped to [-1, 1] defensively."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = b"".join(
        struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples
    )
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(frames)


# A builder receives (rng, sample_rate) and returns raw (un-normalised) samples.
Builder = Callable[[random.Random, int], List[float]]
