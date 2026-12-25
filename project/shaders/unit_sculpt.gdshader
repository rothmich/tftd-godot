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

uniform float skin_scales : hint_range(0.0, 1.0) = 0.0;
uniform float metal_wear : hint_range(0.0, 1.0) = 1.0; // 1: brushed and scratched, 0: stained
instance uniform float lamp_glow = 1.0;
instance uniform float burnt = 0.0; // 0..1: a wreck
// A joint within a part, for dying: what lies above it (w > 0) or below it (w < 0) turns by the quaternion joint_turn;
// |w| is half the height over which the bend is spread, 0: none.
instance uniform vec4 joint_at = vec4(0.0);
instance uniform vec4 joint_turn = vec4(0.0, 0.0, 0.0, 1.0);
// A limp tail within the torso: root and length (0: none), direction and radius, the axis it bends about, and the
// angles near its root and along the rest. The same sum as Tail::bent() in unit_rig.cpp.
instance uniform vec4 tail_root = vec4(0.0);
instance uniform vec4 tail_dir = vec4(0.0, 0.0, 1.0, 0.0);
instance uniform vec3 tail_axis = vec3(1.0, 0.0, 0.0);
instance uniform vec2 tail_bend = vec2(0.0);
// On separate, unskinned limbs the unused hand_cut slot holds motion instead.
// The creature shader already uses all 16 per-instance slots.
#include "res://shaders/alien_reaction.gdshaderinc"
instance uniform vec4 hand_cut = vec4(0.0);
instance uniform vec3 part_offset = vec3(0.0); // joint of this part, so that patterns run on over the joints

varying vec3 v_rest_pos;
varying vec3 v_body_pos;
varying vec3 v_rest_normal;
varying vec4 v_c0; // CLOTH, HARD, RUBBER, METAL
varying vec4 v_c1; // GLASS, LAMP, SKIN, DARKSKIN
varying float v_ao;
varying float v_arm; // people: 1 on the arms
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

float tri_cloth(vec3 p, vec3 b, float fp) {
	return cloth_detail(p.zy, fp) * b.x + cloth_detail(p.xz, fp) * b.y + cloth_detail(p.xy, fp) * b.z;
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

float value_noise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	vec3 u = f * f * (3.0 - 2.0 * f);

	float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
	float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash31(i + vec3(1.0, 1.0, 1.0));

	float nx00 = mix(n000, n100, u.x);
	float nx10 = mix(n010, n110, u.x);
	float nx01 = mix(n001, n101, u.x);
	float nx11 = mix(n011, n111, u.x);
	float nxy0 = mix(nx00, nx10, u.y);
	float nxy1 = mix(nx01, nx11, u.y);
	return mix(nxy0, nxy1, u.z);
}

// 3-octave 3D fBm, antialiased per octave by pixel footprint `fp`
float fbm3(vec3 p, float base_freq, float fp) {
	float sum = 0.0;
	float amp = 0.55;
	float wsum = 0.0;
	float freq = base_freq;
	for (int i = 0; i < 3; i++) {
		float aa = aa_filter(freq, fp);
		float n = mix(0.5, value_noise3(p * freq), aa);
		sum += n * amp;
		wsum += amp;
		freq *= 2.07;
		amp *= 0.5;
	}
	return sum / max(wsum, 1e-4);
}

// Rounded 3D Worley cell dome (0 at cell border, 1 at cell centre)
float worley_scale3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	float min_d2 = 8.0;
	for (int z = -1; z <= 1; z++) {
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				vec3 g = vec3(float(x), float(y), float(z));
				vec3 o = hash33(i + g) * 0.72 + 0.14;
				vec3 r = g + o - f;
				min_d2 = min(min_d2, dot(r, r));
			}
		}
	}
	return 1.0 - smoothstep(0.06, 0.68, sqrt(min_d2));
}

// People (civilians, zombie) get their own surfaces; 0 leaves every other unit as it was.
uniform int people_style = 0; // 1: clean, 2: zombie
uniform bool skinned_body = false; // CUSTOM2 holds the rest position, VERTEX is already posed
uniform bool sailor_collar = false;
uniform bool beach_shorts = false; // likewise, for the tourist
uniform bool swimwear = false; // painted on the bare trunk, with lipstick
// The base's scientists: a lab coat (CLOTH) whose details are painted here; their glasses are vertices with COLOR.g 0.
uniform bool lab_coat = false;
uniform bool coat_tie = false;
uniform float coat_cuff = 1.335; // the sleeves end this high on the standing body, in rest space
uniform vec3 col_shirt = vec3(0.30, 0.40, 0.52);
uniform vec3 col_tie = vec3(0.07, 0.025, 0.03);
uniform bool has_glasses = false;
// Where the coat meets the neck, as the mesh was dressed (human_body.cpp, neck_g): drawn here as a clean line rather
// than along the mesh's triangles.  coat_neck: x radius, z offset, z radius, lowest y; standing body, game axes.
uniform vec4 coat_neck = vec4(0.098, 0.032, 0.088, 2.06);
uniform float coat_neck_top = 2.20;
uniform float coat_rest_scale = 1.0;
instance uniform float glasses = 0.0; // 1: this one wears them
instance uniform vec3 skin_tint = vec3(1.0); // people of several looks on one mesh (TftdUnitNode::set_look)
instance uniform vec3 hair_tint = vec3(1.0);
#include "res://shaders/people_detail.gdshaderinc"

// The lab coat's details, on a body facing +z (p, n): V neck with shirt and tie, front edge and buttons, a breast pocket
// with pens, an ID badge, hip pockets, cuffs, the vent and half belt at the back.
float coat_line(float d, float w, float aa) {
	return 1.0 - smoothstep(w, w + aa, abs(d));
}
float coat_box(vec2 q, vec2 lo, vec2 hi, float aa) { // 1 inside
	vec2 d = max(lo - q, q - hi);
	return 1.0 - smoothstep(-aa, aa, max(d.x, d.y));
}
float coat_frame(vec2 q, vec2 lo, vec2 hi, float w, float aa) {
	vec2 d = max(lo - q, q - hi);
	return coat_line(max(d.x, d.y), w, aa);
}
vec3 lab_coat_colour(vec3 p, vec3 n, float arm, vec3 coat, float fw) {
	vec2 q = p.xy;
	float aa = max(fw, 0.0006);
	float front = smoothstep(0.05, 0.35, n.z) * step(0.0, p.z) * (1.0 - step(0.5, arm));
	float back = smoothstep(0.05, 0.35, -n.z) * (1.0 - step(0.5, arm));
	vec3 c = coat;
	vec3 seam = coat * 0.62;
	if (arm > 0.5) { // a cuff turned back at the end of the sleeve
		float y = p.y - coat_cuff;
		c = mix(c, seam, coat_line(y - 0.032, 0.0018, aa) * 0.8);
		return mix(c, c * 0.88, step(y, 0.032));
	}
	// The V opening at the neck: shirt and tie in it.
	float vw = 0.088 * clamp((q.y - 1.83) / (2.10 - 1.83), 0.0, 1.0);
	float in_v = (1.0 - smoothstep(-aa, aa, abs(q.x) - vw)) * step(1.83, q.y) * front;
	vec3 shirt = col_shirt;
	if (coat_tie) {
		float tw = q.y > 2.035 ? 0.016 : 0.010 + 0.012 * clamp((2.03 - q.y) / 0.20, 0.0, 1.0);
		shirt = mix(shirt, col_tie, 1.0 - smoothstep(tw - aa, tw + aa, abs(q.x)));
	}
	c = mix(c, shirt, in_v);
	c = mix(c, seam, coat_line(abs(q.x) - vw, 0.0022, aa) * step(1.83, q.y) * front); // the lapels' edges
	c = mix(c, seam, coat_line(q.x - 0.018 * step(q.y, 2.0), 0.0016, aa) * step(q.y, 1.83) * front); // the front edge
	for (int i = 0; i < 4; i++) {
		vec2 b = vec2(-0.006, 1.76 - float(i) * 0.15);
		float r = length(q - b);
		c = mix(c, vec3(0.52, 0.54, 0.55), (1.0 - smoothstep(0.0072, 0.0072 + aa, r)) * front);
		c = mix(c, seam * 0.8, coat_line(r - 0.0072, 0.0010, aa) * front);
	}
	// Breast pocket on his left, two pens in it.
	c = mix(c, seam, coat_frame(q, vec2(-0.165, 1.72), vec2(-0.080, 1.845), 0.0015, aa) * front);
	c = mix(c, vec3(0.02, 0.05, 0.16), coat_box(q, vec2(-0.140, 1.835), vec2(-0.132, 1.885), aa) * front);
	c = mix(c, vec3(0.03, 0.03, 0.03), coat_box(q, vec2(-0.124, 1.830), vec2(-0.117, 1.878), aa) * front);
	c = mix(c, vec3(0.45, 0.46, 0.48), coat_box(q, vec2(-0.141, 1.862), vec2(-0.137, 1.886), aa) * front); // a clip
	// The ID badge on the right: a pale card, a teal band, a photograph.
	vec2 b0 = vec2(0.078, 1.745), b1 = vec2(0.140, 1.835);
	float card = coat_box(q, b0, b1, aa) * front;
	vec3 badge = vec3(0.70, 0.72, 0.70);
	badge = mix(badge, vec3(0.010, 0.17, 0.19), step(1.810, q.y));
	badge = mix(badge, vec3(0.20, 0.13, 0.10), coat_box(q, vec2(0.086, 1.756), vec2(0.106, 1.800), aa));
	badge = mix(badge, vec3(0.12), coat_box(q, vec2(0.112, 1.785), vec2(0.133, 1.789), aa) + coat_box(q, vec2(0.112, 1.770), vec2(0.128, 1.774), aa));
	badge = mix(badge, vec3(0.05), coat_frame(q, b0, b1, 0.0012, aa));
	c = mix(c, badge, card);
	c = mix(c, vec3(0.45, 0.46, 0.48), coat_box(q, vec2(0.103, 1.835), vec2(0.115, 1.850), aa) * front);
	// Hip pockets.
	vec2 hq = vec2(abs(q.x), q.y);
	c = mix(c, seam, coat_frame(hq, vec2(0.10, 1.08), vec2(0.225, 1.22), 0.0016, aa) * front);
	c = mix(c, seam, coat_line(q.y - 1.205, 0.0014, aa) * step(0.10, hq.x) * step(hq.x, 0.225) * front);
	// Behind: a half belt with two buttons, the vent below it.
	float belt = coat_box(vec2(abs(q.x), q.y), vec2(0.0, 1.40), vec2(0.15, 1.45), aa) * back;
	c = mix(c, c * 0.90, belt);
	c = mix(c, seam, coat_frame(vec2(abs(q.x), q.y), vec2(-0.01, 1.40), vec2(0.15, 1.45), 0.0013, aa) * back);
	for (int i = 0; i < 2; i++) {
		float r = length(vec2(abs(q.x) - 0.12, q.y - 1.425));
		c = mix(c, vec3(0.52, 0.54, 0.55), (1.0 - smoothstep(0.0065, 0.0065 + aa, r)) * back);
	}
	c = mix(c, seam, coat_line(q.x, 0.0016, aa) * step(q.y, 1.40) * step(0.75, q.y) * back);
	return c;
}

// 3D skin micro-relief: smooth organic bumps + optional 0.02 m rounded Worley scales
float skin_detail3(vec3 bp, float fp) {
	float bumps = fbm3(bp, 22.0, fp);
	float scale_aa = aa_filter(50.0, fp); // 1 / 0.02 m = 50 cycles/m
	float scales = mix(0.5, worley_scale3(bp * 50.0), scale_aa);
	return mix(bumps, bumps * 0.35 + scales * 0.65, skin_scales);
}

// 3D metal detail: metal_wear == 1.0 keeps legacy brushed look; 0.0 uses soft stains + fine curved scratches
float metal_detail3(vec3 p, vec3 n, vec3 blend, float fp) {
	float legacy = metal_detail(p.zy, fp) * blend.x
	             + metal_detail(p.xz, fp) * blend.y
	             + metal_detail(p.xy, fp) * blend.z;
	if (metal_wear >= 0.99) {
		return legacy;
	}
	float stains = fbm3(p, 10.0, fp);
	vec3 warp = p * 38.0 + vec3(
		value_noise3(p * 14.0),
		value_noise3(p * 14.0 + 19.3),
		value_noise3(p * 14.0 + 41.7)
	) * 2.2;
	float sc_aa = aa_filter(42.0, fp);
	float scratch = smoothstep(0.84, 0.95, value_noise3(vec3(warp.x * 2.5, warp.y * 0.45, warp.z * 2.5)));
	float soft_m = stains * 0.72 + mix(0.0, scratch * 0.28, sc_aa);
	return mix(soft_m, legacy, metal_wear);
}

vec3 turn_by(vec4 q, vec3 v) {
	return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v);
}

float complexion_noise(vec3 p) { return value_noise3(p); }
#include "res://shaders/human_face.gdshaderinc"

void vertex() {
	if (has_glasses && COLOR.g < 0.5 && glasses < 0.5) VERTEX = vec3(0.0); // folded away to nothing
	v_rest_pos = skinned_body ? CUSTOM2.xyz : VERTEX;
	v_body_pos = v_rest_pos + part_offset;
	v_rest_normal = normalize(NORMAL);
	if (people_style == 1 && abs(face_state.x) > 0.0)
		VERTEX += face_pose(v_body_pos * vec3(1., 1., -1.), v_rest_normal * vec3(1., 1., -1.), CUSTOM1.b) * vec3(1., 1., -1.) * abs(face_state.x);
	if (!skinned_body) VERTEX = react_limb(VERTEX, v_body_pos, part_offset, hand_cut);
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
	v_ao = COLOR.a;
	v_arm = COLOR.r;
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_cam_dist = distance(CAMERA_POSITION_WORLD, world_pos);
}

// Negative on the host, positive on the emerging zombie.
instance uniform float infection = 0.0;
void fragment() {
	float wound = 0.0;
	if (infection != 0.0) {
		vec3 delta = v_body_pos - vec3(0.09,1.83,-0.13);
		float veins = value_noise3(v_body_pos*10.0) + 0.45*value_noise3(v_body_pos*26.0);
		float edge = length(delta * vec3(1.48,1.,1.1)) + veins*0.24 - abs(infection)*2.65;
		if ((infection < 0.0 && edge < -0.045) || (infection > 0.0 && edge > 0.055)) discard;
		wound = 1.0 - smoothstep(0.04,0.34,abs(edge));
	}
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
	if (lab_coat && v_arm < 0.5 && w_cloth + w_skin > 0.5) {
		vec3 np = v_body_pos * vec3(1.0, 1.0, -1.0) * coat_rest_scale;
		if (np.y > coat_neck.w - 0.12 && np.y < coat_neck_top + 0.06) {
			float r = length(vec2(np.x / coat_neck.x, (np.z + coat_neck.y) / coat_neck.z));
			float g = max(min((np.y - coat_neck.w) / 0.02, (1.0 - r) / 0.06), (np.y - coat_neck_top) / 0.02);
			float aa = max(fwidth(g), 0.05);
			float tot = w_cloth + w_skin;
			w_cloth = tot * (1.0 - smoothstep(-aa, aa, g));
			w_skin = tot - w_cloth;
		}
	}
	float fray = 0.0; // along the torn edges of rags
	if (people_style == 2 && w_darkskin > 0.01 && v_body_pos.y > 2.335) {
		// Most of the zombie's hair has fallen out: thin greasy strands in patches are left.
		float ha = atan(v_body_pos.x, -v_body_pos.z + 0.02);
		float lock = value_noise(vec2(ha * 34.0 + 100.0, 0.5));
		float patchy = fbm3(v_body_pos + vec3(4.0, 1.0, 2.0), 8.0, 0.0001);
		float keep = smoothstep(0.50, 0.56, lock * 0.55 + patchy * 0.60 - 0.08 - 0.22 * smoothstep(0.02, 0.10, -v_body_pos.z) * smoothstep(2.590, 2.520, v_body_pos.y));
		w_skin += w_darkskin * (1.0 - keep);
		w_darkskin *= keep;
	}
	if (people_style == 2 && skinned_body && w_cloth + w_hard > 0.01) {
		vec3 tp = v_body_pos * vec3(1.0, 1.0, -1.0);
		float aa = max(length(fwidth(tp)), 0.0008);
		vec2 t1 = rag_tears(tp, 1);
		vec2 t2 = rag_tears(tp, 2);
		float under = smoothstep(-aa, aa, t1.y);
		float bare1 = smoothstep(-aa, aa, t1.x);
		float bare2 = smoothstep(-aa, aa, t2.x);
		fray = w_cloth * max(1.0 - smoothstep(0.0, 0.012, abs(t1.x)), 1.0 - smoothstep(0.0, 0.014, abs(t1.y)))
		     + w_hard * (1.0 - smoothstep(0.0, 0.012, abs(t2.x)));
		w_skin += w_cloth * bare1 + w_hard * bare2;
		w_hard = w_hard * (1.0 - bare2) + w_cloth * (1.0 - bare1) * under;
		w_cloth *= (1.0 - bare1) * (1.0 - under);
	}
	if (people_style == 1 && skinned_body && w_skin > 0.01) {
		vec3 sp = v_body_pos * vec3(1.0, 1.0, -1.0);
		float aa = max(length(fwidth(sp)), 0.0008);
		if (swimwear && v_arm < 0.5) {
			float suit = smoothstep(-aa, aa, swimsuit(sp));
			w_cloth += w_skin * suit;
			w_skin *= 1.0 - suit;
		}
		if (beach_shorts && v_arm < 0.5) {
			float s = shorts_area(sp);
			float on = smoothstep(-aa, aa, s) * w_skin;
			float blue = on * shorts_trim(sp, s, aa);
			w_hard += on - blue;
			w_cloth += blue;
			w_skin -= on;
		}
		float brow = abs(face_state.x) > 0.0 ? 0.0 : w_skin * eyebrow(sp, aa);
		w_darkskin += brow;
		w_skin -= brow;
	}
	if (sailor_collar && w_cloth > 0.01) {
		vec2 c = navy_collar(v_body_pos * vec3(1.0, 1.0, -1.0));
		w_hard += w_cloth * c.x;
		w_claw += w_cloth * c.y;
		w_cloth *= 1.0 - c.x - c.y;
	}
	float w_sum = max(w_cloth + w_hard + w_rubber + w_metal + w_glass + w_lamp + w_skin + w_darkskin + w_claw, 1e-3);
	w_cloth /= w_sum; w_hard /= w_sum; w_rubber /= w_sum; w_metal /= w_sum; w_glass /= w_sum; w_lamp /= w_sum; w_skin /= w_sum; w_darkskin /= w_sum; w_claw /= w_sum;

	// Close-up pixel footprint in rest-space metres
	float fp = max(length(fwidth(v_rest_pos)), 1e-4);
	float close_boost = 1.0 - smoothstep(2.5, 8.0, v_cam_dist);

	vec3 blend = pow(abs(v_rest_normal), vec3(4.0));
	blend /= max(blend.x + blend.y + blend.z, 1e-4);

	float h_cloth = tri_cloth(v_rest_pos, blend, fp);
	float h_metal = metal_detail3(v_rest_pos, v_rest_normal, blend, fp);
	float h_skin = w_skin + w_darkskin > 0.01 && people_style == 0 ? skin_detail3(v_body_pos, fp) : 0.5;
	// The people's detail is written for a body facing +z; this one faces -z.
	vec3 flip = vec3(1.0, 1.0, -1.0);
	vec3 body_to_rest = v_body_pos - v_rest_pos;

	if (close_boost > 0.01) {
		// Slope of the detail, measured on the surface itself (screen derivatives show 2x2 pixel blocks).
		vec4 w = vec4(w_cloth * 0.45, (w_metal + w_hard * 0.15) * 0.35, (w_skin + w_darkskin) * 0.55, 0.0);
		if (people_style > 0) {
			w.x = 0.0;
			w.y = w_metal * 0.35;
			w.z = 0.0;
		}
		float h0 = dot(w.xyz, vec3(h_cloth, h_metal, h_skin));
		float ph0 = people_style > 0 ? people_height(v_body_pos * flip, v_rest_normal * flip, fp, w_cloth, w_hard, w_rubber, w_darkskin, w_claw, w_skin, people_style) : 0.0;
		float e = max(fp, 0.0008);
		vec3 g;
		for (int i = 0; i < 3; i++) {
			vec3 q = v_rest_pos;
			q[i] += e;
			float h1 = 0.0;
			if (w.x > 0.01) h1 += w.x * tri_cloth(q, blend, fp); else h1 += w.x * h_cloth;
			if (w.y > 0.01) h1 += w.y * metal_detail3(q, v_rest_normal, blend, fp); else h1 += w.y * h_metal;
			if (w.z > 0.01) h1 += w.z * skin_detail3(q + v_body_pos - v_rest_pos, fp); else h1 += w.z * h_skin;
			g[i] = (h1 - h0) / e * detail_depth;
			if (people_style > 0) {
				g[i] += (people_height((q + body_to_rest) * flip, v_rest_normal * flip, fp, w_cloth, w_hard, w_rubber, w_darkskin, w_claw, w_skin, people_style) - ph0) / e;
			}
		}
		g -= v_rest_normal * dot(g, v_rest_normal);
		g *= min(1.0, 0.45 / max(length(g), 1e-4));
		NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(g, 0.0)).xyz * close_boost);
	}

	// Base linear albedos per SculptMat
	// Seamless 3D skin colour across joints: broad blotches + finer tone + small spots + lighter belly/inner limbs + AO hollows
	float blotch = smoothstep(0.36, 0.68, fbm3(v_body_pos, 4.2, fp));
	float fine_tone = fbm3(v_body_pos + vec3(11.3, 4.7, 8.1), 13.0, fp);
	// Round, irregular Worley spots of varying size, appearing only in blotchy patches
	float spot_aa = aa_filter(26.0, fp);
	vec3 spot_warp = v_body_pos * 26.0 + vec3(
		value_noise3(v_body_pos * 12.0),
		value_noise3(v_body_pos * 12.0 + 13.7),
		value_noise3(v_body_pos * 12.0 + 29.1)
	) * 0.45;
	float spot_patch = smoothstep(0.48, 0.72, fbm3(v_body_pos + vec3(7.1, 3.3, 5.9), 5.5, fp));
	float spot_size = mix(0.22, 0.44, value_noise3(v_body_pos * 9.0));
	float spot_cell = worley_scale3(spot_warp); // 1 at cell centre, 0 at border
	float spots = smoothstep(1.0 - spot_size, 1.0 - spot_size * 0.35, spot_cell) * spot_patch * spot_aa;

	// Belly & inner limbs face forward (-Z in Godot) and inward toward X = 0
	float belly_mask = (1.0 - smoothstep(-0.35, 0.10, v_body_pos.z)) * (1.0 - smoothstep(0.08, 0.45, abs(v_body_pos.x)));
	float inner_limb = (1.0 - smoothstep(-0.25, 0.20, sign(v_body_pos.x) * v_rest_normal.x)) * smoothstep(0.25, 0.65, abs(v_body_pos.x));
	float pale_under = clamp(max(belly_mask, inner_limb * 0.65), 0.0, 1.0);

	vec3 skin_base = mix(col_skin, col_skin_dark, blotch * 0.78);
	skin_base = mix(skin_base, col_skin_dark * 0.85, spots * 0.45);
	skin_base *= mix(0.88, 1.12, fine_tone);
	skin_base = mix(skin_base, col_skin * 1.28 + vec3(0.03), pale_under * 0.48);
	if (people_style > 0) skin_base = col_skin * skin_tint; // no alien blotches, spots or pale belly
	skin_base *= mix(0.58, 1.0, v_ao);
	vec3 skin = skin_base * mix(0.92, 1.08, h_skin);

	float cloth_tone = people_style > 0 ? 1.0 : mix(0.90, 1.10, h_cloth);
	vec3 albedo = w_cloth * col_cloth * cloth_tone + w_hard * col_hard + w_rubber * col_rubber
	            + w_metal * col_metal * mix(0.85, 1.15, h_metal) + w_glass * col_glass + w_lamp * col_lamp
	            + w_skin * skin + w_darkskin * col_darkskin * (people_style > 0 ? hair_tint : vec3(1.0)) + w_claw * col_claw;

	float rough = w_cloth * 0.68 + w_hard * 0.28 + w_rubber * 0.58 + w_metal * mix(0.22, 0.42, h_metal)
	            + w_glass * 0.06 + w_lamp * 0.15 + (w_skin + w_darkskin) * 0.28 + w_claw * 0.40;
	rough = mix(rough, rough * 0.60, wetness * (1.0 - w_glass));

	float metal = w_metal * 0.55 + w_hard * 0.15; // little to reflect down here
	float clearcoat = w_glass * 1.0 + (w_skin + w_darkskin) * (0.75 * wetness) + w_hard * 0.45 + w_cloth * (0.20 * wetness);

	if (people_style > 0) {
		if (beach_shorts) {
			// Too much sun: shoulders, chest, the top of the belly and the nose
			vec3 bp = v_body_pos * flip;
			vec3 np = (bp - vec3(0.0, 2.375, 0.165)) / vec3(0.030, 0.030, 0.035);
			float burn = max(smoothstep(1.55, 1.95, bp.y) * (1.0 - smoothstep(2.12, 2.22, bp.y)) * 0.6, exp(-dot(np, np)));
			albedo = mix(albedo, albedo * vec3(1.14, 0.74, 0.72), w_skin * burn);
			if (bp.z > 0.0 && v_arm < 0.5) {
				float nipple = 1.0 - smoothstep(0.011, 0.017, length(vec2(abs(bp.x) - 0.125, bp.y - 1.846)));
				float navel = 1.0 - smoothstep(0.004, 0.015, length(vec2(bp.x, (bp.y - 1.480) * 0.75)));
				albedo *= mix(vec3(1.0), vec3(0.95, 0.52, 0.56), w_skin * nipple) * (1.0 - 0.6 * w_skin * navel);
			}
		}
		if (swimwear && abs(face_state.x) < 0.001) {
			vec3 lp = (v_body_pos * flip - vec3(0.0, 2.316, 0.150)) / vec3(0.044, 0.0135, 0.035);
			albedo = mix(albedo, albedo * vec3(0.88, 0.50, 0.58), w_skin * smoothstep(1.25, 0.75, length(lp)));
		}
		people_colour(v_body_pos * flip, v_rest_normal * flip, fp, w_cloth, w_hard, w_rubber, w_darkskin, w_claw, w_skin, people_style, albedo, rough, clearcoat);
		if (abs(face_state.x) > 0.0) {
			human_skin(v_body_pos * flip, w_skin, fp, albedo, rough, clearcoat);
		}
		if (people_style == 1 && abs(face_state.x) > 0.0) {
			human_face(v_body_pos * flip, v_rest_normal * flip, w_skin, w_glass + w_claw, 0.0, skin_base, col_darkskin * hair_tint, fp, albedo, rough, clearcoat);
		}
		if (lab_coat && w_cloth > 0.01) albedo = mix(albedo, lab_coat_colour(v_body_pos * flip, v_rest_normal * flip, v_arm, albedo, length(fwidth(v_body_pos))), w_cloth);
		if (beach_shorts) { // dry cotton
			rough = mix(rough, 0.80, w_hard);
			clearcoat *= 1.0 - w_hard;
			metal *= 1.0 - w_hard;
		}
	}

	albedo *= 1.0 - 0.6 * clamp(fray, 0.0, 1.0);
	if (burnt > 0.0) {
		// Anchor expanding scorch patches in rest space so they follow the turret.
		vec3 hull_p = v_body_pos;
		float chips = value_noise3(hull_p * 51.0);
		float scars = value_noise3(hull_p*3.6)*.72 + value_noise3(hull_p*11.0)*.20 + chips*.08;
		float edge = scars + burnt*.62;
		float soot = smoothstep(.72,.92,edge)*smoothstep(.0,.21,burnt);
		float scrape = smoothstep(.64,.75,edge)*(1.-soot)*smoothstep(.44,.69,chips)*smoothstep(.0,.18,burnt);
		albedo = mix(albedo,vec3(.32,.215,.131),scrape);
		albedo = mix(albedo,vec3(.012,.011,.010)*( .62+chips ),soot*.97);
		rough = mix(rough, 0.95, soot);
		clearcoat *= 1.0 - soot;
		metal *= 1.0 - soot;
	}
	ALBEDO = mix(albedo,vec3(.145,.009,.024),wound*.92);
	AO = v_ao;
	AO_LIGHT_AFFECT = 0.4;
	ROUGHNESS = clamp(rough, 0.05, 0.95);
	METALLIC = clamp(metal, 0.0, 1.0);
	SPECULAR = mix(mix(0.5, 0.78, wetness), 0.32, abs(face_state.x) > 0.0 ? w_skin : 0.0);
	CLEARCOAT = clamp(clearcoat, 0.0, 1.0);
	CLEARCOAT_ROUGHNESS = mix(mix(0.24, 0.06, wetness), 0.28, abs(face_state.x) > 0.0 ? w_skin : 0.0);

	if ((w_skin + w_darkskin) > 0.05) {
		SSS_STRENGTH = w_skin * 0.45;
		BACKLIGHT = skin * (w_skin * 0.30);
	}

	// Fade the artificial rim before the silhouette. Spread grazing highlights
	// over the surface instead of concentrating them in a one-pixel line.
	float facing = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float edge_fade = smoothstep(0.0, 0.35, facing);
	ROUGHNESS = mix(max(ROUGHNESS, 0.54), ROUGHNESS, edge_fade);
	CLEARCOAT *= edge_fade;
	float fresnel = pow(1.0 - facing, 3.2) * (0.42 * edge_fade);
	vec3 rim = rim_color * (fresnel * rim_strength);
	vec3 glow = col_lamp * (w_lamp * 1.2 * lamp_glow * (1.0 - burnt));
	EMISSION = rim * v_ao + glow;
}
