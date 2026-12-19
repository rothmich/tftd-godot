// Open sea water inside the base (base3d.gd puts it on every room model's "Water_<n>" sheet: the air lock's dive pool,
// the sub pen's moon pool). The base holds air at the sea's pressure, so the sea stands in the pool with a free
// surface: small waves run across it (a sum of travelling waves, longer ones slower, as real water's are); through it
// the shaft below is seen bent by the waves (refraction) and taken by the water with depth, red first, into a deep
// blue-green; the hangar is mirrored on it more at a glancing look (Fresnel), the lamps glint on its waves, and it
// is a little paler where it is shallow against the walls. Then the sea between the eye and the pool, as the water
// over everything (water_post.gdshader) takes it.
shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_disabled, diffuse_lambert, specular_schlick_ggx, fog_disabled;

#include "res://basescape/shaders/water.gdshaderinc"

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 sun_dir = vec3(0.25, -0.93, 0.27);
uniform float clear = 60.0;
uniform vec3 focus = vec3(30.0, 0.0, 30.0);
uniform float reach = 55.0;
uniform float murk = 1.0;
// how much of each colour a metre of the pool's water takes (red first), and the colour the deep water scatters
uniform vec3 absorb = vec3(0.62, 0.17, 0.11);
uniform vec3 deep : source_color = vec3(0.03, 0.30, 0.31);
uniform float chop = 1.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// the slope of the surface: travelling waves in seven directions, short ones fast and small (deep-water dispersion)
vec2 slope(vec2 p, float t) {
	vec2 g = vec2(0.0);
	for (int i = 0; i < 7; i++) {
		float fi = float(i);
		float ang = fi * 2.39996 + 0.4;
		vec2 d = vec2(cos(ang), sin(ang));
		float k = 3.0 + fi * 2.3; // waves per metre * 2 pi
		float w = sqrt(9.81 * k) * 0.55;
		float amp = 0.011 / (1.0 + fi * 0.55);
		float ph = dot(d, p) * k - w * t + fi * 1.7;
		g += d * k * amp * cos(ph);
	}
	// a fine moving chop over them
	vec2 q = p * 9.0 + vec2(t * 0.9, -t * 0.7);
	g += vec2(sin(q.x + 1.3 * sin(q.y * 0.7)), sin(q.y * 1.1 + 1.7 * sin(q.x * 0.6))) * 0.025;
	return g * chop;
}

vec3 view_pos(mat4 inv_proj, vec2 uv, float d) {
	vec4 v = inv_proj * vec4(uv * 2.0 - 1.0, d, 1.0);
	return v.xyz / v.w;
}

void fragment() {
	float t = TIME;
	vec2 g = slope(wpos.xz, t);
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	vec3 vn = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 V = normalize(-VERTEX);
	float surf = length(VERTEX);
	// what is below, bent by the waves; where the bent look lands on something in front of the surface, unbent
	vec3 dn = vn - normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec2 ruv = SCREEN_UV + dn.xy * vec2(1.0, -1.0) * 0.06 * clamp(4.0 / surf, 0.15, 1.0);
	ruv = clamp(ruv, vec2(0.001), vec2(0.999));
	vec3 below_p = view_pos(INV_PROJECTION_MATRIX, ruv, textureLod(depth_tex, ruv, 0.0).r);
	if (length(below_p) < surf) {
		ruv = SCREEN_UV;
		below_p = view_pos(INV_PROJECTION_MATRIX, ruv, textureLod(depth_tex, ruv, 0.0).r);
	}
	float thick = max(length(below_p) - surf, 0.0);
	vec3 below = textureLod(screen_tex, ruv, 0.0).rgb;
	vec3 keep = exp(-absorb * thick);
	// the water's body: what is below, taken by depth into the blue-green the lamps under the water light it
	float swirl = 0.85 + 0.3 * sin(wpos.x * 1.3 + t * 0.4 + sin(wpos.z * 1.1 - t * 0.3) * 2.0);
	vec3 body = below * keep + deep * swirl * (1.0 - keep);
	// the hangar mirrored: dark overhead with the warm of its lamps, more at a glancing look
	float ndv = clamp(dot(vn, V), 0.0, 1.0);
	float fres = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-V, vn), 0.0)).xyz;
	vec3 sky = mix(vec3(0.05, 0.07, 0.075), vec3(0.2, 0.19, 0.16), smoothstep(0.2, 0.9, r.y));
	vec3 col = mix(body, sky, fres);
	// the room's lamps glinting on the waves: a few bright points of the mirrored ceiling
	float glint = 0.0;
	for (int i = 0; i < 4; i++) {
		float a = float(i) * 1.5708 + 0.785;
		vec3 L = normalize(vec3(cos(a) * 0.55, 1.0, sin(a) * 0.55));
		glint += pow(max(dot(r, L), 0.0), 2400.0);
	}
	col += vec3(1.0, 0.9, 0.75) * glint * 1.2;
	// paler and frothy where it lips against the walls
	float edge = 1.0 - smoothstep(0.0, 0.35, thick);
	float froth = smoothstep(0.35, 0.8, 0.5 + 0.5 * sin(wpos.x * 23.0 + t * 2.1) * sin(wpos.z * 19.0 - t * 1.7));
	col += vec3(0.30, 0.38, 0.38) * edge * (0.25 + 0.5 * froth) * 0.4;
	// the sea between the eye and here
	vec3 cam = INV_VIEW_MATRIX[3].xyz;
	vec3 wdir = normalize(wpos - cam);
	vec3 kp = water_keep(water_eff(length(wpos - cam), cam, wdir, clear, focus, reach) * murk);
	col = col * kp + water_colour(wdir, cam, sun_dir) * (1.0 - kp);
	NORMAL = vn;
	ALBEDO = vec3(0.0);
	EMISSION = col;
	ROUGHNESS = 0.04;
	METALLIC = 0.0;
	SPECULAR = 0.6;
	ALPHA = 1.0;
}
