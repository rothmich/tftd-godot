shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

uniform bool is_aquatoid = false;
uniform float wetness : hint_range(0.0, 1.0) = 0.75;
uniform float rim_strength : hint_range(0.0, 1.5) = 0.35;
uniform vec3 rim_color : source_color = vec3(0.25, 0.72, 0.88);
uniform float detail_depth = 0.012; // metres
uniform float detail_fade_start = 4.0;
uniform float detail_fade_end = 14.0;

varying vec3 v_rest_pos;
varying vec3 v_rest_normal;
varying vec4 v_mat_weights;
varying float v_cam_dist;

vec3 srgb_to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

// Smooth cellular value noise for wet scales
float cell_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float md = 1.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			vec2 o = vec2(hash21(i + g), hash21(i + g + 17.3));
			vec2 r = g + 0.5 + 0.35 * sin(o * 6.2831) - f;
			md = min(md, dot(r, r));
		}
	}
	return sqrt(md);
}

// Woven fabric height (suit)
float fabric_height(vec2 p) {
	vec2 w = sin(p * 6.28318);
	return 0.5 + 0.25 * (w.x * w.y);
}

// Subtle bone striations (claws/teeth/fin)
float bone_height(vec2 p) {
	return 0.5 + 0.5 * sin(p.x * 18.0 + 2.0 * sin(p.y * 4.0));
}

float triplanar_height(vec3 p, vec3 n, vec4 w) {
	vec3 blend = pow(abs(n), vec3(4.0));
	blend /= max(blend.x + blend.y + blend.z, 1e-4);

	float h = 0.0;
	// Suit (class A): fine woven fabric
	if (w.r > 0.01) {
		float f = fabric_height(p.zy * 28.0) * blend.x
		        + fabric_height(p.xz * 28.0) * blend.y
		        + fabric_height(p.xy * 28.0) * blend.z;
		h += w.r * f * 0.35;
	}
	// Aquatoid skin (class B when is_aquatoid): small wet cell-like scales
	if (is_aquatoid && w.g > 0.01) {
		float s = cell_noise(p.zy * 20.0) * blend.x
		        + cell_noise(p.xz * 20.0) * blend.y
		        + cell_noise(p.xy * 20.0) * blend.z;
		h += w.g * s * 0.65;
	}
	// Claws/teeth/fin (class C): bone striations
	if (is_aquatoid && w.b > 0.01) {
		float b = bone_height(p.zy * 6.0) * blend.x
		        + bone_height(p.xz * 6.0) * blend.y
		        + bone_height(p.xy * 6.0) * blend.z;
		h += w.b * b * 0.3;
	}
	return h;
}

void vertex() {
	v_rest_pos = VERTEX;
	v_rest_normal = normalize(NORMAL);
	v_mat_weights = CUSTOM0;
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_cam_dist = distance(CAMERA_POSITION_WORLD, world_pos);
}

void fragment() {
	vec3 base_lin = srgb_to_linear(COLOR.rgb);
	vec4 w = v_mat_weights;
	float wsum = max(w.r + w.g + w.b + w.a, 1e-4);
	w /= wsum;

	float detail_fade = 1.0 - smoothstep(detail_fade_start, detail_fade_end, v_cam_dist);

	// Procedural micro-normal perturbation via screen-space derivatives of triplanar height
	if (detail_fade > 0.01) {
		// Height in metres, turned into a surface gradient; steep spikes are capped.
		float h = triplanar_height(v_rest_pos, v_rest_normal, w) * detail_depth;
		vec3 dpdx = dFdx(VERTEX);
		vec3 dpdy = dFdy(VERTEX);
		vec3 r1 = cross(dpdy, NORMAL);
		vec3 r2 = cross(NORMAL, dpdx);
		float det = dot(dpdx, r1);
		vec3 grad = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2) / max(abs(det), 1e-9);
		grad *= min(1.0, 0.6 / max(length(grad), 1e-4));
		NORMAL = normalize(NORMAL - grad * detail_fade);
	}

	float suit_w   = w.r;
	float trim_w   = is_aquatoid ? 0.0 : w.g;
	float skin_w   = is_aquatoid ? w.g : 0.0;
	float claw_w   = is_aquatoid ? w.b : 0.0;
	float glass_w  = is_aquatoid ? 0.0 : w.b; // helmet window
	float orange_w = smoothstep(0.35, 0.65, w.a);

	// Per-class PBR response
	float rough = suit_w * 0.55 + trim_w * 0.24 + skin_w * 0.30 + claw_w * 0.45 + glass_w * 0.1 + orange_w * 0.18;
	rough = mix(rough, rough * mix(0.55, 0.85, suit_w), wetness); // cloth shines less when wet

	float metal = trim_w * 0.3; // the sea has little to reflect: more metal only turns black
	float clearcoat = suit_w * 0.25 + trim_w * 0.5 + skin_w * (0.65 * wetness) + orange_w * 0.8 + glass_w;

	ALBEDO = base_lin;
	AO = COLOR.a;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = clamp(rough, 0.08, 0.95);
	METALLIC = metal;
	SPECULAR = mix(0.5, 0.72, wetness);
	CLEARCOAT = clamp(clearcoat, 0.0, 1.0);
	CLEARCOAT_ROUGHNESS = mix(0.28, 0.08, wetness);

	// Subsurface scattering & backlight for aquatoid skin
	if (is_aquatoid && skin_w > 0.05) {
		SSS_STRENGTH = skin_w * 0.45;
		BACKLIGHT = base_lin * (skin_w * 0.35);
	}

	// Soft Fresnel rim + restrained orange emission (visor/eyes)
	// Fade the artificial rim before the silhouette. Spread grazing highlights
	// over the surface instead of concentrating them in a one-pixel line.
	float facing = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float edge_fade = smoothstep(0.0, 0.35, facing);
	ROUGHNESS = mix(max(ROUGHNESS, 0.54), ROUGHNESS, edge_fade);
	CLEARCOAT *= edge_fade;
	float fresnel = pow(1.0 - facing, 3.2) * (0.42 * edge_fade);
	vec3 rim = rim_color * (fresnel * rim_strength);
	vec3 glow = base_lin * (orange_w * 0.8 + glass_w * 0.12);
	EMISSION = rim * COLOR.a + glow;
}
