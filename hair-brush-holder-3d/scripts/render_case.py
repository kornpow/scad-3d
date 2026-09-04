#!/usr/bin/env python3
"""Render and verify the printable backpack brush case and inspection views."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import re
import subprocess
from collections import Counter

from openscad_cli import find_openscad_command
from render_fit_tests import bounds, stl_triangles


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "brush_case.scad"
STL_RENDER_SOURCE = ROOT / "tools" / "render_stl.scad"
OUTPUT_DIR = ROOT / "output"

METRICS_PATTERN = re.compile(r'ECHO:\s*"CASE_METRICS ([^"]+)"')
METRIC_PATTERN = re.compile(r"([a-z_]+)=([\d.eE+-]+)")


def run_checked(command: list[str], description: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"{description} failed:\n{result.stderr or result.stdout}"
        )
    return result


def parse_metrics(renderer_output: str) -> dict[str, float]:
    match = METRICS_PATTERN.search(renderer_output)
    if not match:
        raise RuntimeError("OpenSCAD did not report CASE_METRICS")
    metrics = {
        name: float(value)
        for name, value in METRIC_PATTERN.findall(match.group(1))
    }
    required = {
        "body_outer_diameter",
        "base_diameter",
        "base_edge_thickness",
        "base_support_height",
        "case_height",
        "bottom_thickness",
        "chamber_diameter",
        "retention_diameter",
        "tip_retention_diameter",
        "tip_retention_length",
        "bristle_diameter",
        "barrel_diameter",
        "handle_diameter",
        "locking_mouth_diameter",
        "vent_count",
        "vent_area",
        "vent_open_ratio",
        "vent_effective_ligament",
        "vent_lower_clearance",
        "vent_width",
        "vent_tracks",
        "vent_helix_pitch",
        "vent_dash_angle",
        "vent_overhang_angle",
        "vent_track_ligament",
        "vent_top_solid_band",
        "tip_clearance",
    }
    missing = required - metrics.keys()
    if missing:
        raise RuntimeError(f"OpenSCAD omitted CASE_METRICS: {sorted(missing)}")
    return metrics


def bottom_face_area(path: Path, tolerance: float = 1e-5) -> float:
    area = 0.0
    for triangle in stl_triangles(path):
        if all(abs(vertex[2]) <= tolerance for vertex in triangle):
            (x1, y1, _), (x2, y2, _), (x3, y3, _) = triangle
            area += abs((x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)) / 2
    return area


def validate_manifold(path: Path, precision: int = 7) -> None:
    edge_counts: Counter[tuple[tuple[float, ...], tuple[float, ...]]] = Counter()
    for triangle in stl_triangles(path):
        vertices = [tuple(round(value, precision) for value in vertex) for vertex in triangle]
        for index in range(3):
            edge = tuple(sorted((vertices[index], vertices[(index + 1) % 3])))
            edge_counts[edge] += 1
    bad_edges = sum(count != 2 for count in edge_counts.values())
    if bad_edges:
        raise RuntimeError(f"manifold check failed: {bad_edges} mesh edges are not shared twice")


def validate_geometry(
    metrics: dict[str, float], output: Path, require_final_airflow: bool = True
) -> tuple[tuple[float, float], ...]:
    mesh_bounds = bounds(output)
    validate_manifold(output)
    radius = metrics["base_diameter"] / 2
    expected = (
        (-radius, radius),
        (-radius, radius),
        (0.0, metrics["case_height"]),
    )
    if any(
        abs(actual - target) > 0.02
        for axis, expected_axis in zip(mesh_bounds, expected)
        for actual, target in zip(axis, expected_axis)
    ):
        raise RuntimeError(f"unexpected bounds: {mesh_bounds}; expected {expected}")

    expected_bottom_area = math.pi * radius**2
    measured_bottom_area = bottom_face_area(output)
    if measured_bottom_area < expected_bottom_area * 0.99:
        raise RuntimeError(
            "closed-bottom check failed: "
            f"measured {measured_bottom_area:.2f} mm^2, "
            f"expected approximately {expected_bottom_area:.2f} mm^2"
        )

    mouth_diameter = metrics["locking_mouth_diameter"]
    if mouth_diameter >= metrics["bristle_diameter"]:
        raise RuntimeError("locking mouth does not close over the bristle envelope")
    if mouth_diameter < metrics["retention_diameter"]:
        raise RuntimeError("locking mouth is tighter than the tested entry grip")
    if mouth_diameter <= max(
        metrics["barrel_diameter"], metrics["handle_diameter"]
    ):
        raise RuntimeError("rigid brush geometry cannot pass the locking mouth")
    if metrics["chamber_diameter"] <= metrics["bristle_diameter"]:
        raise RuntimeError("main chamber does not clear the relaxed bristles")
    if metrics["retention_diameter"] <= max(
        metrics["barrel_diameter"], metrics["handle_diameter"]
    ):
        raise RuntimeError("rigid brush geometry cannot pass the retention collar")
    if metrics["tip_retention_diameter"] <= metrics["barrel_diameter"]:
        raise RuntimeError("rigid barrel end cannot enter the closed-end grip")
    if metrics["vent_count"] < 6 or metrics["vent_area"] < 500:
        raise RuntimeError("ventilation pattern has insufficient open area")
    if metrics["vent_top_solid_band"] < 5:
        raise RuntimeError("ventilation does not preserve the locking-mouth crown")
    if abs(metrics["body_outer_diameter"] - 67.8) > 0.02 and abs(
        metrics["base_diameter"] - 105.9
    ) > 0.02:
        raise RuntimeError("case exterior does not match a supported stand/slim variant")
    if metrics["base_diameter"] < 70:
        if metrics["vent_tracks"] != 20:
            raise RuntimeError("slim case must use twenty self-supporting vent tracks")
        if metrics["vent_effective_ligament"] < 4:
            raise RuntimeError("slim vent ligament is below 4 mm")
        if require_final_airflow and metrics["vent_area"] < 3200:
            raise RuntimeError("slim airflow area is below 3,200 mm^2")
        if require_final_airflow and metrics["vent_open_ratio"] < 0.16:
            raise RuntimeError("slim airflow ratio is below 16%")
        if metrics["vent_lower_clearance"] < 6:
            raise RuntimeError("slim vents enter the lower grip transition clearance")
        if metrics["vent_overhang_angle"] < 55:
            raise RuntimeError("slim vents are too shallow for support-free printing")
        if metrics["vent_track_ligament"] < 4:
            raise RuntimeError("adjacent slim vent tracks leave less than 4 mm")
        if abs(metrics["vent_top_solid_band"] - 10) > 0.001:
            raise RuntimeError("slim locking crown is not exactly 10 mm")

    entry_radial_compression = (
        metrics["bristle_diameter"] - metrics["retention_diameter"]
    ) / 2
    tip_radial_compression = (
        metrics["bristle_diameter"] - metrics["tip_retention_diameter"]
    ) / 2
    mouth_radial_capture = (
        metrics["bristle_diameter"] - metrics["locking_mouth_diameter"]
    ) / 2
    print(
        "closed bottom: "
        f"{metrics['bottom_thickness']:.1f} mm thick, "
        f"{measured_bottom_area:.1f} mm^2 bottom face passed; "
        f"body/base {metrics['body_outer_diameter']:.1f}/{metrics['base_diameter']:.1f} mm, "
        f"{metrics['base_edge_thickness']:.1f} mm edge + "
        f"{metrics['base_support_height']:.1f} mm warped support"
    )
    print(
        "insertion path: "
        f"locking mouth {mouth_diameter:.1f} mm "
        f"({mouth_radial_capture:.1f} mm radial capture) -> "
        f"entry grip {metrics['retention_diameter']:.1f} mm -> "
        f"chamber {metrics['chamber_diameter']:.1f} mm -> "
        f"tip grip {metrics['tip_retention_diameter']:.1f} mm -> "
        f"{metrics['tip_clearance']:.1f} mm bottom clearance; "
        f"radial compression {entry_radial_compression:.1f}/{tip_radial_compression:.1f} mm passed"
    )
    print(
        "airflow pattern: "
        f"{int(metrics['vent_count'])} rounded helical slots, "
        f"approximately {metrics['vent_area']:.0f} mm^2 total open area, "
        f"{metrics['vent_open_ratio']:.1%} of ventilated wall, "
        f"{metrics['vent_effective_ligament']:.2f} mm minimum ligament, "
        f"{metrics['vent_overhang_angle']:.1f} degree self-supporting rise, "
        f"{metrics['vent_top_solid_band']:.1f} mm solid mouth crown passed"
    )
    return mesh_bounds


def render_pngs(
    command: list[str],
    defines: list[str],
    metrics: dict[str, float],
    output: Path,
    stl_render: Path,
    context_render: Path,
    cutaway_render: Path,
    profile_render: Path,
    variant: str,
) -> None:
    case_height = metrics["case_height"]
    assembly_height = (
        metrics["bottom_thickness"]
        + metrics["tip_clearance"]
        + (case_height - metrics["bottom_thickness"] - metrics["tip_clearance"])
        + 140
    )
    render_jobs = [
        (
            stl_render,
            [
                f"--camera=0,0,{case_height / 2:.2f},68,0,32,{case_height * 3.2:.2f}",
                "-D",
                f'stl_path="{output}"',
                str(STL_RENDER_SOURCE),
            ],
        ),
        (
            context_render,
            [
                f"--camera=0,0,{assembly_height / 2:.2f},70,0,28,{assembly_height * 2.5:.2f}",
                *defines,
                "-D",
                'render_mode="context"',
                str(SOURCE),
            ],
        ),
        (
            cutaway_render,
            [
                f"--camera=0,0,{case_height * 0.67:.2f},72,0,32,{case_height * 3.6:.2f}",
                *defines,
                "-D",
                'render_mode="cutaway"',
                str(SOURCE),
            ],
        ),
        (
            profile_render,
            [
                f"--camera=0,0,{case_height * 0.50:.2f},72,0,32,{case_height * 3.4:.2f}",
                *defines,
                "-D",
                'render_mode="profile"',
                str(SOURCE),
            ],
        ),
    ]
    if variant == "slim":
        for azimuth in (152, 272):
            render_jobs.append(
                (
                    OUTPUT_DIR / f"brush_case_slim_stl_render_{azimuth}deg.png",
                    [
                        f"--camera=0,0,{case_height / 2:.2f},68,0,{azimuth},{case_height * 3.2:.2f}",
                        "-D",
                        f'stl_path="{output}"',
                        str(STL_RENDER_SOURCE),
                    ],
                )
            )
    for output, extra_args in render_jobs:
        run_checked(
            [
                *command,
                "-o",
                str(output),
                "--render",
                "--imgsize=1000,1200",
                "--colorscheme=DeepOcean",
                *extra_args,
            ],
            f"rendering {output.name}",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render and verify the slide-in backpack brush case."
    )
    parser.add_argument(
        "--head-length",
        type=float,
        help="Bristle-head length in mm; overrides the OpenSCAD default",
    )
    parser.add_argument(
        "--retention-diameter",
        type=float,
        choices=(57.5, 59.5, 61.0, 61.5),
        help="Grip ID in mm: 61.5 gentle, 61.0 relieved default, 59.5 medium, 57.5 firm",
    )
    parser.add_argument(
        "--variant",
        choices=("stand", "slim"),
        default="stand",
        help="stand has the wide warped base; slim removes it and thins the shell",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    command, version = find_openscad_command()
    OUTPUT_DIR.mkdir(exist_ok=True)
    stem = f"brush_case_{args.variant}"
    output = OUTPUT_DIR / f"{stem}.stl"
    stl_render = OUTPUT_DIR / f"{stem}_stl_render.png"
    context_render = OUTPUT_DIR / f"{stem}_context.png"
    cutaway_render = OUTPUT_DIR / f"{stem}_cutaway.png"
    profile_render = OUTPUT_DIR / f"{stem}_warped_profile.png"
    defines: list[str] = ["-D", f'case_variant="{args.variant}"']
    if args.head_length is not None:
        defines.extend(("-D", f"bristle_head_length={args.head_length}"))
    if args.retention_diameter is not None:
        defines.extend(("-D", f"retention_diameter={args.retention_diameter}"))
    result = run_checked(
        [*command, "-o", str(output), *defines, str(SOURCE)],
        "rendering brush case STL",
    )
    metrics = parse_metrics(result.stdout + result.stderr)
    mesh_bounds = validate_geometry(
        metrics,
        output,
        require_final_airflow=args.variant == "slim" and args.head_length is None,
    )
    render_pngs(
        command,
        defines,
        metrics,
        output,
        stl_render,
        context_render,
        cutaway_render,
        profile_render,
        args.variant,
    )

    print(f"OpenSCAD: {version}")
    print(
        "inputs: "
        f"variant {args.variant}, "
        f"head length {metrics['case_height'] - metrics['bottom_thickness'] - metrics['tip_clearance']:.1f} mm, "
        f"retention diameter {metrics['retention_diameter']:.1f} mm"
    )
    print(f"{output.name}: bounds={mesh_bounds}, manifold render passed, Z=0 passed")
    print(
        "renders: "
        f"{stl_render.name}, {context_render.name}, "
        f"{cutaway_render.name}, {profile_render.name}"
    )


if __name__ == "__main__":
    main()
