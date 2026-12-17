shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Shots and their impacts: light only, nothing is darkened.

uniform vec3 core : source_color = vec3(1.0);
uniform vec3 hull : source_color = vec3(1.0, 0.2, 0.1);
uniform int shape = 0; // 0: solid, 3: hollow like a bubble of light, 1: soft disc turned to the camera, 2: ribbon, UV.y 1 at the shot
instance uniform float strength = 1.0;

void vertex() {
	if (shape == 1) {
		float size = length(MODEL_MATRIX[0].xyz);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, MODEL_MATRIX[3]);
	}
}

void fragment() {
	vec3 light;
	if (shape == 0) {
		float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
		light = mix(hull * 1.6, core * 1.7, smoothstep(0.35, 0.95, facing)) * mix(0.75, 1.0, facing);
	} else if (shape == 3) {
		float rim = 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW)));
		light = mix(core * 0.35, hull * 1.5, smoothstep(0.1, 0.9, rim)) * (0.25 + rim * rim);
	} else if (shape == 1) {
		float d = length(UV - 0.5) * 2.0;
		float soft = max(0.0, 1.0 - d);
		light = hull * (soft * soft * soft) * 0.7;
	} else {
		float across = 1.0 - abs(UV.x - 0.5) * 2.0;
		light = mix(hull, vec3(1.0), 0.25 * across * UV.y) * across * across * UV.y * 2.2;
	}
	ALBEDO = light * strength;
}
