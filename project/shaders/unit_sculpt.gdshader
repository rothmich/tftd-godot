shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Linear colours per material
uniform vec3 col_cloth = vec3(0.008, 0.36, 0.52);
uniform vec3 col_hard = vec3(0.03, 0.56, 0.42);
uniform vec3 col_rubber = vec3(0.03, 0.04, 0.05);
uniform vec3 col_metal = vec3(0.42, 0.48, 0.52);
uniform vec3 col_glass = vec3(0.02, 0.14, 0.20);
uniform vec3 col_lamp = vec3(0.95, 0.65, 0.15);
uniform vec3 col_skin = vec3(0.025, 0.56, 0.42);
uniform vec3 col_skin_dark = vec3(0.006, 0.20, 0.26); // blotches and back
uniform vec3 col_darkskin = vec3(0.02, 0.14, 0.14);
uniform vec3 col_claw = vec3(0.76, 0.74, 0.58);
uniform float wetness : hint_range(0.0, 1.0) = 0.75;
uniform float rim_strength : hint_range(0.0, 1.5) = 0.30;
uniform float detail_depth = 0.006; // metres
uniform vec3 rim_color : source_color = vec3(0.25, 0.72, 0.88);

varying vec3 v_rest_pos;
varying vec3 v_rest_normal;
varying vec4 v_c0; // CLOTH, HARD, RUBBER, METAL
varying vec4 v_c1; // GLASS, LAMP, SKIN, DARKSKIN
varying float v_ao;
varying float v_cam_dist;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.53);
	return fract(p.x * p.y);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i + vec2(0.0, 0.0)), hash21(i + vec2(1.0, 0.0)), u.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

// Pixel-footprint antialiasing factor for a procedural frequency `freq` (cycles/metre)
float aa_filter(float freq, float footprint) {
	return 1.0 - smoothstep(0.25, 0.75, freq * footprint);
}

// Woven cloth + subtle seam stitching
float cloth_detail(vec2 p, float fp) {
	float weave_aa = aa_filter(95.0, fp);
	vec2 w = sin(p * (95.0 * 6.28318));
	float weave = 0.5 + 0.25 * (w.x * w.y);

	// Seam stitch line every 0.22 m
	float seam_aa = aa_filter(22.0, fp);
	float seam_dist = abs(fract(p.x * 4.5 + 0.5) - 0.5);
	float stitch = step(0.46, seam_dist) * (0.5 + 0.5 * sin(p.y * 160.0));
	return mix(0.5, weave, weave_aa) + stitch * 0.25 * seam_aa;
}

// Brushed & scratched metal
float metal_detail(vec2 p, float fp) {
	float aa = aa_filter(45.0, fp);
	float brush = value_noise(vec2(p.x * 90.0, p.y * 12.0));
	float scratch = smoothstep(0.78, 0.92, value_noise(vec2(p.x * 35.0 + p.y * 14.0, p.y * 75.0)));
	return mix(0.5, brush * 0.5 + scratch * 0.5, aa);
}

// Organic pores & fine wet film micro-bumps
float skin_detail(vec2 p, float fp) {
	float aa_coarse = aa_filter(32.0, fp);
	float aa_fine = aa_filter(85.0, fp);
	float bumps = value_noise(p * 32.0);
	float pores = value_noise(p * 85.0);
	return mix(0.5, bumps, aa_coarse) * 0.65 + mix(0.5, pores, aa_fine) * 0.35;
}

float tri_cloth(vec3 p, vec3 b, float fp) {
	return cloth_detail(p.zy, fp) * b.x + cloth_detail(p.xz, fp) * b.y + cloth_detail(p.xy, fp) * b.z;
}

float tri_metal(vec3 p, vec3 b, float fp) {
	return metal_detail(p.zy, fp) * b.x + metal_detail(p.xz, fp) * b.y + metal_detail(p.xy, fp) * b.z;
}

float tri_skin(vec3 p, vec3 b, float fp) {
	return skin_detail(p.zy, fp) * b.x + skin_detail(p.xz, fp) * b.y + skin_detail(p.xy, fp) * b.z;
}

void vertex() {
	v_rest_pos = VERTEX;
	v_rest_normal = normalize(NORMAL);
	v_c0 = CUSTOM0;
	v_c1 = CUSTOM1;
	v_ao = COLOR.a;
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_cam_dist = distance(CAMERA_POSITION_WORLD, world_pos);
}

void fragment() {
	float w_cloth    = v_c0.r;
	float w_hard     = v_c0.g;
	float w_rubber   = v_c0.b;
	float w_metal    = v_c0.a;
	float w_glass    = v_c1.r;
	float w_lamp     = v_c1.g;
	float w_skin     = v_c1.b;
	float w_darkskin = v_c1.a;
	float w_claw     = max(0.0, 1.0 - (w_cloth + w_hard + w_rubber + w_metal + w_glass + w_lamp + w_skin + w_darkskin));

	// The weights run softly across a border: cut them back to a clean, antialiased line.
	#define CRISP(w) w = smoothstep(0.5 - max(fwidth(w), 0.02), 0.5 + max(fwidth(w), 0.02), w)
	CRISP(w_cloth); CRISP(w_hard); CRISP(w_rubber); CRISP(w_metal); CRISP(w_glass); CRISP(w_lamp); CRISP(w_skin); CRISP(w_darkskin); CRISP(w_claw);
	float w_sum = max(w_cloth + w_hard + w_rubber + w_metal + w_glass + w_lamp + w_skin + w_darkskin + w_claw, 1e-3);
	w_cloth /= w_sum; w_hard /= w_sum; w_rubber /= w_sum; w_metal /= w_sum; w_glass /= w_sum; w_lamp /= w_sum; w_skin /= w_sum; w_darkskin /= w_sum; w_claw /= w_sum;

	// Close-up pixel footprint in rest-space metres
	float fp = max(length(fwidth(v_rest_pos)), 1e-4);
	float close_boost = 1.0 - smoothstep(2.5, 8.0, v_cam_dist);

	vec3 blend = pow(abs(v_rest_normal), vec3(4.0));
	blend /= max(blend.x + blend.y + blend.z, 1e-4);

	float h_cloth = tri_cloth(v_rest_pos, blend, fp);
	float h_metal = tri_metal(v_rest_pos, blend, fp);
	float h_skin = tri_skin(v_rest_pos, blend, fp);

	if (close_boost > 0.01) {
		// Slope of the detail, measured on the surface itself (screen derivatives show 2x2 pixel blocks).
		vec4 w = vec4(w_cloth * 0.45, (w_metal + w_hard * 0.15) * 0.35, (w_skin + w_darkskin) * 0.55, 0.0);
		float h0 = dot(w.xyz, vec3(h_cloth, h_metal, h_skin));
		float e = max(fp, 0.0008);
		vec3 g;
		for (int i = 0; i < 3; i++) {
			vec3 q = v_rest_pos;
			q[i] += e;
			float h1 = 0.0;
			if (w.x > 0.01) h1 += w.x * tri_cloth(q, blend, fp); else h1 += w.x * h_cloth;
			if (w.y > 0.01) h1 += w.y * tri_metal(q, blend, fp); else h1 += w.y * h_metal;
			if (w.z > 0.01) h1 += w.z * tri_skin(q, blend, fp); else h1 += w.z * h_skin;
			g[i] = (h1 - h0) / e * detail_depth;
		}
		g -= v_rest_normal * dot(g, v_rest_normal);
		g *= min(1.0, 0.45 / max(length(g), 1e-4));
		NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(g, 0.0)).xyz * close_boost);
	}

	// Base linear albedos per SculptMat
	// Blotches, and a darker back than belly
	float blotch = value_noise(v_rest_pos.xy * 9.0 + v_rest_pos.z * 5.0) * 0.6 + value_noise(v_rest_pos.zy * 21.0) * 0.4;
	float back = smoothstep(-0.2, 0.9, v_rest_normal.z) * 0.35 + smoothstep(0.2, 1.0, v_rest_normal.y) * 0.1;
	vec3 skin = mix(col_skin, col_skin_dark, clamp(smoothstep(0.45, 0.75, blotch) * 0.75 + back, 0.0, 1.0)) * mix(0.90, 1.10, h_skin);

	vec3 albedo = w_cloth * col_cloth * mix(0.90, 1.10, h_cloth) + w_hard * col_hard + w_rubber * col_rubber
	            + w_metal * col_metal * mix(0.85, 1.15, h_metal) + w_glass * col_glass + w_lamp * col_lamp
	            + w_skin * skin + w_darkskin * col_darkskin + w_claw * col_claw;

	float rough = w_cloth * 0.68 + w_hard * 0.28 + w_rubber * 0.58 + w_metal * mix(0.22, 0.42, h_metal)
	            + w_glass * 0.06 + w_lamp * 0.15 + (w_skin + w_darkskin) * 0.28 + w_claw * 0.40;
	rough = mix(rough, rough * 0.60, wetness * (1.0 - w_glass));

	float metal = w_metal * 0.55 + w_hard * 0.15; // little to reflect down here
	float clearcoat = w_glass * 1.0 + (w_skin + w_darkskin) * (0.75 * wetness) + w_hard * 0.45 + w_cloth * (0.20 * wetness);

	ALBEDO = albedo;
	AO = v_ao;
	AO_LIGHT_AFFECT = 0.4;
	ROUGHNESS = clamp(rough, 0.05, 0.95);
	METALLIC = clamp(metal, 0.0, 1.0);
	SPECULAR = mix(0.5, 0.78, wetness);
	CLEARCOAT = clamp(clearcoat, 0.0, 1.0);
	CLEARCOAT_ROUGHNESS = mix(0.24, 0.06, wetness);

	if ((w_skin + w_darkskin) > 0.05) {
		SSS_STRENGTH = w_skin * 0.45;
		BACKLIGHT = skin * (w_skin * 0.30);
	}

	float fresnel = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.2);
	vec3 rim = rim_color * (fresnel * rim_strength);
	vec3 glow = col_lamp * (w_lamp * 1.2);
	EMISSION = rim * v_ao + glow;
}
