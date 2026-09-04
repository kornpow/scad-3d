# Final slim print report

Validated for upright Bambu Lab P1S prints with a 0.4 mm nozzle, a textured PEI plate, and the tested Bambu PETG HF or PLA Basic filament profile.

| Result | Value |
|---|---:|
| Overall height | 152.0 mm |
| Outside diameter | 67.8 mm |
| Comb path | 66.0 mm chamber / 61.0 mm grip waists / 63.0 mm mouth |
| Wall | 0.9 mm / two 0.45 mm Arachne walls |
| Closed base | 3.0 mm |
| Airflow opening | 4700 mm² (19.5% of ventilated wall) |
| Minimum vent ligament | 4.02 mm end / 5.90 mm between tracks |
| Vent winner | 20 staggered tracks, 3.0 mm width, 340 mm pitch, 18° curved dashes at 58.3° rise |
| Maximum Orca vent bridge | 4.25 mm |
| Solid top crown | 10.0 mm |
| Sliced PETG weight | 46.8 g |
| Sliced PLA weight | 47.5 g |
| Solid-equivalent PETG weight | 65.1 g |
| Orca PETG estimated time | 2h 2m |
| Orca PLA estimated time | 1h 27m |
| Selected layer height | 0.28 mm |
| Process | 2 walls, 4 top/bottom layers, 15% gyroid, material profile volumetric limit |

Geometry checks passed: manifold STL, Z=0, closed 3 mm slim bottom, 67.8 mm diameter, 6 mm lower-transition clearance, exact 10 mm crown, rigid-core clearance, and the relieved mouth/tip retention. The default, 100 mm/firm, and 160 mm/gentle variants passed; the stand STL remained byte-identical with its original 4 mm base. Orca generated valid PETG and PLA G-code/3MF with supports disabled and no vent bridge longer than 5 mm. Brim, ironing, and prime tower remain disabled.

Physical bristle fit, pull force, PETG creep, and backpack crush resistance still require one final printed verification.
