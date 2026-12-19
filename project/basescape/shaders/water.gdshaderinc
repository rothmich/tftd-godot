// The water shared by the base's shaders (base3d.gd): caustics (the surface's waves focusing the light into a moving
// net on whatever faces up) and the water's colour taking over with distance, red first, then green, then blue.

// How much of each colour the water takes away per metre, and the colour of the water itself.
const vec3 WATER_ABSORB = vec3(0.07, 0.028, 0.021);
const vec3 WATER_DEEP = vec3(0.001, 0.012, 0.024);
const vec3 WATER_LIT = vec3(0.012, 0.075, 0.10);

// One layer of the moving net of light: a tileable domain-warped pattern (after the well-known "water caustic"
// construction), sharp bright lines on a dark ground. p in metres.
float caustic_layer(vec2 p, float t) {
	vec2 q = mod(p * 6.28318, 6.28318) - 250.0;
	vec2 i = q;
	float c = 1.0;
	const float inten = 0.005;
	for (int n = 0; n < 4; n++) {
		float tt = t * (1.0 - (3.5 / float(n + 1)));
		i = q + vec2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x));
		c += 1.0 / length(vec2(q.x / (sin(i.x + tt) / inten), q.y / (cos(i.y + tt) / inten)));
	}
	c /= 4.0;
	c = 1.17 - pow(c, 1.4);
	return clamp(pow(abs(c), 8.0), 0.0, 4.0);
}

// The caustics at a point of the world, a little apart in red, green and blue as real ones are.
vec3 caustics(vec3 wp, float t) {
	vec2 p = wp.xz / 7.0 + vec2(wp.y * 0.03);
	float r = caustic_layer(p + vec2(0.006, 0.0), t * 0.5);
	float g = caustic_layer(p, t * 0.5);
	float b = caustic_layer(p - vec2(0.006, 0.004), t * 0.5);
	vec3 c = vec3(r, g, b);
	// a second, larger and slower net breaks up the first's repeats
	float big = caustic_layer(wp.xz / 19.0 + 3.1, t * 0.27);
	return c * (0.55 + 0.9 * big);
}

// What is left of a colour seen from `dist` metres away.
vec3 water_keep(float dist) {
	return exp(-WATER_ABSORB * dist);
}

// The water's own colour looking along wdir from an eye at cam: black-blue below, lit blue-green toward the surface,
// brightest toward the sun; darker the deeper the eye.
vec3 water_colour(vec3 wdir, vec3 cam, vec3 sun_dir) {
	float up = clamp(wdir.y * 0.5 + 0.5, 0.0, 1.0);
	vec3 water = mix(WATER_DEEP, WATER_LIT, smoothstep(0.25, 1.0, up));
	water += vec3(0.12, 0.30, 0.30) * pow(max(dot(wdir, -normalize(sun_dir)), 0.0), 10.0) * 0.6;
	return water * exp(-max(0.0, -cam.y) * 0.004);
}

// How many metres of water stand between the eye and a point `dist` along wdir, as the view takes them: the first
// `clear` metres lightly (so the base reads from above it), the rest in full, and more beyond `reach` metres across
// the sea bed from what the camera looks at (out there it is the dark of the deep).
float water_eff(float dist, vec3 cam, vec3 wdir, float clear, vec3 focus, float reach) {
	float eff = min(dist, clear) * 0.15 + max(dist - clear, 0.0);
	vec3 wp = cam + wdir * min(dist, 2000.0);
	return eff + max(length(wp.xz - focus.xz) - reach, 0.0) * 0.9;
}

float shaft_hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float shaft_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(shaft_hash(i), shaft_hash(i + vec2(1, 0)), u.x), mix(shaft_hash(i + vec2(0, 1)), shaft_hash(i + vec2(1, 1)), u.x), u.y);
}
// The light from the surface scattered toward the eye along a look: the water is lit in soft slanting shafts (a
// pattern across the light's direction, drifting with the waves above), summed in steps along the look.
float light_shafts(vec3 cam, vec3 wdir, float dist, float t, vec3 sun_dir, float jitter) {
	vec3 sd = normalize(sun_dir);
	vec3 a = normalize(cross(sd, vec3(0.0, 0.0, 1.0)));
	vec3 b = cross(sd, a);
	float len = min(dist, 140.0);
	const int N = 12;
	float acc = 0.0;
	for (int i = 0; i < N; i++) {
		float s = (float(i) + jitter) / float(N) * len;
		vec3 p = cam + wdir * s;
		vec2 q = vec2(dot(p, a), dot(p, b));
		float n = shaft_noise(q * 0.11 + vec2(t * 0.05, t * 0.03)) * 0.65 + shaft_noise(q * 0.29 - vec2(t * 0.08, 0.0)) * 0.35;
		n = pow(smoothstep(0.45, 0.95, n), 2.0);
		// nearer the surface the shafts are brighter; they fade toward the sea bed
		n *= smoothstep(-6.0, 30.0, p.y) * 0.7 + 0.3;
		acc += n * exp(-s * 0.02);
	}
	return acc * len / float(N);
}
