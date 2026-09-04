#!/usr/bin/env python3
"""Sweep slim-case vent candidates, retain only the best mesh and a report."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from openscad_cli import find_openscad_command
from render_case import OUTPUT_DIR, SOURCE, parse_metrics, validate_geometry


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports"
WIDTHS = (2.8, 3.0)
PITCHES = (310, 340, 370)


def main() -> None:
    command, version = find_openscad_command()
    candidates: list[dict[str, float | bool]] = []
    with tempfile.TemporaryDirectory(prefix="brush-vent-sweep-") as temporary:
        temp_dir = Path(temporary)
        for width in WIDTHS:
            for pitch in PITCHES:
                mesh = temp_dir / f"slim_w{width:.1f}_p{pitch}.stl"
                result = subprocess.run(
                    [
                        *command,
                        "-o",
                        str(mesh),
                        "-D",
                        'case_variant="slim"',
                        "-D",
                        f"vent_width={width}",
                        "-D",
                        f"vent_helix_pitch={pitch}",
                        str(SOURCE),
                    ],
                    text=True,
                    capture_output=True,
                    check=False,
                )
                if result.returncode != 0:
                    raise RuntimeError(result.stderr or result.stdout)
                metrics = parse_metrics(result.stdout + result.stderr)
                valid = (
                    metrics["vent_effective_ligament"] >= 4
                    and metrics["vent_lower_clearance"] >= 6
                    and abs(metrics["vent_top_solid_band"] - 10) < 0.001
                    and metrics["vent_area"] >= 3200
                    and metrics["vent_open_ratio"] >= 0.16
                    and metrics["vent_overhang_angle"] >= 55
                    and metrics["vent_track_ligament"] >= 4
                )
                if valid:
                    validate_geometry(metrics, mesh)
                candidates.append(
                    {
                        "width_mm": width,
                        "pitch_mm": pitch,
                        "dash_angle_deg": metrics["vent_dash_angle"],
                        "tracks": metrics["vent_tracks"],
                        "slot_count": metrics["vent_count"],
                        "airflow_area_mm2": round(metrics["vent_area"], 2),
                        "vent_region_open_ratio": round(metrics["vent_open_ratio"], 5),
                        "effective_ligament_mm": round(metrics["vent_effective_ligament"], 3),
                        "track_ligament_mm": round(metrics["vent_track_ligament"], 3),
                        "overhang_angle_deg": round(metrics["vent_overhang_angle"], 3),
                        "valid": valid,
                        "mesh": mesh,
                    }
                )

        valid_candidates = [candidate for candidate in candidates if candidate["valid"]]
        if not valid_candidates:
            raise RuntimeError("vent sweep produced no candidate meeting every constraint")
        winner = max(valid_candidates, key=lambda item: float(item["airflow_area_mm2"]))
        if (winner["width_mm"], winner["pitch_mm"]) != (3.0, 340):
            raise RuntimeError(
                "source defaults no longer match the maximum-airflow valid candidate: "
                f"{winner['width_mm']} mm / {winner['pitch_mm']} mm"
            )
        OUTPUT_DIR.mkdir(exist_ok=True)
        shutil.copy2(Path(winner["mesh"]), OUTPUT_DIR / "brush_case_slim.stl")

    for candidate in candidates:
        candidate.pop("mesh", None)
    report = {
        "tool": f"OpenSCAD {version}",
        "constraints": {
            "minimum_ligament_mm": 4,
            "minimum_lower_transition_clearance_mm": 6,
            "solid_top_crown_mm": 10,
            "minimum_airflow_area_mm2": 3200,
            "minimum_vent_region_open_ratio": 0.16,
            "minimum_overhang_angle_deg": 55,
        },
        "candidates": candidates,
        "winner": winner | {"mesh": "output/brush_case_slim.stl"},
    }
    REPORT_DIR.mkdir(exist_ok=True)
    report_path = REPORT_DIR / "slim_vent_benchmark.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"winner: 3.0 mm width, 340 mm pitch, {winner['airflow_area_mm2']:.0f} mm^2 airflow")
    print(f"report: {report_path.relative_to(ROOT)}; temporary candidate meshes removed")


if __name__ == "__main__":
    main()
