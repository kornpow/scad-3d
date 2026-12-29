#!/bin/sh
set -eu
mkdir -p output
for p in base lid plate clip_test; do
 openscad --backend=CGAL --export-format binstl -D "part=\"$p\"" -o output/$p.stl ring-case.scad
done
for p in open closed; do
 openscad --autocenter --viewall --imgsize=850,520 --render -D "part=\"$p\"" -o output/$p.png ring-case.scad
done
cp output/plate.stl output/ring-case-smooth.stl
