shader_type spatial;
// Weapons and equipment. COLOR = paint, CUSTOM0/1 = material weights as in unit_sculpt.gdshader.

uniform float glow = 0.9;
varying vec4 v_c0; // CLOTH, HARD, RUBBER, METAL
varying vec4 v_c1; // GLASS, LAMP, SKIN, DARKSKIN
varying vec3 v_pos;

float hash31(vec3 p) {
	p = fract(p * vec3(127.1, 311.7, 74.7));
	p += dot(p, p.yzx + 34.53);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	v_c0 = CUSTOM0;
	v_c1 = CUSTOM1;
	v_pos = VERTEX;
}

void fragment() {
	vec3 paint = pow(COLOR.rgb, vec3(2.2));
	float metal = v_c0.a;
	float glass = v_c1.r;
	float lamp = v_c1.g;
	// Fine wear in the paint, faded out before it would flicker.
	float near = 1.0 - smoothstep(0.001, 0.003, length(fwidth(v_pos)));
	float wear = mix(0.5, hash31(floor(v_pos * 500.0)), near);
	ALBEDO = paint * mix(0.94, 1.06, wear);
	METALLIC = metal * 0.45;
	ROUGHNESS = clamp(0.42 - 0.34 * glass + 0.2 * v_c0.b + 0.08 * (wear - 0.5), 0.05, 1.0);
	SPECULAR = 0.6;
	AO = COLOR.a;
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = paint * lamp * glow;
}
