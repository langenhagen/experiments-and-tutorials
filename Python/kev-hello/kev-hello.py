#!/usr/bin/env python3
"""Ask Kev which of several choice options fits a prompt; print them sorted by
percent.

The Kev server starts on the first run and keeps running; later runs reuse it.

Usage

    uv run kev-hello.py --help
    uv run kev-hello.py "love"
    uv run kev-hello.py "a calm morning by the sea"
    uv run kev-hello.py --stop-server
"""

import argparse
import json
import os
import signal
import socket
import subprocess  # nosec B404  # fixed command only, see start_server
import sys
import time
import urllib.request
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8765
WEIGHTS = "jaredpalmer/kev-4b"
PID_FILE = Path(__file__).with_name(".kev-hello.pid")

INSTRUCTIONS = """
Pick the color that fits the given prompt best. Judge by the feelings and
meanings people associate with the color.
"""

CHOICES = [
    "red",
    "orange",
    "yellow",
    "green",
    "blue",
    "purple",
    "pink",
    "brown",
    "black",
    "white",
]


def port_is_open() -> bool:
    """Return True if something accepts connections on HOST:PORT."""
    with socket.socket() as probe:
        return probe.connect_ex((HOST, PORT)) == 0


def start_server() -> None:
    """Start Kev detached, so it keeps running after this script exits."""
    command = [sys.executable, "-m", "kev.serve", "--run", WEIGHTS, "--port", str(PORT)]
    sys.stderr.write("starting Kev...\n")
    # S603, B603: fixed command list, no shell. R1732: the server must outlive
    # this script, so it is no context manager.
    # pylint: disable-next=consider-using-with
    server = subprocess.Popen(  # noqa: S603  # nosec B603
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    PID_FILE.write_text(str(server.pid), encoding="utf-8")
    while not port_is_open():
        if server.poll() is not None:
            sys.exit(f"Kev server exited with code {server.returncode}")
        time.sleep(1)


def rate_choices(prompt: str, choices: list) -> dict[str, float]:
    """Ask Kev one choice question and return choice -> probability."""
    body = {
        "model": "kev-latest",
        "state": f"Prompt: {prompt}",
        "questions": {
            "pick": {
                "type": "choice",
                "instructions": INSTRUCTIONS,
                "criteria": dict.fromkeys(choices),
            },
        },
    }
    request = urllib.request.Request(
        f"http://{HOST}:{PORT}/v1/systemone",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    # S310, B310: the URL is the local Kev server.
    with urllib.request.urlopen(request) as response:  # noqa: S310  # nosec B310
        reply = json.load(response)
    return reply["answers"]["pick"]["probabilities"]


def main() -> None:
    """Rate the choice for the prompt and print them, highest percent first."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("prompt", nargs="?", help="what the choice should fit")
    parser.add_argument("--stop-server", action="store_true", help="stop Kev and exit")
    args = parser.parse_args()

    if args.stop_server:
        os.kill(int(PID_FILE.read_text(encoding="utf-8")), signal.SIGTERM)
        PID_FILE.unlink()
        return
    if args.prompt is None:
        parser.error("the prompt is required unless --stop-server is given")

    if not port_is_open():
        start_server()

    ratings = rate_choices(args.prompt, CHOICES)
    for choice, probability in sorted(ratings.items(), key=lambda item: -item[1]):
        sys.stdout.write(f"{probability * 100:6.2f}%  {choice}\n")


if __name__ == "__main__":
    main()
