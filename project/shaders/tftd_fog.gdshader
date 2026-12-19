shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform sampler2D albedo_tex : source_color, filter_nearest;
uniform sampler2D fog_tex : filter_nearest;
uniform int map_cols = 20;
uniform int map_rows = 20;
uniform int map_levels = 3;
#include "res://shaders/terrain_glow.gdshaderinc"

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying flat int v_sprite;

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = MODEL_NORMAL_MATRIX * NORMAL;
	vec2 cell = floor(UV * vec2(textureSize(albedo_tex, 0)) / vec2(32.0, 40.0)); // the picture, for its glow
	v_sprite = int(cell.y) * int(round(float(textureSize(albedo_tex, 0).x) / 32.0)) + int(cell.x);
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	if (tex.a < 0.5) {
		discard;
	}

	// Step just inside the face, so faces on a tile border belong to their own tile.
	vec3 p = v_world_pos - normalize(v_world_normal) * 0.02;
	int tx = clamp(int(floor(p.x / 2.0)), 0, map_cols - 1);
	int ty = clamp(int(floor(p.z / 2.0)), 0, map_rows - 1);
	int tz = clamp(int(floor(p.y / 2.4)), 0, map_levels - 1);

	float fog_val = texelFetch(fog_tex, ivec2(tx, tz * map_rows + ty), 0).r;
	float vis = 0.0;
	if (fog_val > 0.75) {
		vis = 1.0;   // Currently visible
	} else if (fog_val > 0.25) {
		vis = 0.35;  // Explored / dimmed
	}

	ALBEDO = tex.rgb * vis;
	ROUGHNESS = 0.85;
	SPECULAR = 0.5 * vis;
	EMISSION = terrain_glow(v_sprite, tex.rgb, v_world_pos, vis, TIME);
}
