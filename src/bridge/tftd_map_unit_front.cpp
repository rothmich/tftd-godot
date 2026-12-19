// Nothing drawn over a unit that the game would not draw over it.
//
// The game draws the map a tile at a time, back to front, and on each tile its floor, walls and object and then the
// unit standing there; with the view on a level, nothing of the levels above it. So a unit is never covered by the
// object of its own tile (a bush, a weed, the rock it stands on), and nothing of a higher level covers it.
// - The terrain shaders set the faces of a unit's own tile's object that lie between the eye and the unit's body back
//   to just behind it, so the unit is drawn over them (shaders/unit_front.gdshaderinc); here they are told every frame
//   where the units on show stand.
// - A model that reaches above the top of its level (a wall stretched up to the modelled roof of the level above, an
//   aerial on the Triton's roof) is cut at that top while its level is the one on show, as the game's pictures end there.
#include "bridge/tftd_map_node.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/material.hpp>
#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/classes/object.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/core/object.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_float32_array.hpp>
#include <godot_cpp/variant/packed_vector2_array.hpp>

#include <algorithm>
#include <cmath>

using namespace godot;

namespace {

constexpr int FRONT_UNITS = 48; // as many as unit_front.gdshaderinc holds

struct Corner {
    Vector3 v, n;
    float t[4] = {0, 0, 0, 1};
    Color c;
    Vector2 uv, uv2;
};

Corner blend(const Corner &a, const Corner &b, float f) {
    Corner r;
    r.v = a.v.lerp(b.v, f);
    r.n = a.n.lerp(b.n, f);
    if (r.n.length_squared() > 1e-8f) r.n.normalize();
    for (int i = 0; i < 4; ++i) r.t[i] = a.t[i] + (b.t[i] - a.t[i]) * f;
    r.c = a.c.lerp(b.c, f);
    r.uv = a.uv.lerp(b.uv, f);
    r.uv2 = a.uv2.lerp(b.uv2, f);
    return r;
}

// The mesh with everything above the height h (in its own space) cut away; a surface with nothing left goes (the
// models cut here carry their materials on the mesh, or one for the whole instance).
Ref<ArrayMesh> cut_above(const Ref<Mesh> &mesh, float h) {
    Ref<ArrayMesh> out;
    out.instantiate();
    for (int s = 0; s < mesh->get_surface_count(); ++s) {
        const Array a = mesh->surface_get_arrays(s);
        const PackedVector3Array V = a[Mesh::ARRAY_VERTEX];
        const PackedVector3Array N = a[Mesh::ARRAY_NORMAL];
        const PackedFloat32Array T = a[Mesh::ARRAY_TANGENT];
        const PackedColorArray C = a[Mesh::ARRAY_COLOR];
        const PackedVector2Array UV = a[Mesh::ARRAY_TEX_UV];
        const PackedVector2Array UV2 = a[Mesh::ARRAY_TEX_UV2];
        const PackedInt32Array I = a[Mesh::ARRAY_INDEX];
        const bool has_n = N.size() == V.size(), has_t = T.size() == V.size() * 4, has_c = C.size() == V.size();
        const bool has_uv = UV.size() == V.size(), has_uv2 = UV2.size() == V.size();
        auto corner = [&](int i) {
            Corner k;
            k.v = V[i];
            if (has_n) k.n = N[i];
            if (has_t) for (int j = 0; j < 4; ++j) k.t[j] = T[i * 4 + j];
            if (has_c) k.c = C[i];
            if (has_uv) k.uv = UV[i];
            if (has_uv2) k.uv2 = UV2[i];
            return k;
        };
        std::vector<Corner> kept;
        const Ref<ArrayMesh> arrays_mesh = mesh;
        const bool triangles = arrays_mesh.is_null() || arrays_mesh->surface_get_primitive_type(s) == Mesh::PRIMITIVE_TRIANGLES;
        const int count = I.is_empty() ? static_cast<int>(V.size()) : static_cast<int>(I.size());
        for (int f = 0; triangles && f + 2 < count; f += 3) {
            Corner in[3];
            for (int j = 0; j < 3; ++j) in[j] = corner(I.is_empty() ? f + j : I[f + j]);
            Corner poly[4];
            int n = 0;
            for (int j = 0; j < 3; ++j) { // what lies at or under h
                const Corner &p = in[j], &q = in[(j + 1) % 3];
                const bool p_in = p.v.y <= h, q_in = q.v.y <= h;
                if (p_in) poly[n++] = p;
                if (p_in != q_in) poly[n++] = blend(p, q, (h - p.v.y) / (q.v.y - p.v.y));
            }
            for (int j = 1; j + 1 < n; ++j) {
                if ((poly[j].v - poly[0].v).cross(poly[j + 1].v - poly[0].v).length_squared() < 1e-12f) continue; // no area
                kept.push_back(poly[0]);
                kept.push_back(poly[j]);
                kept.push_back(poly[j + 1]);
            }
        }
        if (kept.empty()) continue; // nothing of it left
        PackedVector3Array ov, on;
        PackedFloat32Array ot;
        PackedColorArray oc;
        PackedVector2Array ouv, ouv2;
        for (const Corner &k : kept) {
            ov.push_back(k.v);
            if (has_n) on.push_back(k.n);
            if (has_t) for (int j = 0; j < 4; ++j) ot.push_back(k.t[j]);
            if (has_c) oc.push_back(k.c);
            if (has_uv) ouv.push_back(k.uv);
            if (has_uv2) ouv2.push_back(k.uv2);
        }
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX] = ov;
        if (has_n) arrays[Mesh::ARRAY_NORMAL] = on;
        if (has_t) arrays[Mesh::ARRAY_TANGENT] = ot;
        if (has_c) arrays[Mesh::ARRAY_COLOR] = oc;
        if (has_uv) arrays[Mesh::ARRAY_TEX_UV] = ouv;
        if (has_uv2) arrays[Mesh::ARRAY_TEX_UV2] = ouv2;
        out->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
        out->surface_set_material(out->get_surface_count() - 1, mesh->surface_get_material(s));
    }
    return out;
}

} // namespace

void TftdMapNode::_process(double) {
    update_unit_front();
}

void TftdMapNode::update_unit_front() {
    if (_terrain_mat.is_null()) return;
    PackedVector4Array feet, tiles;
    int n = 0;
    for (TftdUnitNode *u : _units) {
        if (n >= FRONT_UNITS) break;
        if (!u || !u->is_alive() || !u->is_inside_tree() || !u->is_visible_in_tree()) continue;
        const Vector3 at = u->get_global_position();
        const Vector3i t = u->get_grid_pos();
        feet.push_back(Vector4(at.x, at.y, at.z, 1.9f));
        tiles.push_back(Vector4(static_cast<float>(t.x), static_cast<float>(t.y), static_cast<float>(t.z), static_cast<float>(u->get_size())));
        ++n;
    }
    feet.resize(FRONT_UNITS);
    tiles.resize(FRONT_UNITS);
    const Ref<Shader> shader = _terrain_mat->get_shader();
    const uint64_t shader_id = shader.is_valid() ? shader->get_instance_id() : 0;
    if (n == _front_count && feet == _front_feet && tiles == _front_tiles &&
            uint64_t(_terrain_mat->get_meta("front_shader", 0)) == shader_id) return;
    _front_count = n;
    _front_feet = feet;
    _front_tiles = tiles;
    _terrain_mat->set_meta("front_shader", shader_id);
    _terrain_mat->set_shader_parameter("unit_count", n);
    _terrain_mat->set_shader_parameter("unit_feet", feet);
    _terrain_mat->set_shader_parameter("unit_tile", tiles);
}

// mi hangs under the root of level (placed in the level's frame, which is the world's). If it reaches above the
// level's top, it gets a form cut there for when this level is the one on show: a wall stretched up to the roof of
// the level above is stretched only to the top, anything else has what is above cut away.
void TftdMapNode::cut_at_ceiling(MeshInstance3D *mi, int level) {
    if (!mi) return;
    const Ref<Mesh> mesh = mi->get_mesh();
    if (mesh.is_null()) return;
    const float ceiling = (level + 1) * tftd::TILE_Z;
    const Vector3 pos = mi->get_position(), scale = mi->get_scale();
    const AABB box = mesh->get_aabb();
    if (pos.y + box.get_end().y * scale.y <= ceiling + 0.02f || scale.y <= 1e-4f) return;
    mi->set_meta("cut_level", level);
    if (scale.y != 1.0f && pos.y + box.get_end().y <= ceiling + 0.02f) {
        mi->set_meta("full_scale", scale);
        mi->set_meta("cut_scale", Vector3(scale.x, std::max(1e-3f, (ceiling - 0.01f - pos.y) / box.get_end().y), scale.z));
    } else {
        const float h = (ceiling - pos.y) / scale.y;
        const String key = String("cut_") + String::num_int64(static_cast<int64_t>(std::lround(h * 1000.0f)));
        Ref<ArrayMesh> cut = mesh->has_meta(key) ? Ref<ArrayMesh>(mesh->get_meta(key)) : Ref<ArrayMesh>();
        if (cut.is_null()) {
            cut = cut_above(mesh, h);
            mesh->set_meta(key, cut);
        }
        mi->set_meta("full_mesh", mesh);
        mi->set_meta("cut_mesh", cut);
    }
    _ceiling_cuts.push_back(ObjectID(mi->get_instance_id()));
    const bool cut_now = level == _visible_level;
    if (mi->has_meta("cut_scale")) mi->set_scale(cut_now ? Vector3(mi->get_meta("cut_scale")) : scale);
    else if (cut_now) mi->set_mesh(mi->get_meta("cut_mesh"));
}

void TftdMapNode::show_ceiling_cuts() {
    size_t kept = 0;
    for (size_t i = 0; i < _ceiling_cuts.size(); ++i) {
        auto *mi = Object::cast_to<MeshInstance3D>(ObjectDB::get_instance(_ceiling_cuts[i]));
        if (!mi) continue;
        _ceiling_cuts[kept++] = _ceiling_cuts[i];
        const bool cut = int(mi->get_meta("cut_level", -1)) == _visible_level;
        if (mi->has_meta("cut_scale")) {
            const Vector3 full = mi->get_meta("full_scale"), cut_scale = mi->get_meta("cut_scale");
            const Vector3 now = mi->get_scale();
            if (now.is_equal_approx(full) || now.is_equal_approx(cut_scale)) mi->set_scale(cut ? cut_scale : full); // not if a door moves it
        } else {
            const Ref<Mesh> full = mi->get_meta("full_mesh"), cut_mesh = mi->get_meta("cut_mesh");
            const Ref<Mesh> now = mi->get_mesh();
            if (now == full || now == cut_mesh) mi->set_mesh(cut ? cut_mesh : full); // not if another form was put in
        }
    }
    _ceiling_cuts.resize(kept);
}
