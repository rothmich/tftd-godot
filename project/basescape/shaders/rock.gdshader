// Rocks on the sea bed (base3d.gd): a rough sphere pushed out of round by noise, faceted, dark stone with a growth of
// silt and weed on top; the caustics on what faces up.
shader_type spatial;
render_mode cull_back;

#include "res://basescape/shaders/water.gdshaderinc"

uniform float seed = 0.0;
varying vec3 wpos;
varying vec3 opos;

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}
float n3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	vec3 p = VERTEX * 1.7 + seed;
	float d = (n3(p) - 0.5) * 0.55 + (n3(p * 2.7) - 0.5) * 0.22;
	VERTEX += NORMAL * d;
	VERTEX.y = max(VERTEX.y, -0.35);
	opos = VERTEX;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	NORMAL = n;
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 stone = mix(vec3(0.20, 0.20, 0.21), vec3(0.33, 0.31, 0.28), n3(opos * 3.0 + seed));
	stone *= 0.8 + 0.4 * n3(opos * 11.0);
	float top = smoothstep(0.35, 0.85, wn.y) * smoothstep(0.3, 0.6, n3(opos * 4.0 + 7.0));
	ALBEDO = mix(stone, vec3(0.30, 0.36, 0.20), top * 0.7);
	ROUGHNESS = 0.9;
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	vec3 c = vec3(1.0);
	if (LIGHT_IS_DIRECTIONAL) {
		c = vec3(0.45) + caustics(wpos, TIME) * 1.3;
	}
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * c / PI;
}
