// Dimensions in mm. Rings lie flat. Measure across the widest point.
part = "open"; // [open,closed,base,lid,plate,clip_test,collision]
outside = [26.33,20];
inside = [20,17.4];
band_width = [7.8,6];
ring_gap = 0.65; // radial clearance
headroom = 0.6;
fit = 0.32; // running clearance
slide = 52;
clip_hole = 6.5;
rim = 3.2;
ear = 2.0;

/* [Hidden] */
$fn=96;
e=0.02;
d=[for(o=outside) o+2*ring_gap];
L=max(56,d[0]+d[1]+8.4);
W=max(d)+10.8;
H=max(band_width)+headroom+1.6;
T=2.8;
Z=H+fit;
Y=6.3+max(d)/2;
X=[4.2+d[0]/2,L-2.4-d[1]/2];
for(i=[0,1]) assert(inside[i]>8 && inside[i]<outside[i] && band_width[i]>0);
assert(fit>0 && fit<0.55);
R=clip_hole/2+rim;
C=L+clip_hole/2+2.6;
assert(ear<=T && ear>=1.4);
echo("Closed envelope", [C+R,W,Z+T],"Clip stack",T+ear+fit);
// The side walls carry the eye down to the bed. The end bar
// bridges across the open channel where the clip swings through.
// Tangent quarter circles blend the shoulders into the body.
module loop_outline(half) {
    neck = 3;
    tip = 4.8;
    difference() {
        union() {
            translate([L-1,-half-neck]) square([neck+1,2*(half+neck)]);
            hull() {
                translate([L,-half]) square([1,2*half]);
                for(side=[-1,1]) translate([C+R-tip,side*(half-tip)]) circle(r=tip);
            }
        }
        for(side=[-1,1]) translate([L+neck,side*(half+neck)]) circle(r=neck);
    }
}
module eye(z) {
    base_eye = z < H;
    slot = clip_hole + 1;
    half = slot/2 + rim;
    translate([0,W/2,0]) difference() {
        translate([0,0,base_eye ? 0 : z])
            linear_extrude(base_eye ? H : T)
                loop_outline(half);
        translate([C,0,-e]) cylinder(d=clip_hole,h=Z+T+2*e);
        if(base_eye) block(L-1,-slot/2,-e,2*R+2,slot,z+e);
    }
}
module block(x,y,z,a,b,c) {
    translate([x,y,z]) cube([a,b,c]);
}
module section(x,len,pts) {
    multmatrix([[0,0,1,x],[1,0,0,0],[0,1,0,0],[0,0,0,1]])
        linear_extrude(len) polygon(pts);
}
module well(i) {
    depth=band_width[i]+headroom;
    r=d[i]/2;
    p=inside[i]/2-ring_gap;
    translate([X[i],Y,H-depth]) {
        difference() {
            union() {
                cylinder(h=depth+e,r=r);
                translate([0,0,depth-.6]) cylinder(h=.6+e,r1=r,r2=r+.6+e);
            }
            translate([0,0,-e]) cylinder(h=depth+2*e,r=p);
        }
        // Opposed scoops through the center island and outer lip
        for(s=[-1,1]) rotate([0,0,i==0 ? 40 : 0]) translate([0,s*(r+p)/2,0])
            scale([5.7,min(6,(r-p)/2+3),1]) cylinder(r=1,h=depth+e);
    }
}
module track(len) {
    section(0,len,[[0,H-e],[2,H-e],[2,Z+1],[3.6,Z+2.6],[3.6,Z+T],[0,Z+T]]);
}
// Round the perimeter while keeping the slide surfaces straight.
module layer(z,inset,r=4.5) {
    translate([r,r,z]) linear_extrude(.01)
        offset(r=r-inset) square([L-2*r,W-2*r]);
}
module shell_limit() {
    hull() {
        // Start the bottom curve at 45 degrees for bed adhesion.
        for(a=[45:9:90]) layer(2*(sin(45)-cos(a)),2*(1-sin(a)));
        for(a=[0:10:90]) layer(Z+T-.01-1.2*(1-sin(a)),1.2*(1-cos(a)));
    }
}
module tray() {
    intersection() {
        shell_limit();
        body();
    }
    eye(H-ear);
}
module body() {
    difference() {
        union() {
            block(0,0,0,L,W,H);

            track(L-16);
            translate([0,W,0]) mirror([0,1,0]) track(L);
            block(0,0,H-e,2,W,T+fit+e);
            block(L-4.5,0,H-e,4.5,2,T+fit+e);
        }
        for(i=[0,1]) well(i);
        translate([L-10.25,-1,H+1]) rotate([-90,0,0]) cylinder(r=5.65,h=4);
    }
}
module cover() {
    eye(Z);
    intersection() {
        hull() {
            layer(Z-.1,0,3.5);
            layer(Z+T-.6,0,3.5);
            layer(Z+T-.01,.59,3.5);
        }
        panel();
    }
}
module panel() {
    f=2+fit;
    b=f+1.6;
    x=2+fit;
    difference() {
        section(x,L-x,[[f,Z],[W-f,Z],[W-f,Z+1-fit],[W-b,Z+2.6-fit],
            [W-b,Z+T],[b,Z+T],[b,Z+2.6-fit],[f,Z+1-fit]]);
        // Rounded outside transition and a tapered flexure with a round slot end.
        translate([L-34,-2,H]) linear_extrude(T+1)
            offset(r=1.3) offset(delta=-1.3) square([38,b+2]);
        translate([0,0,H]) linear_extrude(T+1) hull() {
            translate([L-31,b+3.28]) circle(r=1.16);
            translate([L+1,b+3]) circle(r=1.56);
        }
        for(j=[0:3]) translate([L-5-2*j,W/2+3,Z+T])
            rotate([90,0,0]) cylinder(r=.52,h=10);
    }
    // Long lead-in ramp and a vertical retaining face behind the stop.
    translate([L-15,0,Z]) linear_extrude(T)
        offset(r=.38) offset(delta=-.38)
            polygon([[0,b+.55],[5,.42],[10.5-fit,.42],[10.5-fit,b+.55]]);
}
module printable_lid() {
    translate([0,W,Z+T]) rotate([180,0,0]) cover();
}
if(part=="base") tray();
if(part=="lid") printable_lid();
if(part=="plate") { tray(); translate([0,W+6,0]) printable_lid(); }
if(part=="open" || part=="closed") {
    color("#245460") tray();
    color("#efaa51") translate([part=="open"?slide:0,0,0]) cover();
}
if(part=="collision") intersection(){tray();cover();}
// Exact end sections in print orientation for checking the clip.
if(part=="clip_test") intersection() {
    union(){tray(); translate([0,W+6,0]) printable_lid();}
    for(y=[W/2,1.5*W+6]) block(L-3,y-10,-1,2*R+4,20,Z+T+2);
}
