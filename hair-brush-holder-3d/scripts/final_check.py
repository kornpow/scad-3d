#!/usr/bin/env python3
"""Run the complete final geometry/slicer regression and write its report."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from estimate_weights import DENSITIES_G_CM3, mesh_volume_mm3
from openscad_cli import find_openscad_command
from render_case import SOURCE, parse_metrics, validate_geometry


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
REPORTS = ROOT / "reports"
FINAL_REPORT = ROOT / "FINAL_REPORT.md"
STAND_BASELINE_SHA256 = "3871a4d1bcd1f5253fd70a6421dc40059ace8b5ce99d2bddaa003b1fcf1d4b04"


def run_script(name: str, *arguments: str) -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / name), *arguments],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    print(result.stdout.strip())


def verify_fit_variants() -> None:
    command, _ = find_openscad_command()
    cases = (
        ("default", 146, 61.0),
        ("100mm_firm", 100, 57.5),
        ("160mm_gentle", 160, 61.5),
    )
    with tempfile.TemporaryDirectory(prefix="brush-fit-variants-") as temporary:
        for label, head_length, retention in cases:
            mesh = Path(temporary) / f"{label}.stl"
            result = subprocess.run(
                [
                    *command,
                    "-o", str(mesh),
                    "-D", 'case_variant="slim"',
                    "-D", f"bristle_head_length={head_length}",
                    "-D", f"retention_diameter={retention}",
                    str(SOURCE),
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr or result.stdout)
            metrics = parse_metrics(result.stdout + result.stderr)
            validate_geometry(metrics, mesh, require_final_airflow=label == "default")
            print(
                f"fit variant {label}: {head_length} mm head / "
                f"{retention:.1f} mm retention passed"
            )


def main() -> None:
    run_script("render_fit_tests.py")
    run_script("render_case.py", "--variant", "stand")
    stand = OUTPUT / "brush_case_stand.stl"
    stand_sha = hashlib.sha256(stand.read_bytes()).hexdigest()
    if stand_sha != STAND_BASELINE_SHA256:
        raise RuntimeError(
            "stand regression changed: "
            f"expected {STAND_BASELINE_SHA256}, got {stand_sha}"
        )
    print("stand regression: byte-identical baseline passed")

    verify_fit_variants()
    run_script("benchmark_vents.py")
    run_script("render_case.py", "--variant", "slim")
    run_script("slice_slim.py")
    run_script("estimate_weights.py")

    vent_report = json.loads((REPORTS / "slim_vent_benchmark.json").read_text())
    slice_report = json.loads((REPORTS / "slim_slice_benchmark.json").read_text())
    petg_preset = json.loads(
        (ROOT / "presets" / "Hair Brush Holder PETG @BBL P1S 0.4 nozzle.json").read_text()
    )
    pla_preset = json.loads(
        (ROOT / "presets" / "Hair Brush Holder PLA @BBL P1S 0.4 nozzle.json").read_text()
    )
    selected_layer = float(slice_report["selected_layer_height_mm"])
    if float(petg_preset["layer_height"]) != selected_layer:
        raise RuntimeError("checked-in Orca preset does not match the benchmark winner")
    if float(pla_preset["layer_height"]) != 0.28:
        raise RuntimeError("checked-in PLA preset is not the validated 0.28 mm profile")
    if petg_preset["wall_loops"] != "2" or pla_preset["wall_loops"] != "2":
        raise RuntimeError("material presets do not match the two-wall slim shell")
    benchmarks = {float(item["layer_height_mm"]): item for item in slice_report["benchmarks"]}
    if selected_layer == 0.28 and benchmarks[0.28]["time_seconds"] > benchmarks[0.24]["time_seconds"] * 0.90:
        raise RuntimeError("0.28 mm selection does not satisfy the 10% speed threshold")

    winner = vent_report["winner"]
    selected = benchmarks[selected_layer]
    pla = slice_report["pla_profile"]
    slim = OUTPUT / "brush_case_slim.stl"
    solid_petg_g = mesh_volume_mm3(slim) / 1000 * DENSITIES_G_CM3["Bambu PETG HF"]
    report = f"""# Final slim print report

Validated for upright Bambu Lab P1S prints with a 0.4 mm nozzle, a textured PEI plate, and the tested Bambu PETG HF or PLA Basic filament profile.

| Result | Value |
|---|---:|
| Overall height | 152.0 mm |
| Outside diameter | 67.8 mm |
| Comb path | 66.0 mm chamber / 61.0 mm grip waists / 63.0 mm mouth |
| Wall | 0.9 mm / two 0.45 mm Arachne walls |
| Closed base | 3.0 mm |
| Airflow opening | {winner['airflow_area_mm2']:.0f} mm² ({winner['vent_region_open_ratio']:.1%} of ventilated wall) |
| Minimum vent ligament | {winner['effective_ligament_mm']:.2f} mm end / {winner['track_ligament_mm']:.2f} mm between tracks |
| Vent winner | 20 staggered tracks, {winner['width_mm']:.1f} mm width, {winner['pitch_mm']:.0f} mm pitch, 18° curved dashes at {winner['overhang_angle_deg']:.1f}° rise |
| Maximum Orca vent bridge | {selected['maximum_vent_bridge_span_mm']:.2f} mm |
| Solid top crown | 10.0 mm |
| Sliced PETG weight | {selected['filament_g']:.1f} g |
| Sliced PLA weight | {pla['filament_g']:.1f} g |
| Solid-equivalent PETG weight | {solid_petg_g:.1f} g |
| Orca PETG estimated time | {selected['time']} |
| Orca PLA estimated time | {pla['time']} |
| Selected layer height | {selected_layer:.2f} mm |
| Process | 2 walls, 4 top/bottom layers, 15% gyroid, material profile volumetric limit |

Geometry checks passed: manifold STL, Z=0, closed 3 mm slim bottom, 67.8 mm diameter, 6 mm lower-transition clearance, exact 10 mm crown, rigid-core clearance, and the relieved mouth/tip retention. The default, 100 mm/firm, and 160 mm/gentle variants passed; the stand STL remained byte-identical with its original 4 mm base. Orca generated valid PETG and PLA G-code/3MF with supports disabled and no vent bridge longer than 5 mm. Brim, ironing, and prime tower remain disabled.

Physical bristle fit, pull force, PETG creep, and backpack crush resistance still require one final printed verification.
"""
    FINAL_REPORT.write_text(report)
    print(f"final report: {FINAL_REPORT.name}")


if __name__ == "__main__":
    main()
