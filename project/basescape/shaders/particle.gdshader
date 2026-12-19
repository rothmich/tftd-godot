// Marine snow and bubbles (base3d.gd): each particle a little disc turned to the eye; snow a soft fleck, a bubble a
// bright ring with a highlight. Faded close to the eye and taken by the water with distance.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://basescape/shaders/water.gdshaderinc"

uniform bool bubble = false;
uniform vec3 tint : source_color = vec3(0.7, 0.85, 0.85);
uniform float strength = 0.8;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * s, INV_VIEW_MATRIX[1] * s, INV_VIEW_MATRIX[2] * s,
		MODEL_MATRIX[3]);
}

void fragment() {
	vec2 c = UV * 2.0 - 1.0;
	float r = length(c);
	float a;
	if (bubble) {
		a = (1.0 - smoothstep(0.8, 1.0, r)) * (0.25 + 0.75 * smoothstep(0.45, 0.9, r));
		a += (1.0 - smoothstep(0.0, 0.35, length(c - vec2(-0.35, -0.35)))) * 1.2;
	} else {
		a = pow(max(0.0, 1.0 - r), 1.6);
	}
	float dist = length(VERTEX);
	float near = smoothstep(0.6, 3.0, dist);
	ALBEDO = tint * strength * a * COLOR.a * near * water_keep(dist);
}
