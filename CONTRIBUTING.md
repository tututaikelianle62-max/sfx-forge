# Contributing to sfx-forge

Thanks for your interest! sfx-forge is a small, zero-dependency tool —
contributions that keep it that way are very welcome.

## Ground rules

- **Standard library only.** No third-party runtime dependencies.
- **Python 3.9+** compatibility; CI tests 3.9 through 3.12.
- Every generated file must stay peak-normalised (≤ 0.95) with faded
  edges — route new presets through `sfx_forge.synth.finalize`.
- Seeded generation must stay reproducible: derive all randomness from
  the `rng` passed to your preset builder.

## Adding a preset

1. Write a builder function in `sfx_forge/presets.py`:
   `def _my_sound(rng, sample_rate) -> list[float]`, composing the
   primitives in `sfx_forge/synth.py` (oscillators, sweeps, note
   sequences, filtered noise, envelopes).
2. Register it in `PRESETS` with a one-line description.
3. Jitter pitch/duration/timbre from `rng` so `--count` variations
   actually differ.
4. Run the tests and listen to a few variations:

   ```bash
   python -m unittest discover -s tests -v
   python -m sfx_forge generate --preset my-sound --count 5 --seed 1 --out /tmp/demo
   ```

## Reporting bugs / requesting presets

Open an issue with the command you ran, your Python version, and what
you expected to hear. For preset requests, a reference description
("short descending blip like a menu back button") helps a lot.
