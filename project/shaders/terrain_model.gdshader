shader_type spatial;
render_mode cull_disabled, depth_draw_opaque; // Blender's models are two-sided (some faces are wound inside out)
// A craft part modelled in Blender (tools/blender/terrain), painted as the game's own tile art is: its colour walks
// along one of the palette's colour ramps (src/bridge/tftd_map_terrain_models.cpp matches the model's colour to its
// ramp and place) by how the face turns from the painter's light - up and a little to the west, the pictures' top
// left - in hard steps, with a checkerboard between two steps where the shade falls between them, one check a
// voxel (an eighth of a tile's 2 units, the original pictures' pixel), laid on by world position so it stands still (or
// the model's own, own_checks, for a model that moves).
// A colour on no ramp steps darker the same way. The scene's light then falls on the paint as on the tiles' pictures.

const int RAMP_LEN = 16;
uniform vec3 ramps[176]; // 11 ramps of 16 steps, sRGB 0..1, light to dark
uniform vec3 base : source_color = vec3(0.7); // the model's own colour (as on a face lit from straight above)
uniform int ramp = -1; // -1: on no ramp
uniform float ramp_pos = 0.0; // the colour's place on its ramp, 0..15
uniform float walk = 3.0; // steps from a face turned to the light to one standing upright away from it
uniform float foot = 1.5; // steps darker at the foot of an upright face than at its top (a level up)
uniform float rough = 0.7;
uniform float metal = 0.0;
uniform float dither = 0.25; // how much of a step's span is checked, about its middle (0: hard steps only)
uniform float check_size = 0.125; // a check: a voxel, the original pictures' pixel
uniform vec3 paint_light = vec3(-0.25, 1.0, 0.15);
// A craft's pieces joined into one model that moves (TftdMapNode.build_craft_model, the base's sub pens): the checks
// laid on the model's own coordinates, so they stay put as it bobs, and the height in a piece's level from UV2.x (the
// piece's own height, kept when joining) instead of the vertex's.
uniform bool own_checks = false;

varying vec3 v_world;
varying vec3 v_wnormal;
varying float v_up; // height in the part's own level, 0..1
varying vec3 v_check; // where the checks are laid: world position, or the model's own (own_checks)
varying vec3 v_cnormal; // the face's normal in the same space

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_wnormal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_up = clamp((own_checks ? UV2.x : VERTEX.y) / 2.4, 0.0, 1.0);
	v_check = own_checks ? VERTEX : v_world;
	v_cnormal = own_checks ? NORMAL : v_wnormal;
}

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 step_colour(float pos) {
	if (ramp < 0) {
		return base * pow(0.86, pos - ramp_pos); // no ramp: darker by a seventh a step
	}
	int i = clamp(int(pos), 0, RAMP_LEN - 1);
	return to_linear(ramps[ramp * RAMP_LEN + i]);
}

// Continuous in craft space across tile cuts. Filter out the small grain at a distance.
float paint_hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float paint_noise(vec3 p) {
	vec3 cell = floor(p);
	vec3 t = smoothstep(vec3(0.0), vec3(1.0), fract(p));
	vec3 x = vec3(1.0, 0.0, 0.0);
	vec3 y = x.yzx;
	vec3 z = x.zxy;
	float lower = mix(mix(paint_hash(cell), paint_hash(cell + x), t.x),
					  mix(paint_hash(cell + y), paint_hash(cell + x + y), t.x), t.z);
	cell += z;
	float upper = mix(mix(paint_hash(cell), paint_hash(cell + x), t.x),
					  mix(paint_hash(cell + y), paint_hash(cell + x + y), t.x), t.z);
	return mix(lower, upper, t.y) - 0.5;
}

void fragment() {
	vec3 n = normalize(v_wnormal) * (FRONT_FACING ? 1.0 : -1.0); // a face seen from behind turns to the viewer
	vec3 l = normalize(paint_light);
	float top = l.y; // a flat top: no step
	float shade = walk * (top - dot(n, l)) / top;
	shade += foot * (1.0 - v_up) * smoothstep(0.7, 0.95, 1.0 - abs(n.y)); // upright faces only
	float pos = ramp_pos + max(shade, 0.0); // never lighter than painted: the ramps' light ends part ways
	pos = ramp < 0 ? pos : clamp(pos, 0.0, float(RAMP_LEN - 1));

	// The checks: on the face's own plane, a voxel's grid (its two axes the world's two that lie most along the face).
	vec3 a = abs(v_cnormal);
	vec2 on = a.y >= a.x && a.y >= a.z ? v_check.xz : (a.x >= a.z ? v_check.zy : v_check.xy);
	vec2 cell = floor(on / check_size + 0.001);
	float checker = mod(cell.x + cell.y, 2.0);
	float far = clamp(length(fwidth(on)) / check_size - 0.5, 0.0, 1.0); // a check smaller than a screen pixel: blend
	float lo = floor(pos), f = pos - lo;
	// Solid near a step, checks (the art's 50% dither) where the shade lies about halfway to the next.
	float mixw = f < 0.5 - 0.5 * dither ? 0.0 : (f < 0.5 + 0.5 * dither ? 0.5 : 1.0);
	float pick = mixw == 0.5 ? mix(checker, 0.5, far) : mixw;
	vec3 col = mix(step_colour(lo), step_colour(lo + 1.0), pick);

	ALBEDO = col;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = 0.3;
	// Steel paint on the Triton. Broader patches of faded paint, vertical
	// runoff on the sides and a fine satin finish on the exposed plating.
	if (ramp == 1) {
		vec3 p = v_check;
		float footprint = length(fwidth(p));
		float fade = paint_noise(p * 1.65);
		float streak = paint_noise(p * vec3(10.0, 0.74, 10.0));
		float grain = paint_noise(p * 37.0) * (1.0 - smoothstep(0.012, 0.055, footprint));
		float side = 1.0 - abs(n.y);
		float runoff = smoothstep(0.05, 0.42, streak) * side;
		vec3 enamel = mix(step_colour(lo), step_colour(lo + 1.0), f);
		ALBEDO = enamel * (0.97 + 0.17 * fade + 0.12 * grain - 0.16 * runoff);
		ROUGHNESS = clamp(rough - 0.23 + 0.20 * fade + 0.23 * grain - 0.09 * runoff, 0.29, 0.72);
		METALLIC = 0.13;
		SPECULAR = 0.42;
	}
}
