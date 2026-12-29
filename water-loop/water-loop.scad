// Drip ring tee. All dimensions in mm. Feed on -Y, ring ends on +/-X.
tube_id = 8.8;
crest = tube_id + 0.40;
stem = tube_id - 0.05;
tip = tube_id - 0.65;
bore = 5.6;
hub = 12;
reach = 18;
$fn = 96;
h = hub/2;
assert(tip >= bore + 1.5 && stem < crest && crest < hub);
assert(reach >= 16);

module arm(angle) {
    rotate([0,0,angle]) rotate([0,90,0]) children();
}

module barb() {
    // Shallow insertion ramps, short back slopes for hose retention.
    translate([0,0,h]) rotate_extrude()
        polygon([[0,-1],[stem/2,-1],[stem/2,reach-13],
                 [crest/2,reach-12.5],[stem/2,reach-8],
                 [stem/2,reach-6.5],[crest/2,reach-6],
                 [tip/2,reach-1],[tip/2,reach],[0,reach]]);
}

module tee() 
translate([0,0,h]) difference() {
    union() {
        // Flat base and rounded vertical edges.
        hull() for(x=[-1,1],y=[-1,1])
            translate([x*(h-2),y*(h-2),0]) cylinder(r=2,h=hub,center=true);
        for(a=[0,180,-90]) arm(a) barb();
    }
    arm(0) cylinder(d=bore,h=2*(h+reach+1),center=true);
    arm(-90) cylinder(d=bore,h=h+reach+1);
}

part = "tee";
// Upright fit sample. Use the same barb geometry as the tee.
if (part == "tee") tee();
else union() {
    cylinder(d=14,h=2);
    translate([0,0,2-h]) barb();
}
