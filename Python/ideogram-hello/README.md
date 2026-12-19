# Ideogram Hello

Text-to-image with [Ideogram 4.6 dev](https://ideogram.ai/models/4.6-dev/),
FP8 weights (21 GB), via Ideogram's own inference package.

Ideogram is extremely powerful when it comes to rendering text.  
It's also very slow.  

## Setup

```bash
uv sync
```

The weights are gated and non-commercial (commercial use under US$1M annual
revenue):

1. Log in to Hugging Face and click "Agree and access repository" on
   [Ideogram-4.6-dev-fp8](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-fp8).
   Without it the download fails with 404 / `GatedRepoError`.
2. Create a read token at <https://huggingface.co/settings/tokens>.
3. Run `uv run hf auth login` and paste the token. Alternatively put
   `export HF_TOKEN=hf_...` into the git-ignored `.envrc`.

## Usage

```bash
uv run python text2img.py --help
uv run python text2img.py --prompt "a sign that says HELLO" --dry-run   # cheap pre-check

time uv run python text2img.py                                          # use a default prompt
time uv run python text2img.py --prompt "a sign that says HELLO" --seed 42 --width 1344 --height 768
```

## Hardware

Ideogram documents FP8 for "All" hardware and fits it on one 24 GB GPU. Apple
Silicon (MPS) is not documented for FP8; Ideogram only names MPS for the bf16
weights in Diffusers. This script picks CUDA, then MPS, then CPU, and loads
with `torch.bfloat16`. Whether FP8 runs on MPS is untested here.
