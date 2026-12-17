// Procedural micro-relief and material variation for human/zombie units.
// Expects the including shader to define:
//   aa_filter(freq, fp), hash21, value_noise, value_noise3, fbm3(p, base_freq, fp), worley_scale3.

float people_height(
	vec3 p, vec3 n, float fp,
	float w_cloth, float w_hard, float w_rubber, float w_darkskin, float w_claw, float w_skin,
	int style
) {
	float h = 0.0;

	// 1. Cotton plain weave (~0.0004 m at 120/m); style 2 adds torn cloth fuzz
	if (w_cloth > 0.01) {
		float aa = aa_filter(120.0, fp);
		vec3 t = abs(n);
		vec2 uv = (t.x > t.z) ? p.zy : p.xy;
		float weave = sin(uv.x * 120.0 * 6.2831853) * sin(uv.y * 120.0 * 6.2831853);
		float ch = 0.0004 * weave * aa;
		if (style == 2) {
			ch += 0.0005 * (fbm3(p, 45.0, fp) - 0.5);
		}
		h += ch * w_cloth;
	}

	// 2. Denim twill diagonal ridges (~0.0005 m at 90/m) + slubs
	if (w_hard > 0.01) {
		float aa = aa_filter(90.0, fp);
		vec3 t = abs(n);
		vec2 uv = (t.x > t.z) ? p.zy : p.xy;
		float diag = sin((uv.x + uv.y) * 90.0 * 6.2831853);
		float slub = (value_noise(vec2(uv.y * 140.0, uv.x * 12.0)) - 0.5) * aa_filter(60.0, fp);
		h += (0.0003 * diag * aa + 0.00025 * slub) * w_hard;
	}

	// 3. Leather grain on shoes (RUBBER, y < 0.5) and belt (DARKSKIN, y < 2.15): ~0.0003 m
	float w_leather = w_rubber * step(p.y, 0.5) + w_darkskin * step(p.y, 2.15);
	if (w_leather > 0.01) {
		float aa = aa_filter(180.0, fp);
		float grain = worley_scale3(p * 180.0);
		h += 0.0003 * (grain - 0.5) * aa * w_leather;
	}

	// 4. Hair strands running downward (DARKSKIN, y > 2.15): 0.0006 m, 300/m across & 15/m along
	float w_hair = w_darkskin * step(2.15, p.y);
	if (w_hair > 0.01) {
		float aa = aa_filter(220.0, fp);
		float ang = atan(p.x, p.z + 0.02);
		float across = ang * 0.14 * 300.0;
		float along = p.y * 15.0;
		float strand = value_noise(vec2(across, along)) - 0.5;
		h += 0.0006 * strand * aa * w_hair;
	}

	// 5. Skin pores (~0.00015 m at 400/m) + fine wrinkles; style 2 adds rotting skin cracks (~0.0008 m)
	if (w_skin > 0.01) {
		float aa_p = aa_filter(400.0, fp);
		float pores = (value_noise3(p * 400.0) - 0.5) * 0.00015 * aa_p;
		float wr = (fbm3(p * vec3(1.0, 2.2, 1.0), 38.0, fp) - 0.5) * 0.00025;
		float sh = pores + wr;
		if (style == 2) {
			float crack_cell = worley_scale3(p * 28.0 + vec3(fbm3(p, 12.0, fp) * 1.4));
			float crack = smoothstep(0.08, 0.0, crack_cell);
			sh -= 0.0003 * crack * aa_filter(40.0, fp);
		}
		h += sh * w_skin;
	}

	return h;
}

void people_colour(
	vec3 p, vec3 n, float fp,
	float w_cloth, float w_hard, float w_rubber, float w_darkskin, float w_claw, float w_skin,
	int style,
	inout vec3 albedo, inout float rough, inout float clearcoat
) {
	// 1. Human / zombie skin
	if (w_skin > 0.01) {
		float tone = (fbm3(p, 16.0, fp) - 0.5) * 0.08;
		vec3 sk = albedo * (1.0 + tone);

		if (style == 1) {
			// Subtle redder blush on cheeks, nose, ears, and hand knuckles
			float cheek = exp(-dot((vec3(abs(p.x), p.y, p.z) - vec3(0.055, 2.345, 0.115)) / vec3(0.032, 0.025, 0.030),
			                       (vec3(abs(p.x), p.y, p.z) - vec3(0.055, 2.345, 0.115)) / vec3(0.032, 0.025, 0.030)));
			float nose = exp(-dot((p - vec3(0.0, 2.340, 0.158)) / vec3(0.020, 0.024, 0.022),
			                      (p - vec3(0.0, 2.340, 0.158)) / vec3(0.020, 0.024, 0.022)));
			float ear = exp(-dot((vec3(abs(p.x), p.y, p.z) - vec3(0.128, 2.368, -0.015)) / vec3(0.025, 0.038, 0.026),
			                     (vec3(abs(p.x), p.y, p.z) - vec3(0.128, 2.368, -0.015)) / vec3(0.025, 0.038, 0.026)));
			float knuck = exp(-pow((p.y - 1.09) / 0.035, 2.0)) * smoothstep(0.38, 0.46, abs(p.x));
			float flush = clamp(cheek * 0.35 + nose * 0.30 + ear * 0.28 + knuck * 0.22, 0.0, 0.45);
			sk = mix(sk, sk * vec3(1.16, 0.86, 0.84), flush);
			rough = mix(rough, 0.50, w_skin);
			clearcoat = mix(clearcoat, 0.05, w_skin);
		} else if (style == 2) {
			// Zombie: grey-green with purple bruises and darker veins
			float bruise = smoothstep(0.58, 0.78, fbm3(p + vec3(2.3, 1.1, 4.7), 10.0, fp));
			sk = mix(sk, sk * vec3(0.75, 0.55, 0.88), bruise * 0.45);
			float v_cell = worley_scale3(p * 24.0 + vec3(fbm3(p, 9.0, fp) * 1.2));
			float vein = smoothstep(0.12, 0.0, v_cell) * aa_filter(32.0, fp);
			sk = mix(sk, sk * vec3(0.55, 0.52, 0.62), vein * 0.45);
			rough = mix(rough, 0.58, w_skin);
			clearcoat = mix(clearcoat, 0.12, w_skin);
		}
		albedo = mix(albedo, sk, w_skin);
	}

	// 2. Cotton shirt / uniform / zombie shirt
	if (w_cloth > 0.01) {
		float fuzz = (fbm3(p, 32.0, fp) - 0.5) * 0.07;
		vec3 cl = albedo * (1.0 + fuzz);
		if (style == 2) {
			// Dirt & dried blood stains (irregular, 3..8 cm)
			float dirt = smoothstep(0.45, 0.75, fbm3(p + vec3(5.1, 2.7, 1.3), 14.0, fp));
			cl = mix(cl, cl * vec3(0.65, 0.62, 0.55), dirt * 0.45);
			float blood = smoothstep(0.62, 0.78, fbm3(p + vec3(8.4, 3.2, 6.9), 18.0, fp));
			cl = mix(cl, vec3(0.16, 0.03, 0.02), blood * 0.65);
		}
		albedo = mix(albedo, cl, w_cloth);
	}

	// 3. Denim trousers: white-blue thread mix + lighter wear on front thighs (0.85..1.10) & knees (0.40..0.60)
	if (w_hard > 0.01) {
		float aa = aa_filter(90.0, fp);
		vec2 uv = (abs(n.x) > abs(n.z)) ? p.zy : p.xy;
		float thread = sin((uv.x + uv.y) * 90.0 * 6.2831853) * 0.5 + 0.5;
		vec3 den = mix(albedo * 0.97, mix(albedo, vec3(0.75, 0.80, 0.86), 0.07), thread * aa);

		float front = smoothstep(0.0, 0.5, n.z);
		float knee_w = exp(-pow((p.y - 0.50) / 0.10, 2.0));
		float thigh_w = exp(-pow((p.y - 0.97) / 0.13, 2.0));
		float wear = front * clamp(knee_w * 0.7 + thigh_w * 0.5, 0.0, 1.0) * (0.65 + 0.35 * fbm3(p, 12.0, fp));
		den = mix(den, den * 1.24 + vec3(0.03, 0.04, 0.05), wear * 0.45);
		albedo = mix(albedo, den, w_hard);
	}

	// 4. Hair (DARKSKIN, y > 2.15): streaks of lighter & darker strands, glossier (rough 0.35)
	float w_hair = w_darkskin * step(2.15, p.y);
	if (w_hair > 0.01) {
		float ang = atan(p.x, p.z + 0.02);
		float streak = value_noise(vec2(ang * 42.0, p.y * 8.0)) - 0.5;
		albedo = mix(albedo, albedo * (1.0 + streak * 0.32), w_hair);
		rough = mix(rough, 0.35, w_hair);
	}

	// 5. Shoes (RUBBER, y < 0.5): polished leather (rough 0.30, clearcoat 0.40) with subtle creases
	float w_shoe = w_rubber * step(p.y, 0.5);
	if (w_shoe > 0.01) {
		float cr = smoothstep(0.55, 0.80, value_noise(vec2(p.z * 55.0, p.x * 12.0)));
		albedo = mix(albedo, albedo * (1.0 - 0.12 * cr), w_shoe);
		rough = mix(rough, 0.30 + 0.10 * cr, w_shoe);
		clearcoat = mix(clearcoat, 0.40, w_shoe);
	}
}

// The sailor's collar over his jumper, drawn per pixel: x = navy, y = white stripe. p: body space, face toward +z.
// A V in front down to the knot of the neckerchief, a square flap on the back.
vec2 navy_collar(vec3 p) {
	float ax = abs(p.x);
	float shoulder = p.z + 0.04;            // in front of or behind the shoulder line
	float edge;                             // distance inward from the collar's outer edge
	float inner = 1.0;                      // distance from its inner edge, where the V is open
	if (shoulder > 0.0) {
		float t = clamp((p.y - 1.80) / 0.32, 0.0, 1.0);
		edge = (mix(0.030, 0.200, t) - ax) * 0.88;
		edge = min(edge, p.y - 1.80);
		inner = (ax - mix(-0.045, 0.125, t)) * 0.88;
	} else {
		edge = min(0.200 - ax, p.y - 1.80);
	}
	float aa = max(fwidth(p.x) + fwidth(p.y), 0.0008);
	float on = smoothstep(-aa, aa, edge) * smoothstep(-aa, aa, inner);
	float stripe = smoothstep(0.012 - aa, 0.012 + aa, edge) * (1.0 - smoothstep(0.022 - aa, 0.022 + aa, edge));
	// The knot and the two ends of the neckerchief
	float knot = 0.0;
	if (p.z > 0.02) {
		float d = length(vec2(p.x, (p.y - 1.815) * 0.85)) - 0.026;
		vec2 q = vec2(ax - 0.012 - (1.80 - p.y) * 0.28, p.y - 1.745);
		d = min(d, max(abs(q.x) - 0.012, abs(q.y) - 0.060));
		knot = 1.0 - smoothstep(-aa, aa, d);
	}
	float navy = max(on * (1.0 - stripe), knot);
	return vec2(navy, on * stripe * (1.0 - knot));
}
