shader_type spatial;
render_mode cull_disabled, depth_draw_opaque; // Blender's models are two-sided (some faces are wound inside out)
// An alien sub's part modelled in Blender (UEXT*, UINT*: tools/blender/terrain), worn the way the game's own pictures
// of it are: not one spotless colour, but its colour mottled a palette step darker or lighter in single voxel checks
// (the pictures' pixel), plates that differ a little in tone, brown runs down the hull, grime at the foot, in seams
// and at plate ends, rims and rivets catching the light unevenly, a deck polished where it is walked. Every change is
// a step along the colour's own hue (src/bridge/tftd_map_terrain_models.cpp works out `dark` and `light` for it):
// gold goes brown, teal navy, the roof's pale plates khaki-grey - no rust, no photographs. All of it is laid on by
// position (the tile, the level and the model's own place), so it stands still and neighbouring tiles differ; a door
// leaf carries its wear as it swings. One strength for all, the global `terrain_wear` (0: exactly the plain model).

global uniform float terrain_wear;

uniform vec3 base : source_color = vec3(0.7);
uniform vec3 dark : source_color = vec3(0.5); // a palette step darker along the colour's hue
uniform vec3 light : source_color = vec3(0.8); // a step lighter
uniform float rough = 0.6;
uniform float metal = 0.0;
uniform int role = 0; // 0 a panel, 1 raised trim (rims, rivets, ribs, beams), 2 a seam or recess
uniform float mottle = 1.0; // how much the checks show: 1 the hull's gold, about half inside
uniform float outside = 1.0; // 1: the hull's outside (runs, silt); 0 inside
uniform float deck = 0.0; // 1: a floor that is walked on (its upward faces wear)
uniform float wet = 1.0; // 1: under water (silt on the hull's foot, a wet sheen down its runs)
uniform vec3 silt : source_color = vec3(0.62, 0.58, 0.42); // the sea bed's khaki
uniform sampler2D bumps : hint_normal, filter_linear_mipmap, repeat_enable; // the grain all terrain models share
uniform sampler2D shine : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float check_size = 0.125; // a check: a voxel, the original pictures' pixel
// A model of a whole sub joined into one mesh (TftdMapNode.build_uso_model): all of it laid on the model's own
// coordinates, so it stays put as the model moves and shrinks with it. Its vertices lie where they lay on the map less
// own_offset; each keeps its height in its own piece in UV2.x and its tile in UV2.y (x + 256 y + 65536 level).
uniform bool own_checks = false;
uniform vec3 own_offset = vec3(0.0);

varying vec3 v_pos; // where the point is on the map: the tile's corner plus the model's own place
varying vec3 v_world;
varying vec3 v_wnormal;
varying vec3 v_tile; // tile x, level, tile y
varying float v_up; // height in the part's own level, 0..1

void vertex() {
	// The tile from where the model stands (a door leaf's swing moves it less than half a tile).
	vec3 o = NODE_POSITION_WORLD;
	v_tile = vec3(floor(o.x / 2.0 + 0.25), floor(o.y / 2.4 + 0.25), floor(o.z / 2.0 + 0.25));
	v_pos = VERTEX + vec3(v_tile.x * 2.0, v_tile.y * 2.4, v_tile.z * 2.0);
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_wnormal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_up = clamp(VERTEX.y / 2.4, 0.0, 1.0);
	if (own_checks) {
		float code = UV2.y + 0.5;
		float level = floor(code / 65536.0);
		float ty = floor((code - level * 65536.0) / 256.0);
		v_tile = vec3(floor(code - level * 65536.0 - ty * 256.0), level, ty);
		v_pos = VERTEX + own_offset;
		v_wnormal = NORMAL;
		v_up = clamp(UV2.x / 2.4, 0.0, 1.0);
	}
}

float hash2(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}
float hash3(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}
float vnoise(vec2 p) { // smooth value noise, 0..1
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash2(i), b = hash2(i + vec2(1.0, 0.0)), c = hash2(i + vec2(0.0, 1.0)), d = hash2(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// A colour so many palette steps from the base along its hue: negative darker, positive lighter.
vec3 stepped(float s) {
	if (s < 0.0) {
		vec3 d1 = mix(base, dark, min(-s, 1.0));
		return max(d1 + (dark - base) * 0.7 * max(-s - 1.0, 0.0), vec3(0.0)); // a second step a little smaller
	}
	return mix(base, light, min(s, 1.5));
}

void fragment() {
	float w = clamp(terrain_wear, 0.0, 1.0);
	vec3 n = normalize(v_wnormal) * (FRONT_FACING ? 1.0 : -1.0);
	vec3 a = abs(n);
	int axis = a.y >= a.x && a.y >= a.z ? 1 : (a.x >= a.z ? 0 : 2);
	vec2 on = axis == 1 ? v_pos.xz : (axis == 0 ? v_pos.zy : v_pos.xy); // the face's own plane
	float along = axis == 0 ? v_pos.z : v_pos.x; // across an upright face
	float upright = smoothstep(0.7, 0.95, 1.0 - a.y);
	float up = n.y > 0.6 ? 1.0 : 0.0;
	float far = clamp(length(fwidth(on)) / check_size - 0.5, 0.0, 1.0); // a check smaller than a screen pixel

	// 1 Each plate its own tone: a tile's face on a level, half a step either way.
	float plate = hash3(v_tile * vec3(1.0, 7.0, 1.0) + float(axis) * 13.1 + float(role) * 3.7) * 2.0 - 1.0;
	float tone = plate * 0.45;

	// Where dirt gathers: blotches, runs down upright faces, the foot, plate ends and seams.
	float blotch = vnoise(on * 1.7 + v_tile.xz * 5.3);
	float runs = vnoise(vec2(along * 9.0, v_pos.y * 1.3 + v_tile.y * 4.0)); // narrow, long: down the face
	runs = smoothstep(0.55, 0.85, runs) * upright * mix(0.45, 1.0, outside);
	float foot = (1.0 - smoothstep(0.0, 0.22, v_up)) * upright;
	float to_end = min(fract(along / 2.0), 1.0 - fract(along / 2.0)) * 2.0; // 0 at a tile's border
	float ends = (1.0 - smoothstep(0.0, 0.14, to_end)) * upright;
	float grime = 0.35 * smoothstep(0.45, 0.85, blotch) + 0.8 * runs + 0.6 * foot + 0.5 * ends + (role == 2 ? 0.6 : 0.0);

	// A walked deck: polished in the middle of a tile, dark toward its edges and the walls' feet, a few scuffs.
	float walked = 0.0;
	float scuff = 0.0;
	if (deck > 0.5 && up > 0.5) {
		vec2 c = fract(v_pos.xz / 2.0) - 0.5;
		float r = length(c) * 2.0;
		walked = 1.0 - smoothstep(0.25, 0.85, r);
		grime += 0.7 * smoothstep(0.7, 1.0, max(abs(c.x), abs(c.y)) * 2.0);
		float ang = hash3(v_tile + 5.0) * 3.14159;
		vec2 sp = mat2(vec2(cos(ang), sin(ang)), vec2(-sin(ang), cos(ang))) * v_pos.xz;
		scuff = smoothstep(0.78, 0.92, vnoise(vec2(sp.x * 14.0, sp.y * 1.2))) * smoothstep(0.35, 0.7, vnoise(sp * 0.9 + 3.1));
	}

	// 2 The checks: a voxel's grid, each check a step darker, a step lighter or left, by chance weighted by the dirt.
	vec2 cell = floor(on / check_size + 0.001);
	float r1 = hash3(vec3(cell, v_tile.y * 17.0 + float(axis) * 5.0));
	float m = mottle * w;
	float p_dark = clamp((0.05 + 0.2 * grime) * m, 0.0, 0.5); // the pictures: about one check in six brown, more in dirt
	float p_light = clamp((0.09 + 0.12 * walked + 0.35 * scuff) * m * (role == 2 ? 0.3 : 1.0), 0.0, 0.5);
	if (role == 1) { // a rim or rivet: lit unevenly, chipped here and there
		float broken = vnoise(on * 3.0 + v_tile.xz * 2.1);
		p_light = clamp(smoothstep(0.45, 0.8, broken) * 0.55 * w, 0.0, 0.6);
		p_dark = clamp((0.06 + 0.2 * foot + 0.25 * runs) * w, 0.0, 0.4);
	}
	float steps = r1 < p_dark ? -1.0 : (r1 > 1.0 - p_light ? 1.0 : 0.0);
	if (steps < 0.0 && hash3(vec3(cell + 7.7, v_tile.x)) < (grime - 0.8) * 0.25 * m) steps = -2.0; // deep grime: two steps
	// The pictures' fine dither: about every other check half a step off, so no face is one flat colour.
	float r2 = hash3(vec3(cell + 3.3, v_tile.y * 5.0 + float(axis)));
	float fine = (r2 < 0.3 * m ? -0.45 : (r2 > 1.0 - 0.25 * m ? 0.4 : 0.0)) * (role == 2 ? 0.5 : 1.0);
	steps += steps == 0.0 ? fine : 0.0;
	float avg = p_light - p_dark - 0.03 * m; // far off: the average tone, no shimmer
	steps = mix(steps, avg, far);
	steps += tone * w + 0.25 * walked * w * deck;

	vec3 col = stepped(steps);
	// 4 Silt on the hull's foot under water: the sea bed's khaki, in checks, thickest at the bottom.
	if (wet > 0.5 && outside > 0.5 && v_tile.y < 0.5) {
		float silted = (1.0 - smoothstep(0.0, 0.08, v_up)) * (upright + up);
		float p_silt = silted * (0.35 + 0.5 * blotch) * w;
		float sl = mix(r1 < p_silt ? 1.0 : 0.0, p_silt, far);
		col = mix(col, silt * (0.6 + 0.4 * length(base)), clamp(sl * 0.7, 0.0, 1.0));
	}

	// 7 The grain's bump (stronger with wear), an oil-can wobble per plate, and uneven shine.
	vec3 tw = pow(a, vec3(4.0));
	tw /= tw.x + tw.y + tw.z;
	vec3 tp = v_pos * 1.6; // as the plain models' grain: uv1 scale 1.6, world triplanar
	vec3 bx = texture(bumps, tp.zy).xyz * 2.0 - 1.0;
	vec3 by = texture(bumps, tp.xz).xyz * 2.0 - 1.0;
	vec3 bz = texture(bumps, tp.xy).xyz * 2.0 - 1.0;
	float bs = 0.35 + 0.3 * w;
	vec3 tilt = tw.x * vec3(0.0, bx.y, bx.x) + tw.y * vec3(by.x, 0.0, by.y) + tw.z * vec3(bz.x, bz.y, 0.0);
	vec2 wob = vec2(vnoise(on * 0.9 + plate * 11.0), vnoise(on * 0.9 + plate * 11.0 + 9.2)) - 0.5;
	vec3 wobble = axis == 1 ? vec3(wob.x, 0.0, wob.y) : (axis == 0 ? vec3(0.0, wob.y, wob.x) : vec3(wob.x, wob.y, 0.0));
	vec3 nw = normalize(n + tilt * bs * 0.5 + wobble * 0.12 * w * (role == 0 ? 1.0 : 0.3));
	if (own_checks) {
		nw = normalize((MODEL_MATRIX * vec4(nw, 0.0)).xyz); // worked out on the model's axes
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);

	float sh = tw.x * texture(shine, tp.zy).r + tw.y * texture(shine, tp.xz).r + tw.z * texture(shine, tp.xy).r;
	float rgh = rough * sh; // the grain's uneven shine, as the plain models' roughness map
	rgh += 0.12 * w * clamp(grime, 0.0, 1.0); // dirt is dull
	rgh -= 0.2 * w * walked * deck; // a walked deck is polished
	rgh -= 0.25 * w * wet * outside * runs; // wet down the runs
	ALBEDO = col;
	ROUGHNESS = clamp(rgh, 0.25, 1.0);
	METALLIC = metal;
	SPECULAR = 0.5;
}
