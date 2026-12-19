// Kelp and sea grass (base3d.gd): ribbons that sway in the slow swell, more the higher up they are; light coming
// through them from behind.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert;

uniform vec3 colour : source_color = vec3(0.30, 0.34, 0.12);
uniform vec3 tip : source_color = vec3(0.46, 0.44, 0.16);
uniform float sway = 0.6;
uniform float height = 10.0;

varying float h;

void vertex() {
	h = clamp(VERTEX.y / height, 0.0, 1.0);
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.37, 0.21));
	float bend = pow(h, 1.6) * sway * height * 0.25;
	VERTEX.x += sin(TIME * 0.55 + ph + VERTEX.y * 0.25) * bend;
	VERTEX.z += cos(TIME * 0.43 + ph * 1.3 + VERTEX.y * 0.21) * bend * 0.6;
}

void fragment() {
	ALBEDO = mix(colour, tip, h) * (0.85 + 0.15 * sin(UV.x * 40.0));
	ROUGHNESS = 0.7;
	BACKLIGHT = vec3(0.25, 0.3, 0.08);
}
