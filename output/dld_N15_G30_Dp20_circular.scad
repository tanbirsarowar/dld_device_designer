// ============================================================
// AUTO-GENERATED — DLD Device Designer
// N=15, G=30.0um, D_p=20.0um, shape=circular
// Generated: 2026-03-20 02:58:39
// ============================================================
// All units: micrometres (μm)
// Device: N=15, period; G=30.0 μm gap; D_p=20.0 μm post diameter
// Estimated D_c ≈ unknown μm
// Array: 10 rows × 8 cols = 80 posts
// Channel: 860.0 μm × 500.0 μm × 50.0 μm
// ============================================================

$fn = 64;

// ---- Global parameters ----
device_depth   = 50.0;
channel_width  = 860.0;
channel_height = 500.0;
inlet_length   = 200.0;
outlet_length  = 200.0;
outlet_width   = 50.0;

// ---- Post shape ----
module dld_post() {
  cylinder(h=device_depth, r=10.0000, $fn=64);
}

// ---- Post array (positions pre-computed in Python) ----
// Row shift: delta = (G+D_p)/N = 3.3333 μm per row
// All 80 post positions listed below.
module post_array() {
  translate([0.0, 0.0, 0]) dld_post();
  translate([50.0, 0.0, 0]) dld_post();
  translate([100.0, 0.0, 0]) dld_post();
  translate([150.0, 0.0, 0]) dld_post();
  translate([200.0, 0.0, 0]) dld_post();
  translate([250.0, 0.0, 0]) dld_post();
  translate([300.0, 0.0, 0]) dld_post();
  translate([350.0, 0.0, 0]) dld_post();
  translate([3.33, 50.0, 0]) dld_post();
  translate([53.33, 50.0, 0]) dld_post();
  translate([103.33, 50.0, 0]) dld_post();
  translate([153.33, 50.0, 0]) dld_post();
  translate([203.33, 50.0, 0]) dld_post();
  translate([253.33, 50.0, 0]) dld_post();
  translate([303.33, 50.0, 0]) dld_post();
  translate([353.33, 50.0, 0]) dld_post();
  translate([6.67, 100.0, 0]) dld_post();
  translate([56.67, 100.0, 0]) dld_post();
  translate([106.67, 100.0, 0]) dld_post();
  translate([156.67, 100.0, 0]) dld_post();
  translate([206.67, 100.0, 0]) dld_post();
  translate([256.67, 100.0, 0]) dld_post();
  translate([306.67, 100.0, 0]) dld_post();
  translate([356.67, 100.0, 0]) dld_post();
  translate([10.0, 150.0, 0]) dld_post();
  translate([60.0, 150.0, 0]) dld_post();
  translate([110.0, 150.0, 0]) dld_post();
  translate([160.0, 150.0, 0]) dld_post();
  translate([210.0, 150.0, 0]) dld_post();
  translate([260.0, 150.0, 0]) dld_post();
  translate([310.0, 150.0, 0]) dld_post();
  translate([360.0, 150.0, 0]) dld_post();
  translate([13.33, 200.0, 0]) dld_post();
  translate([63.33, 200.0, 0]) dld_post();
  translate([113.33, 200.0, 0]) dld_post();
  translate([163.33, 200.0, 0]) dld_post();
  translate([213.33, 200.0, 0]) dld_post();
  translate([263.33, 200.0, 0]) dld_post();
  translate([313.33, 200.0, 0]) dld_post();
  translate([363.33, 200.0, 0]) dld_post();
  translate([16.67, 250.0, 0]) dld_post();
  translate([66.67, 250.0, 0]) dld_post();
  translate([116.67, 250.0, 0]) dld_post();
  translate([166.67, 250.0, 0]) dld_post();
  translate([216.67, 250.0, 0]) dld_post();
  translate([266.67, 250.0, 0]) dld_post();
  translate([316.67, 250.0, 0]) dld_post();
  translate([366.67, 250.0, 0]) dld_post();
  translate([20.0, 300.0, 0]) dld_post();
  translate([70.0, 300.0, 0]) dld_post();
  translate([120.0, 300.0, 0]) dld_post();
  translate([170.0, 300.0, 0]) dld_post();
  translate([220.0, 300.0, 0]) dld_post();
  translate([270.0, 300.0, 0]) dld_post();
  translate([320.0, 300.0, 0]) dld_post();
  translate([370.0, 300.0, 0]) dld_post();
  translate([23.33, 350.0, 0]) dld_post();
  translate([73.33, 350.0, 0]) dld_post();
  translate([123.33, 350.0, 0]) dld_post();
  translate([173.33, 350.0, 0]) dld_post();
  translate([223.33, 350.0, 0]) dld_post();
  translate([273.33, 350.0, 0]) dld_post();
  translate([323.33, 350.0, 0]) dld_post();
  translate([373.33, 350.0, 0]) dld_post();
  translate([26.67, 400.0, 0]) dld_post();
  translate([76.67, 400.0, 0]) dld_post();
  translate([126.67, 400.0, 0]) dld_post();
  translate([176.67, 400.0, 0]) dld_post();
  translate([226.67, 400.0, 0]) dld_post();
  translate([276.67, 400.0, 0]) dld_post();
  translate([326.67, 400.0, 0]) dld_post();
  translate([376.67, 400.0, 0]) dld_post();
  translate([30.0, 450.0, 0]) dld_post();
  translate([80.0, 450.0, 0]) dld_post();
  translate([130.0, 450.0, 0]) dld_post();
  translate([180.0, 450.0, 0]) dld_post();
  translate([230.0, 450.0, 0]) dld_post();
  translate([280.0, 450.0, 0]) dld_post();
  translate([330.0, 450.0, 0]) dld_post();
  translate([380.0, 450.0, 0]) dld_post();
}

// ---- Channel body ----
module channel_body() {
  translate([-240.0, -25.0, 0])
    cube([channel_width, channel_height, device_depth]);
}

// ---- Inlet channel (left) ----
module inlet_channel() {
  translate([-240.0, 225.0 - channel_height/2, 0])
    cube([inlet_length, channel_height, device_depth]);
}

// ---- Bumped outlet (top lateral — for CTCs) ----
module outlet_bumped() {
  translate([620.0, 450.0 - outlet_width/2, 0])
    cube([outlet_length, outlet_width, device_depth]);
}

// ---- Zigzag outlet (straight — for blood cells) ----
module outlet_zigzag() {
  translate([620.0, 0.0 - outlet_width/2, 0])
    cube([outlet_length, outlet_width, device_depth]);
}

// ---- Alignment marks (4 cross features at channel corners) ----
module cross_mark(cx, cy) {
  arm = 20;    // μm
  w   = 5;     // μm
  union() {
    translate([cx - arm/2, cy - w/2, 0]) cube([arm, w, device_depth]);
    translate([cx - w/2, cy - arm/2, 0]) cube([w, arm, device_depth]);
  }
}

module alignment_marks() {
  cross_mark(-240.0,           -25.0);
  cross_mark(-240.0,           475.0);
  cross_mark(620.0, -25.0);
  cross_mark(620.0, 475.0);
}

// ============================================================
// Main assembly:
//   fluid region = channel + inlet + outlets, minus posts
// ============================================================
difference() {
  union() {
    channel_body();
    inlet_channel();
    outlet_bumped();
    outlet_zigzag();
  }
  post_array();
}

// Alignment marks (not subtracted — they are surface features)
alignment_marks();
