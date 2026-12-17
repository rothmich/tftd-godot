shader_type spatial;
render_mode cull_back, depth_draw_never, diffuse_burley, specular_schlick_ggx;
// Clear shell over a body: the glass dome of the Bio-Drone, the bell of the Hallucinoid.

uniform vec3 tint = vec3(0.45, 0.75, 0.90); // linear
uniform float clear_alpha : hint_range(0.0, 1.0) = 0.10;
uniform float edge_alpha : hint_range(0.0, 1.0) = 0.75;

varying float v_up;

void vertex() {
	v_up = NORMAL.y;
}

void fragment() {
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.2);
	ALBEDO = tint;
	ROUGHNESS = 0.06;
	SPECULAR = 0.8;
	EMISSION = tint * edge * 0.25;
	ALPHA = mix(clear_alpha, edge_alpha, edge) * smoothstep(-0.75, -0.35, v_up); // open underneath
}
