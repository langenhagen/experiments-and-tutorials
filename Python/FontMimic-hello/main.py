#!/usr/bin/env python3
"""Generate a TTF font from a reference text image with FontMimic.

This is a small local wrapper around the upstream FontMimic inference code.
It expects the upstream repository at vendor/FontMimic and the downloaded
checkpoints under vendor/.
"""

from __future__ import annotations

import argparse
import string
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
VENDOR_DIR = PROJECT_ROOT / "vendor"
UPSTREAM_DIR = VENDOR_DIR / "FontMimic"
DEFAULT_CHECKPOINT = VENDOR_DIR / "font_generator" / "epoch_0200.pt"
DEFAULT_CONFIG = VENDOR_DIR / "font_generator" / "resolved_config.yaml"
DEFAULT_STYLE_CHECKPOINT = VENDOR_DIR / "style_encoder" / "epoch_0070.pt"
IMAGE_EXTENSIONS = {
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Reference image file(s) or directory(ies).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("output"),
        help="Output directory (default: output).",
    )
    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=DEFAULT_CHECKPOINT,
        help=f"Generator checkpoint (default: {DEFAULT_CHECKPOINT}).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help=f"Training config for compact exports (default: {DEFAULT_CONFIG}).",
    )
    parser.add_argument(
        "--style-checkpoint",
        type=Path,
        default=DEFAULT_STYLE_CHECKPOINT,
        help=f"FontStyleViT checkpoint (default: {DEFAULT_STYLE_CHECKPOINT}).",
    )
    parser.add_argument(
        "--device",
        default="auto",
        help="Device: auto, mps, cpu, cuda, cuda:0, ... (default: auto).",
    )
    parser.add_argument(
        "--family-name",
        default="Mimic Font",
        help="Base family name for the generated font.",
    )
    parser.add_argument("--batch-size", type=int, default=13, help="Letters per batch.")
    parser.add_argument("--seed", type=int, default=42, help="Generator noise seed.")
    parser.add_argument(
        "--amp",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Use CUDA mixed precision when available (default: true).",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=160,
        help="Pixels darker than this become ink (1..255).",
    )
    return parser.parse_args()


def load_upstream() -> None:
    """Make the upstream FontMimic modules importable."""
    if not UPSTREAM_DIR.is_dir():
        raise FileNotFoundError(
            "Missing upstream FontMimic checkout at "
            f"{UPSTREAM_DIR}. Clone it with:\n"
            "  git clone --depth 1 https://github.com/HCRJKF2/FontMimic.git vendor/FontMimic"
        )
    sys.path.insert(0, str(UPSTREAM_DIR))


def collect_inputs(inputs: list[Path]) -> list[Path]:
    """Expand file and directory inputs into a sorted image list."""
    images: list[Path] = []
    for raw_path in inputs:
        path = raw_path.expanduser().resolve()
        if path.is_dir():
            images.extend(
                sorted(
                    candidate.resolve()
                    for candidate in path.rglob("*")
                    if candidate.is_file()
                    and candidate.suffix.lower() in IMAGE_EXTENSIONS
                )
            )
        elif path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            images.append(path)
        else:
            raise FileNotFoundError(
                f"Input is not a supported image file or directory: {raw_path}"
            )
    unique_images = list(dict.fromkeys(images))
    if not unique_images:
        raise RuntimeError("No supported input images found.")
    return unique_images


def choose_device(requested: str):
    """Pick a torch device, preferring Apple Silicon MPS for auto."""
    import torch

    requested = requested.strip().lower()
    if requested == "auto":
        if torch.backends.mps.is_available():
            return torch.device("mps")
        if torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("cpu")
    if requested.startswith("cuda") and not torch.cuda.is_available():
        print("CUDA requested but unavailable; falling back to CPU.", flush=True)
        return torch.device("cpu")
    if requested == "mps" and not torch.backends.mps.is_available():
        print("MPS requested but unavailable; falling back to CPU.", flush=True)
        return torch.device("cpu")
    return torch.device(requested)


def resolve_output_paths(images: list[Path], output: Path) -> list[Path]:
    """Map input images to output .ttf paths in the output directory."""
    output_dir = output.expanduser().resolve()
    if output_dir.suffix.lower() == ".ttf":
        raise ValueError("--output must be a directory, not a .ttf file path")
    return [output_dir / f"{image.stem}.ttf" for image in images]


def main() -> None:
    """Run the CLI."""
    args = parse_args()
    load_upstream()

    import torch
    from generate_font import generate_one
    from utils.font_inference import load_models

    images = collect_inputs(args.inputs)
    outputs = resolve_output_paths(images, args.output)
    checkpoint_path = args.checkpoint.expanduser().resolve()
    config_path = args.config.expanduser().resolve()
    style_checkpoint = args.style_checkpoint.expanduser().resolve()

    for path, label in (
        (checkpoint_path, "Checkpoint"),
        (config_path, "Config"),
        (style_checkpoint, "Style checkpoint"),
    ):
        if not path.is_file():
            raise FileNotFoundError(f"{label} not found: {path}")

    device = choose_device(args.device)
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    generator, encoder, config, state = load_models(
        checkpoint_path,
        config_path,
        style_checkpoint,
        "auto",
        device,
        checkpoint=checkpoint,
    )
    saved_letters = "".join(checkpoint.get("letters", string.ascii_letters))
    if len(set(saved_letters)) != len(saved_letters) or set(string.ascii_letters) - set(
        saved_letters
    ):
        raise ValueError("Checkpoint must contain all 52 unique ASCII letters.")
    ids = torch.tensor(
        [saved_letters.index(character) for character in string.ascii_letters],
        dtype=torch.long,
    )
    noise = torch.randn(
        52, generator.latent_dim, generator=torch.Generator().manual_seed(args.seed)
    )
    del checkpoint

    dataset = config.get("dataset", {})
    options = argparse.Namespace(
        batch_size=args.batch_size,
        seed=args.seed,
        amp=args.amp and device.type == "cuda",
        threshold=args.threshold,
        min_component_area=3,
        simplify=0.35,
        baseline=None,
        side_bearing=50,
        space_width=300,
        font_size=64,
        text="abcdefghijklmnopqrstuvwxyz\nABCDEFGHIJKLMNOPQRSTUVWXYZ\n"
        "the quick brown fox jumps over the lazy dog\n"
        "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG",
    )

    print(f"Loaded {state} on {device}; generating {len(images)} font(s).", flush=True)
    for image_path, output_path in zip(images, outputs):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        family_name = (
            f"{args.family_name} {image_path.stem}"
            if len(images) > 1
            else args.family_name
        )
        font_path, preview_path = generate_one(
            image_path,
            output_path,
            family_name,
            options,
            generator,
            encoder,
            dataset,
            ids,
            noise,
            state,
            checkpoint_path,
            device,
        )
        print(f"Wrote {font_path}", flush=True)
        print(f"Preview {preview_path}", flush=True)


if __name__ == "__main__":
    main()
