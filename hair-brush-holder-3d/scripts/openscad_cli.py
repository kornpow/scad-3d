#!/usr/bin/env python3
"""Find and run a recent OpenSCAD CLI consistently on macOS and Linux."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


MAC_APP_BINARY = Path("/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD")


def _candidates() -> list[Path]:
    candidates: list[Path] = []
    if configured := os.environ.get("OPENSCAD"):
        candidates.append(Path(configured).expanduser())
    if on_path := shutil.which("openscad"):
        candidates.append(Path(on_path))
    if platform.system() == "Darwin":
        candidates.append(MAC_APP_BINARY)
    return list(dict.fromkeys(candidates))


def _probe(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [*command, "--version"],
        text=True,
        capture_output=True,
        check=False,
    )


def find_openscad_command() -> tuple[list[str], str]:
    failures: list[str] = []
    for candidate in _candidates():
        if not candidate.is_file():
            continue
        native = [str(candidate)]
        result = _probe(native)
        if result.returncode == 0:
            return native, (result.stdout or result.stderr).strip()

        failures.append(f"{candidate}: {(result.stderr or result.stdout).strip()}")

        # Some universal macOS snapshot builds fail in their arm64 Qt slice.
        # Retrying the same signed binary's x86_64 slice is an explicit fallback,
        # and the doctor output makes the Rosetta dependency visible.
        if platform.system() == "Darwin" and platform.machine() == "arm64":
            translated = ["arch", "-x86_64", str(candidate)]
            result = _probe(translated)
            if result.returncode == 0:
                version = (result.stdout or result.stderr).strip()
                return translated, f"{version} (x86_64/Rosetta fallback)"

    detail = "\n".join(failures) if failures else "no candidate binaries found"
    raise RuntimeError(
        "OpenSCAD is unavailable. Run `mise run setup`, or set OPENSCAD to "
        f"the binary path.\n{detail}"
    )


def smoke_test(command: list[str]) -> None:
    with tempfile.TemporaryDirectory(prefix="openscad-smoke-") as temp:
        root = Path(temp)
        source = root / "smoke.scad"
        output = root / "smoke.stl"
        source.write_text("cube([3, 4, 5]);\n", encoding="utf-8")
        result = subprocess.run(
            [*command, "-o", str(output), str(source)],
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(
                "OpenSCAD was found but the render smoke test failed:\n"
                + (result.stderr or result.stdout)
            )


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "run":
        try:
            command, _ = find_openscad_command()
            return subprocess.run([*command, *sys.argv[2:]], check=False).returncode
        except RuntimeError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1

    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="action", required=True)
    subparsers.add_parser("doctor")
    args = parser.parse_args()

    try:
        command, version = find_openscad_command()
        if args.action == "doctor":
            smoke_test(command)
            print(f"command: {' '.join(command)}")
            print(f"version: {version}")
            print("render smoke test: passed")
            return 0
    except RuntimeError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
