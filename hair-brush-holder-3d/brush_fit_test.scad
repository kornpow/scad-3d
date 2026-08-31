// Ergo ER43 brush bristle-compression fit test
// All dimensions are millimeters.

// Measured brush dimensions
barrel_diameter = 31.75;       // 1.25 in, rigid barrel under the bristles
bristle_diameter = 63.50;      // 2.50 in, relaxed bristle envelope
handle_diameter = 28.575;      // 1.125 in, not used in this test

// Select one of: "gentle", "medium", "firm", or "custom"
fit = "medium";
custom_inside_diameter = 59.5;

// Select one of: "model", "side_section", or "top_section"
render_mode = "model";
preview_color = "#FF6A00";    // high-contrast safety orange

// Print geometry
test_length = 22;
wall_thickness = 2.4;
entry_lead_in = 2.0;
entry_flare = 1.5;
$fn = 160;

inside_diameter =
    fit == "gentle" ? 61.5 :
    fit == "medium" ? 59.5 :
    fit == "firm"   ? 57.5 :
    custom_inside_diameter;

assert(inside_diameter > barrel_diameter,
    "Sleeve ID must remain larger than the rigid barrel.");
assert(test_length > entry_lead_in,
    "Test sleeve must be longer than its lead-in.");

module fit_sleeve() {
    difference() {
        cylinder(d = inside_diameter + 2 * wall_thickness,
                 h = test_length);

        // Main bore extends through the bottom to keep this an open-ended ring.
        translate([0, 0, -0.1])
            cylinder(d = inside_diameter,
                     h = test_length - entry_lead_in + 0.2);

        // A shallow flare makes insertion less likely to catch or fold bristles.
        translate([0, 0, test_length - entry_lead_in])
            cylinder(d1 = inside_diameter,
                     d2 = inside_diameter + 2 * entry_flare,
                     h = entry_lead_in + 0.1);
    }
}

if (render_mode == "side_section") {
    // Central section along the sleeve axis; useful in headless environments.
    projection(cut = true)
        rotate([90, 0, 0])
            fit_sleeve();
} else if (render_mode == "top_section") {
    // Plan section through the constant-diameter portion of the sleeve.
    projection(cut = true)
        translate([0, 0, -test_length / 2])
            fit_sleeve();
} else {
    color(preview_color)
        fit_sleeve();
}
