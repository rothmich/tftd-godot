#include "bridge/tftd_uso_target.h"
#include "bridge/tftd_map_node.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

void TftdUsoTarget::_bind_methods() {
    ClassDB::bind_method(D_METHOD("hit", "local_point", "power"), &TftdUsoTarget::hit);
    ClassDB::bind_method(D_METHOD("hit_tile", "tile", "power"), &TftdUsoTarget::hit_tile);
    ClassDB::bind_method(D_METHOD("hits"), &TftdUsoTarget::hits);
    ClassDB::bind_method(D_METHOD("hit_tiles", "list"), &TftdUsoTarget::hit_tiles);
    ClassDB::bind_method(D_METHOD("tile_at", "local_point"), &TftdUsoTarget::tile_at);
    ClassDB::bind_method(D_METHOD("tile_point", "tile"), &TftdUsoTarget::tile_point);
    ClassDB::bind_method(D_METHOD("tile_part_names", "tile"), &TftdUsoTarget::tile_part_names);
    ClassDB::bind_method(D_METHOD("get_map_size"), &TftdUsoTarget::get_map_size);
}

TftdUsoTarget::~TftdUsoTarget() {
    if (_map) memdelete(_map);
    _map = nullptr;
}

Node3D *TftdMapNode::build_uso_target(const String &tftd_root, const String &uso_type, int depth) {
    return TftdUsoTarget::make(tftd_root, uso_type, depth);
}

// The sub's map as build_uso_model sets it down and shows it (the same sets, depth, pieces and paint), kept; each chunk
// of it joined on its own around the middle of the whole, so that a chunk can be joined again after a hit.
TftdUsoTarget *TftdUsoTarget::make(const String &tftd_root, const String &uso_type, int depth) {
    const String map_name = TftdMapNode::uso_map(uso_type);
    if (map_name.is_empty()) {
        UtilityFunctions::push_warning("No alien sub of the type '", uso_type, "'");
        return nullptr;
    }
    depth = std::clamp(depth, 0, 3);
    tftd::Battlefield field;
    try {
        field = tftd::uso_alone(tftd_root.utf8().get_data(), map_name.utf8().get_data());
    } catch (const std::exception &e) {
        UtilityFunctions::push_warning("No alien sub '", map_name, "' under ", tftd_root, ": ", e.what());
        return nullptr;
    }
    auto *map = memnew(TftdMapNode);
    map->_craft_model = "blender";
    map->_field = std::move(field);
    map->_model_only = true;
    map->_model_pictures = true;
    map->show_map(tftd_root, map->_field.sets, std::move(map->_field.map), depth, map_name);
    // Every piece the map may come to show (its die parts too) read now, not at the first hit.
    for (const Ref<ArrayMesh> &m : map->_part_models) {
        if (m.is_null()) continue;
        for (int sf = 0; sf < m->get_surface_count(); ++sf) TftdMapNode::kept_surface(m, sf);
    }
    AABB box;
    int pieces = 0;
    {
        std::vector<TftdMapNode::JoinPart> all;
        for (size_t i = 0; i < map->_chunk_meshes.size(); ++i) {
            const int level = static_cast<int>(i / (static_cast<size_t>(map->_chunks_x) * map->_chunks_y));
            Node3D *root = level < static_cast<int>(map->_level_roots.size()) ? map->_level_roots[level] : nullptr;
            TftdMapNode::add_join_parts(root, map->_chunk_meshes[i], true, all, &box, pieces);
            if (i < map->_chunk_models.size()) TftdMapNode::add_join_parts(root, map->_chunk_models[i], false, all, &box, pieces);
        }
    }
    if (pieces == 0) {
        UtilityFunctions::push_warning("No Blender models of '", map_name, "' (cache/terrain/models)");
        memdelete(map);
        return nullptr;
    }
    auto *out = memnew(TftdUsoTarget);
    out->set_name(map_name);
    out->_map = map;
    out->_middle = Vector3(box.position.x + box.size.x * 0.5f, box.position.y, box.position.z + box.size.z * 0.5f);
    out->_hull = memnew(Node3D);
    out->_hull->set_name("Hull");
    const float turn = TftdMapNode::uso_bow_turn(map_name);
    out->_hull->set_rotation_degrees(Vector3(0, turn, 0));
    out->add_child(out->_hull);
    // Cells of 5 tiles a side, larger on the large maps: no more than 4 by 4 of them on a level.
    const tftd::MapData &md = map->_map_data;
    out->_cell = std::max(5, (std::max<int>(md.cols, md.rows) + 3) / 4);
    out->_cells_x = (md.cols + out->_cell - 1) / out->_cell;
    out->_cells_y = (md.rows + out->_cell - 1) / out->_cell;
    out->_cells.assign(static_cast<size_t>(out->_cells_x) * out->_cells_y * md.levels, nullptr);
    out->_cell_held.assign(out->_cells.size(), 0);
    out->_cell_joined.assign(out->_cells.size(), false);
    out->_pictures.assign(map->_chunk_meshes.size(), nullptr);
    for (size_t i = 0; i < out->_cells.size(); ++i) out->join_cell(static_cast<int>(i));
    for (size_t i = 0; i < out->_pictures.size(); ++i) out->join_pictures(static_cast<int>(i));
    const float r = Math::deg_to_rad(turn);
    const float c = Math::abs(Math::cos(r)), s = Math::abs(Math::sin(r));
    out->set_meta("size", Vector3(box.size.x * c + box.size.z * s, box.size.y, box.size.x * s + box.size.z * c));
    out->set_meta("hull_size", box.size);
    out->set_meta("bow_turn", turn);
    out->set_meta("parts", static_cast<int64_t>(pieces));
    out->set_meta("map", map_name);
    out->set_meta("depth", depth);
    out->set_meta("live", true);
    return out;
}

// A cell's pieces as the map shows them now, joined again into its own mesh.
void TftdUsoTarget::join_cell(int cell) {
    if (cell < 0 || static_cast<size_t>(cell) >= _cells.size()) return;
    const int per_level = _cells_x * _cells_y;
    const int level = cell / per_level, cy = cell / _cells_x % _cells_y, cx = cell % _cells_x;
    const int x0 = cx * _cell, y0 = cy * _cell, x1 = x0 + _cell, y1 = y0 + _cell;
    Node3D *root = level < static_cast<int>(_map->_level_roots.size()) ? _map->_level_roots[level] : nullptr;
    std::vector<TftdMapNode::JoinPart> parts, mine;
    int pieces = 0;
    for (int ky = y0 / tftd::CHUNK_TILES; ky <= (y1 - 1) / tftd::CHUNK_TILES && ky < _map->_chunks_y; ++ky) { // the chunks it lies in
        for (int kx = x0 / tftd::CHUNK_TILES; kx <= (x1 - 1) / tftd::CHUNK_TILES && kx < _map->_chunks_x; ++kx) {
            const size_t c = (static_cast<size_t>(level) * _map->_chunks_y + ky) * _map->_chunks_x + kx;
            if (c < _map->_chunk_models.size()) TftdMapNode::add_join_parts(root, _map->_chunk_models[c], false, parts, nullptr, pieces);
        }
    }
    uint64_t sig = 1469598103934665603ull; // what the cell holds: each piece's mesh, tile and place
    auto mix = [&](const void *data, size_t n) {
        const auto *b = static_cast<const uint8_t *>(data);
        for (size_t i = 0; i < n; ++i) sig = (sig ^ b[i]) * 1099511628211ull;
    };
    for (const TftdMapNode::JoinPart &p : parts) {
        if (p.tile.x < x0 || p.tile.x >= x1 || p.tile.y < y0 || p.tile.y >= y1) continue;
        mine.push_back(p);
        const uint64_t id = p.mesh->get_instance_id();
        const real_t xf[12] = {p.at.basis[0][0], p.at.basis[0][1], p.at.basis[0][2], p.at.basis[1][0], p.at.basis[1][1], p.at.basis[1][2],
            p.at.basis[2][0], p.at.basis[2][1], p.at.basis[2][2], p.at.origin.x, p.at.origin.y, p.at.origin.z};
        mix(&id, sizeof id);
        mix(xf, sizeof xf);
        mix(&p.tile, sizeof p.tile);
    }
    if (static_cast<size_t>(cell) < _cell_held.size() && _cell_held[cell] == sig && _cell_joined[cell]) return; // as it was
    if (static_cast<size_t>(cell) < _cell_held.size()) _cell_held[cell] = sig, _cell_joined[cell] = true;
    Ref<ArrayMesh> mesh;
    if (!mine.empty()) mesh = TftdMapNode::join_parts(mine, _middle, _map->_terrain_mat, _paints);
    if (mesh.is_valid() && mesh->get_surface_count() == 0) mesh.unref();
    MeshInstance3D *&mi = _cells[cell];
    if (!mi && mesh.is_null()) return;
    if (!mi) {
        mi = memnew(MeshInstance3D);
        mi->set_name(String("Cell_") + String::num_int64(cell));
        _hull->add_child(mi);
    }
    mi->set_mesh(mesh);
}

// The parts of a chunk drawn from their pictures (on the subs' maps, nothing to see), as the map shows them now.
void TftdUsoTarget::join_pictures(int chunk) {
    if (chunk < 0 || static_cast<size_t>(chunk) >= _pictures.size()) return;
    const int level = chunk / (_map->_chunks_x * _map->_chunks_y);
    Node3D *root = level < static_cast<int>(_map->_level_roots.size()) ? _map->_level_roots[level] : nullptr;
    std::vector<TftdMapNode::JoinPart> parts;
    int pieces = 0;
    TftdMapNode::add_join_parts(root, _map->_chunk_meshes[chunk], true, parts, nullptr, pieces);
    Ref<ArrayMesh> mesh;
    if (!parts.empty()) mesh = TftdMapNode::join_parts(parts, _middle, _map->_terrain_mat, _paints);
    if (mesh.is_valid() && mesh->get_surface_count() == 0) mesh.unref();
    MeshInstance3D *&mi = _pictures[chunk];
    if (!mi && mesh.is_null()) return;
    if (!mi) {
        mi = memnew(MeshInstance3D);
        mi->set_name(String("Pictures_") + String::num_int64(chunk));
        _hull->add_child(mi);
    }
    mi->set_mesh(mesh);
}

// The chunks the blasts redrew: the cells of those whose pieces are not the same as before joined again (a broken
// part, its die part, a wall's lift under a roof gone), and their pictures if a part drawn from its picture came or went.
void TftdUsoTarget::rejoin(std::vector<int32_t> chunks) {
    const tftd::MapData &m = _map->_map_data;
    std::vector<int32_t> cells;
    std::sort(chunks.begin(), chunks.end());
    chunks.erase(std::unique(chunks.begin(), chunks.end()), chunks.end());
    const int chunk_level = _map->_chunks_x * _map->_chunks_y;
    for (const int32_t c : chunks) { // the cells of the chunks placed again; join_cell passes over those that hold the same
        const int level = c / chunk_level, ky = c / _map->_chunks_x % _map->_chunks_y, kx = c % _map->_chunks_x;
        const int x0 = kx * tftd::CHUNK_TILES, y0 = ky * tftd::CHUNK_TILES;
        const int x1 = std::min<int>(m.cols, x0 + tftd::CHUNK_TILES), y1 = std::min<int>(m.rows, y0 + tftd::CHUNK_TILES);
        for (int y = y0 / _cell; y <= (y1 - 1) / _cell; ++y) {
            for (int x = x0 / _cell; x <= (x1 - 1) / _cell; ++x) cells.push_back((level * _cells_y + y) * _cells_x + x);
        }
    }
    std::sort(cells.begin(), cells.end());
    cells.erase(std::unique(cells.begin(), cells.end()), cells.end());
    const bool pictures = _pictures_changed;
    _pictures_changed = false;
    for (const int32_t c : cells) join_cell(c);
    if (pictures) {
        for (const int32_t c : chunks) join_pictures(c);
    }
}

bool TftdUsoTarget::on_map(const Vector3i &t) const {
    const tftd::MapData &m = _map->_map_data;
    return t.x >= 0 && t.y >= 0 && t.z >= 0 && t.x < m.cols && t.y < m.rows && t.z < m.levels;
}

// The battle's own blast (TftdMapNode::explode_at: high explosive, radius power / 20, its parts broken as the battle
// breaks them), and its redraw (show_broken: the chunks around what changed and the one above rebuilt, their pieces
// placed again by place_chunk_models; the pictures only where a part drawn from its picture came or went - on the
// subs' maps, never). Returns the parts it changed; adds the chunks redrawn.
int TftdUsoTarget::blast(const Vector3i &tile, int power, std::vector<int32_t> &redrawn) {
    const std::vector<tftd::MapTile> before = _map->_map_data.tiles;
    // explode_at without its look round (nobody here to see): the blast as the battle sets it off
    tftd::WeaponType he{};
    he.key = "blast";
    he.power = power;
    he.damage_type = 2;
    he.blast_radius = power / 20;
    Dictionary res;
    _map->_no_redraw = true; // the rules only: the pieces are placed again below, where they changed
    _map->explode(tile, he, nullptr, 0.0f, res);
    _map->_no_redraw = false;
    const tftd::MapData &m = _map->_map_data;
    int changed = 0;
    bool pictures = false;
    std::vector<int32_t> chunks;
    for (size_t i = 0; i < before.size() && i < m.tiles.size(); ++i) {
        const tftd::MapTile &a = before[i], &b = m.tiles[i];
        const int n = (a.floor != b.floor) + (a.west_wall != b.west_wall) + (a.north_wall != b.north_wall) + (a.object != b.object);
        if (n == 0) continue;
        changed += n;
        for (const uint16_t part : {a.floor, a.west_wall, a.north_wall, a.object, b.floor, b.west_wall, b.north_wall, b.object}) {
            if (part > 1 && (part >= _map->_part_models.size() || _map->_part_models[part].is_null())) pictures = true;
        }
        const int x = static_cast<int>(i % m.cols), y = static_cast<int>(i / m.cols % m.rows), z = static_cast<int>(i / (static_cast<size_t>(m.cols) * m.rows));
        _map->chunks_around(Vector3i(x, y, z), chunks);
    }
    std::sort(chunks.begin(), chunks.end());
    chunks.erase(std::unique(chunks.begin(), chunks.end()), chunks.end());
    const int per_level = _map->_chunks_x * _map->_chunks_y;
    for (const int32_t c : chunks) {
        const int cx = c % _map->_chunks_x, cy = c / _map->_chunks_x % _map->_chunks_y, level = c / per_level;
        if (pictures) {
            _map->rebuild_chunk(cx, cy, level);
        } else {
            _map->place_chunk_models(cx, cy, level);
        }
        redrawn.push_back(c);
    }
    _pictures_changed = _pictures_changed || pictures;
    return changed;
}

Dictionary TftdUsoTarget::hit_tile(const Vector3i &tile, int power) {
    Dictionary res;
    res["tile"] = tile;
    res["power"] = power;
    res["destroyed"] = 0;
    if (!_map || !on_map(tile) || power <= 0) return res;
    std::vector<int32_t> chunks;
    res["destroyed"] = blast(tile, power, chunks);
    rejoin(chunks);
    Dictionary kept;
    kept["tile"] = tile;
    kept["power"] = power;
    _hits.push_back(kept);
    return res;
}

Dictionary TftdUsoTarget::hit(const Vector3 &local_point, int power) {
    return hit_tile(tile_at(local_point), power);
}

Array TftdUsoTarget::hits() const { return _hits.duplicate(true); }

void TftdUsoTarget::hit_tiles(const Array &list) {
    if (!_map) return;
    std::vector<int32_t> chunks;
    for (int64_t i = 0; i < list.size(); ++i) {
        Vector3i tile;
        int power = 0;
        if (!read_hit(list[i], tile, power) || !on_map(tile) || power <= 0) continue;
        blast(tile, power, chunks);
        Dictionary kept;
        kept["tile"] = tile;
        kept["power"] = power;
        _hits.push_back(kept);
    }
    rejoin(chunks);
}

Vector3i TftdUsoTarget::tile_at(const Vector3 &local_point) const {
    if (!_map || !_hull) return Vector3i();
    const Vector3 p = _hull->get_transform().affine_inverse().xform(local_point) + _middle;
    const tftd::MapData &m = _map->_map_data;
    Vector3i best(-1, -1, -1);
    float best_d = 1e30f;
    for (int z = 0; z < m.levels; ++z) {
        for (int y = 0; y < m.rows; ++y) {
            for (int x = 0; x < m.cols; ++x) {
                const tftd::MapTile &t = m.at(x, y, z);
                if (t.floor <= 1 && t.west_wall <= 1 && t.north_wall <= 1 && t.object <= 1) continue; // nothing of the sub
                const Vector3 c((x + 0.5f) * tftd::TILE_XY, (z + 0.5f) * tftd::TILE_Z, (y + 0.5f) * tftd::TILE_XY);
                const float d = c.distance_squared_to(p);
                if (d < best_d) best_d = d, best = Vector3i(x, y, z);
            }
        }
    }
    if (best.x >= 0) return best;
    return Vector3i(std::clamp(static_cast<int>(p.x / tftd::TILE_XY), 0, m.cols - 1), std::clamp(static_cast<int>(p.z / tftd::TILE_XY), 0, m.rows - 1),
        std::clamp(static_cast<int>(p.y / tftd::TILE_Z), 0, m.levels - 1));
}

Vector3 TftdUsoTarget::tile_point(const Vector3i &tile) const {
    if (!_hull) return Vector3();
    const Vector3 c((tile.x + 0.5f) * tftd::TILE_XY, (tile.z + 0.5f) * tftd::TILE_Z, (tile.y + 0.5f) * tftd::TILE_XY);
    return _hull->get_transform().xform(c - _middle);
}

PackedStringArray TftdUsoTarget::tile_part_names(const Vector3i &tile) const {
    return _map ? _map->get_tile_part_names(tile) : PackedStringArray();
}

Vector3i TftdUsoTarget::get_map_size() const {
    return _map ? Vector3i(_map->_map_data.cols, _map->_map_data.rows, _map->_map_data.levels) : Vector3i();
}

bool TftdUsoTarget::read_hit(const Variant &entry, Vector3i &tile, int &power) {
    if (entry.get_type() != Variant::DICTIONARY) return false;
    const Dictionary d = entry;
    const Variant t = d.get("tile", Variant());
    power = static_cast<int>(d.get("power", 0));
    switch (t.get_type()) {
        case Variant::VECTOR3I: tile = t; return true;
        case Variant::VECTOR3: {
            const Vector3 v = t;
            tile = Vector3i(static_cast<int>(Math::round(v.x)), static_cast<int>(Math::round(v.y)), static_cast<int>(Math::round(v.z)));
            return true;
        }
        case Variant::ARRAY: case Variant::PACKED_INT32_ARRAY: case Variant::PACKED_FLOAT64_ARRAY: case Variant::PACKED_INT64_ARRAY: case Variant::PACKED_FLOAT32_ARRAY: {
            const Array a = t;
            if (a.size() < 3) return false;
            tile = Vector3i(static_cast<int>(a[0]), static_cast<int>(a[1]), static_cast<int>(a[2]));
            return true;
        }
        case Variant::STRING: { // as JSON keeps a Vector3i: "(x, y, z)"
            const PackedStringArray p = String(t).replace("(", "").replace(")", "").split(",");
            if (p.size() < 3) return false;
            tile = Vector3i(p[0].strip_edges().to_int(), p[1].strip_edges().to_int(), p[2].strip_edges().to_int());
            return true;
        }
        default: return false;
    }
}

// A crash site: each hit the sub took in the interception, blown again where the sub lies, by the battle's own blasts
// (explode_at), before anybody is on the battlefield. Returns how many were blown.
int TftdMapNode::apply_uso_hits(const Array &hits) {
    if (_field.uso.x < 0) return 0;
    int done = 0;
    for (int64_t i = 0; i < hits.size(); ++i) {
        Vector3i tile;
        int power = 0;
        if (!TftdUsoTarget::read_hit(hits[i], tile, power) || power <= 0) continue;
        const Vector3i at = tile + _field.uso;
        if (at.x < 0 || at.y < 0 || at.z < 0 || at.x >= _map_data.cols || at.y >= _map_data.rows || at.z >= _map_data.levels) continue;
        explode_at(at, power, 2);
        ++done;
    }
    return done;
}

PackedStringArray TftdMapNode::get_tile_part_names(const Vector3i &t) const {
    PackedStringArray out;
    if (t.x < 0 || t.y < 0 || t.z < 0 || t.x >= _map_data.cols || t.y >= _map_data.rows || t.z >= _map_data.levels) return out;
    const tftd::MapTile &tile = _map_data.at(t.x, t.y, t.z);
    for (const uint16_t part : {tile.floor, tile.west_wall, tile.north_wall, tile.object}) {
        out.push_back(part && part < _mcd_names.size() ? String(_mcd_names[part].c_str()) : String());
    }
    return out;
}
