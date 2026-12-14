"""Command-line interface for sfx-forge.

Examples:
    sfx-forge list-presets
    sfx-forge generate --preset coin --count 5 --seed 42 --out sounds/
    sfx-forge --all --count 3 --out sounds/
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from . import __version__
from .presets import PRESETS, generate, preset_names
from .synth import MAX_PEAK, peak, write_wav


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sfx-forge",
        description="Procedurally synthesize retro arcade game sound effects (WAV).",
    )
    parser.add_argument("--version", action="version", version=f"sfx-forge {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list-presets", help="list available presets and exit")

    gen = sub.add_parser("generate", help="generate sound effects (default command)")
    gen.add_argument(
        "--preset",
        action="append",
        default=[],
        metavar="NAME",
        help="preset to generate; repeatable, comma-separated allowed",
    )
    gen.add_argument("--all", action="store_true", help="generate every preset")
    gen.add_argument("--count", type=int, default=1,
                     help="variations per preset (default: 1)")
    gen.add_argument("--seed", type=int, default=0,
                     help="base seed; same seed reproduces identical files (default: 0)")
    gen.add_argument("--out", default="output",
                     help="output directory (default: output/)")
    gen.add_argument("--sample-rate", type=int, default=44100,
                     help="sample rate in Hz (default: 44100)")
    gen.add_argument("--format", default="wav", choices=["wav"],
                     help="output format (only wav is supported)")
    gen.add_argument("--peak", type=float, default=MAX_PEAK,
                     help=f"peak normalisation target, max {MAX_PEAK} (default: {MAX_PEAK})")
    return parser


def _resolve_presets(args: argparse.Namespace, parser: argparse.ArgumentParser) -> List[str]:
    names: List[str] = []
    for item in args.preset:
        names.extend(part.strip() for part in item.split(",") if part.strip())
    if args.all:
        names = preset_names()
    if not names:
        parser.error("nothing to generate: pass --preset NAME or --all")
    unknown = [n for n in names if n not in PRESETS]
    if unknown:
        parser.error(
            f"unknown preset(s): {', '.join(unknown)}; "
            f"available: {', '.join(preset_names())}"
        )
    # De-duplicate while preserving order.
    return list(dict.fromkeys(names))


def cmd_list_presets() -> int:
    width = max(len(n) for n in PRESETS)
    for name in preset_names():
        print(f"{name:<{width}}  {PRESETS[name].description}")
    return 0


def cmd_generate(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if args.count < 1:
        parser.error("--count must be at least 1")
    if args.sample_rate <= 0:
        parser.error("--sample-rate must be positive")
    if not (0.0 < args.peak <= MAX_PEAK):
        parser.error(f"--peak must be in (0, {MAX_PEAK}]")

    names = _resolve_presets(args, parser)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = []
    for name in names:
        for index in range(args.count):
            samples = generate(
                name,
                seed=args.seed,
                index=index,
                sample_rate=args.sample_rate,
                target_peak=args.peak,
            )
            filename = f"{name}_{index + 1:02d}.wav"
            write_wav(out_dir / filename, samples, args.sample_rate)
            entry = {
                "file": filename,
                "preset": name,
                "seed": args.seed,
                "index": index,
                "sample_rate": args.sample_rate,
                "duration_seconds": round(len(samples) / args.sample_rate, 4),
                "peak": round(peak(samples), 4),
            }
            manifest.append(entry)
            print(f"{filename}  {entry['duration_seconds']:.2f}s  peak {entry['peak']:.2f}")

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"\n{len(manifest)} file(s) written to {out_dir}/ (manifest: {manifest_path})")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # Allow bare flags: `sfx-forge --preset coin` == `sfx-forge generate ...`.
    if argv and argv[0].startswith("-") and argv[0] not in ("-h", "--help", "--version"):
        argv.insert(0, "generate")
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "list-presets":
        return cmd_list_presets()
    if args.command == "generate":
        return cmd_generate(args, parser)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
