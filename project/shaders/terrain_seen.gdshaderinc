// What X-COM has seen of a tile, as the original draws it (docs/original_sight.md): fog_tex holds per tile the game's
// seen bits (1 its west wall, 2 its north wall, 4 its floor with the object and all on it; src/game/line_of_sight.h).
// The chunk meshes carry per vertex which part a face is of, in COLOR.r * 255: 0 floor, 1 west wall, 2 north wall,
// 3 object, plus 4 when the part is a door (src/mesh/voxel_mesh_builder.cpp).
uniform sampler2D fog_tex : filter_nearest;

// 1: the part is drawn in its colours; 0: black, as the game draws what has not been seen. All parts of a tile show once
// its floor has been seen; a door in a wall also when that wall has been seen from its other side. Seen once, seen for
// good: there is no dimming of what is out of view now.
float part_seen(int bits, int part) {
	if ((bits & 4) != 0) return 1.0;
	bool door = (part & 4) != 0;
	int slot = part & 3;
	if (door && slot == 1 && (bits & 1) != 0) return 1.0;
	if (door && slot == 2 && (bits & 2) != 0) return 1.0;
	return 0.0;
}

float tile_part_seen(ivec2 tile_xy, int tz, int rows, int part) {
	int bits = int(round(texelFetch(fog_tex, ivec2(tile_xy.x, tz * rows + tile_xy.y), 0).r * 255.0));
	return part_seen(bits, part);
}
