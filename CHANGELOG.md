# Changelog

All notable changes to sfx-forge are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

## [0.1.0] - 2026-12-14

### Added

- 12 procedural retro arcade presets: jump, coin, laser, explosion,
  powerup, hit, click, hurt, win, lose, shoot, pickup.
- CLI: `generate` (also bare flags) and `list-presets` subcommands.
- Seeded, reproducible variations (`--seed`, `--count` per preset).
- Peak normalisation (max 0.95) and edge fades on every file.
- `manifest.json` output describing each generated file.
- Library API: `sfx_forge.generate`, `sfx_forge.preset_names`.
- Unit tests and GitHub Actions CI (Python 3.9-3.12).
