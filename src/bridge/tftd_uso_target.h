#pragma once

#include <godot_cpp/classes/material.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/node3d.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_string_array.hpp>
#include <godot_cpp/variant/string.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <godot_cpp/variant/vector3i.hpp>
#include <utility>
#include <vector>

namespace godot {

class TftdMapNode;

// An alien sub alone for the interception, as build_uso_model shows it, but live (TftdMapNode::build_uso_target): its
// battle map is kept (a model-only TftdMapNode, outside the tree) and its pieces are joined chunk by chunk, so a hit is
// the battle's own blast on that map (TftdMapNode::explode_at: the original's spread and the parts' armour, each broken
// part turned into its die part) and the model then shows the pieces the battle would show. The hits are kept as tiles
// of the sub's own map and their power, for the crash site (TftdMapNode::apply_uso_hits).
// Children: "Hull" (turned bow to -Z as build_uso_model's), under it the pieces joined by cells of a few tiles on each
// level ("Cell_n": a hit joins again only the cells it changed, a few dozen draws for a small sub) and the parts drawn
// from their pictures by the map's chunks ("Pictures_n").
class TftdUsoTarget : public Node3D {
    GDCLASS(TftdUsoTarget, Node3D)

private:
    TftdMapNode *_map = nullptr; // the sub's own battle map, owned
    Node3D *_hull = nullptr;
    Vector3 _middle; // the map's point at the model's origin
    int _cell = 5, _cells_x = 1, _cells_y = 1; // tiles a side of a cell; cells across and along each level
    std::vector<MeshInstance3D *> _cells; // (level * _cells_y + y) * _cells_x + x
    std::vector<uint64_t> _cell_held; // what each cell was joined from (its pieces, tiles and places), to pass it over
    std::vector<bool> _cell_joined;
    std::vector<MeshInstance3D *> _pictures; // by the map's chunk index
    std::vector<std::pair<String, Ref<Material>>> _paints; // the paints, shared by every chunk
    Array _hits;
    bool _pictures_changed = false; // a part drawn from its picture came or went: the chunks' pictures are rebuilt too
    void rejoin(std::vector<int32_t> chunks); // the cells of the chunks redrawn that changed
    void join_cell(int cell);
    void join_pictures(int chunk);
    int blast(const Vector3i &tile, int power, std::vector<int32_t> &redrawn);
    bool on_map(const Vector3i &tile) const;

protected:
    static void _bind_methods();

public:
    ~TftdUsoTarget();
    static TftdUsoTarget *make(const String &tftd_root, const String &uso_type, int depth);
    // A hit of `power` at `local_point` (the node's own space, before any scale): the battle's high-explosive blast at
    // the tile of the sub nearest it. Returns {tile, power, destroyed: parts knocked out}.
    Dictionary hit(const Vector3 &local_point, int power);
    Dictionary hit_tile(const Vector3i &tile, int power); // the same at a tile of the map
    Array hits() const; // every {tile, power} so far
    void hit_tiles(const Array &list); // blows them again, in order, and keeps them
    Vector3i tile_at(const Vector3 &local_point) const; // the nearest tile with something of the sub in it
    Vector3 tile_point(const Vector3i &tile) const; // a tile's middle, in the node's own space
    PackedStringArray tile_part_names(const Vector3i &tile) const;
    Vector3i get_map_size() const;
    // {tile, power} out of a hit as kept, or as saved (its tile a Vector3i, a Vector3, [x, y, z] or "(x, y, z)").
    static bool read_hit(const Variant &entry, Vector3i &tile, int &power);
};

} // namespace godot
