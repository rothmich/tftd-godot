// The game draws a unit after its own tile's object, so a bush, a weed or a rock on the tile it stands on never hides
// it. Here the faces of a unit's own tile's object that lie between the eye and the unit's body are set back, in
// depth, to just behind the body: the unit is drawn over them, and where the unit is not they show as before.
// (src/bridge/tftd_map_unit_front.cpp fills these in every frame with the units on show.) Only the object: the floor
// and walls of the tile, and every other tile, cover a unit as the game's do.
uniform int unit_count = 0;
uniform vec4 unit_feet[48]; // xyz: where the unit stands, in the world; w: how tall it is
uniform vec4 unit_tile[48]; // xyz: its tile (its north-west one if large); w: its size in tiles

// p: the point on the face, a hair inside it; part: the face's part (terrain_seen.gdshaderinc); tile: its tile;
// depth: the face's own depth. Returns the depth to draw the face at.
float unit_front_depth(vec3 p, int part, ivec3 tile, vec3 eye, vec3 forward, bool ortho, mat4 view, mat4 projection, float depth) {
	if ((part & 3) != 3) {
		return depth;
	}
	for (int i = 0; i < unit_count; i++) {
		vec4 t = unit_tile[i];
		int size = int(t.w);
		if (tile.z != int(t.z) || tile.x < int(t.x) || tile.y < int(t.y) || tile.x >= int(t.x) + size || tile.y >= int(t.y) + size) {
			continue;
		}
		vec4 f = unit_feet[i];
		if (p.y < f.y + 0.03) {
			continue; // what it stands on
		}
		vec3 d = ortho ? forward : normalize(p - eye); // on from the face, away from the eye
		vec2 q = p.xz - f.xz;
		float dh = dot(d.xz, d.xz);
		if (dh < 1e-6) {
			continue;
		}
		float r = 0.45 * float(size);
		float s = -dot(q, d.xz) / dh; // nearest to the body's axis
		vec2 near = q + s * d.xz;
		float miss = dot(near, near);
		if (miss > r * r) {
			continue;
		}
		float half_span = sqrt((r * r - miss) / dh);
		float s_out = s + half_span;
		if (s_out <= 0.0) {
			continue; // the body is on the eye's side of the face
		}
		float s_in = max(s - half_span, 0.0);
		float y_in = p.y + s_in * d.y - f.y, y_out = p.y + s_out * d.y - f.y;
		if (max(y_in, y_out) >= 0.0 && min(y_in, y_out) <= f.w) {
			vec4 clip = projection * view * vec4(p + d * (s_out + 0.05), 1.0);
			return clip.z / clip.w;
		}
	}
	return depth;
}
