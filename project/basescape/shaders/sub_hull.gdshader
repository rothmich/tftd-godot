// The hull of the craft at home in its pen (base3d.gd, our own stand-in of the Triton): painted plates in welded
// panels with rows of rivets, a darker anti-fouling red below the water line with a black boot-top band at it, and the
// grime and wear of the sea; the craft's own length along z (model space).
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec3 paint : source_color = vec3(0.52, 0.58, 0.58);
uniform vec3 below : source_color = vec3(0.36, 0.12, 0.08);
uniform float water_y = -0.3; // the water line, in the craft's own space
uniform float panel = 1.0; // 0: a plain part (fins, tower)

varying vec3 opos;
varying vec3 onrm;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

void vertex() {
	opos = VERTEX;
	onrm = NORMAL;
}

void fragment() {
	// panels: 1.4 m along the hull, 0.9 m round it
	float ang = atan(opos.y, opos.x) * 1.6;
	vec2 pp = vec2(opos.z / 1.4, ang / 0.9 * 1.6);
	vec2 f = abs(fract(pp) - 0.5);
	float seam = max(smoothstep(0.485, 0.5, f.x), smoothstep(0.485, 0.5, f.y)) * panel;
	// rivets along the seams
	vec2 rv = fract(pp * vec2(9.0, 6.0));
	float rivet = (1.0 - smoothstep(0.12, 0.2, length(rv - 0.5))) * max(smoothstep(0.44, 0.47, f.x), smoothstep(0.44, 0.47, f.y)) * panel;
	vec3 c = paint;
	float wl = opos.y - water_y;
	c = mix(below, c, smoothstep(-0.02, 0.02, wl));
	c = mix(c, vec3(0.04, 0.045, 0.05), 1.0 - smoothstep(0.08, 0.1, abs(wl - 0.1)));
	// grime: streaks running down, and the plates a little uneven
	float streak = noise(vec2(opos.z * 3.0 + opos.x * 2.0, opos.y * 0.4));
	c *= 0.86 + 0.18 * noise(pp * 2.3) - 0.12 * smoothstep(0.55, 0.9, streak) * step(0.0, wl);
	c *= 1.0 - seam * 0.35;
	c = mix(c, c * 1.25, rivet);
	ALBEDO = c;
	METALLIC = 0.35;
	ROUGHNESS = 0.5 + 0.2 * noise(pp * 5.0) + seam * 0.2;
}
