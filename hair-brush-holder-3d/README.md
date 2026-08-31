# Hair brush backpack case

Parametric OpenSCAD prototypes for a protective backpack case for an Ergo ER43
round brush.

Measured input dimensions:

- rigid barrel: 31.75 mm (1.25 in)
- relaxed bristle envelope: 63.50 mm (2.50 in)
- handle: 28.575 mm (1.125 in)

## Tool setup

The project uses mise as the cross-platform entrypoint and uv for Python
automation. It intentionally uses a recent OpenSCAD development snapshot:

- macOS: official `openscad@snapshot` cask, installed by mise bootstrap
- Linux x86_64: official checksum-verified nightly AppImage, pinned in
  `mise.toml`

Install everything and prove that the CLI can perform a real render:

```sh
mise run setup
```

Use `mise run doctor` to repeat the smoke test and `mise run render-fits` to
regenerate and validate all fit-test STLs. Linux arm64 nightly AppImages are not
published consistently; use the official multi-architecture OpenSCAD snapshot
container on that platform rather than silently falling back to the 2021 build.

Generate the printable case, verify it, and render inspection images with:

```sh
mise run render-case
```

This produces `output/brush_case_stand.stl`, an STL render, a brush-in-case context
view, a brush cutaway, and an empty warped-profile cutaway. The validator checks
manifold rendering, exact bounds, Z=0, the solid bottom-face area, and every
diameter along the insertion path.

Apply a measured head length and the preferred fit-coupon result without
editing source:

```sh
mise run render-case --head-length 130 --retention-diameter 59.5
```

Supported retention diameters are 61.5 mm (gentle), 59.5 mm (medium), and
57.5 mm (firm). The same overrides are applied to the STL and inspection views.

Generate and validate both exterior options together with:

```sh
mise run render-options
```

- `brush_case_stand.stl` has the robust 71.9 mm body and 105.9 mm warped
  standing footprint.
- `brush_case_slim.stl` keeps the closed bottom and retention geometry,
  removes the standing footprint, and reduces the exterior to 68.1 mm using
  1 mm chamber clearance and 1.8 mm walls. Its denser four-track spiral is
  optimized independently; the stand geometry remains unchanged.

Re-render both options and estimate their solid-equivalent PLA/PETG weights:

```sh
mise run estimate-weights
```

The estimator uses Bambu's material densities (PLA Basic 1.26 g/cm³ and PETG
HF 1.28 g/cm³). These are 100% solid-equivalent upper bounds; Orca's sliced
weight is recorded separately with the 15% gyroid process.

## Physical completion checks

Before printing the full case:

1. Print the 59.5 mm medium coupon upright with the intended case material and
   slicer settings.
2. Insert the bristles through the flared end. It should not require force or
   permanently bend bristles.
3. Hold the coupon and perform a gentle downward shake over a soft surface. The
   brush should remain retained, then release with a deliberate pull.
4. If it slips, test 57.5 mm firm. If insertion is unpleasant, test 61.5 mm
   gentle.
5. Measure from the rounded bristle tip to where the bristles stop at the black
   neck, then pass that value to `--head-length`.

After those checks, generate the final STL with the measured length and selected
coupon diameter using `mise run render-case` as shown above.

## First fit test

`brush_fit_test.scad` creates a short, open-ended sleeve to test how much the
bristles should compress. It deliberately avoids the handle and uses little
filament. The three starting inside diameters are:

- gentle: 61.5 mm
- medium: 59.5 mm
- firm: 57.5 mm

Print one or more upright, without supports. Slide the flared end over the brush
head. The preferred fit should go on without forcing or permanently bending the
bristles, but should resist a light pull and shaking motion.

The OpenSCAD model uses high-contrast safety orange for easier inspection.
Ordinary STL files do not carry that preview color; select the actual filament
color in the slicer.

## Bambu P1S print profile

An Orca-native single-material P1S/0.4 mm process preset is included at
[`presets/Hair Brush Holder PETG @BBL P1S 0.4 nozzle.json`](presets/Hair%20Brush%20Holder%20PETG%20%40BBL%20P1S%200.4%20nozzle.json).
Import the JSON and choose **Hair Brush Holder — PETG Fast Strength @BBL P1S
0.4 nozzle** as the process preset.

The preset inherits Bambu's current 0.24 mm draft process and overrides the
settings important to this upright functional part:

- P1S with a 0.4 mm nozzle and benchmark-selected 0.28 mm layers
- four 0.45 mm Arachne walls matching the 1.8 mm shell
- four top/bottom layers and 15% gyroid infill
- 120/200/160/220/35 mm/s outer/inner/solid/sparse/bridge speeds
- the PETG profile's 21 mm³/s volumetric limit
- supports, brim, and prime tower disabled

Select the filament profile separately. PETG is a good starting material for a
backpack part that needs toughness and some flex; PLA is suitable for the first
dimensional fit print. Print the case upright on its broad closed base and
always inspect the sliced Preview before sending it to the printer.

## Development slicer

OrcaSlicer 2.4.2 is pinned as the preferred development slicer because it keeps
native Bambu P1S/profile compatibility while providing an open-source CLI that
can be exercised independently of Bambu Studio's device UI. Install it and
verify the command-line executable with:

```sh
mise run setup-slicer
```

macOS uses Homebrew's OrcaSlicer cask. Linux x86-64 and arm64 use the pinned
official AppImages through mise's HTTP backend. Repeat the non-mutating smoke
test with `mise run slicer-doctor`. Keep Bambu Studio for the final sliced
Preview, device/AMS synchronization, and sending the job to the P1S.

Sweep the six slim ventilation candidates and retain only the maximum-airflow
valid STL with `mise run benchmark-vents`. Run `mise run slice-slim` to compare
0.24 and 0.28 mm on the real mesh and generate the selected G-code/3MF. The
0.28 mm result is 12.5% faster (1 h 52 m versus 2 h 08 m), so it satisfies the
10% selection threshold. `mise run final-check` repeats all geometry, fit,
stand-regression, render, slicer, and weight checks and updates
[`FINAL_REPORT.md`](FINAL_REPORT.md).

## Full case concept

`brush_case.scad` uses a smooth double-waist interior. The wall bows inward to
grip the bristles near the open handle-side end, opens into a roomy ventilated
middle chamber, then bows inward again to grip the bristles near the closed tip
end. The 61.5 mm re-entrant mouth closes over the relaxed bristle envelope, so
the bristles expand beneath the upper collar and resist being pulled back out.
This is a friction capture rather than a rigid snap latch.

The backpack shell has 3.2 mm walls and a solid 4 mm bottom. Its 71.9 mm body
widens to a 105.9 mm footprint with a 5 mm-thick outer edge. Above that edge, a
12 mm smooth inward warp braces the case body without a fragile knife edge,
making the loaded holder more substantial and less likely to tip when stood
upright. Actual standing stability still depends on the brush's mass
distribution and must be checked with the physical brush.

The slim airflow winner uses four phase-staggered dashed helices with 3.5 mm
rounded openings, 48 mm pitch, and 32° curved dashes. It stops exactly 10 mm
below the top, stays 6 mm above the lower grip transition, and provides about
3,641 mm² of opening (17.5% of the ventilated wall) while preserving a 4.01 mm
effective ligament. The stand retains its original three-track 58 mm pattern.

Insert the rounded brush-head tip through the rounded upper collar until it
reaches the tip clearance above the closed bottom. The handle remains outside.
The current path is 61.5 mm at the locking mouth, 59.5 mm at the first grip,
65.5 mm through the main chamber, and 59.5 mm at the tip grip. The 63.5 mm
relaxed bristle envelope is captured by 1 mm per side at the mouth and
compresses locally by 2 mm per side at both internal grips, while the rigid
barrel and handle clear the full insertion path.

The vertical cut shown in the inspection PNGs exists only to reveal the warped
interior. Both generated STL options are complete, uncut printable shells.

The current 130 mm bristle-head length is an estimate made by scaling two
side-on photos against the brush's known overall length. Replace it with a
direct physical measurement before the final full-length print.
