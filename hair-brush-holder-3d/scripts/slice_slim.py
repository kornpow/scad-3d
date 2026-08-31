#!/usr/bin/env python3
"""Benchmark and slice the slim case with OrcaSlicer 2.4.2."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from slicer_cli import find_orca_command


ROOT = Path(__file__).resolve().parents[1]
STL = ROOT / "output" / "brush_case_slim.stl"
OUTPUT = ROOT / "output" / "slice"
REPORT = ROOT / "reports" / "slim_slice_benchmark.json"
PRESET = ROOT / "presets" / "Hair Brush Holder PETG @BBL P1S 0.4 nozzle.json"
RESOURCE_ROOT = Path("/Applications/OrcaSlicer.app/Contents/Resources/profiles/BBL")
MACHINE_NAME = "Bambu Lab P1S 0.4 nozzle"
FILAMENT_NAME = "Bambu PETG HF @BBL X1C"
PROCESS_BASES = {
    0.24: "0.24mm Draft @BBL X1C",
    0.28: "0.28mm Extra Draft @BBL X1C",
}


def profile_index() -> dict[str, Path]:
    if not RESOURCE_ROOT.is_dir():
        raise RuntimeError("OrcaSlicer resource profiles were not found")
    index: dict[str, Path] = {}
    for path in RESOURCE_ROOT.rglob("*.json"):
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        name = data.get("name")
        if isinstance(name, str):
            index[name] = path
    return index


def flatten_profile(name: str, index: dict[str, Path]) -> dict:
    if name not in index:
        raise RuntimeError(f"Orca system profile not found: {name}")
    data = json.loads(index[name].read_text())
    parent_name = data.get("inherits")
    merged = flatten_profile(parent_name, index) if parent_name else {}
    merged.update(data)
    merged.pop("inherits", None)
    return merged


def run_slice(layer_height: float, index: dict[str, Path], directory: Path) -> dict:
    custom = json.loads(PRESET.read_text())
    process = flatten_profile(PROCESS_BASES[layer_height], index)
    process.update({key: value for key, value in custom.items() if key != "inherits"})
    process["layer_height"] = str(layer_height)
    process["name"] = f"Hair Brush Holder PETG {layer_height:.2f} benchmark"
    process["print_settings_id"] = process["name"]
    process["curr_bed_type"] = "Textured PEI Plate"
    machine = flatten_profile(MACHINE_NAME, index)
    filament = flatten_profile(FILAMENT_NAME, index)
    if float(filament["filament_max_volumetric_speed"][0]) != 21:
        raise RuntimeError("Bambu PETG HF volumetric limit is no longer 21 mm^3/s")

    layer_dir = directory / f"{layer_height:.2f}"
    layer_dir.mkdir(parents=True)
    paths = {}
    for kind, data in (("machine", machine), ("process", process), ("filament", filament)):
        path = layer_dir / f"{kind}.json"
        path.write_text(json.dumps(data))
        paths[kind] = path

    log = layer_dir / "orca.log"
    command = [
        find_orca_command(),
        "--debug", "3",
        "--logfile", str(log),
        "--load-settings", f"{paths['process']};{paths['machine']}",
        "--load-filaments", str(paths["filament"]),
        "--arrange", "1",
        "--slice", "0",
        "--outputdir", str(layer_dir),
        str(STL),
    ]
    result = subprocess.run(command, text=True, capture_output=True, check=False, timeout=300)
    gcode_files = list(layer_dir.glob("*.gcode"))
    if result.returncode != 0 or len(gcode_files) != 1:
        detail = result.stderr or result.stdout or log.read_text()
        raise RuntimeError(f"Orca slicing failed at {layer_height:.2f} mm:\n{detail[-5000:]}")
    gcode = gcode_files[0]
    content = gcode.read_text(errors="replace")
    time_match = re.search(
        r"(?:estimated printing time \(normal mode\)|total estimated time) = (.+)",
        content,
    )
    weight_match = re.search(r"(?:total )?filament used \[g\] = ([\d.]+)", content)
    length_match = re.search(r"(?:total )?filament used \[mm\] = ([\d.]+)", content)
    remaining_match = re.search(r"^M73 P0 R(\d+)$", content, re.MULTILINE)
    if not ((time_match or remaining_match) and weight_match and length_match):
        metric_lines = "\n".join(
            line for line in content.splitlines()
            if line.startswith(";") and ("filament" in line.lower() or "time" in line.lower())
        )
        log_metrics = "\n".join(
            line for line in log.read_text(errors="replace").splitlines()
            if "time" in line.lower() or "filament" in line.lower()
        )
        raise RuntimeError(
            "Orca G-code omitted time or material metrics:\n"
            f"{metric_lines[-2000:]}\nLOG:\n{log_metrics[-4000:]}"
        )
    if time_match:
        hours = minutes = seconds = 0
        for value, unit in re.findall(r"(\d+)\s*([hms])", time_match.group(1)):
            if unit == "h": hours = int(value)
            elif unit == "m": minutes = int(value)
            else: seconds = int(value)
        time_seconds = hours * 3600 + minutes * 60 + seconds
        time_text = time_match.group(1).strip()
    else:
        minutes = int(remaining_match.group(1))
        time_seconds = minutes * 60
        time_text = f"{minutes // 60}h {minutes % 60}m"
    if time_seconds <= 0:
        raise RuntimeError("Orca reported a zero print time")
    if "support" in content.lower() and re.search(r"; support material = [^0]", content.lower()):
        raise RuntimeError("unexpected support material in sliced output")
    return {
        "layer_height_mm": layer_height,
        "time_seconds": time_seconds,
        "time": time_text,
        "filament_g": float(weight_match.group(1)),
        "filament_mm": float(length_match.group(1)),
        "gcode": gcode,
        "process": paths["process"],
        "machine": paths["machine"],
        "filament": paths["filament"],
    }


def main() -> None:
    if not STL.is_file():
        raise SystemExit(f"missing {STL}; run `mise run benchmark-vents` first")
    index = profile_index()
    with tempfile.TemporaryDirectory(prefix="brush-orca-") as temporary:
        temp = Path(temporary)
        results = [run_slice(layer, index, temp) for layer in PROCESS_BASES]
        by_layer = {result["layer_height_mm"]: result for result in results}
        faster = by_layer[0.28]["time_seconds"] <= by_layer[0.24]["time_seconds"] * 0.90
        winner = by_layer[0.28] if faster else by_layer[0.24]
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for old in OUTPUT.glob("brush_case_slim*"):
            old.unlink()
        gcode_target = OUTPUT / f"brush_case_slim_{winner['layer_height_mm']:.2f}mm.gcode"
        shutil.copy2(winner["gcode"], gcode_target)

        project_target = OUTPUT / f"brush_case_slim_{winner['layer_height_mm']:.2f}mm.3mf"
        export_command = [
            find_orca_command(),
            "--load-settings", f"{winner['process']};{winner['machine']}",
            "--load-filaments", str(winner["filament"]),
            "--arrange", "1",
            "--export-3mf", str(project_target),
            str(STL),
        ]
        exported = subprocess.run(export_command, text=True, capture_output=True, check=False, timeout=300)
        if exported.returncode != 0 or not project_target.is_file():
            raise RuntimeError(exported.stderr or exported.stdout or "Orca 3MF export failed")
        with zipfile.ZipFile(project_target) as archive:
            required_3mf_members = {"[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"}
            missing_members = required_3mf_members - set(archive.namelist())
            if missing_members or archive.testzip() is not None:
                raise RuntimeError(f"invalid Orca 3MF container; missing {sorted(missing_members)}")

        serializable = []
        for result in results:
            serializable.append({key: value for key, value in result.items() if key not in {"gcode", "process", "machine", "filament"}})
        report = {
            "slicer": "OrcaSlicer 2.4.2",
            "printer": MACHINE_NAME,
            "filament": FILAMENT_NAME,
            "filament_max_volumetric_speed_mm3_s": 21,
            "orientation": "upright",
            "supports": False,
            "brim": False,
            "prime_tower": False,
            "benchmarks": serializable,
            "selection_rule": "Use 0.28 mm only when it is at least 10% faster than 0.24 mm.",
            "selected_layer_height_mm": winner["layer_height_mm"],
            "selected_gcode": str(gcode_target.relative_to(ROOT)),
            "selected_3mf": str(project_target.relative_to(ROOT)),
        }
        REPORT.parent.mkdir(exist_ok=True)
        REPORT.write_text(json.dumps(report, indent=2) + "\n")

    print(" | ".join(f"{r['layer_height_mm']:.2f} mm: {r['time']}, {r['filament_g']:.1f} g" for r in results))
    print(f"selected {winner['layer_height_mm']:.2f} mm; G-code and 3MF passed")


if __name__ == "__main__":
    main()
