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
mise run render-case --variant slim --head-length 146 --retention-diameter 61.0
```

Supported retention diameters are 61.5 mm (gentle), 61.0 mm (relieved slim
default), 59.5 mm (medium), and 57.5 mm (firm). The same overrides are applied
to the STL and inspection views.

Generate and validate both exterior options together with:

```sh
mise run render-options
```

- `brush_case_stand.stl` has the robust 71.9 mm body and 105.9 mm warped
  standing footprint.
- `brush_case_slim.stl` keeps the closed bottom and retention geometry,
  removes the standing footprint, and uses a 67.8 mm exterior around a 66.0 mm
  chamber with two 0.45 mm walls and a 3 mm closed base. Its steep support-free vents are optimized
  independently; the stand geometry remains unchanged.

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

Orca-native single-material P1S/0.4 mm process presets are included for both
PETG and PLA:

- [`Hair Brush Holder PETG`](presets/Hair%20Brush%20Holder%20PETG%20%40BBL%20P1S%200.4%20nozzle.json)
- [`Hair Brush Holder PLA`](presets/Hair%20Brush%20Holder%20PLA%20%40BBL%20P1S%200.4%20nozzle.json)

Import the desired JSON and select the matching PETG or PLA process preset.

The presets inherit Bambu's current 0.28 mm extra-draft process and override the
settings important to this upright functional part:

- P1S with a 0.4 mm nozzle and benchmark-selected 0.28 mm layers
- two 0.45 mm Arachne walls matching the 0.9 mm shell
- four top/bottom layers and 15% gyroid infill
- 120/200/160/220/35 mm/s outer/inner/solid/sparse/bridge speeds
- each selected filament profile's volumetric limit (21 mm³/s for the tested
  Bambu PETG HF and PLA Basic profiles)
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

Sweep the six self-supporting slim ventilation candidates and retain only the maximum-airflow
valid STL with `mise run benchmark-vents`. Run `mise run slice-slim` to compare
0.24 and 0.28 mm PETG on the real mesh, validate the PLA profile, and generate
G-code/3MF for both materials. The current estimates are 1 h 55 m / 45.6 g for
PETG and 1 h 22 m / 46.3 g for PLA at 0.28 mm. `mise run final-check` repeats
all geometry, fit, stand-regression, render, slicer, and weight checks and updates
[`FINAL_REPORT.md`](FINAL_REPORT.md).

## Full case concept

`brush_case.scad` uses a smooth double-waist interior. The wall bows inward to
grip the bristles near the open handle-side end, opens into a roomy ventilated
middle chamber, then bows inward again to grip the bristles near the closed tip
end. On the revised slim case, the 63.0 mm re-entrant mouth closes lightly over
the 63.5 mm relaxed bristle envelope, so the bristles expand beneath the upper
collar and resist being pulled back out. This is a light friction capture rather
than a rigid snap latch.

The backpack shell has 3.2 mm walls and a solid 4 mm bottom. Its 71.9 mm body
widens to a 105.9 mm footprint with a 5 mm-thick outer edge. Above that edge, a
12 mm smooth inward warp braces the case body without a fragile knife edge,
making the loaded holder more substantial and less likely to tip when stood
upright. Actual standing stability still depends on the brush's mass
distribution and must be checked with the physical brush.

The slim airflow winner uses twenty phase-staggered steep tracks with 3.0 mm
rounded openings, 340 mm pitch, and 18° curved dashes. Each opening rises at
58.3°, replacing the failed long horizontal roofs with short cap bridges under
5 mm. The vents stop exactly 10 mm below the top, stay 6 mm above the lower
grip transition, and provide about 4,382 mm² of opening (20.2% of the
ventilated wall) while preserving at least 4 mm ligament. The stand retains its
original three-track 58 mm pattern.

Insert the rounded brush-head tip through the rounded upper collar until it
reaches the tip clearance above the closed bottom. The handle remains outside.
The revised slim path is 63.0 mm at the locking mouth, 61.0 mm at the first
grip, 66.0 mm through the main chamber, and 61.0 mm at the tip grip. This adds
1.5 mm diametral relief throughout the comb path: the 63.5 mm relaxed bristle
envelope is captured by 0.25 mm per side at the mouth and compresses locally by
1.25 mm per side at both internal grips. The rigid barrel and handle clear the
full insertion path.

The vertical cut shown in the inspection PNGs exists only to reveal the warped
interior. Both generated STL options are complete, uncut printable shells.

The current slim 146 mm protected head length combines the first 5 mm increase
with another 11 mm above the now 1 mm thinner base. The resulting case is 152
mm tall, exactly 10 mm taller overall than the preceding revision. The original
130 mm estimate came from scaling two
side-on photos against the brush's known overall length. Replace it with a
direct physical measurement before the final full-length print.
