shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// The ring under the selected unit, with a wave running outward.
uniform vec3 glow_color : source_color = vec3(0.25, 0.95, 1.0);

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float pulse = 0.5 + 0.5 * sin(TIME * 4.2);
	float ring = smoothstep(0.08, 0.0, abs(r - 0.80));
	float wave = fract(TIME * 4.2 / 6.2831853 + 0.25);
	float run = smoothstep(0.12, 0.0, abs(r - mix(0.35, 0.98, wave))) * (1.0 - wave);
	float inside = smoothstep(0.80, 0.2, r) * 0.10;
	ALBEDO = glow_color * (ring * mix(0.5, 1.2, pulse) + run * 0.5 + inside) * step(r, 1.0);
}
