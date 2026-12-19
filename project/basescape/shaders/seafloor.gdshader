// The sea bed (base3d.gd): sand in long ripples, dunes and hollows, patches of silt and pebbles, the base's ground
// levelled flat; the caustics play on it where the light from above falls (in shadow they are gone). With `grid` up,
// the base's 6 x 6 cells show as faint lines (placing a facility). Where a room has open water down through its floor
// (a dive pool, a moon pool: `holes`) there is no sand: the pool's shaft goes down into the sea bed there.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;

#include "res://basescape/shaders/water.gdshaderinc"

uniform vec2 base_min = vec2(0.0, 0.0);
uniform vec2 base_max = vec2(60.0, 60.0);
uniform float grid = 0.0;
uniform float cell = 10.0;
// the pools' openings: centre x, z and half sizes x, z (m); hole_round > 0.5: an ellipse, else a rectangle
uniform vec4 holes[8];
uniform float hole_round[8];
uniform int hole_count = 0;

varying vec3 wpos;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) {
	float a = 0.5, s = 0.0;
	for (int i = 0; i < 4; i++) {
		s += a * noise(p);
		p = p * 2.03 + 17.0;
		a *= 0.5;
	}
	return s;
}
// how far outside the base's levelled ground, in metres
float off_base(vec2 p) {
	vec2 d = max(base_min - 3.0 - p, p - base_max - 3.0);
	return length(max(d, 0.0));
}
float ground(vec2 p) {
	float h = (fbm(p * 0.018) - 0.5) * 7.0 + (fbm(p * 0.07 + 5.0) - 0.5) * 1.4;
	h += smoothstep(80.0, 260.0, length(p - (base_min + base_max) * 0.5)) * 14.0 * fbm(p * 0.008 + 2.0);
	float lev = smoothstep(0.0, 16.0, off_base(p));
	return mix(-0.06, h, lev);
}
// the sand's ripples: long crests across the current, bent by a slow noise
float ripples(vec2 p) {
	float bend = fbm(p * 0.05) * 6.0;
	float r = sin((p.x * 0.8 + p.y * 0.35) * 2.6 + bend * 2.0);
	r = 1.0 - abs(r); // sharp crests
	return r * r * 0.05 * (0.6 + 0.8 * noise(p * 0.2)) + (noise(p * 3.0) - 0.5) * 0.012;
}

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = ground(w.xz);
	float e = 0.6;
	float hx = ground(w.xz + vec2(e, 0.0));
	float hz = ground(w.xz + vec2(0.0, e));
	VERTEX.y += h;
	vec3 n = normalize(vec3(h - hx, e, h - hz));
	NORMAL = n; // the floor is laid unturned
	wpos = w + vec3(0.0, h, 0.0);
}

void fragment() {
	vec2 p = wpos.xz;
	for (int i = 0; i < 8; i++) {
		if (i >= hole_count) {
			break;
		}
		vec2 d = abs(p - holes[i].xy) / holes[i].zw;
		if ((hole_round[i] > 0.5 ? length(d) : max(d.x, d.y)) < 1.0) {
			discard;
		}
	}
	// the ripples' slopes bend the normal
	float e = 0.05;
	float r0 = ripples(p);
	vec3 rn = normalize(vec3(r0 - ripples(p + vec2(e, 0.0)), e, r0 - ripples(p + vec2(0.0, e))));
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 n = normalize(wn + vec3(rn.x, 0.0, rn.z) * 1.5);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// colour: pale sand, darker silt patches, grey-brown pebbles, a greener tinge here and there
	float patch = fbm(p * 0.06);
	vec3 sand = mix(vec3(0.62, 0.58, 0.46), vec3(0.50, 0.49, 0.40), smoothstep(0.35, 0.7, patch));
	sand = mix(sand, vec3(0.36, 0.38, 0.33), smoothstep(0.58, 0.78, fbm(p * 0.11 + 9.0)) * 0.7);
	float peb = smoothstep(0.82, 0.9, noise(p * 2.2)) * smoothstep(0.45, 0.7, fbm(p * 0.09 + 3.0));
	sand = mix(sand, vec3(0.30, 0.28, 0.25), peb);
	sand *= 0.85 + 0.3 * r0 / 0.05 * 0.4 + (noise(p * 9.0) - 0.5) * 0.12;
	// the base's levelled ground: packed, a little darker, tracks of work
	float on_base = 1.0 - smoothstep(0.0, 6.0, off_base(p));
	sand = mix(sand, sand * vec3(0.86, 0.9, 0.9), on_base * 0.7);
	// worked ground about the rooms: trodden and dragged patches, silt settled in hollows
	float worked = fbm(p * 0.21 + 31.0);
	sand *= mix(1.0, 0.78 + 0.34 * worked + 0.1 * (noise(p * 1.3) - 0.5), on_base);
	if (grid > 0.0) {
		vec2 g = (p - base_min) / cell;
		vec2 f = abs(fract(g + 0.5) - 0.5) * cell; // metres from the nearest line
		float line = 1.0 - smoothstep(0.05, 0.18, min(f.x, f.y));
		float inside = step(base_min.x - 0.2, p.x) * step(p.x, base_max.x + 0.2) * step(base_min.y - 0.2, p.y) * step(p.y, base_max.y + 0.2);
		EMISSION = vec3(0.2, 0.9, 1.0) * line * inside * grid * 0.6;
	}
	ALBEDO = sand;
	ROUGHNESS = 0.92;
	SPECULAR = 0.2;
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	vec3 c = vec3(1.0);
	if (LIGHT_IS_DIRECTIONAL) {
		c = vec3(0.5) + caustics(wpos, TIME) * 1.0;
	}
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * c / PI;
}
