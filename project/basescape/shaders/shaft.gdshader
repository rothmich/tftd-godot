// A shaft of light from the surface (base3d.gd): a tall quad turned about its own long axis to face the eye, bright
// near the top and fading down, in soft streaks that shimmer as the waves above move; soft where it meets the ground,
// gone close to the eye, and taken by the water with distance.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://basescape/shaders/water.gdshaderinc"

uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 tint : source_color = vec3(0.45, 0.85, 0.95);
uniform float strength = 0.10;
uniform float seed = 0.0;

varying vec3 wpos;

void vertex() {
	// turned about the shaft's own (tilted) up axis toward the camera
	vec3 up = normalize(MODEL_MATRIX[1].xyz);
	vec3 to_cam = INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz;
	vec3 sc = cross(up, to_cam);
	vec3 side = length(sc) > 1e-4 ? normalize(sc) : normalize(cross(up, vec3(0.0, 0.0, 1.0)));
	vec3 fwd = cross(side, up);
	mat4 m = mat4(vec4(side * length(MODEL_MATRIX[0].xyz), 0.0), MODEL_MATRIX[1], vec4(fwd, 0.0), MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * m;
	wpos = (m * vec4(VERTEX, 1.0)).xyz;
}

float hash(float x) { return fract(sin(x * 91.17) * 43758.5); }
float vnoise(float x) {
	float i = floor(x), f = fract(x);
	return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f));
}

void fragment() {
	float x = UV.x;
	float edge = pow(sin(x * 3.14159), 2.0);
	float streak = 0.35 + 0.65 * vnoise(x * 9.0 + seed * 13.0 + TIME * 0.05);
	streak *= 0.6 + 0.4 * vnoise(x * 23.0 - seed * 7.0 - TIME * 0.11);
	float flicker = 0.75 + 0.25 * sin(TIME * (0.7 + seed * 0.3) + seed * 10.0);
	float along = clamp(1.0 - UV.y, 0.0, 1.0); // 1 at the top
	float v = smoothstep(0.0, 0.55, along) * pow(along, 0.6) * (1.0 - smoothstep(0.85, 1.0, along));
	// soft where it meets what is behind it
	float d = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 sv = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	sv.xyz /= sv.w;
	float soft = clamp((VERTEX.z - sv.z) / 6.0, 0.0, 1.0);
	float dist = length(VERTEX);
	float near = smoothstep(8.0, 40.0, dist);
	vec3 keep = water_keep(dist * 0.45);
	vec3 c = tint * strength * edge * streak * flicker * v * soft * near * keep;
	ALBEDO = (any(isnan(c)) || any(isinf(c))) ? vec3(0.0) : clamp(c, vec3(0.0), vec3(4.0));
}
