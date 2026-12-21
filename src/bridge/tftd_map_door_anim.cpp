// Doors on the move, for the eye only. The rules swap a door for its open record (or back) at once, as before, and
// the chunk shows the record's model at once; here the leaf that went (or came) is drawn moving for a moment over it:
// a sub's or a craft's sliding leaf runs into the wall, drops into the deck or rises into its header, the inner sub
// door parts up and down along its seam, a hinged door swings on its hinge.
//
// The leaf is what the shut record's model has and the open one's has not (triangle by triangle: the jamb, sill and
// frame they share stay put, drawn by the open record's model). How it moves comes from the two models: which side
// the open record keeps its stub or jamb on, where its sill or header is, where the swung leaf of a hinged door lies
// (its hinge is the one turn of a quarter that brings the shut leaf there). The moving leaf is cut where it goes into
// the wall, the jamb, the deck or the header, so nothing of it shows past them.
#include "bridge/tftd_map_node.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/cpu_particles3d.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/scene_tree_timer.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/sphere_mesh.hpp>
#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/scene_tree.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

#include <algorithm>
#include <array>
#include <cmath>
#include <map>
#include <set>

using namespace godot;

namespace {
constexpr float BIG = 1e9f;
constexpr float PI_F = 3.14159265f;

struct Vtx {
    Vector3 p, n;
    Vector2 uv;
    Color color = Color(1,1,1,1);
    float t[4] = {1, 0, 0, 1};
};

Vtx lerp_vtx(const Vtx &a, const Vtx &b, float k) {
    Vtx v;
    v.p = a.p.lerp(b.p, k);
    v.n = a.n.lerp(b.n, k);
    v.color = a.color.lerp(b.color, k);
    v.uv = a.uv.lerp(b.uv, k);
    for (int i = 0; i < 4; ++i) v.t[i] = a.t[i] + (b.t[i] - a.t[i]) * k;
    return v;
}

struct Surf {
    Ref<Material> mat;
    bool has_uv = false, has_tan = false;
    std::vector<Vtx> tris; // three by three
};

// One moving piece of a door: its triangles in the tile's model space (x east 0..2, y up, z south 0..2), the way it
// goes at full travel, and the box it shows within (outside it the piece is inside a wall, the deck or the header).
struct Piece {
    std::vector<Surf> surfs;
    Vector3 shift;           // a slide, at full travel
    float turn = 0.0f;       // a swing about the upright through `pivot`, radians at full travel
    Vector3 pivot;
    Vector3 clip_lo{-BIG, -BIG, -BIG}, clip_hi{BIG, BIG, BIG};
    // A face of the box that moves with the door (a wipe): along `wipe_axis` the low face (wipe_hi false) or the high
    // one goes from `wipe_from` shut to `wipe_to` open.
    int wipe_axis = -1;
    bool wipe_hi = false;
    float wipe_from = 0.0f, wipe_to = 0.0f;
};

enum Kind { NONE, SLIDE, DROP, LIFT, SPLIT, HINGE };
const char *KIND_NAMES[] = {"none", "slide", "drop", "lift", "split", "hinge"};

struct Rig {
    Kind kind = NONE;
    std::vector<Piece> pieces;
    float seconds = 0.45f;
    AABB puff; // under water: where the gap opens, a puff of bubbles comes out (model space)
    // While it moves, what the wall's own model shows under it (the open record's model without its stub: the stub is
    // wiped in as the leaf runs into it, so neither end of the move changes anything when the record's model returns).
    Ref<ArrayMesh> frame;
};

Ref<ArrayMesh> pose_mesh(const Rig &rig, float k);

using TriKey = std::array<int, 9>;

TriKey tri_key(const Vector3 &a, const Vector3 &b, const Vector3 &c) {
    std::array<std::array<int, 3>, 3> v;
    const Vector3 *p[3] = {&a, &b, &c};
    for (int i = 0; i < 3; ++i) {
        v[i] = {static_cast<int>(std::lround(p[i]->x * 500.0f)), static_cast<int>(std::lround(p[i]->y * 500.0f)),
                static_cast<int>(std::lround(p[i]->z * 500.0f))};
    }
    std::sort(v.begin(), v.end());
    return {v[0][0], v[0][1], v[0][2], v[1][0], v[1][1], v[1][2], v[2][0], v[2][1], v[2][2]};
}

// Every triangle of a mesh, surface by surface.
std::vector<Surf> mesh_tris(const Ref<ArrayMesh> &mesh) {
    std::vector<Surf> out;
    if (mesh.is_null()) return out;
    for (int s = 0; s < mesh->get_surface_count(); ++s) {
        if (mesh->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES) continue;
        const Array arr = mesh->surface_get_arrays(s);
        const PackedVector3Array pos = arr[Mesh::ARRAY_VERTEX];
        const PackedVector3Array nrm = arr[Mesh::ARRAY_NORMAL];
        const PackedFloat32Array tan = arr[Mesh::ARRAY_TANGENT];
        const PackedColorArray colors = arr[Mesh::ARRAY_COLOR];
        const PackedVector2Array uv = arr[Mesh::ARRAY_TEX_UV];
        PackedInt32Array idx = arr[Mesh::ARRAY_INDEX];
        if (idx.is_empty()) {
            for (int i = 0; i < pos.size(); ++i) idx.push_back(i);
        }
        Surf sf;
        sf.mat = mesh->surface_get_material(s);
        sf.has_uv = uv.size() == pos.size();
        sf.has_tan = tan.size() == pos.size() * 4;
        for (int i = 0; i + 2 < idx.size(); i += 3) {
            for (int k = 0; k < 3; ++k) {
                const int j = idx[i + k];
                Vtx v;
                v.p = pos[j];
                v.n = nrm.size() == pos.size() ? nrm[j] : Vector3(0, 1, 0);
                if (colors.size() == pos.size()) v.color = colors[j];
                if (sf.has_uv) v.uv = uv[j];
                if (sf.has_tan) {
                    for (int q = 0; q < 4; ++q) v.t[q] = tan[j * 4 + q];
                }
                sf.tris.push_back(v);
            }
        }
        out.push_back(std::move(sf));
    }
    return out;
}

void grow(AABB &box, bool &any, const Vector3 &p) {
    if (!any) {
        box = AABB(p, Vector3());
        any = true;
    } else {
        box.expand_to(p);
    }
}

// The inner sub door's seam (UINT3_02 and _05, tools/blender/terrain/models/UINT3): along the wall (0..1 of the
// tile), up (0..1 of a level); the halves meet on it.
const float SEAM[][2] = {{0.0f, 0.42f}, {0.12f, 0.42f}, {0.12f, 0.50f}, {0.22f, 0.50f}, {0.22f, 0.40f}, {0.32f, 0.40f},
                         {0.32f, 0.56f}, {0.42f, 0.56f}, {0.42f, 0.47f}, {0.55f, 0.47f}, {0.55f, 0.63f}, {0.66f, 0.63f},
                         {0.66f, 0.55f}, {0.78f, 0.55f}, {0.78f, 0.66f}, {0.88f, 0.66f}, {0.88f, 0.60f}, {1.0f, 0.60f}};

float seam_at(float a) { // a: along the wall, 0..1; the seam's height there, 0..1 of a level
    float u = SEAM[0][1];
    for (const auto &s : SEAM) {
        if (a >= s[0]) u = s[1];
    }
    return u;
}

bool is_split_door(const std::string &name) { return name == "UINT3_02" || name == "UINT3_05"; }

// Clip a polygon to one side of an axis plane: keep coordinate `axis` >= v (keep_above) or <= v.
void clip_poly(std::vector<Vtx> &poly, int axis, float v, bool keep_above) {
    if (poly.empty()) return;
    std::vector<Vtx> out;
    out.reserve(poly.size() + 2);
    auto inside = [&](const Vtx &p) { return keep_above ? p.p[axis] >= v : p.p[axis] <= v; };
    for (size_t i = 0; i < poly.size(); ++i) {
        const Vtx &a = poly[i], &b = poly[(i + 1) % poly.size()];
        const bool ia = inside(a), ib = inside(b);
        if (ia) out.push_back(a);
        if (ia != ib) {
            const float k = (v - a.p[axis]) / (b.p[axis] - a.p[axis]);
            out.push_back(lerp_vtx(a, b, k));
        }
    }
    poly.swap(out);
}

// Ease: quick start, soft settle with a small bump past the end (opening); closing comes back and thuds home.
float ease_in_out(float t) { return t < 0.5f ? 4.0f * t * t * t : 1.0f - std::pow(-2.0f * t + 2.0f, 3.0f) / 2.0f; }
float bump(float t, float from, float size) {
    if (t <= from) return 0.0f;
    return size * std::sin(static_cast<float>(PI_F) * std::clamp((t - from) / (1.0f - from), 0.0f, 1.0f));
}
float travel_at(Kind kind, bool opening, float t) {
    t = std::clamp(t, 0.0f, 1.0f);
    if (kind == HINGE) {
        if (!opening) return 1.0f - ease_in_out(t);
        // Ease out onto its stop, then a little rebound off it and settle: never past the open record's leaf (it lies
        // along the next wall or fence, and a swing past it would put the leaf through that).
        if (t < 0.8f) {
            const float q = 1.0f - t / 0.8f;
            return 1.0f - q * q * q;
        }
        return 1.0f - 0.025f * std::sin(PI_F * (t - 0.8f) / 0.2f);
    }
    if (opening) return ease_in_out(t) + bump(t, 0.6f, 0.035f);
    return 1.0f - ease_in_out(t) + bump(t, 0.8f, 0.025f);
}
} // namespace

struct TftdMapNode::DoorMotion {
    std::map<std::pair<uint16_t, int>, Rig> rigs; // by shut record and wall (1 west, 2 north)
    struct Anim {
        Vector3i tile;
        int slot = 1;
        uint16_t closed = 0, open = 0;
        bool opening = true;
        float t = 0.0f;
        ObjectID node, taken;
    };
    std::vector<Anim> anims;
    bool ticking = false;
    uint64_t last_frame = 0;
    float hold = -1.0f; // tests and pictures: every door held at this much of its way
};

namespace {
// What moves, and how, for the shut record `closed` in wall `slot` whose open record is `open`.
Rig make_rig(const Ref<ArrayMesh> &closed_mesh, const Ref<ArrayMesh> &open_mesh, int slot, bool sliding, const std::string &name) {
    Rig rig;
    const std::vector<Surf> shut = mesh_tris(closed_mesh), opened = mesh_tris(open_mesh);
    std::set<TriKey> in_open, in_shut;
    AABB open_box, common_box, leaf_box, open_only_box;
    bool any_open = false, any_common = false, any_leaf = false, any_open_only = false;
    for (const Surf &s : opened) {
        for (size_t i = 0; i + 2 < s.tris.size(); i += 3) {
            in_open.insert(tri_key(s.tris[i].p, s.tris[i + 1].p, s.tris[i + 2].p));
            for (int k = 0; k < 3; ++k) grow(open_box, any_open, s.tris[i + k].p);
        }
    }
    std::vector<Surf> leaf;
    for (const Surf &s : shut) {
        Surf l;
        l.mat = s.mat;
        l.has_uv = s.has_uv;
        l.has_tan = s.has_tan;
        for (size_t i = 0; i + 2 < s.tris.size(); i += 3) {
            const TriKey key = tri_key(s.tris[i].p, s.tris[i + 1].p, s.tris[i + 2].p);
            in_shut.insert(key);
            const bool common = in_open.count(key) > 0;
            for (int k = 0; k < 3; ++k) {
                if (common) grow(common_box, any_common, s.tris[i + k].p);
                else {
                    grow(leaf_box, any_leaf, s.tris[i + k].p);
                    l.tris.push_back(s.tris[i + k]);
                }
            }
        }
        if (!l.tris.empty()) leaf.push_back(std::move(l));
    }
    std::vector<Surf> open_only, open_common;
    for (const Surf &s : opened) {
        Surf o, c;
        o.mat = s.mat;
        c.mat = s.mat;
        o.has_uv = c.has_uv = s.has_uv;
        o.has_tan = c.has_tan = s.has_tan;
        for (size_t i = 0; i + 2 < s.tris.size(); i += 3) {
            const bool common = in_shut.count(tri_key(s.tris[i].p, s.tris[i + 1].p, s.tris[i + 2].p)) > 0;
            (common ? c : o).tris.insert((common ? c : o).tris.end(), s.tris.begin() + i, s.tris.begin() + i + 3);
            if (common) continue;
            for (int k = 0; k < 3; ++k) grow(open_only_box, any_open_only, s.tris[i + k].p);
        }
        if (!o.tris.empty()) open_only.push_back(std::move(o));
        if (!c.tris.empty()) open_common.push_back(std::move(c));
    }
    if (!any_leaf) return rig;
    const int along = slot == 2 ? 0 : 2; // a north wall runs east (x), a west one south (z)
    const float W = tftd::TILE_XY, H = tftd::TILE_Z;

    if (!sliding) {
        // A hinged door: the quarter turn about an upright that brings the shut leaf onto the open record's leaf.
        rig.kind = HINGE;
        rig.seconds = 0.4f;
        Piece pc;
        pc.surfs = std::move(leaf);
        const Vector3 lc = leaf_box.get_center(), ls = leaf_box.size;
        float best = BIG, turn = 0.0f;
        Vector3 pivot;
        if (any_open_only) {
            const Vector3 oc = open_only_box.get_center(), os = open_only_box.size;
            const bool fits = std::abs(ls.x - os.z) + std::abs(ls.z - os.x) < 0.35f * W;
            for (const float sgn : {1.0f, -1.0f}) {
                // R(+90): (x, z) -> (z, -x); R(-90): (x, z) -> (-z, x). Solve (I - R) p = oc - R lc.
                const float rx = sgn > 0 ? lc.z : -lc.z, rz = sgn > 0 ? -lc.x : lc.x;
                const float b0 = oc.x - rx, b1 = oc.z - rz;
                const float px = sgn > 0 ? (b0 + b1) / 2.0f : (b0 - b1) / 2.0f;
                const float pz = sgn > 0 ? (b1 - b0) / 2.0f : (b0 + b1) / 2.0f;
                float d = BIG; // from the nearest corner of the shut leaf: a hinge is at its end
                for (const float cx : {leaf_box.position.x, leaf_box.get_end().x}) {
                    for (const float cz : {leaf_box.position.z, leaf_box.get_end().z}) d = std::min(d, Vector2(px - cx, pz - cz).length());
                }
                if (fits && d < best) {
                    best = d;
                    turn = sgn * static_cast<float>(PI_F) / 2.0f;
                    pivot = Vector3(px, 0.0f, pz);
                }
            }
        }
        if (best > 0.3f * W) { // no swung leaf to go by: on its west (north) end, into the tile
            pivot = Vector3(leaf_box.position.x, 0.0f, leaf_box.position.z);
            turn = (slot == 2 ? -1.0f : 1.0f) * static_cast<float>(PI_F) / 2.0f;
        }
        pc.turn = turn;
        pc.pivot = pivot;
        rig.pieces.push_back(std::move(pc));
        // Under the swinging leaf the wall shows the open record's model without its swung leaf (the frame, posts and
        // fence they share): the held-open leaf comes only when the swing has ended, and goes as the closing one starts.
        Rig under;
        Piece still;
        still.surfs = std::move(open_common);
        under.pieces.push_back(std::move(still));
        rig.frame = pose_mesh(under, 0.0f);
        return rig;
    }

    const bool membrane = name == "ORGANIC1_89" || name == "ORGANIC1_92";
    if (is_split_door(name) || membrane) {
        // The halves part on the seam: the lower one down into the sill, the upper one up into the ceiling. What
        // crosses the seam (the ribs, the core) is cut there.
        rig.kind = SPLIT;
        rig.seconds = 0.5f;
        const float floor_y = membrane ? 0.0f : (any_open ? open_box.get_end().y : 0.0f);
        Piece lower, upper;
        lower.shift = Vector3(0, -0.68f * H, 0);
        upper.shift = Vector3(0, 0.66f * H, 0);
        lower.clip_lo.y = floor_y;
        upper.clip_hi.y = H;
        for (const Surf &s : leaf) {
            Surf lo, hi;
            lo.mat = s.mat;
            hi.mat = s.mat;
            lo.has_uv = hi.has_uv = s.has_uv;
            lo.has_tan = hi.has_tan = s.has_tan;
            for (size_t i = 0; i + 2 < s.tris.size(); i += 3) {
                const Vector3 c = (s.tris[i].p + s.tris[i + 1].p + s.tris[i + 2].p) / 3.0f;
                const float cut = membrane ? 1.16f : seam_at(std::clamp(c[along] / W, 0.0f, 1.0f)) * H;
                float y0 = BIG, y1 = -BIG;
                for (int k = 0; k < 3; ++k) {
                    y0 = std::min(y0, s.tris[i + k].p.y);
                    y1 = std::max(y1, s.tris[i + k].p.y);
                }
                if (y1 <= cut + 0.02f * H) {
                    lo.tris.insert(lo.tris.end(), s.tris.begin() + i, s.tris.begin() + i + 3);
                } else if (y0 >= cut - 0.02f * H) {
                    hi.tris.insert(hi.tris.end(), s.tris.begin() + i, s.tris.begin() + i + 3);
                } else {
                    for (int half = 0; half < 2; ++half) {
                        std::vector<Vtx> poly(s.tris.begin() + i, s.tris.begin() + i + 3);
                        clip_poly(poly, 1, cut, half == 1);
                        for (size_t k = 1; k + 1 < poly.size(); ++k) {
                            Surf &to = half ? hi : lo;
                            to.tris.push_back(poly[0]);
                            to.tris.push_back(poly[k]);
                            to.tris.push_back(poly[k + 1]);
                        }
                    }
                }
            }
            if (!lo.tris.empty()) lower.surfs.push_back(std::move(lo));
            if (!hi.tris.empty()) upper.surfs.push_back(std::move(hi));
        }
        rig.pieces.push_back(std::move(lower));
        rig.pieces.push_back(std::move(upper));
        rig.puff = leaf_box;
        rig.puff.position.y = 0.45f * H;
        rig.puff.size.y = 0.2f * H;
        return rig;
    }

    Piece pc;
    pc.surfs = std::move(leaf);
    if (!any_open || open_box.get_end().y < 0.3f * H) {
        // Only a sill left: the leaf drops into the deck.
        rig.kind = DROP;
        rig.seconds = 0.5f;
        const float floor_y = any_open ? open_box.get_end().y : 0.0f;
        pc.clip_lo.y = floor_y;
        pc.shift = Vector3(0, -(leaf_box.get_end().y - floor_y + 0.02f), 0);
        rig.puff = leaf_box;
        rig.puff.position.y = floor_y;
        rig.puff.size.y = 0.1f * H;
    } else if (open_box.position.y > 0.5f * H) {
        // Only a header left: the leaf rolls up into it.
        rig.kind = LIFT;
        rig.seconds = 0.5f;
        const float head = open_box.position.y;
        pc.clip_hi.y = head;
        pc.shift = Vector3(0, head - leaf_box.position.y + 0.02f, 0);
        rig.puff = leaf_box;
        rig.puff.size.y = 0.1f * H;
    } else {
        // Along the wall, to the side the open record keeps its jamb or the leaf's end on.
        rig.kind = SLIDE;
        rig.seconds = 0.45f;
        const float mid = W / 2.0f, dir = open_box.get_center()[along] >= mid ? 1.0f : -1.0f;
        const float l0 = leaf_box.position[along], l1 = leaf_box.get_end()[along];
        float travel = l1 - l0;
        float stub_face = -BIG; // where the open record's stub begins, if the leaf comes to rest on it
        if (any_open_only) {
            const float s0 = open_only_box.position[along], s1 = open_only_box.get_end()[along];
            const float t = dir > 0 ? s0 - l0 : l1 - s1;
            if (t > 0.3f * W && t <= l1 - l0 + 0.01f) {
                travel = t;
                stub_face = dir > 0 ? s0 : s1;
            }
        }
        Vector3 shift;
        shift[along] = dir * travel;
        pc.shift = shift;
        // It goes into the wall beyond the tile, or into the jamb it shares with the open record.
        float lo = 0.0f, hi = W;
        if (any_common && dir > 0 && common_box.get_center()[along] > mid) hi = std::max(mid, common_box.position[along]);
        if (any_common && dir < 0 && common_box.get_center()[along] < mid) lo = std::min(mid, common_box.get_end()[along]);
        pc.clip_lo[along] = lo;
        pc.clip_hi[along] = hi;
        if (stub_face > -BIG) {
            // The open record keeps a stub where the shut one has leaf: shut, all of that span is leaf; open, all of
            // it is stub. A face sweeps across it as the door goes, leaf on one side and stub on the other.
            const float s0 = open_only_box.position[along], s1 = open_only_box.get_end()[along];
            Piece stub;
            stub.surfs = std::move(open_only);
            stub.wipe_axis = along;
            pc.wipe_axis = along;
            if (dir > 0) {
                stub.wipe_hi = false;
                stub.wipe_from = s1 + 0.01f;
                stub.wipe_to = s0 - 0.01f;
                pc.wipe_hi = true;
                pc.wipe_from = std::max(hi, s1 + 0.01f);
                pc.wipe_to = s0 - 0.01f;
            } else {
                stub.wipe_hi = true;
                stub.wipe_from = s0 - 0.01f;
                stub.wipe_to = s1 + 0.01f;
                pc.wipe_hi = false;
                pc.wipe_from = std::min(lo, s0 - 0.01f);
                pc.wipe_to = s1 + 0.01f;
            }
            Rig under;
            Piece still;
            still.surfs = std::move(open_common);
            under.pieces.push_back(std::move(still));
            rig.frame = pose_mesh(under, 0.0f);
            rig.pieces.push_back(std::move(stub));
        }
        rig.puff = leaf_box; // the leaf's end that leaves the gap behind it
        rig.puff.position[along] = dir > 0 ? l0 : l1 - 0.1f * W;
        rig.puff.size[along] = 0.1f * W;
    }
    rig.pieces.push_back(std::move(pc));
    return rig;
}

// The leaf drawn at `k` of its way (0 shut, 1 open).
Ref<ArrayMesh> pose_mesh(const Rig &rig, float k) {
    Ref<ArrayMesh> mesh;
    mesh.instantiate();
    for (const Piece &pc : rig.pieces) {
        const Basis turn(Vector3(0, 1, 0), pc.turn * k);
        const Vector3 shift = pc.shift * k;
        Vector3 clip_lo = pc.clip_lo, clip_hi = pc.clip_hi;
        if (pc.wipe_axis >= 0) {
            const float kk = std::clamp(k, 0.0f, 1.0f);
            const float face = pc.wipe_from + (pc.wipe_to - pc.wipe_from) * kk;
            if (pc.wipe_hi) clip_hi[pc.wipe_axis] = std::min(clip_hi[pc.wipe_axis], face);
            else clip_lo[pc.wipe_axis] = std::max(clip_lo[pc.wipe_axis], face);
        }
        for (const Surf &s : pc.surfs) {
            // Built every frame: gathered in plain vectors (room for the whole leaf), then copied over in one go.
            static thread_local std::vector<Vector3> vpos, vnrm;
            static thread_local std::vector<Vector2> vuv;
            static thread_local std::vector<float> vtan;
            PackedColorArray colors;
            vpos.clear();
            vnrm.clear();
            vuv.clear();
            vtan.clear();
            vpos.reserve(s.tris.size() + 64);
            vnrm.reserve(s.tris.size() + 64);
            std::vector<Vtx> poly;
            for (size_t i = 0; i + 2 < s.tris.size(); i += 3) {
                poly.assign(s.tris.begin() + i, s.tris.begin() + i + 3);
                for (Vtx &v : poly) {
                    if (pc.turn != 0.0f) {
                        v.p = pc.pivot + turn.xform(v.p - pc.pivot);
                        v.n = turn.xform(v.n);
                        const Vector3 t = turn.xform(Vector3(v.t[0], v.t[1], v.t[2]));
                        v.t[0] = t.x, v.t[1] = t.y, v.t[2] = t.z;
                    }
                    v.p += shift;
                }
                // Most triangles lie wholly inside the box (kept as they are) or wholly out of it (dropped): only
                // those across one of its faces are cut.
                bool out = false;
                int cross = 0; // bit 2*axis: across the low face, 2*axis+1: across the high one
                for (int axis = 0; axis < 3 && !out; ++axis) {
                    const float a0 = poly[0].p[axis], a1 = poly[1].p[axis], a2 = poly[2].p[axis];
                    const float mn = std::min({a0, a1, a2}), mx = std::max({a0, a1, a2});
                    if (mx < clip_lo[axis] || mn > clip_hi[axis]) out = true;
                    if (mn < clip_lo[axis]) cross |= 1 << (2 * axis);
                    if (mx > clip_hi[axis]) cross |= 1 << (2 * axis + 1);
                }
                if (out) continue;
                for (int axis = 0; axis < 3 && cross; ++axis) {
                    if (cross & (1 << (2 * axis))) clip_poly(poly, axis, clip_lo[axis], true);
                    if (cross & (1 << (2 * axis + 1))) clip_poly(poly, axis, clip_hi[axis], false);
                }
                for (size_t j = 1; j + 1 < poly.size(); ++j) {
                    for (const Vtx *v : {&poly[0], &poly[j], &poly[j + 1]}) {
                        vpos.push_back(v->p);
                        colors.push_back(v->color);
                        vnrm.push_back(v->n.normalized());
                        if (s.has_uv) vuv.push_back(v->uv);
                        if (s.has_tan) vtan.insert(vtan.end(), v->t, v->t + 4);
                    }
                }
            }
            if (vpos.empty()) continue;
            PackedVector3Array pos, nrm;
            PackedVector2Array uv;
            PackedFloat32Array tan;
            pos.resize(static_cast<int64_t>(vpos.size()));
            nrm.resize(static_cast<int64_t>(vnrm.size()));
            std::copy(vpos.begin(), vpos.end(), pos.ptrw());
            std::copy(vnrm.begin(), vnrm.end(), nrm.ptrw());
            if (s.has_uv) {
                uv.resize(static_cast<int64_t>(vuv.size()));
                std::copy(vuv.begin(), vuv.end(), uv.ptrw());
            }
            if (s.has_tan) {
                tan.resize(static_cast<int64_t>(vtan.size()));
                std::copy(vtan.begin(), vtan.end(), tan.ptrw());
            }
            Array arr;
            arr.resize(Mesh::ARRAY_MAX);
            arr[Mesh::ARRAY_VERTEX] = pos;
            arr[Mesh::ARRAY_COLOR] = colors;
            arr[Mesh::ARRAY_NORMAL] = nrm;
            if (s.has_uv) arr[Mesh::ARRAY_TEX_UV] = uv;
            if (s.has_tan) arr[Mesh::ARRAY_TANGENT] = tan;
            mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arr);
            mesh->surface_set_material(mesh->get_surface_count() - 1, s.mat);
        }
    }
    return mesh;
}
} // namespace

void TftdMapNode::bind_door_motion_methods() {
    ClassDB::bind_method(D_METHOD("get_terrain_instance", "tile", "slot"), &TftdMapNode::door_model_instance);
    ClassDB::bind_method(D_METHOD("get_door_motion_count"), &TftdMapNode::get_door_motion_count);
    ClassDB::bind_method(D_METHOD("set_door_motion_hold", "fraction"), &TftdMapNode::set_door_motion_hold);
    ClassDB::bind_method(D_METHOD("get_door_rig", "part", "slot"), &TftdMapNode::get_door_rig);
}

// DoorKeeper updates the collision map immediately. Wait for the visible leaves
// across the leading edge, including both halves of a platform's exit.
bool TftdMapNode::waiting_for_door(const Vector3i &from, const Vector3i &to, int size) const {
    if (!_door_motion || from.z != to.z) return false;
    for (const auto &a : _door_motion->anims) {
        if (a.tile.z != from.z) continue;
        const bool closing_hinge = !a.opening && tftd::DoorKeeper::swung(_mcd_table, a.open, a.slot == 2);
        if (!a.opening && !closing_hinge) continue;
        const bool west = closing_hinge ? a.slot == 2 : a.slot == 1;
        const int axis = west ? 0 : 1;
        const int cross = 1 - axis;
        if (from[axis] == to[axis]) continue;
        const int edge = to[axis] > from[axis] ? from[axis] + size : from[axis];
        if (a.tile[axis] == edge && a.tile[cross] >= std::min(from[cross], to[cross])
            && a.tile[cross] < std::max(from[cross], to[cross]) + size) return true;
    }
    return false;
}

int TftdMapNode::get_door_motion_count() const { return _door_motion ? static_cast<int>(_door_motion->anims.size()) : 0; }

void TftdMapNode::set_door_motion_hold(float fraction) {
    if (!_door_motion) _door_motion = std::make_shared<DoorMotion>();
    _door_motion->hold = fraction;
}

// What a shut door record does (tests, pictures): its kind, how far, its pieces.
Dictionary TftdMapNode::get_door_rig(int part, int slot) {
    Dictionary d;
    if (part <= 0 || part >= static_cast<int>(_mcd_table.size()) || !tftd::DoorKeeper::is_closed_door(_mcd_table, part)) return d;
    if (!_door_motion) _door_motion = std::make_shared<DoorMotion>();
    const uint16_t open = static_cast<uint16_t>(_mcd_table[part].mcd_offset + _mcd_table[part].rec.alt_mcd);
    const Rig *rig = static_cast<const Rig *>(door_rig(static_cast<uint16_t>(part), open, slot));
    d["name"] = part < static_cast<int>(_mcd_names.size()) ? String(_mcd_names[part].c_str()) : String();
    d["kind"] = String(rig ? KIND_NAMES[rig->kind] : "none");
    if (!rig) return d;
    d["seconds"] = rig->seconds;
    d["stub_wiped"] = rig->frame.is_valid();
    Array pieces;
    for (const Piece &pc : rig->pieces) {
        Dictionary p;
        int tris = 0;
        for (const Surf &s : pc.surfs) tris += static_cast<int>(s.tris.size() / 3);
        p["triangles"] = tris;
        p["shift"] = pc.shift;
        p["turn"] = pc.turn;
        p["pivot"] = pc.pivot;
        p["clip_lo"] = pc.clip_lo;
        p["clip_hi"] = pc.clip_hi;
        pieces.push_back(p);
    }
    d["pieces"] = pieces;
    return d;
}

const void *TftdMapNode::door_rig(uint16_t closed, uint16_t open, int slot) {
    auto key = std::make_pair(closed, slot);
    auto it = _door_motion->rigs.find(key);
    if (it == _door_motion->rigs.end()) {
        Rig rig;
        const bool modelled = closed < _part_models.size() && _part_models[closed].is_valid();
        // The craft are drawn from their Blender pieces only in that mode; otherwise their doors move as they did.
        const bool craft_ok = !is_craft_part(closed) || _craft_model == "blender";
        if (modelled && craft_ok) {
            const Ref<ArrayMesh> open_mesh = open < _part_models.size() ? _part_models[open] : Ref<ArrayMesh>();
            rig = make_rig(_part_models[closed], open_mesh, slot, _mcd_table[closed].rec.ufo_door != 0,
                           closed < _mcd_names.size() ? _mcd_names[closed] : std::string());
        }
        it = _door_motion->rigs.emplace(key, std::move(rig)).first;
    }
    return it->second.kind == NONE ? nullptr : &it->second;
}

void TftdMapNode::doors_before_move() {
    const size_t n = _map_data.tiles.size();
    _walls_before.resize(n);
    for (size_t i = 0; i < n; ++i) _walls_before[i] = (uint32_t(_map_data.tiles[i].west_wall) << 16) | _map_data.tiles[i].north_wall;
}

void TftdMapNode::doors_moved(bool opening) {
    if (_walls_before.size() != _map_data.tiles.size() || !is_inside_tree()) return;
    if (!_door_motion) _door_motion = std::make_shared<DoorMotion>();
    for (int z = 0; z < _map_data.levels; ++z) {
        for (int y = 0; y < _map_data.rows; ++y) {
            for (int x = 0; x < _map_data.cols; ++x) {
                const tftd::MapTile &t = _map_data.at(x, y, z);
                const size_t i = static_cast<size_t>(&t - _map_data.tiles.data());
                for (int slot = 1; slot <= 2; ++slot) {
                    const uint16_t was = slot == 1 ? uint16_t(_walls_before[i] >> 16) : uint16_t(_walls_before[i] & 0xffff);
                    const uint16_t now = slot == 1 ? t.west_wall : t.north_wall;
                    if (was == now) continue;
                    const uint16_t closed = opening ? was : now, open = opening ? now : was;
                    if (!tftd::DoorKeeper::is_closed_door(_mcd_table, closed)) continue;
                    if (_mcd_table[closed].mcd_offset + _mcd_table[closed].rec.alt_mcd != open) continue;
                    if (!door_rig(closed, open, slot)) continue;
                    start_door_motion(Vector3i(x, y, z), slot, closed, open, opening);
                }
            }
        }
    }
    _walls_before.clear();
}

// A puff of bubbles out of the gap a sliding door opens (or the last of the water it pushes out as it shuts).
void TftdMapNode::door_puff(const Vector3 &origin, const AABB &box, bool opening) {
    if (_door_puff_mesh.is_null()) {
        Ref<ShaderMaterial> material;
        material.instantiate();
        material->set_shader(ResourceLoader::get_singleton()->load("res://shaders/fx_bubble.gdshader"));
        Ref<SphereMesh> ball;
        ball.instantiate();
        ball->set_radius(0.035f);
        ball->set_height(0.07f);
        ball->set_radial_segments(8);
        ball->set_rings(5);
        ball->set_material(material);
        _door_puff_mesh = ball;
    }
    auto *bubbles = memnew(CPUParticles3D);
    bubbles->set_one_shot(true);
    bubbles->set_amount(opening ? 18 : 10);
    bubbles->set_lifetime(1.4f);
    bubbles->set_explosiveness_ratio(0.7f);
    bubbles->set_randomness_ratio(0.6f);
    bubbles->set_mesh(_door_puff_mesh);
    bubbles->set_emission_shape(CPUParticles3D::EMISSION_SHAPE_BOX);
    bubbles->set_emission_box_extents(box.size / 2.0f);
    bubbles->set_direction(Vector3(0, 1, 0));
    bubbles->set_spread(35.0f);
    bubbles->set_gravity(Vector3(0, 0.6f, 0)); // they rise faster as they go
    bubbles->set_param_min(CPUParticles3D::PARAM_INITIAL_LINEAR_VELOCITY, 0.25f);
    bubbles->set_param_max(CPUParticles3D::PARAM_INITIAL_LINEAR_VELOCITY, 0.6f);
    bubbles->set_param_min(CPUParticles3D::PARAM_DAMPING, 0.4f);
    bubbles->set_param_max(CPUParticles3D::PARAM_DAMPING, 0.8f);
    bubbles->set_param_min(CPUParticles3D::PARAM_SCALE, 0.4f);
    bubbles->set_param_max(CPUParticles3D::PARAM_SCALE, 1.3f);
    bubbles->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
    bubbles->set_position(origin + box.get_center());
    Node *parent = nullptr;
    const int level = static_cast<int>(std::floor(origin.y / tftd::TILE_Z + 0.5f));
    if (level >= 0 && level < static_cast<int>(_level_roots.size())) parent = _level_roots[level];
    (parent ? parent : static_cast<Node *>(this))->add_child(bubbles);
    bubbles->set_emitting(true);
    get_tree()->create_timer(2.0)->connect("timeout", callable_mp(static_cast<Node *>(bubbles), &Node::queue_free));
}

void TftdMapNode::start_door_motion(const Vector3i &tile, int slot, uint16_t closed, uint16_t open, bool opening) {
    auto &anims = _door_motion->anims;
    // The doors already moving are brought up to now first, so the ones started together (a sub's pair) keep in step.
    if (_door_motion->ticking) door_motion_tick();
    float t0 = 0.0f;
    for (size_t i = 0; i < anims.size(); ++i) {
        if (anims[i].tile != tile || anims[i].slot != slot) continue;
        t0 = 1.0f - std::clamp(anims[i].t, 0.0f, 1.0f); // turned back part of the way: from where it was
        end_door_motion(i);
        break;
    }
    DoorMotion::Anim a;
    a.tile = tile;
    a.slot = slot;
    a.closed = closed;
    a.open = open;
    a.opening = opening;
    a.t = t0;
    auto *mi = memnew(MeshInstance3D);
    mi->set_name("DoorMoving");
    mi->set_position(Vector3(tile.x * tftd::TILE_XY, tile.z * tftd::TILE_Z, tile.y * tftd::TILE_XY));
    if (tile.z < static_cast<int>(_level_roots.size()) && _level_roots[tile.z]) _level_roots[tile.z]->add_child(mi);
    else add_child(mi);
    a.node = ObjectID(mi->get_instance_id());
    anims.push_back(a);
    const Rig *rig = static_cast<const Rig *>(door_rig(closed, open, slot));
    if (_depth > 0 && rig && rig->kind != HINGE && rig->puff.has_volume() && part_seen(tile, slot, closed)) door_puff(mi->get_position(), rig->puff, opening);
    if (!_door_motion->ticking) {
        _door_motion->ticking = true;
        _door_motion->last_frame = Engine::get_singleton()->get_process_frames();
        get_tree()->connect("process_frame", callable_mp(this, &TftdMapNode::door_motion_tick));
    }
    door_motion_tick();
}

// A wall that stands a level high under a modelled roof reaches up to it (as place_chunk_models draws it): so does
// its leaf.
float TftdMapNode::door_leaf_stretch(const Vector3i &tile, uint16_t part) const {
    if (part >= _part_models.size() || _part_models[part].is_null() || _part_lift[part] != 0.0f) return 1.0f;
    const float top = _part_models[part]->get_aabb().get_end().y;
    if (top <= 0.8f * tftd::TILE_Z || top >= tftd::TILE_Z || tile.z + 1 >= _map_data.levels) return 1.0f;
    float lift = 0.0f;
    for (int dy = -1; dy <= 1; ++dy) {
        for (int dx = -1; dx <= 1; ++dx) {
            const int ax = tile.x + dx, ay = tile.y + dy;
            if (ax < 0 || ay < 0 || ax >= _map_data.cols || ay >= _map_data.rows) continue;
            const tftd::MapTile &above = _map_data.at(ax, ay, tile.z + 1);
            for (const uint16_t a : {above.floor, above.west_wall, above.north_wall}) {
                if (a != 0 && a < _part_lift.size() && _part_models[a].is_valid()) lift = std::max(lift, _part_lift[a]);
            }
        }
    }
    return lift > 0.0f ? (tftd::TILE_Z + lift - 0.01f) / top : 1.0f;
}

// The model the chunk placed for this wall (nullptr: none).
MeshInstance3D *TftdMapNode::door_model_instance(const Vector3i &tile, int slot) const {
    const int cx = tile.x / tftd::CHUNK_TILES, cy = tile.y / tftd::CHUNK_TILES;
    const size_t idx = (static_cast<size_t>(tile.z) * _chunks_y + cy) * _chunks_x + cx;
    if (idx >= _chunk_models.size() || !_chunk_models[idx]) return nullptr;
    Node3D *root = _chunk_models[idx];
    for (int i = 0; i < root->get_child_count(); ++i) {
        auto *mi = Object::cast_to<MeshInstance3D>(root->get_child(i));
        if (mi && !mi->is_queued_for_deletion() && Vector3i(mi->get_meta("tile", Vector3i(-1, -1, -1))) == tile &&
            int(mi->get_meta("slot", -1)) == slot) {
            return mi;
        }
    }
    return nullptr;
}

void TftdMapNode::end_door_motion(size_t i) {
    auto &anims = _door_motion->anims;
    DoorMotion::Anim &a = anims[i];
    if (auto *n = Object::cast_to<Node>(ObjectDB::get_instance(a.node))) n->queue_free();
    // A shut door's own model comes back (it showed the open one's while the leaf came out).
    if (auto *mi = Object::cast_to<MeshInstance3D>(ObjectDB::get_instance(a.taken))) {
        const int part = int(mi->get_meta("part", 0));
        mi->set_mesh(part > 0 && part < static_cast<int>(_part_models.size()) ? _part_models[part] : Ref<ArrayMesh>());
    }
    anims.erase(anims.begin() + static_cast<std::ptrdiff_t>(i));
}

void TftdMapNode::door_motion_tick() {
    if (!_door_motion) return;
    auto &anims = _door_motion->anims;
    // Starting another leaf can tick this several times in one frame. Use
    // movement's scaled frame delta exactly once, including at fixed frame rates.
    const uint64_t frame = Engine::get_singleton()->get_process_frames();
    const float dt = frame == _door_motion->last_frame || !can_process()
        ? 0.f : std::min(0.1f, static_cast<float>(get_process_delta_time()));
    _door_motion->last_frame = frame;
    for (size_t i = 0; i < anims.size();) {
        DoorMotion::Anim &a = anims[i];
        auto *mi = Object::cast_to<MeshInstance3D>(ObjectDB::get_instance(a.node));
        const bool on_map = a.tile.x < _map_data.cols && a.tile.y < _map_data.rows && a.tile.z < _map_data.levels;
        const uint16_t part = !on_map ? 0 : a.slot == 1 ? _map_data.at(a.tile.x, a.tile.y, a.tile.z).west_wall
                                                         : _map_data.at(a.tile.x, a.tile.y, a.tile.z).north_wall;
        const auto rit = _door_motion->rigs.find(std::make_pair(a.closed, a.slot));
        // Gone (a new map, the door shot away, changed again): drop it.
        if (!mi || part != (a.opening ? a.open : a.closed) || rit == _door_motion->rigs.end()) {
            end_door_motion(i);
            continue;
        }
        const Rig &rig = rit->second;
        a.t += dt / rig.seconds;
        if (a.t >= 1.0f && _door_motion->hold < 0.0f) {
            end_door_motion(i);
            continue;
        }
        const float t = _door_motion->hold >= 0.0f ? _door_motion->hold : a.t;
        // Under the moving leaf the wall shows the open record's model (while it closes), or that model without the
        // stub the leaf runs into (either way, when it has one: the stub is wiped in and out with the leaf).
        const Ref<ArrayMesh> under = rig.frame.is_valid() ? rig.frame
                                     : !a.opening && a.open < _part_models.size() ? _part_models[a.open] : Ref<ArrayMesh>();
        if (under.is_valid()) {
            MeshInstance3D *placed = door_model_instance(a.tile, a.slot);
            if (placed && ObjectID(placed->get_instance_id()) != a.taken) {
                placed->set_mesh(under);
                a.taken = ObjectID(placed->get_instance_id());
            }
        }
        const bool seen = part_seen(a.tile, a.slot, a.closed);
        mi->set_visible(seen);
        const float k = travel_at(rig.kind, a.opening, t);
        const float stretch = door_leaf_stretch(a.tile, a.closed);
        if (rig.kind == HINGE && rig.pieces.size() == 1) {
            // A swing cuts nothing away: the shut leaf's mesh is turned as a whole about its hinge.
            const Piece &pc = rig.pieces[0];
            if (mi->get_mesh().is_null()) mi->set_mesh(pose_mesh(rig, 0.0f));
            const Basis turn(Vector3(0, 1, 0), pc.turn * k);
            const Vector3 base(a.tile.x * tftd::TILE_XY, a.tile.z * tftd::TILE_Z, a.tile.y * tftd::TILE_XY);
            mi->set_transform(Transform3D(turn * Basis::from_scale(Vector3(1.0f, stretch, 1.0f)), base + pc.pivot - turn.xform(pc.pivot)));
        } else {
            if (seen) mi->set_mesh(pose_mesh(rig, k)); // an unseen leaf is not posed
            mi->set_scale(Vector3(1.0f, stretch, 1.0f));
        }
        ++i;
    }
    if (anims.empty() && _door_motion->ticking && _door_motion->hold < 0.0f) {
        _door_motion->ticking = false;
        if (is_inside_tree()) get_tree()->disconnect("process_frame", callable_mp(this, &TftdMapNode::door_motion_tick));
    }
}
