"""Built-in retro arcade sound-effect presets.

Each preset is a small synthesis recipe, not a sample: oscillators and
filtered noise shaped by frequency and amplitude envelopes. A seeded RNG
jitters pitch, duration and timbre per variation, so `--count 5 --seed 42`
always produces the same five distinct variants.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List

from . import synth
from .synth import Builder


@dataclass(frozen=True)
class Preset:
    name: str
    description: str
    builder: Builder


def _pitch(rng: random.Random, low: float = 0.92, high: float = 1.09) -> float:
    return rng.uniform(low, high)


def _jump(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng)
    dur = rng.uniform(0.14, 0.22)
    body = synth.tone(280 * p, dur, sr, "square", freq_end=880 * p)
    body = synth.lowpass(body, 0.85, 0.45)
    return synth.envelope(body, sr, attack=0.004, decay_power=1.2)


def _coin(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng, 0.97, 1.04)
    # Classic two-note coin: short high blip into a longer higher note.
    body = synth.notes([(988 * p, 0.07), (1319 * p, 0.32)], sr, "square")
    sparkle = synth.notes([(1976 * p, 0.07), (2637 * p, 0.32)], sr, "triangle")
    return synth.envelope(synth.mix([(body, 0.8), (sparkle, 0.25)]), sr,
                          attack=0.002, decay_power=1.6)


def _laser(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng)
    dur = rng.uniform(0.2, 0.32)
    body = synth.tone(1500 * p, dur, sr, "sawtooth", freq_end=180 * p)
    body = synth.lowpass(body, 0.7, 0.12)
    hiss = synth.noise(dur, sr, rng, lowpass_start=0.6, lowpass_end=0.05)
    return synth.envelope(synth.mix([(body, 0.9), (hiss, 0.18)]), sr,
                          attack=0.002, decay_power=1.1)


def _explosion(rng: random.Random, sr: int) -> List[float]:
    dur = rng.uniform(0.55, 0.85)
    boom = synth.noise(dur, sr, rng, lowpass_start=0.55, lowpass_end=0.015)
    crackle = synth.noise(dur * 0.5, sr, rng, lowpass_start=0.9, lowpass_end=0.1)
    sub = synth.tone(130, dur, sr, "sine", freq_end=32)
    mixed = synth.mix([(boom, 1.0), (crackle, 0.35), (sub, 0.7)])
    return synth.envelope(mixed, sr, attack=0.004, decay_power=1.8)


def _powerup(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng, 0.97, 1.05)
    steps = [523, 659, 784, 1047, 1319]
    body = synth.notes([(f * p, 0.09) for f in steps], sr, "square", glide=True)
    harmony = synth.notes([(f * 2 * p, 0.09) for f in steps], sr, "triangle", glide=True)
    return synth.envelope(synth.mix([(body, 0.75), (harmony, 0.3)]), sr,
                          attack=0.003, decay_power=0.7, sustain=0.25)


def _hit(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng)
    thump = synth.tone(220 * p, 0.13, sr, "square", freq_end=70 * p)
    thump = synth.lowpass(thump, 0.5, 0.15)
    snap = synth.noise(0.05, sr, rng, lowpass_start=0.95, lowpass_end=0.3)
    return synth.envelope(synth.mix([(thump, 0.9), (snap, 0.5)]), sr,
                          attack=0.001, decay_power=2.2)


def _click(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng, 0.9, 1.15)
    body = synth.tone(1250 * p, 0.045, sr, "square", freq_end=900 * p)
    body = synth.lowpass(body, 0.8, 0.4)
    tick = synth.noise(0.012, sr, rng, lowpass_start=1.0, lowpass_end=0.5)
    return synth.envelope(synth.mix([(body, 0.8), (tick, 0.3)]), sr,
                          attack=0.001, decay_power=2.5)


def _hurt(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng)
    body = synth.tone(420 * p, 0.28, sr, "square", freq_end=140 * p,
                      vibrato_hz=28, vibrato_depth=0.06)
    body = synth.lowpass(body, 0.65, 0.25)
    grunt = synth.tone(210 * p, 0.28, sr, "sawtooth", freq_end=80 * p)
    grunt = synth.lowpass(grunt, 0.3, 0.1)
    return synth.envelope(synth.mix([(body, 0.8), (grunt, 0.4)]), sr,
                          attack=0.003, decay_power=1.3)


def _win(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng, 0.98, 1.03)
    melody = [(523, 0.13), (659, 0.13), (784, 0.13), (1047, 0.34)]
    body = synth.notes([(f * p, d) for f, d in melody], sr, "triangle")
    lead = synth.notes([(f * p, d) for f, d in melody], sr, "square")
    bass = synth.notes([(262 * p, 0.39), (523 * p, 0.34)], sr, "triangle")
    mixed = synth.mix([(body, 0.8), (lead, 0.35), (bass, 0.5)])
    return synth.envelope(mixed, sr, attack=0.004, decay_power=0.8, sustain=0.3)


def _lose(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng, 0.96, 1.02)
    melody = [(392, 0.18), (370, 0.18), (349, 0.18), (311, 0.42)]
    body = synth.notes([(f * p, d) for f, d in melody], sr, "triangle", glide=True)
    lead = synth.notes([(f * p, d) for f, d in melody], sr, "square", glide=True)
    mixed = synth.mix([(body, 0.85), (lead, 0.3)])
    mixed = synth.lowpass(mixed, 0.7, 0.3)
    return synth.envelope(mixed, sr, attack=0.004, decay_power=0.9, sustain=0.25)


def _shoot(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng)
    dur = rng.uniform(0.1, 0.16)
    body = synth.tone(950 * p, dur, sr, "sawtooth", freq_end=240 * p)
    body = synth.lowpass(body, 0.8, 0.2)
    blast = synth.noise(dur * 0.7, sr, rng, lowpass_start=0.85, lowpass_end=0.08)
    return synth.envelope(synth.mix([(body, 0.85), (blast, 0.45)]), sr,
                          attack=0.001, decay_power=1.7)


def _pickup(rng: random.Random, sr: int) -> List[float]:
    p = _pitch(rng, 0.95, 1.08)
    body = synth.notes([(880 * p, 0.08), (1320 * p, 0.16)], sr, "triangle", glide=True)
    shimmer = synth.notes([(1760 * p, 0.08), (2640 * p, 0.16)], sr, "sine", glide=True)
    return synth.envelope(synth.mix([(body, 0.85), (shimmer, 0.35)]), sr,
                          attack=0.002, decay_power=1.4)


PRESETS: Dict[str, Preset] = {
    p.name: p
    for p in [
        Preset("jump", "Rising square-wave sweep for jumps and bounces", _jump),
        Preset("coin", "Classic two-note coin / currency pickup", _coin),
        Preset("laser", "Descending sawtooth zap with filtered hiss", _laser),
        Preset("explosion", "Filtered noise boom with sub-bass drop", _explosion),
        Preset("powerup", "Ascending gliding arpeggio for power-ups", _powerup),
        Preset("hit", "Short thump and snap for impacts", _hit),
        Preset("click", "Crisp UI click / button press", _click),
        Preset("hurt", "Wobbling descending buzz for taking damage", _hurt),
        Preset("win", "Major-key victory fanfare", _win),
        Preset("lose", "Descending minor-key game-over sting", _lose),
        Preset("shoot", "Short sawtooth shot with noise blast", _shoot),
        Preset("pickup", "Bright two-note sparkle for item pickups", _pickup),
    ]
}


def preset_names() -> List[str]:
    return sorted(PRESETS)


def generate(
    preset: str,
    *,
    seed: int = 0,
    index: int = 0,
    sample_rate: int = 44100,
    target_peak: float = synth.MAX_PEAK,
) -> List[float]:
    """Generate one finished (faded + peak-normalised) variation.

    The RNG is seeded from (seed, preset, index), so the same arguments
    always produce byte-identical audio on any machine.
    """
    if preset not in PRESETS:
        raise ValueError(
            f"unknown preset {preset!r}; available: {', '.join(preset_names())}"
        )
    if sample_rate <= 0:
        raise ValueError(f"sample_rate must be positive, got {sample_rate}")
    rng = random.Random(f"sfx-forge:{seed}:{preset}:{index}")
    raw = PRESETS[preset].builder(rng, sample_rate)
    return synth.finalize(raw, sample_rate, target_peak)
