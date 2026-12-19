shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform sampler2D albedo_tex : source_color, filter_nearest;
uniform int map_cols = 20;
uniform int map_rows = 20;
uniform int map_levels = 3;
#include "res://shaders/terrain_glow.gdshaderinc"
#include "res://shaders/terrain_seen.gdshaderinc"
#include "res://shaders/unit_front.gdshaderinc"

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying flat int v_sprite;
varying flat int v_part; // terrain_seen.gdshaderinc

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = MODEL_NORMAL_MATRIX * NORMAL;
	v_part = int(round(COLOR.r * 255.0));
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

	// The game draws a unit over its own tile's object (unit_front.gdshaderinc).
	DEPTH = unit_front_depth(p, v_part, ivec3(tx, ty, tz), CAMERA_POSITION_WORLD, -INV_VIEW_MATRIX[2].xyz, PROJECTION_MATRIX[3][3] == 1.0, VIEW_MATRIX, PROJECTION_MATRIX, FRAGCOORD.z);
	float vis = tile_part_seen(ivec2(tx, ty), tz, map_rows, v_part);

	ALBEDO = tex.rgb * vis;
	ROUGHNESS = 0.85;
	SPECULAR = 0.5 * vis;
	EMISSION = terrain_glow(v_sprite, tex.rgb, v_world_pos, vis, TIME);
}
