#!/usr/bin/env python3
"""Render all fit coupons and validate their STL bounds."""

from __future__ import annotations

from pathlib import Path
import struct
import subprocess

from openscad_cli import find_openscad_command


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "brush_fit_test.scad"
OUTPUT = ROOT / "output"
VARIANTS = {
    "gentle": 61.5,
    "medium": 59.5,
    "firm": 57.5,
}
WALL = 2.4
HEIGHT = 22.0


def stl_triangles(path: Path):
    data = path.read_bytes()
    if len(data) >= 84:
        triangles = struct.unpack_from("<I", data, 80)[0]
        if 84 + triangles * 50 == len(data):
            for triangle in range(triangles):
                offset = 84 + triangle * 50 + 12
                yield tuple(
                    struct.unpack_from("<fff", data, offset + vertex * 12)
                    for vertex in range(3)
                )
            return

    triangle_vertices = []
    for line in data.decode("utf-8").splitlines():
        fields = line.strip().split()
        if len(fields) == 4 and fields[0] == "vertex":
            triangle_vertices.append(tuple(float(value) for value in fields[1:]))
            if len(triangle_vertices) == 3:
                yield tuple(triangle_vertices)
                triangle_vertices = []


def stl_vertices(path: Path):
    for triangle in stl_triangles(path):
        yield from triangle


def bounds(path: Path) -> tuple[tuple[float, float], ...]:
    vertices = list(stl_vertices(path))
    if not vertices:
        raise RuntimeError(f"no STL vertices found in {path}")
    return tuple((min(axis), max(axis)) for axis in zip(*vertices))


def main() -> None:
    command, version = find_openscad_command()
    OUTPUT.mkdir(exist_ok=True)
    print(f"OpenSCAD: {version}")

    for fit, inside_diameter in VARIANTS.items():
        output = OUTPUT / f"brush_fit_{fit}_{inside_diameter:.1f}mm.stl"
        result = subprocess.run(
            [
                *command,
                "-o",
                str(output),
                "-D",
                f'fit="{fit}"',
                str(SOURCE),
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)
        mesh_bounds = bounds(output)
        expected_radius = (inside_diameter + 2 * WALL) / 2
        expected = (
            (-expected_radius, expected_radius),
            (-expected_radius, expected_radius),
            (0.0, HEIGHT),
        )
        if any(
            abs(actual - target) > 0.02
            for axis, expected_axis in zip(mesh_bounds, expected)
            for actual, target in zip(axis, expected_axis)
        ):
            raise RuntimeError(
                f"unexpected bounds for {output.name}: {mesh_bounds}; expected {expected}"
            )
        print(f"{output.name}: bounds={mesh_bounds}, Z=0 passed")


if __name__ == "__main__":
    main()
