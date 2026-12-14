# sfx-forge

Procedurally synthesize retro arcade game sound effects as WAV files —
**zero dependencies**, pure Python 3.9+ standard library.

sfx-forge builds every sound from oscillators (square / triangle /
sawtooth / sine), filtered noise, frequency sweeps and amplitude
envelopes. There are no bundled samples: each file is synthesized on
demand, peak-normalised (never above 0.95, so no clipping) and faded at
both ends (no clicks). A `--seed` makes generation fully reproducible,
so you can regenerate the exact same pack in CI or share a seed with a
teammate instead of sending files around.

Built for indie game developers who need placeholder-to-shippable retro
SFX fast: jump, coin, laser, explosion and friends, ready to drop into
Unity, Godot, GameMaker or a web game.

## Install

From source (until the first PyPI release):

```bash
git clone https://github.com/<your-username>/sfx-forge.git
cd sfx-forge
pip install .
```

Or run it without installing, straight from the repository root:

```bash
python -m sfx_forge --help
```

## Quick start

```bash
# See what's available
sfx-forge list-presets

# One coin sound
sfx-forge generate --preset coin --out sounds/

# Five reproducible coin variations
sfx-forge generate --preset coin --count 5 --seed 42 --out sounds/

# A full pack: 3 variations of every preset
sfx-forge --all --count 3 --seed 42 --out sounds/
```

Output files are named `<preset>_<NN>.wav` (mono, 16-bit PCM) plus a
`manifest.json` describing every file (preset, seed, index, sample rate,
duration, peak).

## Presets

| Preset      | Sound                                            |
|-------------|--------------------------------------------------|
| `jump`      | Rising square-wave sweep for jumps and bounces   |
| `coin`      | Classic two-note coin / currency pickup          |
| `laser`     | Descending sawtooth zap with filtered hiss       |
| `explosion` | Filtered noise boom with sub-bass drop           |
| `powerup`   | Ascending gliding arpeggio for power-ups         |
| `hit`       | Short thump and snap for impacts                 |
| `click`     | Crisp UI click / button press                    |
| `hurt`      | Wobbling descending buzz for taking damage       |
| `win`       | Major-key victory fanfare                        |
| `lose`      | Descending minor-key game-over sting             |
| `shoot`     | Short sawtooth shot with noise blast             |
| `pickup`    | Bright two-note sparkle for item pickups         |

Each variation jitters pitch, duration and timbre from the seed, so
`--count 10` gives ten related-but-distinct takes — handy for avoiding
the "same sample every time" fatigue in gameplay.

## Parameters

| Flag            | Default  | Meaning                                              |
|-----------------|----------|------------------------------------------------------|
| `--preset NAME` | —        | Preset to generate; repeatable, comma-separated OK   |
| `--all`         | off      | Generate every preset                                |
| `--count N`     | `1`      | Variations per preset                                |
| `--seed N`      | `0`      | Base seed; same seed → byte-identical files          |
| `--out DIR`     | `output` | Output directory (created if missing)                |
| `--sample-rate` | `44100`  | Sample rate in Hz                                    |
| `--format`      | `wav`    | Output format (only `wav` for now)                   |
| `--peak`        | `0.95`   | Peak normalisation target, max `0.95`                |

## Library use

```python
from sfx_forge import generate, preset_names
from sfx_forge.synth import write_wav

samples = generate("laser", seed=42, index=0, sample_rate=44100)
write_wav("laser.wav", samples, 44100)
print(preset_names())
```

## Generated-sound licence

Sounds you generate with sfx-forge are yours: use them in commercial
and non-commercial projects, no attribution required. Please don't
resell the raw generated files as a competing sound pack. The tool
itself is MIT-licensed (see `LICENSE`).

## Development

```bash
python -m unittest discover -s tests -v
python examples/generate_demo.py   # writes examples/output/
```

## Roadmap

- More presets (alarm, teleport, typewriter, engine, ambient loops)
- Stereo width and simple reverb/delay effects
- JSON preset definitions so users can ship their own recipes
- Optional OGG export via an external encoder
- PyPI release

## Maintainer

sfx-forge is maintained by **Teo**, an indie game developer building
small games and asset tools. Issues and pull requests are welcome —
see `CONTRIBUTING.md`. New preset recipes are especially welcome: each
one is a small Python function in `sfx_forge/presets.py`.

---

## 中文说明

sfx-forge 是一个零依赖的 Python 命令行工具，用程序合成复古街机
游戏音效（WAV）：跳跃、金币、激光、爆炸、升级、打击、点击、受伤、
胜利、失败、射击、拾取共 12 类预设，每类可生成多个变体。
`--seed` 保证可复现，输出自动做峰值归一化（≤0.95 防削波）和
淡入淡出（防爆音），并生成 `manifest.json` 清单。

```bash
pip install .                       # 从源码安装
sfx-forge list-presets              # 查看预设
sfx-forge --all --count 3 --seed 42 --out sounds/   # 生成整包音效
```

生成的音效可免费用于商业项目，无需署名；工具本身为 MIT 协议。
