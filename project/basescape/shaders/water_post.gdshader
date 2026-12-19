// The water over everything opaque (base3d.gd): a quad over the whole view that takes the picture already drawn and
// lets the water have it by distance: each colour fades at its own rate (red is gone first), the water's own colour
// comes in, lighter looking up toward the surface, brightest toward the sun; the light from the surface scattered in
// soft slanting shafts through the water between the eye and what it sees; nothing at all where nothing was drawn.
shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_disabled, blend_mix, fog_disabled, shadows_disabled;

#include "res://basescape/shaders/water.gdshaderinc"

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 sun_dir = vec3(0.25, -0.93, 0.27); // where the light goes
uniform float murk = 1.0; // more: thicker water
// Water this far from the eye is taken lightly (at 15 %), so that the base, seen from well above it, still reads;
// beyond it the water closes in at its full rate. Set by base3d.gd from the camera's distance.
uniform float clear = 60.0;
// Beyond `reach` metres (across the sea bed) from what the camera looks at, the water closes in faster still: the
// lamps of the base light the water round it; out there it is the dark of the deep.
uniform vec3 focus = vec3(30.0, 0.0, 30.0);
uniform float reach = 55.0;
uniform float shafts = 1.0; // the shafts of light in the water

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.5, 1.0);
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec3 scene = textureLod(screen_tex, SCREEN_UV, 0.0).rgb;
	// a pixel gone bad in a shader (not a number, or endless) would bloom into a great white ball: the water's own
	scene = (any(isnan(scene)) || any(isinf(scene))) ? vec3(0.0) : min(scene, vec3(64.0));
	float depth = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	v.xyz /= v.w;
	float dist = depth <= 0.0 ? 100000.0 : length(v.xyz);
	vec3 wdir = normalize((INV_VIEW_MATRIX * vec4(v.xyz, 0.0)).xyz);
	vec3 cam = INV_VIEW_MATRIX[3].xyz;
	vec3 water = water_colour(wdir, cam, sun_dir);
	vec3 keep = water_keep(water_eff(dist, cam, wdir, clear, focus, reach) * murk);
	vec3 col = scene * keep + water * (1.0 - keep);
	// the shafts of light: scattered light added along the look, more toward the sun
	if (shafts > 0.0) {
		float j = hash(SCREEN_UV * 731.0 + fract(TIME * 0.37));
		float s = light_shafts(cam, wdir, dist, TIME, sun_dir, j);
		float toward = 0.55 + 0.45 * max(dot(wdir, -normalize(sun_dir)), 0.0);
		col += vec3(0.10, 0.26, 0.28) * s * 0.0065 * toward * shafts;
	}
	// a breath of noise, so the gradients do not band
	col += (hash(SCREEN_UV * 1000.0 + TIME) - 0.5) / 255.0;
	ALBEDO = col;
}
