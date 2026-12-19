shader_type canvas_item;
// A 320 x 200 screen of the game shown at any size with its edges kept: Scale2x done twice (Scale4x), worked out for
// each pixel of the output from the original pixels around it, then each of those sixteen sub-pixels drawn as a
// block. Diagonal lines and round letters come out smooth instead of as squares.

uniform sampler2D screen_tex : filter_nearest;
// With `indexed`, the screen holds colour numbers (in its red) and the palette is looked up at the end: the screen
// can then be handed over as it is drawn, with no colouring pass in script.
uniform bool indexed = false;
uniform sampler2D palette_tex : filter_nearest;
uniform vec2 src_size = vec2(320.0, 200.0);

vec4 px(ivec2 p) {
	p = clamp(p, ivec2(0), ivec2(src_size) - 1);
	return texelFetch(screen_tex, p, 0);
}

bool same(vec4 a, vec4 b) {
	return distance(a.rgb, b.rgb) < 0.004;
}

// One pixel of the source enlarged twice by Scale2x: q is the quadrant (0 or 1 in x and y).
vec4 s2(ivec2 p, ivec2 q) {
	vec4 e = px(p);
	vec4 b = px(p + ivec2(0, -1));
	vec4 h = px(p + ivec2(0, 1));
	vec4 d = px(p + ivec2(-1, 0));
	vec4 f = px(p + ivec2(1, 0));
	if (same(b, h) || same(d, f)) return e;
	vec4 v = q.y == 0 ? b : h;
	vec4 s = q.x == 0 ? d : f;
	return same(v, s) ? v : e;
}

// The same, one step further: a pixel of the twice-enlarged picture enlarged twice again.
vec4 s2x(ivec2 p2) {
	return s2(p2 / 2, p2 - (p2 / 2) * 2);
}

void fragment() {
	ivec2 p4 = ivec2(floor(UV * src_size * 4.0));
	ivec2 p2 = p4 / 2;
	ivec2 q = p4 - p2 * 2;
	vec4 e = s2x(p2);
	vec4 b = s2x(p2 + ivec2(0, -1));
	vec4 h = s2x(p2 + ivec2(0, 1));
	vec4 d = s2x(p2 + ivec2(-1, 0));
	vec4 f = s2x(p2 + ivec2(1, 0));
	vec4 c = e;
	if (!(same(b, h) || same(d, f))) {
		vec4 v = q.y == 0 ? b : h;
		vec4 s = q.x == 0 ? d : f;
		c = same(v, s) ? v : e;
	}
	if (indexed) {
		c = texelFetch(palette_tex, ivec2(int(c.r * 255.0 + 0.5), 0), 0);
	}
	COLOR = vec4(c.rgb, 1.0);
}
