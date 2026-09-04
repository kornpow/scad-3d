// Ergo ER43 backpack case concept
// All dimensions are millimeters.
case_variant = "stand";       // stand | slim
slim_variant = case_variant == "slim";

// Measured brush dimensions
barrel_diameter = 31.75;       // user measurement: rigid barrel
bristle_diameter = 63.50;      // relaxed bristle envelope
handle_diameter = 28.575;      // user measurement: handle

// Estimated from two side-on photos scaled against the 292.1 mm overall length.
// Replace with a direct measurement before the final full-length print.
bristle_head_length = slim_variant ? 146 : 130;
handle_reference_length = 140;

// Case fit
slim_fit_relief = 1.5;
chamber_clearance = slim_variant ? 1.0 + slim_fit_relief : 2.0;
retention_diameter = 59.5 + (slim_variant ? slim_fit_relief : 0);
tip_retention_diameter = retention_diameter;
tip_retention_length = 10;
tip_transition = 10;
retention_length = 10;
retention_transition = 10;
entry_lead_in = 5;
locking_mouth_diameter = bristle_diameter - 2.0
    + (slim_variant ? slim_fit_relief : 0);
entry_flare = (locking_mouth_diameter - retention_diameter) / 2;
warp_steps = 12;

// FDM geometry
wall_thickness = slim_variant ? 0.9 : 3.2;
bottom_thickness = slim_variant ? 3.0 : 4.0;
base_extra_diameter = slim_variant ? 0 : 34.0;
base_edge_thickness = slim_variant ? 0 : 5.0;
base_support_height = slim_variant ? 0 : 12.0;
base_warp_steps = 16;
tip_clearance = 3.0;
vent_width = slim_variant ? 3.0 : 3.5;
vent_tracks = slim_variant ? 20 : 3;
vent_helix_pitch = slim_variant ? 340 : 58;
vent_dash_angle = slim_variant ? 18 : 28;
vent_min_ligament = slim_variant ? 4 : 0.5;
vent_curve_steps = 7;
vent_retention_margin = 6;
vent_top_solid_band = 10;
preview_color = "#FF6A00";
render_mode = "case";          // case | context | cutaway | profile
$fn = 160;

assert(case_variant == "stand" || case_variant == "slim",
    "case_variant must be stand or slim.");

chamber_diameter = bristle_diameter + chamber_clearance;
body_outer_diameter = chamber_diameter + 2 * wall_thickness;
base_diameter = body_outer_diameter + base_extra_diameter;
inside_length = bristle_head_length + tip_clearance;
case_height = inside_length + bottom_thickness;
retention_start = case_height
    - retention_length
    - retention_transition
    - entry_lead_in;
tip_retention_end = bottom_thickness + tip_retention_length;
tip_transition_end = tip_retention_end + tip_transition;
vent_lower_center = tip_transition_end
    + vent_retention_margin
    + vent_width / 2;
vent_upper_center = case_height
    - vent_top_solid_band
    - vent_width / 2;
vent_axial_span = vent_upper_center - vent_lower_center;
vent_rise_per_degree = vent_helix_pitch / 360;
vent_helix_angle_span = vent_axial_span / vent_rise_per_degree;
vent_mid_radius = (chamber_diameter + body_outer_diameter) / 4;
vent_centerline_mm_per_degree = sqrt(
    pow(vent_mid_radius * PI / 180, 2)
    + pow(vent_rise_per_degree, 2));
vent_overhang_angle = atan(
    vent_rise_per_degree
    / (vent_mid_radius * PI / 180));
vent_track_ligament = 2 * vent_mid_radius
    * sin(180 / vent_tracks)
    * sin(vent_overhang_angle)
    - vent_width;
// A small curvature allowance keeps the straight-line edge clearance from
// rounding below the requested ligament on the cylindrical surface.
vent_gap_angle = slim_variant
    ? (vent_width + vent_min_ligament)
        / vent_centerline_mm_per_degree * 1.003
    : 7;
vent_nominal_step_angle = vent_dash_angle + vent_gap_angle;
vent_dashes_per_track = floor((vent_helix_angle_span - vent_dash_angle)
                               / vent_nominal_step_angle) + 1;
vent_dash_step_angle = vent_dashes_per_track > 1
    ? (vent_helix_angle_span - vent_dash_angle)
        / (vent_dashes_per_track - 1)
    : 0;
function vent_track_phase(track) = slim_variant
    ? track * vent_dash_step_angle / vent_tracks
    : 0;
function vent_track_dash_count(track) = slim_variant
    ? max(0, floor(
        (vent_helix_angle_span - vent_dash_angle - vent_track_phase(track))
        / vent_dash_step_angle + 0.000001) + 1)
    : vent_dashes_per_track;
function vent_count_sum(track = 0) = track >= vent_tracks
    ? 0
    : vent_track_dash_count(track) + vent_count_sum(track + 1);
vent_count = vent_count_sum();
vent_effective_ligament = sqrt(
    pow(2 * vent_mid_radius * sin(vent_gap_angle / 2), 2)
    + pow(vent_rise_per_degree * vent_gap_angle, 2))
    - vent_width;
vent_dash_arc_length = vent_mid_radius * vent_dash_angle * PI / 180;
vent_dash_rise = vent_rise_per_degree * vent_dash_angle;
vent_dash_length = sqrt(pow(vent_dash_arc_length, 2)
                        + pow(vent_dash_rise, 2));
vent_area_each = PI * pow(vent_width / 2, 2)
    + vent_width * (vent_dash_length - vent_width);
vent_region_area = PI * body_outer_diameter
    * ((vent_upper_center + vent_width / 2)
       - (vent_lower_center - vent_width / 2));
vent_open_ratio = vent_count * vent_area_each / vent_region_area;

assert(retention_diameter > barrel_diameter,
    "Retention opening must clear the rigid barrel.");
assert(retention_diameter > handle_diameter,
    "Retention opening must clear the handle.");
assert(tip_retention_diameter > barrel_diameter,
    "Tip grip must clear the rigid barrel end.");
assert(locking_mouth_diameter > max(barrel_diameter, handle_diameter),
    "Locking mouth must clear every rigid part of the brush.");
assert(locking_mouth_diameter >= retention_diameter,
    "Locking mouth cannot be tighter than the tested retention collar.");
assert(locking_mouth_diameter < bristle_diameter,
    "Locking mouth must close over the relaxed bristle envelope.");
assert(chamber_diameter > bristle_diameter,
    "Main chamber must clear the relaxed bristle envelope.");
assert(bristle_diameter - retention_diameter > 0
       && bristle_diameter - retention_diameter <= 8,
    "Retention compression must be positive and within the test range.");
assert(retention_start > tip_transition_end,
    "Case is too short for two separated grip regions.");
assert(vent_dash_length > vent_width,
    "Vent dash length must exceed its rounded-end width.");
assert(vent_lower_center - vent_width / 2
       >= tip_transition_end + vent_retention_margin,
    "Lowest vent would weaken the tip-grip transition.");
assert(vent_dashes_per_track >= 1,
    "Case is too short to place a safe ventilation spiral.");
assert(vent_upper_center + vent_width / 2
       <= case_height - vent_top_solid_band,
    "Highest vent would pierce the solid mouth crown.");
assert(vent_top_solid_band >= entry_lead_in,
    "Top solid band must preserve the complete locking mouth lead-in.");
assert(vent_effective_ligament + 0.001 >= vent_min_ligament,
    "Vent ligament is below the structural minimum.");
assert(!slim_variant || vent_overhang_angle >= 55,
    "Slim vents are too shallow to print without support.");
assert(!slim_variant || vent_track_ligament >= vent_min_ligament,
    "Adjacent slim vent tracks are too close together.");

echo(str("CASE_METRICS ",
    "body_outer_diameter=", body_outer_diameter, " ",
    "base_diameter=", base_diameter, " ",
    "base_edge_thickness=", base_edge_thickness, " ",
    "base_support_height=", base_support_height, " ",
    "case_height=", case_height, " ",
    "bottom_thickness=", bottom_thickness, " ",
    "chamber_diameter=", chamber_diameter, " ",
    "retention_diameter=", retention_diameter, " ",
    "tip_retention_diameter=", tip_retention_diameter, " ",
    "tip_retention_length=", tip_retention_length, " ",
    "bristle_diameter=", bristle_diameter, " ",
    "barrel_diameter=", barrel_diameter, " ",
    "handle_diameter=", handle_diameter, " ",
    "locking_mouth_diameter=", locking_mouth_diameter, " ",
    "vent_count=", vent_count, " ",
    "vent_area=", vent_count * vent_area_each, " ",
    "vent_open_ratio=", vent_open_ratio, " ",
    "vent_effective_ligament=", vent_effective_ligament, " ",
    "vent_lower_clearance=", vent_retention_margin, " ",
    "vent_width=", vent_width, " ",
    "vent_tracks=", vent_tracks, " ",
    "vent_helix_pitch=", vent_helix_pitch, " ",
    "vent_dash_angle=", vent_dash_angle, " ",
    "vent_overhang_angle=", vent_overhang_angle, " ",
    "vent_track_ligament=", vent_track_ligament, " ",
    "vent_top_solid_band=", vent_top_solid_band, " ",
    "tip_clearance=", tip_clearance));

function smoothstep(value) = value * value * (3 - 2 * value);

module internal_void() {
    tip_radius = tip_retention_diameter / 2;
    chamber_radius = chamber_diameter / 2;
    retention_radius = retention_diameter / 2;
    retention_end = retention_start
        + retention_transition
        + retention_length;

    // Rotate a smooth axial profile around the centerline. The two inward
    // waists grip the bristles near the closed tip and open handle-side end;
    // the larger middle chamber avoids continuous compression.
    profile = concat(
        [[0, bottom_thickness],
         [tip_radius, bottom_thickness],
         [tip_radius, tip_retention_end]],
        [for (index = [1 : warp_steps])
            let(amount = index / warp_steps,
                blend = smoothstep(amount))
            [tip_radius + (chamber_radius - tip_radius) * blend,
             tip_retention_end + tip_transition * amount]],
        [[chamber_radius, retention_start]],
        [for (index = [1 : warp_steps])
            let(amount = index / warp_steps,
                blend = smoothstep(amount))
            [chamber_radius
                 + (retention_radius - chamber_radius) * blend,
             retention_start + retention_transition * amount]],
        [[retention_radius,
          retention_start + retention_transition + retention_length]],
        [for (index = [1 : warp_steps])
            let(amount = index / warp_steps,
                blend = smoothstep(amount))
            [retention_radius + entry_flare * blend,
             retention_end + entry_lead_in * amount]],
        [[0, case_height + 0.2]]
    );

    rotate_extrude(convexity = 10)
        polygon(points = profile);
}

module radial_vent_hole(angle, z) {
    cutter_start = chamber_diameter / 2 - 1;
    cutter_depth = wall_thickness + 3;

    rotate([0, 0, angle])
        translate([cutter_start, 0, z])
            rotate([0, 90, 0])
                cylinder(d = vent_width,
                         h = cutter_depth);
}

module curved_vent_dash(track, dash) {
    // Offset each track by a fraction of one dash repeat so neighboring
    // openings do not align into a weak circumferential row. Slim dashes rise
    // at least 55 degrees, leaving only a slot-width bridge at each rounded
    // cap instead of a long unsupported roof.
    dash_start = dash * vent_dash_step_angle + vent_track_phase(track);
    track_offset = track * 360 / vent_tracks;

    // Short hull segments follow the cylindrical surface instead of cutting
    // one straight tangent slot. This makes every dash visibly curve with the
    // helix while preserving rounded, printable ends.
    for (segment = [0 : vent_curve_steps - 1]) {
        angle_1 = dash_start
            + vent_dash_angle * segment / vent_curve_steps;
        angle_2 = dash_start
            + vent_dash_angle * (segment + 1) / vent_curve_steps;
        hull() {
            radial_vent_hole(track_offset + angle_1,
                             vent_lower_center
                                 + angle_1 * vent_rise_per_degree);
            radial_vent_hole(track_offset + angle_2,
                             vent_lower_center
                                 + angle_2 * vent_rise_per_degree);
        }
    }
}

module ventilation() {
    // Interleaved dashed helices fill the chamber while leaving regular
    // solid bridges and untouched strength bands around both grip regions.
    for (track = [0 : vent_tracks - 1])
        for (dash = [0 : vent_track_dash_count(track) - 1])
            curved_vent_dash(track, dash);
}

module outer_shell() {
    base_radius = base_diameter / 2;
    body_radius = body_outer_diameter / 2;

    // A real vertical edge gives the broad stand useful thickness. Above it,
    // a smoothstep profile warps inward to brace the case body without a
    // sharp stress concentration or a fragile knife edge.
    outer_profile = concat(
        [[0, 0],
         [base_radius, 0],
         [base_radius, base_edge_thickness]],
        [for (index = [1 : base_warp_steps])
            let(amount = index / base_warp_steps,
                blend = smoothstep(amount))
            [base_radius + (body_radius - base_radius) * blend,
             base_edge_thickness + base_support_height * amount]],
        [[body_radius, case_height],
         [0, case_height]]
    );

    if (slim_variant)
        cylinder(d = body_outer_diameter, h = case_height);
    else
        rotate_extrude(convexity = 10)
            polygon(points = outer_profile);
}

module brush_case() {
    difference() {
        // The thicker body protects the brush in a backpack. The gently
        // flared closed end gives the tall, loaded holder a stable footprint.
        outer_shell();
        internal_void();
        ventilation();
    }
}

module brush_reference() {
    brush_tip_z = bottom_thickness + tip_clearance;

    // Rigid barrel inside the bristle envelope.
    color("#7B2CBF")
        translate([0, 0, brush_tip_z])
            cylinder(d = barrel_diameter, h = bristle_head_length);

    // Transparent relaxed bristle envelope. It intentionally intersects both
    // warped grip waists to depict local compression at the two ends.
    color("#FF4FA3", 0.38)
        translate([0, 0, brush_tip_z])
            cylinder(d = bristle_diameter, h = bristle_head_length);

    // Handle remains outside the open end when the brush is fully inserted.
    color("#B8C2CC")
        translate([0, 0, brush_tip_z + bristle_head_length])
            cylinder(d1 = handle_diameter + 5,
                     d2 = handle_diameter,
                     h = handle_reference_length);
}

module cutaway_case() {
    intersection() {
        brush_case();
        // Keep the rear half so the bottom, chamber, and collar remain visible.
        translate([-base_diameter, 0, -1])
            cube([2 * base_diameter,
                  base_diameter,
                  case_height + 2]);
    }
}

if (render_mode == "context") {
    color(preview_color, 0.42)
        brush_case();
    brush_reference();
} else if (render_mode == "cutaway") {
    color(preview_color)
        cutaway_case();
    brush_reference();
} else if (render_mode == "profile") {
    color(preview_color)
        cutaway_case();
} else {
    color(preview_color)
        brush_case();
}
