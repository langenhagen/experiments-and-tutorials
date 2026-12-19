#!/usr/bin/env python3
"""Text-to-image with Ideogram 4.6 dev, FP8 weights.

Usage

    time uv run python text2img.py --help
    time uv run python text2img.py
    time uv run python text2img.py --prompt "a sign that says HELLO" --seed 42
    time uv run python text2img.py --prompt "a sign that says HELLO" -r 4 -o hello.png
    uv run python text2img.py --prompt "a sign that says HELLO" --dry-run

The first run downloads about 21 GB from Hugging Face (gated, see README).
The model has no --steps or --guidance: the sampler preset fixes 12 steps and
uses no classifier-free guidance.

author: andreasl
"""

import argparse
import contextlib
import random
from datetime import datetime
from pathlib import Path

DEFAULT_PROMPT = "a ginger cat wearing a tiny wizard hat reading a spellbook"
WEIGHTS_REPO = "ideogram-ai/Ideogram-4.6-dev-fp8"


def patch_schedule_for_mps() -> None:
    """Compute the noise schedule on the CPU.

    ideogram4's LogitNormalSchedule casts to float64, which MPS does not support
    (TypeError: Cannot convert a MPS Tensor to float64 dtype). Same math, run in
    float64 on the CPU, result moved back to the input's device.
    """
    from ideogram4.scheduler import LogitNormalSchedule

    original_call = LogitNormalSchedule.__call__

    def call_on_cpu(self, t):
        return original_call(self, t.cpu()).to(t.device)

    LogitNormalSchedule.__call__ = call_on_cpu


def main() -> None:
    """Run the program."""
    parser = argparse.ArgumentParser(
        description="Generate an image with Ideogram 4.6 FP8.",
        add_help=False,  # -h means --height here
    )
    parser.add_argument(
        "--help", action="help", help="Show this help message and exit."
    )
    parser.add_argument(
        "-p",
        "--prompt",
        default=DEFAULT_PROMPT,
        help="Text describing the image.",
    )
    parser.add_argument(
        "-w",
        "--width",
        type=int,
        default=512,
        help="Width in pixels (multiple of 16).",
    )
    parser.add_argument(
        "-h",
        "--height",
        type=int,
        default=512,
        help="Height in pixels (multiple of 16).",
    )
    parser.add_argument(
        "-s",
        "--seed",
        type=int,
        default=None,
        help="Seed of the first image; repetition i uses seed + i. Default: every image gets its own random seed.",
    )
    parser.add_argument(
        "-r",
        "--repetitions",
        type=int,
        default=1,
        help="Number of images to render, each with its own seed.",
    )
    parser.add_argument(
        "-m",
        "--weights-repo",
        default=WEIGHTS_REPO,
        help="HF repo id or local directory.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="text2img.png",
        help="Output file name. Each image gets a YYYYMMDDHHMMSS- prefix.",
    )
    parser.add_argument(
        "-d",
        "--dry-run",
        action="store_true",
        help="Show prompt, size, seeds and output names without loading the model.",
    )
    args = parser.parse_args()

    if args.dry_run:
        output = Path(args.output)
        print(f"weights: {args.weights_repo}")
        print(f"size: {args.width}x{args.height}")
        print(f"prompt:\n{args.prompt}")
        for repetition in range(args.repetitions):
            seed = "random" if args.seed is None else args.seed + repetition
            print(
                f"[{repetition + 1}/{args.repetitions}] seed: {seed}, "
                f"image: YYYYMMDDHHMMSS-{output.name}"
            )
        return

    # Import late so that --help and --dry-run stay fast.
    import torch
    from ideogram4 import PRESETS_4_6, Ideogram4_6Pipeline, Ideogram4_6PipelineConfig

    config = Ideogram4_6PipelineConfig()
    config.weights_repo = args.weights_repo
    device = (
        "cuda"
        if torch.cuda.is_available()
        else "mps"
        if torch.backends.mps.is_available()
        else "cpu"
    )
    print(f"weights: {args.weights_repo}, device: {device}")
    if device == "mps":
        patch_schedule_for_mps()
    pipe = Ideogram4_6Pipeline.from_pretrained(
        config=config, device=device, dtype=torch.bfloat16
    )

    preset = PRESETS_4_6["V4_6_TURBO_12"]
    output = Path(args.output)
    for repetition in range(args.repetitions):
        seed = random.randint(0, 2**31) if args.seed is None else args.seed + repetition
        print(f"[{repetition + 1}/{args.repetitions}] seed: {seed}")
        images = pipe(
            args.prompt,
            height=args.height,
            width=args.width,
            num_steps=preset.num_steps,
            mu=preset.mu,
            std=preset.std,
            alpha=preset.alpha,
            seed=seed,
        )
        out_file = output.with_name(f"{datetime.now():%Y%m%d%H%M%S}-{output.name}")
        images[0].save(out_file)
        print(f"wrote {out_file}")


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt):
        main()
