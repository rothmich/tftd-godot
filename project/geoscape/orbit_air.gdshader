shader_type spatial;
render_mode unshaded, cull_front, blend_add, depth_draw_never, shadows_disabled;
uniform vec3 sun_dir;
uniform float intensity = 1.0;
varying vec3 position_os;
void vertex() { position_os = VERTEX; }

void fragment() {
	// Closest approach along the eye ray, not the back face of the shell.
	// The opaque sphere depth-tests away the far face inside the limb.
	vec3 ray = normalize(position_os - CAMERA_POSITION_WORLD);
	vec3 tangent = position_os - ray * dot(ray, position_os);
	float h = max(0., length(tangent) - 1.);
	float mu = dot(normalize(tangent),sun_dir);
	float sunlight = smoothstep(-.21, .37, mu);
	float dusk = exp(-abs(mu) * 14.);
	vec3 scattering = vec3(.002,.006,.019) + vec3(.048,.255,.77) * sunlight;
	scattering += vec3(.31,.088,.016) * dusk;
	vec3 color = scattering * exp(-h*193.) + vec3(.009,.053,.22) * sunlight * exp(-h*79.);
	float forward = pow(max(.0,dot(ray,sun_dir)),370.);
	color += vec3(.86,.63,.36)*forward*exp(-h*71.);
	ALBEDO = color * intensity * (1. - smoothstep(.022,.040,h));
	ALPHA = 1.0;
}
