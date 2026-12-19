// Alien gear that shines (src/bridge/tftd_map_glow.cpp): per picture, the glow's colour (rgb, linear) and strength (a);
// then the brightness its lit texels start at (r) and how it moves (g: 0 lamp, 1 screen, 2 power, 3 embers, 4 panel).
// Only texels of about the glow's colour and that bright shine, so a console's screen glows and not its casing.
uniform sampler2D glow_tex : filter_nearest, repeat_disable;
uniform bool glow_on = false;

// The same as scripts/terrain_glow.gd's lights.
float glow_pulse(int kind, float t) {
	if (kind == 1) return 0.84 + 0.10 * sin(t * 1.9) + 0.06 * sin(t * 7.3 + 2.0 * sin(t * 2.1)); // a screen
	if (kind == 2) return 0.72 + 0.28 * (0.5 + 0.5 * sin(t * 1.1)); // a power source breathes
	if (kind == 3) return 0.62 + 0.22 * sin(t * 13.0) + 0.16 * sin(t * 23.7 + 1.3); // embers, sparks
	if (kind == 4) return 1.0; // a panel
	return 0.94 + 0.06 * sin(t * 0.8); // a lamp
}

vec3 terrain_glow(int sprite, vec3 col, vec3 world, float vis, float t) {
	if (!glow_on || vis <= 0.0) return vec3(0.0);
	vec4 g = texelFetch(glow_tex, ivec2(0, sprite), 0);
	if (g.a <= 0.0) return vec3(0.0);
	vec4 m = texelFetch(glow_tex, ivec2(1, sprite), 0);
	float lum = max(col.r, max(col.g, col.b));
	float near = dot(normalize(col + 1e-4), normalize(g.rgb + 1e-4));
	float mask = smoothstep(m.r * 0.8, m.r * 1.05 + 0.01, lum) * smoothstep(0.84, 0.95, near);
	float phase = dot(floor(world.xz * 0.5), vec2(1.7, 3.1));
	return col * mask * g.a * 1.6 * glow_pulse(int(m.g + 0.5), t + phase) * vis;
}
