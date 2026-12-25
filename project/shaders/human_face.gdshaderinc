// Coordinates are the standing human mesh in its rest pose, looking along +Z.
// x = +model scale for male, -model scale for female (0 disables);
// y = expression (-1..0 smile, 0..0.7 focus, 0.7..1.0 alarm, >1.0 pain, <-1.5 dead/still);
// z = phase/seed (0..1); w = gaze down (near work).
uniform vec4 face_state = vec4(0.0);

float face_lip_seam(float x, float fem) {
	float u = clamp(x / .042, 0., 1.);
	return mix(2.3190, 2.3238, fem) - mix(.0018, .0030, fem) * u * u;
}

float face_blink_amount(float t, float seed, float pain, bool still) {
	if (still) return 1.0;
	float cycle = mod(t, 3.1 + seed * 2.3);
	float b = smoothstep(.0, .055, cycle) * (1. - smoothstep(.075, .175, cycle));
	return max(b, pain * .88);
}

// Move the eyelids, brows, cheeks, lip corners and hinged lower jaw in rest-space
// regions, keeping the same weights when the body changes pose or detail level.
vec3 face_pose(vec3 p, vec3 n, float weight) {
	if (weight < .01 || p.z < .035 || p.y < 2.15 || p.y > 2.54 || abs(p.x) > .136 || abs(face_state.x) < .001) return vec3(0.);
	float fem = float(face_state.x < 0.0);
	bool still = face_state.y < -1.5;
	float seed = face_state.z;
	float t = still ? 0.0 : TIME + seed * 41.0;
	float mood = still ? 0.0 : face_state.y;
	float stress = clamp(mood, 0., 1.);
	float pain = smoothstep(.88, 1.22, mood);
	float alarm = smoothstep(.64, .88, mood) * (1. - pain);
	float smile = max(0., -mood) * (.82 + .18 * sin(t * 1.9));
	float blink = face_blink_amount(t, seed, pain, still);
	float x = abs(p.x);
	vec3 disp = vec3(0.0);

	// 1. Physical eyelid closure & wide-eyed / squint aperture on the actual eyelid geometry
	float eye_cx = mix(.0510, .0524, fem);
	float eye_cy = mix(2.4291, 2.4307, fem);
	float dx = (x - eye_cx) / .0225;
	if (abs(dx) < 1.18 && p.y > eye_cy - .017 && p.y < eye_cy + .022 && p.z > .105) {
		float arch = sqrt(max(0., 1. - min(1., dx * dx)));
		float lid_z = smoothstep(.108, .121, p.z);
		float rest_top = eye_cy + mix(.0055, .0078, fem) * arch;
		float rest_low = eye_cy - mix(.0088, .0076, fem) * arch;
		float open_shift = (.0026 * alarm - .0024 * stress - .0016 * smile) * arch;
		// Meet cleanly at the lower lid rim during a blink/wince so no cornea gap remains
		float want_top = mix(rest_top + open_shift, rest_low - .0012 * arch, blink);
		float want_low = mix(rest_low + (.0018 * smile + .0014 * stress + .0020 * pain) * arch, rest_low + .0018 * arch, blink);
		// Upper lid skin pulls down over the cornea (+Z bulge so it clears the eyeball sphere at z ~ 0.130)
		float up_w = smoothstep(eye_cy - .0015, eye_cy + .0030, p.y) * (1. - smoothstep(eye_cy + .013, eye_cy + .022, p.y));
		// Lower lid rises on smile, squint, or wince
		float lo_w = (1. - smoothstep(eye_cy - .0025, eye_cy + .001, p.y)) * smoothstep(eye_cy - .016, eye_cy - .0065, p.y);
		float dy_lid = up_w * (want_top - rest_top) + lo_w * (want_low - rest_low);
		float cover = up_w * blink * arch;
		disp.y += dy_lid * lid_z;
		disp.z += (.0052 * cover) * lid_z;
	}

	// 2. Inner/outer brow muscles (corrugator furrow + frontalis raise)
	if (!still && p.y > 2.435 && p.y < 2.525 && p.z > .085) {
		float b_front = smoothstep(.090, .125, p.z);
		vec2 bi = (vec2(x, p.y) - vec2(.026, 2.464)) / vec2(.030, .021);
		vec2 bo = (vec2(x, p.y) - vec2(.066, 2.462)) / vec2(.028, .019);
		float wi = exp(-dot(bi, bi));
		float wo = exp(-dot(bo, bo));
		float micro = .0010 * sin(t * 1.35 + sign(p.x) * .7);
		disp.y += (wi * (.011 * alarm - .0065 * stress - .0045 * pain + .0025 * smile + micro)
		         + wo * (.006 * alarm + .0030 * smile - .0020 * stress + .0010 * pain)) * b_front;
		disp.x -= sign(p.x) * wi * (.0035 * stress + .0045 * pain) * b_front;
		disp.z += wi * (.0018 * stress + .0020 * pain) * b_front;
	}

	// 3. Hinged jaw & mouth parting (alarm gasp / pain grimace) using normal+height lip split
	float open_amt = still ? 0.0 : clamp(.55 * alarm + .95 * pain, 0., 1.);
	float sy = face_lip_seam(x, fem);
	float jaw_w = 0.0;
	if (open_amt > .001 && p.y < 2.39 && p.y > 2.15 && p.z > .035) {
		// Inside the mouth or right at the touching lip seam (z up to ~0.156), normal.y separates lower (+1) from upper (-1)
		bool in_cavity = p.z < .1515 && p.z > .040 && p.y > 2.275 && p.y < 2.352 && x < .046 && n.z < -.05;
		bool at_seam = abs(p.y - sy) < .0045 && x < .043 && p.z > .120 && p.z < .1585;
		if (in_cavity || at_seam) {
			float s = n.y + (sy - p.y) * (in_cavity ? 24.0 : 85.0);
			jaw_w = smoothstep(-.10, .10, s) * smoothstep(.038, .065, p.z);
		} else {
			float half_band = .0008 + .034 * smoothstep(.038, .085, x);
			jaw_w = smoothstep(sy + half_band, sy - half_band, p.y) * smoothstep(.01, .08, p.z) * smoothstep(2.15, 2.23, p.y);
		}
		if (jaw_w > .001) {
			// Hinge around the jaw condyle (0, 2.385, 0.005): swings chin and lower lip cleanly down (-Y) and slightly back (-Z)
			float ang = (.055 * alarm + .095 * pain) * jaw_w;
			vec3 piv = vec3(0.0, 2.385, 0.005);
			vec3 r = p - piv;
			float ca = cos(ang), sa = sin(ang);
			disp += vec3(0.0, r.y * (ca - 1.0) - r.z * sa, r.y * sa + r.z * (ca - 1.0));
		}
		// Upper lip curls up slightly in pain grimace / alarm gasp to expose upper teeth
		float ulip = smoothstep(sy - .002, sy + .003, p.y) * (1. - smoothstep(sy + .011, sy + .020, p.y))
		           * (1. - smoothstep(.020, .042, x)) * smoothstep(.130, .152, p.z) * (1. - jaw_w);
		disp.y += ulip * (.0020 * alarm + .0042 * pain);
	}

	// 4. Lip corners, cheeks & grimace stretch
	if (!still) {
		float front = smoothstep(.065, .120, p.z);
		vec2 c = (vec2(x, p.y) - vec2(.041, sy)) / vec2(.026, .022);
		vec2 cheek = (vec2(x, p.y) - vec2(.068, 2.356)) / vec2(.040, .035);
		float corner = exp(-dot(c, c));
		float raise = exp(-dot(cheek, cheek));
		disp.x += sign(p.x) * corner * (.0065 * smile + .0045 * pain - .0018 * alarm) * front;
		disp.y += (corner * (.0125 * smile - .0030 * stress - .0025 * pain) + raise * (.0065 * smile + .0038 * pain)) * front;
		disp.z += (raise * .0032 * smile - corner * .0022 * smile) * front;
	}

	return disp * weight;
}

float face_band(float d, float width, float aa) {
	return 1.0 - smoothstep(width - aa, width + aa, abs(d));
}

//Rest-space pigment stays attached to the animated mesh. Fade each band
// before its features become smaller than a pixel in tactical views.
void human_skin(vec3 p, float weight, float fp, inout vec3 colour,
		inout float rough, inout float coat) {
	if (weight < .005) return;
	// Match natural skin warmth so studio/portrait lights don't blow out pale complexions
	float lum = dot(colour, vec3(.333));
	float light_skin = smoothstep(.13, .52, lum);
	vec3 tone = mix(vec3(1.03, .97, .93), vec3(.76, .61, .54), light_skin);
	float red = 0.;
	float oil = 0.;
	if (p.y > 2.21) {
		vec2 xy = vec2(abs(p.x), p.y);
		vec2 cheek = (xy - vec2(.072, 2.368)) / vec2(.045, .035);
		vec2 nose = (xy - vec2(0., 2.376)) / vec2(.024, .030);
		float front = smoothstep(.04, .115, p.z);
		float tip = exp(-dot(nose, nose));
		red = front * (.95 * exp(-dot(cheek, cheek)) + .68 * tip);
		red += .56 * smoothstep(.123, .15, xy.x);
		oil = front * (tip + .45 * smoothstep(2.46, 2.50, p.y));
	}
	float variation = 0.;
	float pores = 0.;
	if (fp < .027) {
		float patch = complexion_noise(p * 19.) - .5;
		float grain = (complexion_noise(p * 87.) - .5) * (1. - smoothstep(.003, .009, fp));
		red += (.55 * patch + .38 * grain) * (1. - smoothstep(.009, .027, fp));
		variation = (.14 * patch + .11 * grain) * (1. - smoothstep(.009, .027, fp));
		if (fp < .0032) {
			pores = (complexion_noise(p * 386.) - .5) * (1. - smoothstep(.001, .0032, fp));
			variation += .16 * pores - .20 * smoothstep(.23, .46, pores);
		}
	}
	tone *= (1. + variation) * (vec3(1.) + vec3(.062, -.118, -.104) * red);
	colour *= mix(vec3(1.), tone, weight);
	rough = mix(rough, .62 - .11 * oil + .14 * pores + .32 * variation, weight);
	coat *= 1. - .94 * weight;
}

void human_face(vec3 p, vec3 n, float skin_weight, float eyeball, float baked_brows,
		vec3 complexion, vec3 hair, float aa, inout vec3 pigment, inout float gloss_rough, inout float shine) {
	if (p.y < 2.25 || p.y > 2.52 || abs(p.x) > .118 || p.z < .042 || aa > .038 || abs(face_state.x) < .001) return;
	float fem = float(face_state.x < 0.0);
	bool still = face_state.y < -1.5;
	float seed = face_state.z;
	float t = still ? 0.0 : TIME + 41.0 * seed;
	float mood = still ? 0.0 : face_state.y;
	float stress = clamp(mood, 0., 1.);
	float smile = max(0., -mood) * (.86 + .14 * sin(t * 1.9));
	float pain = smoothstep(.88, 1.22, mood);
	float alarm = smoothstep(.64, .88, mood) * (1. - pain);
	float blink = face_blink_amount(t, seed, pain, still);
	float detail = 1. - smoothstep(.008, .038, aa);
	float x = abs(p.x);
	float edge = clamp(aa * .45, .00055, .010);

	float eye_cx = mix(.0510, .0524, fem);
	float eye_cy = mix(2.4291, 2.4307, fem);
	float dx = (x - eye_cx) / .0215;
	float arch_eye = sqrt(max(0., 1. - min(1., dx * dx)));
	float socket = length((vec2(x, p.y) - vec2(eye_cx, eye_cy)) / vec2(.038, .021));

	// 1. Mouth interior: shade deep cavity dark crimson and paint enamel upper teeth right behind parted lips.
	// Outer face skin faces forward (n.z > +0.3); inner mouth walls face strictly backward (n.z < -0.10).
	bool in_cavity = p.z < .1510 && p.z > .042 && p.y > 2.275 && p.y < 2.352 && x < .044 && n.z < -.10;
	if (in_cavity && skin_weight > .1) {
		float sy_c = face_lip_seam(x, fem);
		float is_lower = smoothstep(-.12, .12, n.y + (sy_c - p.y) * 24.0);
		// Upper teeth sit along the upper inner wall (z ~ 0.140..0.150, y ~ sy_c to sy_c + 6mm);
		// the lower mouth floor and throat remain deep dark crimson so the open mouth reads with clear 3D depth!
		float front_arch = smoothstep(.134, .145, p.z) * (1. - smoothstep(.024, .031, x));
		float up_tooth_band = smoothstep(sy_c - .0005, sy_c + .0010, p.y) * (1. - smoothstep(sy_c + .0052, sy_c + .0076, p.y)) * (1. - is_lower);
		float tooth_mask = up_tooth_band * front_arch;
		float groove = 1. - .38 * clamp(pow(abs(sin(x * 410.0)), 10.0), 0.0, 1.0);
		float depth_ao = smoothstep(.110, .149, p.z);
		vec3 gum_col = vec3(.028, .004, .005) * (.25 + .75 * depth_ao);
		vec3 tooth_col = vec3(.86, .83, .77) * groove * (.68 + .32 * depth_ao);
		vec3 cav_col = mix(gum_col, tooth_col, tooth_mask);
		pigment = mix(pigment, cav_col, skin_weight * detail);
		gloss_rough = mix(gloss_rough, mix(.55, .16, tooth_mask), skin_weight * detail);
		shine = mix(shine, .34 * tooth_mask, skin_weight * detail);
		return;
	}

	if (p.z < .075) return;

	vec3 skin_col = pigment;
	// Subtle warm orbital shadow (no muddy cyan ring) + upper lid crease & lash line
	float shade = exp(-socket * socket) * (1. - smoothstep(.118, .134, p.z) * .35);
	skin_col *= 1. - shade * vec3(.14, .21, .23);

	// Dynamic expression creases: glabellar frown lines (between brows) & nasolabial smile/grimace folds
	float frown = clamp(stress * .7 + pain, 0., 1.);
	if (frown > .02 && p.y > 2.435 && p.y < 2.485 && x < .024) {
		float furrow = exp(-pow((x - .0095) / .0032, 2.0)) * exp(-pow((p.y - 2.456) / .014, 2.0));
		skin_col *= 1. - furrow * frown * vec3(.15, .20, .20);
	}
	float fold_amt = clamp(smile * .85 + pain * .75, 0., 1.);
	if (fold_amt > .02 && p.y > 2.305 && p.y < 2.375 && x > .022 && x < .065) {
		// Diagonal line from nostril wing (0.024, 2.362) past mouth corner (0.050, 2.312)
		float fold_x = .024 + (2.362 - p.y) * .52;
		float fold = exp(-pow((x - fold_x) / .0042, 2.0)) * smoothstep(2.305, 2.325, p.y) * (1. - smoothstep(2.355, 2.375, p.y));
		skin_col *= 1. - fold * fold_amt * vec3(.12, .17, .18);
	}

	// 2. Eyebrows (only when mesh doesn't already have CLAW baked brows, i.e. baked_brows < 0.5)
	if (baked_brows < 0.5) {
		float arch = clamp((x - .017) / .070, 0., 1.);
		// Rest brow tracks mesh geometry smoothly; deformation is handled by face_pose()
		float brow_y = mix(2.460, 2.463, fem) + .0085 * sin(arch * 2.75) - .0025 * arch * arch;
		float half_w = mix(.0052, .0038, fem) * (1. - .48 * arch * arch);
		float hairs = .84 + .16 * sin(p.x * 820.0 + p.y * 420.0);
		float brow = face_band(p.y - brow_y, half_w, edge * 1.15) * hairs;
		brow *= smoothstep(.015, .026, x) * (1. - smoothstep(.072, .088, x)) * smoothstep(.10, .122, p.z);
		// Natural brow shade relative to hair & skin (dark enough to read clearly on blondes too)
		vec3 brow_col = clamp(hair * mix(.55, .62, fem), vec3(.020, .014, .011), complexion * .42);
		skin_col = mix(skin_col, brow_col, brow * mix(.88, .82, fem));
	}

	// 3. Eyelash rim & upper lid fold on surrounding eyelid skin
	float mesh_low = eye_cy - mix(.0088, .0076, fem) * arch_eye;
	float mesh_top = eye_cy + mix(.0055, .0078, fem) * arch_eye;
	float lash = face_band(p.y - mesh_top, mix(.0014, .0018, fem), edge) * (1. - smoothstep(.78, 1.12, abs(dx))) * smoothstep(.116, .124, p.z);
	float crease_y = mesh_top + mix(.0038, .0045, fem) * (.65 + .35 * arch_eye);
	float crease = face_band(p.y - crease_y, .0009, edge * 1.2) * (1. - smoothstep(.72, 1.08, abs(dx))) * (1. - blink * .5) * smoothstep(.116, .126, p.z);
	float low_lash = face_band(p.y - mesh_low, .0011, edge) * (1. - smoothstep(.75, 1.08, abs(dx))) * smoothstep(.116, .124, p.z);
	// Soft closed-eye seam line along the lower lid margin when blinking or wincing
	float closed_line = face_band(p.y - (mesh_low + .0012), .0013, edge) * (1. - smoothstep(.78, 1.10, abs(dx))) * blink * smoothstep(.116, .125, p.z);
	skin_col *= 1. - .52 * lash - .25 * crease - .18 * low_lash - .38 * closed_line;

	// 4. Anatomically aligned upper & lower lips with vermilion tone, Cupid's bow, and lip gloss
	float sy = face_lip_seam(x, fem);
	float u = clamp(x / .043, 0., 1.);
	float bow = (1. - smoothstep(.0, .022, x)) * (.0024 * exp(-pow((x - .0095) / .0065, 2.0)) - .0010 * exp(-pow(x / .0045, 2.0)));
	float up_thick = mix(.0078, .0088, fem) * sqrt(max(0., 1. - u * u)) + bow;
	float lo_thick = mix(.0105, .0112, fem) * (1. - u * u * (.85 + .15 * u));
	float lip_front = smoothstep(.126, .144, p.z) * (1. - smoothstep(.038, .045, x));
	float in_up = smoothstep(sy - edge, sy + edge, p.y) * (1. - smoothstep(sy + up_thick - edge * 1.5, sy + up_thick + edge * 1.5, p.y));
	float in_lo = (1. - smoothstep(sy - edge, sy + edge, p.y)) * smoothstep(sy - lo_thick - edge * 1.5, sy - lo_thick + edge * 1.5, p.y);
	float lip_mask = clamp(in_up + in_lo, 0., 1.) * lip_front;
	if (lip_mask > .005) {
		// Upper lip angles downward (slightly darker), lower lip catches top light with a soft sheen
		vec3 vermilion = mix(vec3(.84, .49, .47), vec3(.78, .41, .44), fem);
		float shade_up = mix(1.0, .85, in_up);
		float pill = in_lo * exp(-pow((p.y - (sy - lo_thick * .42)) / (.0032), 2.0)) * (1. - u * u);
		vec3 lip_target = skin_col * vermilion * shade_up + vec3(.042, .028, .026) * pill;
		skin_col = mix(skin_col, lip_target, lip_mask * mix(.72, .80, fem));
		gloss_rough = mix(gloss_rough, mix(.42, .32, fem), lip_mask * skin_weight * detail);
		shine = mix(shine, mix(.12, .22, fem), lip_mask * skin_weight * detail);
	}
	// Fade out the closed-lip dark seam when the mouth physically opens so it doesn't paint a black rim on parted lips
	float open_fade = 1. - clamp(.65 * alarm + .95 * pain, 0., .85);
	float seam = face_band(p.y - sy, .0010, edge) * (1. - smoothstep(.034, .044, x)) * smoothstep(.130, .148, p.z) * open_fade;
	skin_col *= 1. - seam * .60;

	pigment = mix(pigment, skin_col, skin_weight * detail);

	// 5. Realistic eyeball: clean bright sclera with soft top-lid AO, crisp limbal ring, fibrous iris, pupil & dual catchlight
	// p.z < .138 excludes tourist sunglasses lenses (z ~ 0.16..0.17) while covering the eyeball surface (z <= 0.130)
	if (eyeball > .001 && socket < 1.25 && p.z < .138) {
		float beat = t * (.58 + .18 * seed);
		float gaze_x = still ? 0.0 : mix(sin(floor(beat) * 7.83 + seed), sin((floor(beat) + 1.) * 7.83 + seed), smoothstep(.92, 1., fract(beat)));
		float gaze_y = still ? 0.0 : -.0032 * face_state.w + .0008 * alarm;
		// Place iris slightly higher so upper lid lightly grazes top of iris (natural alert gaze, not wide-eyed stare)
		vec2 iris_at = vec2(sign(p.x) * (eye_cx - .0004) + gaze_x * .0036, eye_cy + .0008 + gaze_y);
		vec2 delta = p.xy - iris_at;
		float r = length(delta);

		// Bright natural sclera with subtle warm inner-corner tint and top-lid shadow
		float lid_ao = smoothstep(mesh_top + .001, mesh_top - .0045, p.y) * (.72 + .28 * arch_eye);
		float orb_shade = .76 + .24 * clamp(1. - length((p.xy - vec2(sign(p.x) * eye_cx, eye_cy)) / vec2(.017, .012)), 0., 1.);
		vec3 sclera = vec3(.75, .73, .71) * orb_shade * (.58 + .42 * lid_ao);
		float corner_pink = smoothstep(.036, .029, x) * smoothstep(.115, .125, p.z);
		sclera = mix(sclera, vec3(.62, .34, .33), corner_pink * .45);

		// Iris palette varied by seed: deep ocean blue-teal, hazel-green, warm amber-brown
		vec3 c_blue = vec3(.072, .178, .238);
		vec3 c_green = vec3(.105, .182, .110);
		vec3 c_brown = vec3(.188, .100, .045);
		vec3 iris_base = seed < .5 ? mix(c_blue, c_green, seed * 2.0) : mix(c_green, c_brown, (seed - .5) * 2.0);
		float ang = atan(delta.y, delta.x);
		float fibers = .80 + .20 * sin(ang * 26.0 + sin(r * 900.0) * 1.4) * (.5 + .5 * sin(ang * 11.0 + 2.1));
		// Collarette brightening around pupil + caustic lower-iris bounce light
		float collarette = exp(-pow((r - .0038) / .0016, 2.0));
		float caustic = clamp(-delta.y / .0062, 0., 1.) * .35;
		vec3 iris = iris_base * fibers * (.85 + .45 * collarette + caustic) * (.68 + .32 * lid_ao);

		float r_iris = .0063;
		float r_pupil = clamp(.0024 - .0004 * alarm + .0003 * smile, .0018, .0030);
		float limbal = 1. - smoothstep(r_iris - edge, r_iris + edge, r);
		float inner_iris = 1. - smoothstep(r_iris - .0010 - edge, r_iris - .0010 + edge, r);
		float pupil = 1. - smoothstep(r_pupil - edge * .8, r_pupil + edge * .8, r);

		vec3 eye = sclera;
		eye = mix(eye, iris_base * .22, limbal);        // dark limbal ring
		eye = mix(eye, iris, inner_iris);               // rich iris stroma
		eye = mix(eye, vec3(.004, .004, .005), pupil);  // crisp black pupil

		// Primary crisp corneal catchlight + secondary soft fill reflection
		float spec1 = 1. - smoothstep(.00055, .00135 + edge * .6, length(delta - vec2(-.0019, .0021)));
		float spec2 = 1. - smoothstep(.00035, .00095 + edge * .6, length(delta - vec2(.0016, -.0018)));
		eye += (vec3(.92, .95, 1.0) * spec1 * .85 + vec3(.75, .85, .95) * spec2 * .28) * (1. - blink);

		// Darken eyeball behind descending eyelids so zero white slit leaks even at grazing angles
		vec3 closed_lid = complexion * vec3(.65, .52, .48) * (.70 + .30 * arch_eye);
		float open_vis = 1. - smoothstep(.45, .82, blink);
		pigment = mix(pigment, mix(closed_lid, eye, open_vis), eyeball);
		gloss_rough = mix(gloss_rough, mix(.62, .06, open_vis), eyeball);
		shine = mix(shine, .92 * open_vis, eyeball);
	}
}

