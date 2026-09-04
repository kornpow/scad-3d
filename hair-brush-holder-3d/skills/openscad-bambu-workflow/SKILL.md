---
name: openscad-bambu-workflow
description: Design, iterate, render, and validate parametric OpenSCAD parts for FDM printing and Bambu Studio. Use for measured-object fit, protective cases, fit coupons, STL/3MF exports, multicolor parts, bed constraints, slicer preparation, and print-failure diagnosis.
---

# OpenSCAD and Bambu workflow

Make portable parametric geometry the source of truth. Treat generated meshes
and Bambu projects as reproducible outputs unless the user asks to commit them.

## Inspect before changing

Read repository instructions, status, documentation, SCAD entry points,
automation, presets, and ignore rules. Preserve unrelated work. Establish the
printer, nozzle, material, plate, required dimensions, fit intent, colors, and
whether parts must move independently.

Inspect supplied photos and meshes before modeling. For measured objects,
distinguish rigid dimensions from compliant envelopes such as bristles, foam,
fabric, or cables. Photos reveal shape and interfaces but are not measurement
references unless they include a known scale.

If a known overall dimension can scale a nearly orthographic photo, use two or
more views to estimate a missing dimension and label the result as provisional.
Keep the estimate as an overridable parameter; do not present perspective-based
pixel scaling as a substitute for the final physical measurement.

Use the repository's mise tasks and uv environment when present. For a new
cross-platform project, prefer mise as the uniform task/bootstrap entrypoint and
uv for portable Python automation. Treat OpenSCAD as a host GUI/system package,
not a Python dependency. On macOS and Linux, declare suitable host packages in
mise bootstrap configuration and verify the discovered binary with a real CLI
render; package presence or `--version` alone is insufficient.

When recent OpenSCAD features are required, avoid the 2021 stable package. A
practical cross-platform setup is the official snapshot cask on macOS and a
pinned, checksum-verified official nightly AppImage on Linux x86_64. Keep the
version in project configuration and upgrade it intentionally. If upstream does
not publish a recent native artifact for an architecture, state that limitation
and choose an explicit supported fallback such as the official snapshot
container instead of silently installing an old build.

Locate native tools rather than assuming shell aliases. On macOS inspect both
PATH and app-bundle binaries with `file`. A universal binary can still fail in
one architecture; an explicit architecture may be used when compatible with
the user's requirements. Do not silently introduce a Rosetta dependency when
native-only execution matters.

## Resolve uncertain fits cheaply

When fit or retention is uncertain, make a small coupon before the complete
part. Isolate one unknown per coupon: diameter, clearance, snap force, thread,
or insertion depth. Offer a small set of meaningfully spaced variants centered
on the best estimate, encode the tested dimension in each filename, and keep
all other geometry identical.

For compliant envelopes, specify compression diametrically and radially. A
retaining fit should survive the intended pull and shake test without forcing
insertion, permanent deformation, or damage. Add a short lead-in that guides
flexible features instead of catching or folding them. Do not infer that a good
short-coupon fit will have acceptable friction over a much longer contact
length; validate full-length insertion separately.

For long dense bristles or similar flexible arrays, prefer a roomy protective
chamber with a short local retention collar over a tight full-length bore. This
separates protection from retention, reduces cumulative insertion friction, and
limits permanent compression. Show the object/case relationship explicitly in
concept views; a coupon cross-section alone does not communicate the product.

When the object must be stabilized at both axial ends, use two short smooth
inward waists separated by the roomy chamber. Validate that the far-end waist
still clears any rigid core, keep vents out of both transition zones, and test
the combined contact length against the coupon rather than assuming two grips
have the same removal force as one.

For selectable grip diameters, derive the lead-in mouth from the relaxed object
envelope instead of using a fixed flare. Render the most aggressive fit option;
otherwise a tighter collar can accidentally make the entrance smaller than the
uncompressed object even though the default variant works.

When the requested feel is "locked in," distinguish a re-entrant capture mouth
from a snag-free open lead-in. A capture mouth may be intentionally smaller
than the relaxed compliant envelope so the object expands beneath it, but it
must still clear every rigid core, use a smooth edge and transition, and be
verified with a short physical insertion/removal test. Describe this as friction
capture unless the geometry provides a true positive latch.

## Design parametric geometry

- Put measured dimensions, manufacturing clearances, and feature switches near
  the top of the SCAD entry point. Derive repeated values.
- Keep the printable bottom at Z=0.
- Export separate colors or materials as named modules with identical world
  origins and transforms.
- Use boolean overlap only where it prevents zero-thickness or non-manifold
  interfaces without changing the intended exterior.
- Parameterize bed size, printable margin, machine exclusion zones, and any
  reserved slicer space.
- Use printable walls and fillets appropriate to nozzle, material, orientation,
  layer adhesion, and expected loads.

For backpack or travel cases, protect delicate geometry from crushing and
snagging, avoid sharp external hooks, and ensure the case cannot shake loose.
Consider ventilation and drainage for damp objects, cleanability, a graspable
removal feature, debris traps, and whether retention remains reliable after
material creep. Use compliant object features for retention only when repeated
compression will not damage them.

For decorative ventilation in a structural shell, prefer rounded slots or
other cutouts without sharp internal corners. Stagger or rotate successive rows
so openings do not form continuous weak axial lines, keep solid bridges between
features, keep openings out of grip/load-transition zones, and report the total
open area rather than judging airflow only by hole count.

For rounded dashed vents, measure ligament edge-to-edge between the closest
caps, including the opening width; an angular or centerline gap alone
overstates the remaining material. Sweep candidate width and pitch values in a
temporary directory, reject candidates against ligament and safety-band
constraints, and retain only the maximum-open-area valid mesh plus its report.

On a cylindrical shell, straight tangent slots can read as rows rather than a
spiral. When the spiral itself is the visual feature, construct each opening as
short connected segments that follow the cylindrical helix, then preserve a
constant angular gap and axial safety bands around load-bearing regions.

A long rounded slot with a shallow axis still has a long unsupported roof and
can produce hanging strands even when slicer supports are disabled. For an
upright shell that must print support-free, make each slot axis steep enough for
the material's overhang capability so only the short cap width bridges. Verify
the angle in geometry and inspect the real sliced G-code's external bridge
spans; do not infer support-free behavior from the cutout's rounded ends.

For a closed-bottom slide-in case, verify more than overall mesh bounds. Check
that the interior void starts above Z=0, openings cannot intersect the bottom,
and the exported STL contains the expected bottom-face area. Validate the whole
insertion path in order—mouth, minimum retention diameter, main chamber, and tip
clearance—against both rigid dimensions and the compliant envelope.

If a tall loaded case must stand, a short tapered base can add footprint without
making the full body bulky. Validate mesh bounds and bottom-face area against
the widest base diameter, and test the physical assembly because geometry alone
does not establish the center of mass.

For small lettering, fit from actual glyph geometry when possible. Use a bold
face, avoid strokes near nozzle width, and express base and text heights as
whole layer counts.

## Render and validate outputs

Render each material or color separately with identical parameters. Prefer
aligned STL parts for broad compatibility; use standard multipart 3MF when a
single portable container is useful. Put generated meshes and slicer projects
in an ignored output directory or fresh temporary directory.

Fail on any nonzero renderer exit code. Validate exported triangle bounds,
minimum Z=0, manifold status, intended clearances, and bed/exclusion-zone fit.
For multipart objects, confirm shared placement and intended material mapping.

Perform visual QA after numeric checks. If OpenSCAD cannot obtain a graphics
context, keep the real mesh render and use a mesh-based preview or exported 2D
cross-sections; report the limitation rather than silently skipping visual
verification. Test representative edge cases and every fit variant handed to
the user.

Use a preview color with strong contrast against the viewing background. Make
clear that ordinary STL exports do not preserve display color; actual print
color comes from slicer material assignment. When describing retention, call a
friction fit, detent, snap, and positive lock by the correct name so the user
does not overestimate how securely the object is retained.

## Prepare Bambu Studio

Keep normal exports vendor-neutral. For multipart color work, import aligned
parts together, explicitly load printer/filament/process presets, assign actual
component extruders, configure the prime tower in validated free space, and
slice before calling the project ready. UI color alone does not establish
material assignment. Validate internal mesh transforms and settings in any
generated Bambu-native 3MF.

When Bambu Studio's GUI lifecycle makes automated development awkward,
OrcaSlicer is a practical P1S-compatible development slicer. Pin and smoke-test
its CLI separately, retain vendor-neutral mesh outputs, and still validate the
final project in the device vendor's slicer before sending it to the printer.

Benchmark layer-height choices by slicing the real final mesh with the same
machine, material, wall, speed, and volumetric-limit settings. Apply a stated
selection threshold to reported print time rather than assuming the taller
layer is materially faster. Orca CLI loads raw JSON paths without reliably
resolving every system-profile inheritance chain, so flatten inherited system
profiles into temporary configs for automation while keeping the checked-in
user process preset minimal and native.

For a checked-in Bambu process preset, inherit an installed vendor process and
override only settings that materially serve the model. Keep machine/process
settings separate from the user's filament profile, constrain compatibility to
the intended printer and nozzle, give the preset a unique visible name, and
disable multicolor features for a single-material part. Validate JSON syntax,
then load the preset with the installed Bambu Studio version and slice the real
mesh; schema validity alone does not prove the inherited profile resolves.

## Diagnose print failures

Classify evidence before changing geometry:

- lifting or dragging: inspect plate cleanliness, first layer, cooling, and
  calibration;
- joined neighbors: increase real mesh clearance or remove shared adhesion;
- poor small text: increase real stroke width/layers and tune surface speed;
- out-of-bounds: calculate transformed vertex bounds rather than trusting the
  object origin or auto-arrange;
- missing prime tower: verify multiple component extruders and tower settings;
- excessive or weak retention: change the isolated fit parameter before
  redesigning unrelated geometry.

## Finish and improve

Run project checks and a real renderer smoke test. Report outputs, bounds,
presets, fit assumptions, and remaining physical or slicer checks. Do not commit
or push unless authorized.

When real project work exposes a reusable decision rule or failure mode, update
this skill with the narrow lesson and validate it again. Do not add one-off
measurements, user-specific preferences, or speculative rules to the skill.
