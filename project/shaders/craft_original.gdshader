shader_type spatial;
render_mode cull_back, depth_draw_opaque;
// The squad's craft from the player's game files, refined at load (src/mesh/craft_smooth.cpp). The colour of a vertex
// is the colour of the original picture there; its alpha says how open the place is.

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable; // the craft's pictures, enlarged
varying vec3 v_pos;

void vertex() {
	v_pos = VERTEX;
}

float hash(vec3 p) {
	p = fract(p * 0.3183 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise(vec3 x) {
	vec3 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void fragment() {
	vec3 col = pow(COLOR.rgb, vec3(2.2));
	vec4 painted = texture(picture, UV);
	col = mix(col, painted.rgb, step(0.5, UV2.x) * smoothstep(0.4, 0.6, painted.a)); // what the game's view shows is the picture itself
	float near = clamp(1.0 - length(fwidth(v_pos)) * 12.0, 0.0, 1.0);
	float cloud = noise(v_pos * 1.7) * 0.6 + noise(v_pos * 5.3) * 0.4;
	float grain = noise(v_pos * 41.0);
	col *= 0.90 + 0.16 * cloud + 0.08 * (grain - 0.5) * near;
	float bright = dot(col, vec3(0.3, 0.6, 0.1));
	ALBEDO = col * mix(0.5, 1.0, COLOR.a);
	ROUGHNESS = clamp(0.62 - 0.25 * bright + 0.15 * (cloud - 0.5), 0.2, 1.0);
	METALLIC = 0.25;
	SPECULAR = 0.45;
	AO = COLOR.a;
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = col * (0.10 + smoothstep(0.55, 0.95, bright) * 0.35); // a little of its own colour, so the sea does not tint it away; // lamps and screens in the picture
}
