shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never, shadows_disabled;
// Air bubbles: a bright rim, a glint, hardly anything in between.

void fragment() {
	vec3 n = normalize(NORMAL);
	float edge = 1.0 - clamp(dot(n, normalize(VIEW)), 0.0, 1.0);
	float glint = smoothstep(0.90, 0.97, dot(n, normalize(vec3(-0.45, 0.65, 0.62))));
	ALBEDO = mix(vec3(0.45, 0.72, 0.82), vec3(0.95, 1.0, 1.0), max(edge, glint));
	ALPHA = clamp(0.10 + edge * edge * 0.75 + glint, 0.0, 1.0);
}
