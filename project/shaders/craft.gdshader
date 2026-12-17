shader_type spatial;
render_mode cull_back, depth_draw_opaque;
// A craft sculpted in Blender (tools/blender/petrel.py). The colour of a vertex holds its material and ambient
// occlusion; the materials' colours come with the model. Numbers as in triton.gdshader: 0 paint, 1 panel, 2 glass,
// 3 trim, 4 keel, 5 deck, 9 screen, 10 keys, 14 lamp.

uniform vec3 paint[16] : source_color;
uniform vec2 surface[16]; // roughness, metallic

varying flat int v_mat;
varying vec3 v_pos;
varying vec3 v_normal;

void vertex() {
	v_mat = int(round(COLOR.r * 255.0));
	v_pos = VERTEX;
	v_normal = NORMAL;
}

float hash(vec3 p) {
	p = fract(p * 0.3183 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise(vec3 x) {
	vec3 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void fragment() {
	int m = clamp(v_mat, 0, 15);
	vec3 col = paint[m];
	vec2 surf = surface[m];
	float ao = COLOR.g;
	vec3 n = normalize(v_normal);
	float near = clamp(1.0 - length(fwidth(v_pos)) * 12.0, 0.0, 1.0); // fine patterns fade out with the distance
	float cloud = noise(v_pos * 1.3) * 0.6 + noise(v_pos * 4.1) * 0.4;
	float speck = noise(v_pos * 34.0);

	if (m <= 1 || m == 3 || m == 4) { // paint that has been under water: streaks down the sides, growth near the keel
		float streak = noise(vec3(v_pos.x * 7.0, v_pos.y * 0.7, v_pos.z * 7.0));
		float side = 1.0 - abs(n.y);
		col *= 0.88 + 0.20 * cloud - 0.14 * side * smoothstep(0.45, 0.9, streak);
		col = mix(col, vec3(0.10, 0.15, 0.10), 0.30 * smoothstep(1.0, 0.1, v_pos.y + cloud * 0.6));
		float worn = smoothstep(0.82, 0.94, speck * 0.45 + cloud * 0.62) * near;
		col = mix(col, vec3(0.42, 0.45, 0.47), worn * 0.5);
		surf.x += 0.18 * (cloud - 0.5) - 0.12 * worn;
	} else if (m == 5) { // deck plates: raised studs
		vec2 cell = abs(fract(v_pos.xz * 8.0) - 0.5);
		float stud = smoothstep(0.30, 0.22, length(cell)) * step(0.6, n.y) * near;
		col *= 0.75 + 0.5 * stud + 0.25 * cloud;
		surf.x = mix(0.7, 0.35, stud);
	} else if (m == 9) { // screen: a sweep going round, rings
		float line = 0.75 + 0.25 * sin((v_pos.x + v_pos.y + v_pos.z) * 180.0) * near;
		float sweep = fract(TIME * 0.35 + noise(v_pos * 9.0) * 0.6);
		EMISSION = col * (line * 0.8 + 1.6 * smoothstep(0.85, 1.0, sweep));
		col *= 0.15;
	} else if (m == 10) {
		float on = hash(floor(v_pos * 11.0));
		EMISSION = col * step(0.4, on) * (0.5 + 0.4 * sin(TIME * (1.0 + 2.0 * on) + on * 40.0));
	} else if (m == 14) {
		EMISSION = col * 1.8;
	} else if (m != 2) {
		col *= 0.88 + 0.22 * cloud - 0.06 * speck * near;
	}

	ALBEDO = col * mix(0.55, 1.0, ao);
	ROUGHNESS = clamp(surf.x, 0.04, 1.0);
	METALLIC = surf.y;
	SPECULAR = m == 2 ? 0.8 : 0.45;
	AO = ao;
	AO_LIGHT_AFFECT = 0.35;
}
