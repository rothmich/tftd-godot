// The ghost of a facility being placed (base3d.gd): the room's own model drawn as light, green where it may go, red
// where not: its edges and the faces turned from the eye bright, a faint body, bands of light rising through it.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 colour : source_color = vec3(0.3, 1.0, 0.45);
uniform float strength = 1.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), normalize(-VERTEX))), 2.0);
	float band = smoothstep(0.82, 1.0, fract(wpos.y * 1.2 - TIME * 0.6));
	float pulse = 0.8 + 0.2 * sin(TIME * 4.0);
	float a = (0.05 + rim * 0.55 + band * 0.12) * pulse;
	ALBEDO = colour * a * strength * exp(-length(VERTEX) * 0.004);
}
