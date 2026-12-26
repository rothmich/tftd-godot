shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Aliens and vehicles from tools/blender/creatures: the colour is painted into the mesh, with the shade of the hollows in
// its alpha. This adds what is finer than the mesh: pores, scales, grain, scratches and the gloss of wet skin.
// CUSTOM0: cloth, hard (shell, painted armour), rubber, metal; CUSTOM1: glass, lamp, skin, wet (inside of a mouth, jelly);
// claw, tooth and bone are the rest.
uniform vec3 lamp_color = vec3(1.0, 0.75, 0.3);
uniform float lamp_power = 1.6;
uniform float gloss : hint_range(0.0, 1.0) = 0.5; // of the skin: 0 dry, 1 slimy
uniform float scale_size = 0.0;      // metres; 0: pores only
uniform float scale_depth = 0.5;
uniform float pore_size = 0.012;
uniform float pore_depth = 0.5;
uniform float shell_gloss : hint_range(0.0, 1.0) = 0.5; // of HARD
uniform float shell_bumps = 0.5;
uniform float skin_glow = 0.15;      // light that shines through
uniform vec3 rim_color : source_color = vec3(0.25, 0.60, 0.75);
uniform float rim_strength = 0.12;
uniform bool skinned_body = false;   // CUSTOM2 holds the rest position

instance uniform float lamp_glow = 1.0;
instance uniform float burnt = 0.0;
instance uniform vec3 skin_tint = vec3(1.0); // aquanauts: one mesh, several people; hair is in the share of claws
instance uniform vec3 hair_tint = vec3(1.0);
// A body opened on the autopsy table: what lies inside this ellipsoid (world space, its axes the world's) is cut away.
instance uniform vec4 cut_centre = vec4(0.0); // w 1: on
instance uniform vec4 cut_radii = vec4(1.0);
// Joints and the tail that go limp: the same as in unit_sculpt.gdshader.
instance uniform vec4 joint_at = vec4(0.0);
instance uniform vec4 joint_turn = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec4 tail_root = vec4(0.0);
instance uniform vec4 tail_dir = vec4(0.0, 0.0, 1.0, 0.0);
instance uniform vec3 tail_axis = vec3(1.0, 0.0, 0.0);
instance uniform vec2 tail_bend = vec2(0.0);
// On separate, unskinned limbs the unused hand_cut slot holds motion instead.
// The creature shader already uses all 16 per-instance slots.
#include "res://shaders/alien_reaction.gdshaderinc"
instance uniform vec3 part_offset = vec3(0.0);
// The rude gesture (tftd_unit_gesture.cpp): the body's hand gives way to a hand of its own. What hangs on the forearm
// (bone hand_to.w) and lies beyond the wrist (rest space: hand_cut.xyz) along hand_axis.xyz, less far than hand_axis.w
// and nearer the axis than hand_cut.w, is drawn into hand_to.xyz, the wrist as it is now, out of sight inside the cuff.
// The bone matters: a woman's hand at rest touches her thigh. Whatever touches a hidden point is not drawn either, or
// the skin that joins her glove to her hip would stretch up to the wrist. hand_cut.w 0: nothing hidden.
instance uniform vec4 hand_cut = vec4(0.0);
instance uniform vec4 hand_axis = vec4(0.0, -1.0, 0.0, 0.0);
instance uniform vec4 hand_to = vec4(0.0);

varying vec3 v_pos;
varying vec3 v_normal;
varying vec4 v_c0;
varying vec4 v_c1;
varying vec4 v_paint;
varying float v_hidden;

vec3 turn_by(vec4 q, vec3 v) {
	return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v);
}

float hash31(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

vec3 hash33(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

float noise3(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	vec3 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash31(i), hash31(i + vec3(1, 0, 0)), u.x), mix(hash31(i + vec3(0, 1, 0)), hash31(i + vec3(1, 1, 0)), u.x), u.y),
		mix(mix(hash31(i + vec3(0, 0, 1)), hash31(i + vec3(1, 0, 1)), u.x), mix(hash31(i + vec3(0, 1, 1)), hash31(i + vec3(1, 1, 1)), u.x), u.y), u.z);
}

float complexion_noise(vec3 p) { return noise3(p); }
#include "res://shaders/human_face.gdshaderinc"

#include "res://shaders/triscene.gdshaderinc"

void vertex() {
	v_pos = skinned_body ? CUSTOM2.xyz : VERTEX + part_offset;
	v_normal = NORMAL;
	if (abs(face_state.x) > 0.0 && skinned_body) {
		float fscale = abs(face_state.x);
		float w_brow_skin = clamp(CUSTOM1.b + max(0.0, 1.0 - dot(CUSTOM0, vec4(1.0)) - dot(CUSTOM1, vec4(1.0))) * step(0.10, -v_pos.z / fscale) * (1.0 - step(2.50, v_pos.y / fscale)), 0.0, 1.0);
		// Model space has Z negated relative to sculpt space (+Z forward), so negate Z back after face_pose!
		VERTEX += face_pose(v_pos * vec3(1., 1., -1.) / fscale, normalize(v_normal) * vec3(1., 1., -1.), w_brow_skin) * vec3(fscale, fscale, -fscale);
	}
	v_hidden = 0.0;
	if (skinned_body && hand_cut.w > 0.0) {
		vec3 r = CUSTOM2.xyz - hand_cut.xyz;
		float along = dot(r, hand_axis.xyz);
		uint bone = uint(hand_to.w);
		float fore = dot(vec4(equal(BONE_INDICES, uvec4(bone))), BONE_WEIGHTS);
		if (fore > 0.5 && along > 0.0 && along < hand_axis.w && length(r - hand_axis.xyz * along) < hand_cut.w) {
			VERTEX = hand_to.xyz;
			v_hidden = 1.0;
		}
	}
	// Lobsterman upper arms share the shell mesh. Pivot the two pincers
	// independently at their sockets and allow the long feelers to whip.
	// Negative hand_to.w is only used on this unskinned torso during death.
	if (!skinned_body && hand_to.w < 0.0) {
		float side = CUSTOM2.x > CUSTOM2.y ? -1. : 1.;
		float angle = dot(CUSTOM2.xy,vec2(hand_to.x,-hand_to.y));
		float flex = hand_to.z * CUSTOM2.z * CUSTOM2.z;
		vec4 rot = vec4(0.,0.,sin(.5*angle),cos(.5*angle));
		vec3 pivot = vec3(.52*side,1.84,0.) - part_offset;
		VERTEX = pivot + turn_by(rot,VERTEX-pivot);
		NORMAL = turn_by(rot,NORMAL);
		VERTEX.z += flex;
	}
	if (!skinned_body) {
		if (hand_cut.w < -0.5) {
			triscene_pose(VERTEX, NORMAL, v_pos, part_offset, hand_cut);
		} else {
			VERTEX = react_limb(VERTEX, v_pos, part_offset, hand_cut);
		}
	}
	if (joint_at.w != 0.0) {
		float k = smoothstep(-1.0, 1.0, (VERTEX.y - joint_at.y) / joint_at.w);
		vec4 q = normalize(mix(vec4(0.0, 0.0, 0.0, 1.0), joint_turn * (joint_turn.w < 0.0 ? -1.0 : 1.0), k));
		VERTEX = joint_at.xyz + turn_by(q, VERTEX - joint_at.xyz);
		NORMAL = turn_by(q, NORMAL);
	}
	if (tail_root.w > 0.0) {
		vec3 r = VERTEX - tail_root.xyz;
		float s = dot(r, tail_dir.xyz);
		vec3 off = r - tail_dir.xyz * s;
		if (s > 0.0 && length(off) < tail_dir.w) {
			float u = s / tail_root.w;
			vec3 at = vec3(0.0);
			for (int i = 0; i < 8; i++) {
				float k = (float(i) + 0.5) / 8.0 * u;
				float a = tail_bend.x * smoothstep(0.0, 0.4, k) + tail_bend.y * smoothstep(0.3, 1.0, k);
				at += turn_by(vec4(tail_axis * sin(a * 0.5), cos(a * 0.5)), tail_dir.xyz) * (s / 8.0);
			}
			float a = tail_bend.x * smoothstep(0.0, 0.4, u) + tail_bend.y * smoothstep(0.3, 1.0, u);
			vec4 q = vec4(tail_axis * sin(a * 0.5), cos(a * 0.5));
			VERTEX = tail_root.xyz + at + turn_by(q, off);
			NORMAL = turn_by(q, NORMAL);
		}
	}
	v_c0 = CUSTOM0;
	v_c1 = CUSTOM1;
	v_paint = COLOR;
}

// 0 in the grooves between cells, 1 on their backs
float cells3(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	float a = 8.0, b = 8.0;
	for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
		vec3 g = vec3(float(x), float(y), float(z));
		vec3 r = g + hash33(i + g) * 0.7 + 0.15 - f;
		float d = dot(r, r);
		if (d < a) { b = a; a = d; } else if (d < b) { b = d; }
	}
	return smoothstep(0.0, 0.35, sqrt(b) - sqrt(a));
}

// Fades a pattern out before it gets finer than the pixels.
float seen(float size, float fp) {
	return 1.0 - smoothstep(0.25, 0.8, fp / size);
}

// Height of the fine relief in metres; w: skin, hard, metal, cloth
float relief(vec3 p, vec4 w, float fp) {
	float h = 0.0;
	if (w.x > 0.01) {
		float s = seen(pore_size, fp);
		if (s > 0.0) h += w.x * s * pore_depth * pore_size * 0.22 * (cells3(p / pore_size) + noise3(p / pore_size * 0.37) * 1.5);
		if (scale_size > 0.0) {
			float big = seen(scale_size, fp);
			if (big > 0.0) h += w.x * big * scale_depth * scale_size * 0.16 * cells3(p / scale_size);
		}
	}
	if (w.y > 0.01) h += w.y * shell_bumps * seen(0.02, fp) * 0.0022 * (noise3(p * 48.0) + 0.5 * noise3(p * 130.0));
	if (w.z > 0.01) h += w.z * seen(0.012, fp) * 0.0006 * (noise3(p * vec3(60.0, 240.0, 60.0)) + noise3(p * 25.0));
	if (w.w > 0.01) h += w.w * seen(0.009, fp) * 0.0006 * sin(p.x * 700.0 + p.z * 500.0) * sin(p.y * 700.0);
	return h;
}

// All 16 instance slots are occupied. A negative cut_radii.w carries
// the host's infection front, independent of the xyz visibility cut.
void fragment() {
	float wound = 0.0;
	if (cut_radii.w < 0.0) {
		vec3 delta = v_pos - vec3(.09,1.83,-.13);
		float veins = noise3(v_pos*10.0) + .45*noise3(v_pos*26.0);
		float edge = length(delta*vec3(1.48,1.,1.1)) + veins*.24 + cut_radii.w*2.65;
		if (edge < -.07) discard;
		wound = 1.0 - smoothstep(.04,.34,abs(edge));
	}
	if (v_hidden > 0.0) discard; // the body's hand while the rude one stands in for it
	if (cut_centre.w > 0.5) {
		vec3 cq = ((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz - cut_centre.xyz) / cut_radii.xyz;
		if (dot(cq, cq) < 1.0) discard;
	}
	// At an outline the values are carried on beyond the triangle, below 0 or above 1: that glitters.
	vec4 c0 = clamp(v_c0, 0.0, 1.0), c1 = clamp(v_c1, 0.0, 1.0), paint = clamp(v_paint, 0.0, 1.0);
	float w_cloth = c0.r, w_hard = c0.g, w_rubber = c0.b, w_metal = c0.a;
	float w_glass = c1.r, w_lamp = c1.g, w_skin = c1.b, w_wet = c1.a;
	float w_claw = max(0.0, 1.0 - (w_cloth + w_hard + w_rubber + w_metal + w_glass + w_lamp + w_skin + w_wet));

	vec3 n0 = v_normal / max(length(v_normal), 1e-4);
	float fp = max(length(fwidth(v_pos)), 1e-4);
	vec4 w = vec4(w_skin + w_wet * 0.4, w_hard, w_metal, w_cloth + w_rubber * 0.5);
	float h0 = relief(v_pos, w, fp);
	if (fp < 0.02) {
		float e = max(fp, 0.0008);
		vec3 g = vec3(relief(v_pos + vec3(e, 0, 0), w, fp), relief(v_pos + vec3(0, e, 0), w, fp), relief(v_pos + vec3(0, 0, e), w, fp));
		g = (g - h0) / e;
		g -= n0 * dot(g, n0);
		g *= min(1.0, 0.55 / max(length(g), 1e-4));
		NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(g, 0.0)).xyz);
		float away = dot(NORMAL, VIEW); // relief must not turn the surface from the eye: that glitters at the outline
		if (away < 0.08) NORMAL = normalize(NORMAL + VIEW * (0.08 - away));
	}

	vec3 albedo = paint.rgb * paint.rgb; // stored as square roots
	float hair_mask = w_claw;
	if (abs(face_state.x) > 0.0 && skinned_body) {
		// On dark-haired aquanauts (hair_tint << 1), blend vertex-painted hair transitions cleanly on scalp & brows so pale vertex edges don't halo
		float fscale = abs(face_state.x);
		float head_region = step(2.24, v_pos.y / fscale);
		float brow_band = step(2.43, v_pos.y / fscale) * (1.0 - step(2.495, v_pos.y / fscale)) * step(0.06, -v_pos.z / fscale);
		float dark_hair = 1.0 - clamp(dot(hair_tint, vec3(0.333)) * 2.5, 0.0, 1.0);
		float clean_claw = mix(smoothstep(0.04, 0.35, w_claw), smoothstep(0.02, 0.25, w_claw) * 0.88, brow_band);
		hair_mask = mix(w_claw, clean_claw, head_region * dark_hair);
	}
	albedo *= mix(vec3(1.0), skin_tint, w_skin) * mix(vec3(1.0), hair_tint, hair_mask);
	float ao = paint.a;
	float tone = noise3(v_pos * 21.0) * 0.6 + noise3(v_pos * 55.0 + 7.0) * 0.4;
	albedo *= mix(1.0, mix(0.86, 1.14, tone), w_skin + w_hard * 0.6 + w_cloth * 0.5);
	if (scale_size > 0.0) albedo *= mix(1.0, mix(0.80, 1.06, cells3(v_pos / scale_size)), w_skin * scale_depth * seen(scale_size, fp));
	float scuff = smoothstep(0.62, 0.85, noise3(v_pos * vec3(30.0, 95.0, 30.0))) * smoothstep(0.45, 0.7, noise3(v_pos * 7.0));
	albedo = mix(albedo, albedo * 1.35 + 0.02, scuff * w_metal * 0.5);
	albedo *= mix(0.55, 1.0, ao);

	float patchy = mix(0.75, 1.25, noise3(v_pos * 9.0 + 3.0)); // some places are wetter than others
	float rough = w_cloth * 0.85 + w_hard * mix(0.62, 0.26, shell_gloss) * patchy + w_rubber * 0.72 + w_metal * (0.36 + 0.2 * tone)
		+ w_glass * 0.06 + w_lamp * 0.2 + w_skin * mix(0.72, 0.34, gloss) * patchy + w_wet * 0.18 + w_claw * (hair_tint == vec3(1.0) ? 0.38 : 0.62);
	float metal = w_metal * 0.65;
	float coat = w_glass + w_skin * gloss * 0.45 + w_wet * 0.7 + w_hard * shell_gloss * 0.35;
	if (abs(face_state.x) > 0.0 && skinned_body) {
		float fscale = abs(face_state.x);
		vec3 fp_pos = v_pos * vec3(1., 1., -1.) / fscale;
		human_skin(fp_pos, w_skin, fp / fscale, albedo, rough, coat);
		human_face(fp_pos, n0 * vec3(1., 1., -1.), w_skin, w_glass, 1.0,
			vec3(.60, .38, .28) * skin_tint, hair_tint, fp / fscale, albedo, rough, coat);
	}
	if (burnt > 0.0) {
		// Anchor expanding scorch patches in rest space so they follow the turret.
		vec3 hull_p = v_pos;
		float chips = noise3(hull_p * 51.0);
		float scars = noise3(hull_p*3.6)*.72 + noise3(hull_p*11.0)*.20 + chips*.08;
		float edge = scars + burnt*.62;
		float soot = smoothstep(.72,.92,edge)*smoothstep(.0,.21,burnt);
		float scrape = smoothstep(.64,.75,edge)*(1.-soot)*smoothstep(.44,.69,chips)*smoothstep(.0,.18,burnt);
		albedo = mix(albedo,vec3(.32,.215,.131),scrape);
		albedo = mix(albedo,vec3(.012,.011,.010)*( .62+chips ),soot*.97);
		rough = mix(rough, 0.95, soot);
		coat *= 1.0 - soot;
		metal *= 1.0 - soot;
	}
	ALBEDO = mix(albedo,vec3(.145,.009,.024),wound*.92);
	AO = ao;
	AO_LIGHT_AFFECT = 0.45;
	ROUGHNESS = clamp(rough, 0.05, 0.95);
	METALLIC = clamp(metal, 0.0, 1.0);
	SPECULAR = mix(0.5, 0.32, abs(face_state.x) > 0.0 ? w_skin : 0.0);
	CLEARCOAT = clamp(coat, 0.0, 1.0) * ao;
	CLEARCOAT_ROUGHNESS = mix(0.30, 0.10, gloss);
	SSS_STRENGTH = (w_skin + w_wet) * 0.35;
	BACKLIGHT = albedo * (w_skin + w_wet) * skin_glow * (1.0 - burnt);
	// Fade the artificial rim before the silhouette. Spread grazing highlights
	// over the surface instead of concentrating them in a one-pixel line.
	float facing = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float edge_fade = smoothstep(0.0, 0.35, facing);
	ROUGHNESS = mix(max(ROUGHNESS, 0.54), ROUGHNESS, edge_fade);
	CLEARCOAT *= edge_fade;
	float fresnel = pow(1.0 - facing, 3.2) * (0.42 * edge_fade);
	EMISSION = rim_color * (fresnel * rim_strength * ao) + lamp_color * (w_lamp * lamp_power * lamp_glow * (1.0 - burnt));
}
