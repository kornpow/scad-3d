#!/usr/bin/env python3
"""Locate and smoke-test the project slicer without opening its GUI."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess


MACOS_ORCA = Path("/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer")


def find_orca_command() -> str:
    for name in ("orca-slicer", "OrcaSlicer", "orcaslicer"):
        command = shutil.which(name)
        if command:
            return command
    if MACOS_ORCA.is_file():
        return str(MACOS_ORCA)
    raise RuntimeError(
        "OrcaSlicer was not found; run `mise run setup-slicer` first"
    )


def doctor() -> None:
    command = find_orca_command()
    result = subprocess.run(
        [command, "--help"],
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0 or "Usage" not in output:
        raise RuntimeError(f"OrcaSlicer CLI smoke test failed:\n{output}")
    banner = next(
        (line.strip() for line in output.splitlines() if "OrcaSlicer" in line),
        "OrcaSlicer CLI responded",
    )
    print(f"command: {command}")
    print(f"version/banner: {banner}")
    print("CLI smoke test: passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("doctor",))
    args = parser.parse_args()
    if args.command == "doctor":
        doctor()


if __name__ == "__main__":
    main()
