# FontMimic Hello

Small `uv` wrapper around [FontMimic](https://github.com/HCRJKF2/FontMimic) to generate a TTF font
from a reference text image.

Isn't anywhere near production quality but is a nice thing to play around with if you quickly want
your own font.

## Setup

```bash
git clone --depth 1 https://github.com/HCRJKF2/FontMimic.git vendor/FontMimic
uv sync
```

Download the pretrained checkpoints and extract them into `vendor/` (see `vendor/README.md`):
- Google Drive: https://drive.google.com/drive/folders/1g0N-G40FCwub-0kV3bFwkoFn0zQJ4sqd?usp=sharing
- Baidu Netdisk: https://pan.baidu.com/s/16Yv6bqvLe3aNgMN6CxTZzQ?pwd=gyhk (code: `gyhk`)

Download both folders as zip files (`font_generator` and `style_encoder`) and extract them there:
```bash
cd vendor
unzip -d . font_generator-*.zip
unzip -d . style_encoder-*.zip
```

Expected files:
- `vendor/font_generator/epoch_0200.pt`
- `vendor/font_generator/resolved_config.yaml`
- `vendor/style_encoder/epoch_0070.pt`

Also clone the upstream FontMimic code into `vendor/FontMimic`:
```sh
git clone --depth 1 https://github.com/HCRJKF2/FontMimic.git FontMimic
```


## Usage

```bash
uv run python main.py path/to/reference.png
```

Writes the font and preview assets into `output/` by default (`output/reference.ttf` and
`output/reference_assets/`).

Options:
- `INPUT [INPUT ...]` image file(s) or directory(ies)
- `-o/--output` output directory (default: `output`)
- `--checkpoint`, `--config`, `--style-checkpoint` checkpoint paths
- `--device auto|mps|cpu|cuda` (default: `auto`; picks MPS on Apple Silicon)

Notes: the model generates `a-z` and `A-Z` only. Output quality depends on the reference image (dark
text on light background works best). No MLX port exists; inference uses PyTorch (MPS on Apple
Silicon).
