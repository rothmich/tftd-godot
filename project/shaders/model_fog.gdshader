shader_type spatial;
render_mode blend_mul, unshaded, depth_draw_never, cull_back;
// Laid over the terrain parts modelled in Blender: the fog, as terrain.gdshader has it - in view as it is, seen
// before at a third, never seen black.
uniform sampler2D fog_tex : filter_nearest;
uniform int map_cols = 20;
uniform int map_rows = 20;
uniform int map_levels = 3;
varying vec3 v_world_pos;
varying vec3 v_world_normal;

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 p = v_world_pos - normalize(v_world_normal) * 0.02;
	int tx = clamp(int(floor(p.x / 2.0)), 0, map_cols - 1);
	int ty = clamp(int(floor(p.z / 2.0)), 0, map_rows - 1);
	int tz = clamp(int(floor(p.y / 2.4)), 0, map_levels - 1);
	float fog_val = texelFetch(fog_tex, ivec2(tx, tz * map_rows + ty), 0).r;
	float vis = fog_val > 0.75 ? 1.0 : (fog_val > 0.25 ? 0.35 : 0.0);
	ALBEDO = vec3(vis);
}
