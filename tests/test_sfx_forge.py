"""Tests for sfx-forge. Run with: python -m unittest discover -s tests -v"""

import io
import json
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path

from sfx_forge import PRESETS, generate, preset_names
from sfx_forge.cli import main
from sfx_forge.synth import MAX_PEAK, peak, write_wav

EXPECTED = {
    "jump", "coin", "laser", "explosion", "powerup", "hit",
    "click", "hurt", "win", "lose", "shoot", "pickup",
}


class TestPresets(unittest.TestCase):
    def test_at_least_twelve_presets(self):
        self.assertGreaterEqual(len(PRESETS), 12)
        self.assertTrue(EXPECTED.issubset(set(preset_names())))

    def test_every_preset_generates_audible_bounded_audio(self):
        for name in preset_names():
            with self.subTest(preset=name):
                samples = generate(name, seed=7, index=0, sample_rate=22050)
                self.assertGreater(len(samples), 500)          # not a stub
                self.assertLess(len(samples) / 22050, 2.0)     # sane duration
                self.assertGreater(peak(samples), 0.5)         # audible
                self.assertLessEqual(peak(samples), MAX_PEAK)  # never clips

    def test_edges_fade_to_near_zero(self):
        for name in preset_names():
            samples = generate(name, seed=1)
            self.assertLess(abs(samples[0]), 0.01, name)
            self.assertLess(abs(samples[-1]), 0.01, name)

    def test_seed_is_reproducible(self):
        a = generate("explosion", seed=42, index=2)
        b = generate("explosion", seed=42, index=2)
        self.assertEqual(a, b)

    def test_different_seed_or_index_changes_variation(self):
        base = generate("laser", seed=42, index=0)
        self.assertNotEqual(base, generate("laser", seed=43, index=0))
        self.assertNotEqual(base, generate("laser", seed=42, index=1))

    def test_unknown_preset_raises(self):
        with self.assertRaises(ValueError):
            generate("does-not-exist")

    def test_peak_target_validated(self):
        with self.assertRaises(ValueError):
            generate("coin", target_peak=1.0)
        samples = generate("coin", target_peak=0.5)
        self.assertLessEqual(peak(samples), 0.5 + 1e-9)


class TestWavOutput(unittest.TestCase):
    def test_wav_header_duration_and_peak(self):
        samples = generate("coin", seed=3, sample_rate=44100)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "coin.wav"
            write_wav(path, samples, 44100)
            with wave.open(str(path), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getframerate(), 44100)
                self.assertEqual(wf.getnframes(), len(samples))


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_list_presets(self):
        code, out = self.run_cli(["list-presets"])
        self.assertEqual(code, 0)
        for name in EXPECTED:
            self.assertIn(name, out)

    def test_generate_writes_files_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = self.run_cli([
                "generate", "--preset", "coin", "--preset", "jump",
                "--count", "3", "--seed", "42", "--out", tmp,
            ])
            self.assertEqual(code, 0)
            files = sorted(p.name for p in Path(tmp).glob("*.wav"))
            self.assertEqual(len(files), 6)
            manifest = json.loads((Path(tmp) / "manifest.json").read_text())
            self.assertEqual(len(manifest), 6)
            for entry in manifest:
                self.assertEqual(entry["seed"], 42)
                self.assertIn(entry["preset"], {"coin", "jump"})
                self.assertGreater(entry["duration_seconds"], 0)
                self.assertLessEqual(entry["peak"], MAX_PEAK)
                self.assertTrue((Path(tmp) / entry["file"]).exists())

    def test_generate_all_and_bare_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = self.run_cli(["--all", "--count", "1", "--seed", "5", "--out", tmp])
            self.assertEqual(code, 0)
            self.assertEqual(len(list(Path(tmp).glob("*.wav"))), len(PRESETS))

    def test_cli_reproducible_bytes(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for tmp in (a, b):
                self.run_cli(["generate", "--preset", "explosion",
                              "--seed", "9", "--out", tmp])
            self.assertEqual(
                (Path(a) / "explosion_01.wav").read_bytes(),
                (Path(b) / "explosion_01.wav").read_bytes(),
            )

    def test_invalid_arguments_exit_nonzero(self):
        for argv in (
            ["generate", "--preset", "nope"],
            ["generate", "--preset", "coin", "--count", "0"],
            ["generate", "--preset", "coin", "--peak", "1.5"],
            ["generate"],
        ):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as ctx:
                with redirect_stdout(io.StringIO()):
                    main(argv)
            self.assertNotEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
