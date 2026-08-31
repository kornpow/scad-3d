#!/usr/bin/env python3
"""Estimate solid-equivalent PLA and PETG weights from generated STL volume."""

from __future__ import annotations

from pathlib import Path

from render_fit_tests import stl_triangles


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "output"
MODELS = (
    OUTPUT_DIR / "brush_case_stand.stl",
    OUTPUT_DIR / "brush_case_slim.stl",
)
DENSITIES_G_CM3 = {
    "Bambu PLA Basic": 1.26,
    "Bambu PETG HF": 1.28,
}


def mesh_volume_mm3(path: Path) -> float:
    signed_volume = 0.0
    for a, b, c in stl_triangles(path):
        signed_volume += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        ) / 6
    return abs(signed_volume)


def main() -> None:
    for model in MODELS:
        if not model.exists():
            raise SystemExit(f"missing {model}; run `mise run render-options` first")
        volume_cm3 = mesh_volume_mm3(model) / 1000
        weights = ", ".join(
            f"{material} {volume_cm3 * density:.1f} g"
            for material, density in DENSITIES_G_CM3.items()
        )
        print(f"{model.name}: {volume_cm3:.2f} cm^3; {weights}")

    print(
        "These are 100% solid-equivalent weights. Actual sliced weight depends "
        "on wall generation, shell layers, infill, purge, and supports."
    )


if __name__ == "__main__":
    main()
