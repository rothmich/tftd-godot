shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

// Laid over the model of the selected unit: its outline glows and pulsates.
uniform vec3 glow_color : source_color = vec3(0.25, 0.95, 1.0);
uniform float strength = 1.0;

void fragment() {
	float pulse = 0.5 + 0.5 * sin(TIME * 4.2);
	float edge = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 1.8);
	ALBEDO = glow_color * strength * (mix(0.45, 1.5, pulse) * edge + mix(0.02, 0.10, pulse));
}
