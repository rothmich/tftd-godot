shader_type spatial;
render_mode cull_back, depth_draw_opaque;
// The map with its tile pictures enlarged (tile_art.cpp), the painted light and shade cut in as relief, and fine grain.
// tftd_fog.gdshader is the same with the original pixels.

uniform sampler2D albedo_tex : source_color, filter_nearest; // the original pictures; here only for their layout
uniform sampler2DArray art_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D info_tex : filter_nearest, repeat_disable;
uniform sampler2D tops_tex : filter_nearest, repeat_disable;
uniform sampler2D grain_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform int map_cols = 20;
uniform int map_rows = 20;
uniform int map_levels = 3;
// A model of a whole sub joined into one mesh (TftdMapNode.build_uso_model): the pictures laid on the model's own
// coordinates (a vertex plus own_offset is where it lay on the map), every part seen, no unit in front.
uniform bool own_space = false;
uniform vec3 own_offset = vec3(0.0);
#include "res://shaders/terrain_glow.gdshaderinc"
#include "res://shaders/terrain_seen.gdshaderinc"
#include "res://shaders/unit_front.gdshaderinc"

const vec2 CELL = vec2(32.0, 40.0);
const vec3 VOXEL = vec3(0.125, 0.2, 0.125);
const float FADE = 3.5; // voxels on each side of a tile border

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying flat int v_sprite;
varying flat vec2 v_corner;
varying vec2 v_px;
varying flat int v_part; // terrain_seen.gdshaderinc

void vertex() {
	v_world_pos = own_space ? VERTEX + own_offset : (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = own_space ? NORMAL : MODEL_NORMAL_MATRIX * NORMAL;
	v_part = int(round(COLOR.r * 255.0));
	// All corners of a face lie well inside one picture.
	vec2 px = UV * vec2(textureSize(albedo_tex, 0));
	vec2 cell = floor(px / CELL);
	v_corner = cell * CELL;
	v_px = px;
	v_sprite = int(cell.y) * int(round(float(textureSize(albedo_tex, 0).x) / CELL.x)) + int(cell.x);
}

vec4 neighbour(ivec2 at, int tz, float height, vec2 spot, vec4 own, vec2 gx, vec2 gy) {
	if (at.x < 0 || at.y < 0 || at.x >= map_cols || at.y >= map_rows) {
		return own;
	}
	vec3 top = texelFetch(tops_tex, ivec2(at.x, tz * map_rows + at.y), 0).rgb;
	if (top.r < 0.0 || abs(top.b - height) > 0.1 || texelFetch(info_tex, ivec2(1, int(top.r)), 0).r < 0.5) {
		return own;
	}
	vec2 px = clamp(vec2(16.0 + spot.x - spot.y, top.g + 0.5 * (spot.x + spot.y)), vec2(0.5), CELL - 0.5);
	return textureGrad(art_tex, vec3(px / CELL, texelFetch(info_tex, ivec2(0, int(top.r)), 0).r), gx, gy);
}

void fragment() {
	vec3 n = normalize(v_world_normal);
	// Step just inside the face, so faces on a tile border belong to their own tile.
	vec3 p = v_world_pos - n * 0.02;
	int tx = clamp(int(floor(p.x / 2.0)), 0, map_cols - 1);
	int ty = clamp(int(floor(p.z / 2.0)), 0, map_rows - 1);
	int tz = clamp(int(floor(p.y / 2.4)), 0, map_levels - 1);
	// The game draws a unit over its own tile's object (unit_front.gdshaderinc).
	DEPTH = own_space ? FRAGCOORD.z : unit_front_depth(p, v_part, ivec3(tx, ty, tz), CAMERA_POSITION_WORLD, -INV_VIEW_MATRIX[2].xyz, PROJECTION_MATRIX[3][3] == 1.0, VIEW_MATRIX, PROJECTION_MATRIX, FRAGCOORD.z);
	float vis = own_space ? 1.0 : tile_part_seen(ivec2(tx, ty), tz, map_rows, v_part); // seen: in its colours; not: black

	vec4 info = texelFetch(info_tex, ivec2(0, v_sprite), 0);
	vec2 uv = (v_px - v_corner) / CELL;
	vec2 gx = dFdx(v_px) / CELL, gy = dFdy(v_px) / CELL;
	vec4 tex = textureGrad(art_tex, vec3(uv, info.r), gx, gy);
	if (tex.a < 0.1) {
		discard;
	}

	// The painted light and shade as relief. The picture is a fixed projection of the tile (tile_shape.h), so its
	// slope along the picture is also known along the world's axes.
	vec3 slope = vec3(0.0);
	float texel_rate = max(length(gx), length(gy));
	if (texel_rate > 1e-6) { // otherwise a face of one colour
		vec2 e = max(vec2(0.35) / CELL, vec2(texel_rate * 0.5));
		float hu = (textureGrad(art_tex, vec3(uv + vec2(e.x, 0.0), info.r), gx, gy).a - textureGrad(art_tex, vec3(uv - vec2(e.x, 0.0), info.r), gx, gy).a) / (2.0 * e.x * CELL.x);
		float hv = (textureGrad(art_tex, vec3(uv + vec2(0.0, e.y), info.r), gx, gy).a - textureGrad(art_tex, vec3(uv - vec2(0.0, e.y), info.r), gx, gy).a) / (2.0 * e.y * CELL.y);
		slope = vec3(hu + 0.5 * hv, -2.0 * hv, -hu + 0.5 * hv) / VOXEL * info.a * 1.275; // alpha holds 200/255 of the brightness
	}

	// Natural ground runs on into the next tile.
	vec3 col = tex.rgb;
	if (n.y > 0.5 && texelFetch(info_tex, ivec2(1, v_sprite), 0).r > 0.5) {
		vec3 top = texelFetch(tops_tex, ivec2(tx, tz * map_rows + ty), 0).rgb;
		vec2 spot = fract(p.xz / 2.0) * 16.0;
		float height = (v_world_pos.y - float(tz) * 2.4) / VOXEL.y;
		if (int(round(top.r)) == v_sprite && abs(top.b - height) < 0.3) {
			vec2 to_edge = min(spot, 16.0 - spot);
			vec2 w = 0.5 * (1.0 - smoothstep(vec2(0.0), vec2(FADE), to_edge));
			ivec2 side = ivec2(spot.x < 8.0 ? -1 : 1, spot.y < 8.0 ? -1 : 1);
			ivec2 here = ivec2(tx, ty);
			vec2 across = 16.0 - spot; // the mirrored place in the next tile
			if (w.x > 0.0 || w.y > 0.0) {
				vec4 a = w.x > 0.0 ? neighbour(here + ivec2(side.x, 0), tz, top.b, vec2(across.x, spot.y), tex, gx, gy) : tex;
				vec4 b = w.y > 0.0 ? neighbour(here + ivec2(0, side.y), tz, top.b, vec2(spot.x, across.y), tex, gx, gy) : tex;
				vec4 c = w.x > 0.0 && w.y > 0.0 ? neighbour(here + side, tz, top.b, across, tex, gx, gy) : tex;
				col = mix(mix(tex.rgb, a.rgb, w.x), mix(b.rgb, c.rgb, w.x), w.y);
				slope *= (1.0 - 2.0 * w.x) * (1.0 - 2.0 * w.y);
			}
		}
	}

	// Grain: one picture laid on the plane of the face, at two sizes so that its repeats do not show.
	vec3 axis = abs(n);
	vec2 on = axis.y > 0.5 ? v_world_pos.xz : (axis.x > 0.5 ? v_world_pos.zy : v_world_pos.xy);
	vec3 g1 = texture(grain_tex, on * 0.57).rgb;
	vec3 g2 = texture(grain_tex, mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * on * 0.173).rgb;
	vec2 d1 = g1.rg - 0.502, d2 = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * (g2.rg - 0.502);
	vec2 d = (d1 * 1.1 + d2 * 1.3) * info.g;
	slope += axis.y > 0.5 ? vec3(d.x, 0.0, d.y) : (axis.x > 0.5 ? vec3(0.0, d.y, d.x) : vec3(d.x, d.y, 0.0));
	float bump = 0.5 * (g1.b + g2.b);

	slope -= n * dot(slope, n);
	slope *= min(1.0, 0.9 / max(length(slope), 1e-4));
	vec3 bent = normalize(n - slope);
	if (own_space) {
		bent = normalize((MODEL_MATRIX * vec4(bent, 0.0)).xyz); // worked out on the model's axes
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(bent, 0.0)).xyz);

	ALBEDO = col * mix(1.0, 0.60 + 0.95 * bump, info.g) * vis;
	ROUGHNESS = info.b;
	SPECULAR = 0.4 * vis;
	AO = mix(1.0, smoothstep(0.1, 0.45, bump), 0.45 * info.g);
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = terrain_glow(v_sprite, col, v_world_pos, vis, TIME);
}
