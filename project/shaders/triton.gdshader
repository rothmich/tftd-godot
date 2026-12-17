shader_type spatial;
render_mode cull_back, depth_draw_opaque;
// The Triton (triton_model.cpp). The colour of a vertex holds its material and ambient occlusion.

const vec3 PAINT[16] = vec3[16](
	vec3(0.50, 0.60, 0.66), vec3(0.27, 0.38, 0.46), vec3(0.010, 0.022, 0.050), vec3(0.78, 0.62, 0.05),
	vec3(0.045, 0.095, 0.21), vec3(0.15, 0.17, 0.22), vec3(0.17, 0.40, 0.42), vec3(0.62, 0.64, 0.50),
	vec3(0.46, 0.53, 0.46), vec3(0.10, 0.07, 0.01), vec3(0.50, 0.50, 0.36), vec3(0.03, 0.46, 0.44),
	vec3(0.42, 0.45, 0.48), vec3(0.022, 0.024, 0.028), vec3(0.80, 0.88, 0.92), vec3(0.50, 0.53, 0.56));
const vec2 SURFACE[16] = vec2[16]( // roughness, metallic
	vec2(0.46, 0.15), vec2(0.50, 0.2), vec2(0.06, 0.0), vec2(0.5, 0.0), vec2(0.6, 0.1), vec2(0.5, 0.6), vec2(0.55, 0.1), vec2(0.5, 0.1),
	vec2(0.5, 0.1), vec2(0.15, 0.0), vec2(0.5, 0.0), vec2(0.75, 0.0), vec2(0.3, 0.85), vec2(0.8, 0.0), vec2(0.4, 0.0), vec2(0.32, 0.8));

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

// Joints between the plates of the hull, every second one set off by half a plate.
float plates(vec3 p, vec3 n) {
	vec3 a = abs(n);
	vec2 q = a.y > 0.6 ? p.xz : (a.x > 0.5 ? p.yz + vec2(0.1, 0.0) : p.yx + vec2(0.1, 0.0));
	vec2 size = a.y > 0.6 ? vec2(1.5, 2.0) : vec2(0.85, 2.0);
	q /= size;
	q.y += 0.5 * mod(floor(q.x), 2.0);
	vec2 d = (0.5 - abs(fract(q) - 0.5)) * size;
	vec2 w = max(fwidth(p.xz) + fwidth(p.yy), vec2(0.001));
	float width = 0.011;
	float pixel = max(w.x, w.y);
	return smoothstep(width + pixel, width * 0.4, min(d.x, d.y)) * min(1.0, 2.0 * width / pixel);
}

void fragment() {
	int m = clamp(v_mat, 0, 15);
	vec3 col = PAINT[m];
	vec2 surf = SURFACE[m];
	float ao = COLOR.g;
	vec3 n = normalize(v_normal);
	float near = clamp(1.0 - length(fwidth(v_pos)) * 12.0, 0.0, 1.0); // fine patterns fade out with the distance

	float cloud = noise(v_pos * 1.3) * 0.6 + noise(v_pos * 4.1) * 0.4;
	float speck = noise(v_pos * 34.0);
	if (m <= 1 || m == 3 || m == 4) { // paint that has been under water: streaks down the sides, growth near the keel
		float streak = noise(vec3(v_pos.x * 7.0, v_pos.y * 0.7, v_pos.z * 7.0));
		float side = 1.0 - abs(n.y);
		col *= 0.86 + 0.22 * cloud - 0.16 * side * smoothstep(0.45, 0.9, streak);
		col = mix(col, vec3(0.10, 0.15, 0.10), 0.35 * smoothstep(1.1, 0.2, v_pos.y + cloud * 0.6));
		float worn = smoothstep(0.80, 0.93, speck * 0.45 + cloud * 0.62) * near;
		col = mix(col, vec3(0.42, 0.45, 0.47), worn * 0.5);
		surf.x += 0.18 * (cloud - 0.5) - 0.12 * worn;
		if (m <= 1) {
			float joint = plates(v_pos, n) * smoothstep(0.0, 0.4, near);
			col *= 1.0 - 0.55 * joint;
			surf.x += 0.2 * joint;
		}
	} else if (m == 5) { // deck grating: raised lozenges, dark in between
		vec2 g = vec2(v_pos.x + v_pos.z, v_pos.x - v_pos.z) * 5.0;
		vec2 cell = abs(fract(g) - 0.5);
		float bar = smoothstep(0.27, 0.20, max(cell.x, cell.y)) * step(0.6, n.y);
		float pattern = mix(0.45, bar, near);
		col = mix(col * 0.45, mix(vec3(0.30, 0.33, 0.38), vec3(0.33, 0.28, 0.33), step(0.5, fract((floor(g.x) + floor(g.y)) * 0.5))), pattern);
		surf.x = mix(0.8, 0.38, pattern);
		col *= 0.8 + 0.35 * cloud;
	} else if (m == 9) { // screen: lines and a trace
		float line = 0.75 + 0.25 * sin(v_pos.y * 260.0) * near;
		float trace = smoothstep(0.03, 0.0, abs(fract(v_pos.y * 2.3 + 0.13 * sin(v_pos.x * 17.0 + v_pos.z * 17.0 + TIME * 1.7)) - 0.5));
		EMISSION = (vec3(0.50, 0.33, 0.03) * line + vec3(1.2, 1.0, 0.25) * trace) * 1.1;
	} else if (m == 10) {
		float on = hash(floor(v_pos * 11.0));
		EMISSION = mix(vec3(0.5, 0.42, 0.06), vec3(0.05, 0.45, 0.50), step(0.6, on)) * step(0.35, on) * (0.6 + 0.4 * sin(TIME * (1.0 + 2.0 * on) + on * 40.0));
	} else if (m == 14) {
		EMISSION = vec3(0.75, 0.95, 1.0) * 1.8;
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
