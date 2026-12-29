#include <godot_cpp/classes/omni_light3d.hpp>
#include "bridge/tftd_pool.h"
// Terrain parts modelled in Blender (tools/blender/terrain: a script for each MCD record, SET_NN.py), written by
// Blender into cache/terrain/models/SET_NN.glb. A part that has one is drawn by it, placed on each tile that has
// the part, instead of from its picture; its shape from the picture stays for picking. Damage swaps a part for its
// broken record, which then shows its own model or its picture.
//
// As the game draws its tiles: nothing on a tile nobody has seen yet, the part as it is once somebody has.
// A flat part is lifted onto the floor's one layer (units stand on it there).
// Model space: one tile, its north-west bottom corner at the origin; x east 0..2, y up (a level is 2.4), z south
// 0..2 - the map's own units, so a model is placed by moving it to its tile.
#include "bridge/tftd_map_node.h"
#include "mesh/item_model_builder.h"
#include "mesh/voxel_mesh_builder.h"

#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/classes/rendering_server.hpp>
#include <godot_cpp/classes/base_material3d.hpp>
#include <godot_cpp/classes/fast_noise_lite.hpp>
#include <godot_cpp/classes/noise_texture2d.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/os.hpp>
#include <godot_cpp/classes/standard_material3d.hpp>
#include <godot_cpp/classes/texture2d.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>

#include <algorithm>

using namespace godot;

namespace {

// A part not seen is drawn black, as the game draws it (shaders/terrain_seen.gdshaderinc), not left out: it still hides
// what lies behind it (the far side of a sub's hull seen from inside is a black wall, not a hole onto the sea).
void show_as_seen(Object *owner, GeometryInstance3D *mi, bool seen) {
    mi->set_visible(true);
    if (seen) {
        if (mi->get_material_override().is_valid()) mi->set_material_override(Ref<Material>());
        return;
    }
    Ref<StandardMaterial3D> black; // a nil default still counts as none: ask first, so no error is printed
    if (owner->has_meta("unseen_black")) black = owner->get_meta("unseen_black");
    if (black.is_null()) {
        black.instantiate();
        black->set_albedo(Color(0.0f, 0.0f, 0.0f));
        black->set_metallic(0.0f);
        black->set_specular(0.0f);
        black->set_roughness(1.0f);
        owner->set_meta("unseen_black", black);
    }
    if (mi->get_material_override().ptr() != black.ptr()) mi->set_material_override(black);
}

// The grain of worked metal, shared by every terrain model: a fine bump and a little uneven shine, laid on by
// position (triplanar), so the panels are not glass smooth. Blender's renders draw theirs with Cycles' own nodes,
// which do not go into the models.
Ref<NoiseTexture2D> grain(bool as_normal) {
    Ref<FastNoiseLite> noise;
    noise.instantiate();
    noise->set_noise_type(FastNoiseLite::TYPE_SIMPLEX_SMOOTH);
    noise->set_frequency(0.045f);
    noise->set_fractal_octaves(4);
    noise->set_seed(1995);
    Ref<NoiseTexture2D> tex;
    tex.instantiate();
    tex->set_width(256);
    tex->set_height(256);
    tex->set_seamless(true);
    tex->set_noise(noise);
    if (as_normal) {
        tex->set_as_normal_map(true);
        tex->set_bump_strength(6.0f);
    }
    return tex;
}
// The colour ramps the game's battlescape palette paints its craft with, light to dark, 16 steps each (sRGB): typed
// in as numbers, the way any colour is. Every ramp ends in the sea's deep blue.
const uint8_t RAMPS[][16][3] = {
    // 0 the subs' hull: cream, sage, teal, blue (the Hammerhead and the Leviathan)
    {{255, 255, 199}, {239, 239, 187}, {223, 223, 179}, {195, 207, 179}, {171, 195, 179}, {143, 183, 179}, {111, 171, 175}, {79, 163, 171},
     {69, 149, 163}, {60, 134, 154}, {50, 120, 146}, {40, 104, 145}, {30, 88, 143}, {20, 72, 142}, {10, 56, 140}, {0, 40, 139}},
    // 1 steel: the Triton's blue-grey
    {{203, 211, 215}, {184, 199, 206}, {165, 186, 197}, {146, 174, 187}, {127, 161, 178}, {108, 149, 169}, {98, 139, 161}, {88, 130, 153},
     {79, 120, 146}, {69, 111, 138}, {59, 101, 130}, {47, 89, 132}, {35, 77, 134}, {24, 64, 135}, {12, 52, 137}, {0, 40, 139}},
    // 2 ice: pale cyan to blue (the subs' couplers and end caps, lights)
    {{255, 255, 255}, {223, 247, 251}, {195, 239, 247}, {171, 235, 247}, {143, 227, 243}, {119, 219, 239}, {87, 211, 231}, {59, 195, 223},
     {52, 177, 208}, {45, 158, 193}, {38, 140, 178}, {30, 120, 170}, {23, 100, 162}, {15, 80, 155}, {8, 60, 147}, {0, 40, 139}},
    // 3 gold: the yellow trim, going olive, then blue
    {{255, 251, 15}, {239, 235, 35}, {223, 219, 55}, {211, 207, 71}, {195, 191, 83}, {179, 171, 95}, {163, 155, 103}, {151, 143, 103},
     {127, 131, 107}, {107, 119, 119}, {87, 107, 127}, {70, 94, 129}, {52, 80, 132}, {35, 67, 134}, {17, 53, 137}, {0, 40, 139}},
    // 4 lemon: yellow through olive (screens, warning marks)
    {{255, 219, 0}, {228, 202, 0}, {201, 185, 0}, {173, 169, 0}, {146, 152, 0}, {119, 135, 0}, {103, 123, 0}, {87, 111, 11},
     {71, 95, 27}, {79, 87, 23}, {63, 79, 55}, {50, 71, 72}, {38, 63, 89}, {25, 56, 105}, {13, 48, 122}, {0, 40, 139}},
    // 5 sea green: seats, lamps, console lights
    {{51, 255, 179}, {47, 239, 179}, {43, 223, 179}, {39, 207, 179}, {35, 195, 179}, {31, 191, 179}, {27, 183, 175}, {23, 175, 171},
     {20, 159, 163}, {18, 143, 154}, {15, 127, 146}, {12, 110, 145}, {9, 92, 143}, {6, 75, 142}, {3, 57, 140}, {0, 40, 139}},
    // 6 rose to slate violet: the deck grating's violet
    {{235, 163, 127}, {219, 151, 119}, {207, 143, 115}, {191, 131, 115}, {179, 123, 119}, {163, 123, 127}, {147, 116, 125}, {131, 108, 122},
     {115, 101, 120}, {99, 93, 118}, {83, 86, 116}, {66, 77, 121}, {50, 68, 125}, {33, 58, 130}, {17, 49, 134}, {0, 40, 139}},
    // 7 pink to mauve: seat backs, the grating's darks
    {{243, 163, 187}, {227, 151, 175}, {211, 143, 163}, {199, 135, 155}, {195, 123, 155}, {175, 123, 155}, {155, 119, 155}, {138, 111, 149},
     {121, 103, 144}, {104, 95, 138}, {87, 87, 132}, {70, 78, 133}, {52, 68, 135}, {35, 59, 136}, {17, 49, 138}, {0, 40, 139}},
    // 8 night: black to navy (glass, deep recesses, slots)
    {{0, 0, 7}, {0, 0, 11}, {0, 0, 19}, {0, 0, 27}, {0, 7, 35}, {0, 7, 39}, {0, 11, 47}, {0, 15, 55},
     {0, 19, 61}, {1, 23, 67}, {0, 27, 79}, {0, 30, 91}, {0, 32, 103}, {0, 35, 115}, {0, 37, 127}, {0, 40, 139}},
    // 9 khaki to slate
    {{155, 123, 55}, {143, 119, 63}, {135, 111, 67}, {127, 103, 75}, {119, 99, 87}, {111, 95, 87}, {99, 91, 91}, {91, 99, 87},
     {80, 93, 89}, {69, 86, 91}, {58, 80, 93}, {46, 72, 102}, {35, 64, 111}, {23, 56, 121}, {12, 48, 130}, {0, 40, 139}},
    // 10 leaf green to blue
    {{191, 255, 71}, {179, 239, 71}, {167, 223, 75}, {155, 207, 79}, {143, 195, 83}, {123, 179, 91}, {99, 163, 99}, {88, 150, 100},
     {77, 137, 100}, {67, 125, 101}, {56, 112, 101}, {45, 98, 109}, {34, 83, 116}, {22, 69, 124}, {11, 54, 131}, {0, 40, 139}},
};
const int RAMP_COUNT = sizeof(RAMPS) / sizeof(RAMPS[0]);

// Where a colour (sRGB 0..255) lies on the ramps: the ramp and its place (0..15, between two steps when it is), if it
// lies within `reach` of one; ramp -1 otherwise. The night ramp only takes colours that are nearly black or navy.
std::pair<int, float> on_ramp(float r, float g, float b, float reach = 30.0f) {
    int best = -1;
    float best_pos = 0.0f, best_d = reach * reach;
    for (int k = 0; k < RAMP_COUNT; ++k) {
        for (int i = 0; i + 1 < 16; ++i) {
            const float ax = RAMPS[k][i][0], ay = RAMPS[k][i][1], az = RAMPS[k][i][2];
            const float dx = RAMPS[k][i + 1][0] - ax, dy = RAMPS[k][i + 1][1] - ay, dz = RAMPS[k][i + 1][2] - az;
            const float len2 = dx * dx + dy * dy + dz * dz;
            float t = len2 > 0.0f ? ((r - ax) * dx + (g - ay) * dy + (b - az) * dz) / len2 : 0.0f;
            t = std::clamp(t, 0.0f, 1.0f);
            const float ex = ax + t * dx - r, ey = ay + t * dy - g, ez = az + t * dz - b;
            const float d = ex * ex + ey * ey + ez * ez;
            if (d < best_d - 1e-3f) {
                best_d = d;
                best = k;
                best_pos = static_cast<float>(i) + t;
            }
        }
    }
    return {best, best_pos};
}

// A number after a tag in a material's name ("hull@w12" - walk 12 steps), or `fallback`.
float name_tag(const String &name, const String &tag, float fallback) {
    const int at = name.find(tag);
    if (at < 0) return fallback;
    String digits;
    for (int i = at + tag.length(); i < name.length(); ++i) {
        const char32_t c = name[i];
        if ((c >= '0' && c <= '9') || c == '.') digits += String::chr(c);
        else break;
    }
    return digits.is_empty() ? fallback : static_cast<float>(digits.to_float());
}

// Only static scenery can have a second visual. The map keeps its original
// meshes for door rigs, hit testing, tile elevation and damage rules.
bool scenery_set(const std::string &key) {
    for (const char *prefix : {"ISLAND1_", "ISLAND2_", "ISLAND3_", "PORT01_", "PORT02_", "PIPES_",
                              "PLANE_", "ASUNK_", "MSUNK1_", "MSUNK2_", "DEBRIS_", "ATLANTIS_", "MU_",
                              "PYRAMID_", "CRYPT1_", "CRYPT2_", "CRYPT3_", "CRYPT4_", "GRUNGE1_",
                              "GRUNGE2_", "GRUNGE3_", "GRUNGE4_", "GRUNGE5_"}) {
        if (key.starts_with(prefix)) return key != "PIPES_14"; // cut back beside a staircase
    }
    return false;
}

bool compatible_scenery(const Ref<ArrayMesh> &stock, const Ref<ArrayMesh> &detail) {
    if (detail.is_null()) return false;
    const AABB a = stock->get_aabb(), b = detail->get_aabb();
    if (!b.is_finite() || (a.position - b.position).length() > 0.025f ||
            (a.get_end() - b.get_end()).length() > 0.025f) return false;
    bool painted = false;
    for (int i = 0; i < detail->get_surface_count(); ++i) {
        const auto format = detail->surface_get_format(i);
        if (!(format & Mesh::ARRAY_FORMAT_NORMAL) || !(format & Mesh::ARRAY_FORMAT_TEX_UV)) return false;
        Ref<BaseMaterial3D> mat = detail->surface_get_material(i);
        if (mat.is_null()) return false;
        Ref<Texture2D> base = mat->get_texture(BaseMaterial3D::TEXTURE_ALBEDO);
        if (base.is_null()) {
            // Glass can have a constant tint alongside the textured body.
            if (mat->get_transparency() == BaseMaterial3D::TRANSPARENCY_DISABLED) return false;
            continue;
        }
        const int size = base->get_width();
        if ((size != 512 && size != 1024 && size != 2048 && size != 4096) || base->get_height() != size)
            return false;
        for (auto slot : {BaseMaterial3D::TEXTURE_NORMAL, BaseMaterial3D::TEXTURE_AMBIENT_OCCLUSION,
                          BaseMaterial3D::TEXTURE_ROUGHNESS, BaseMaterial3D::TEXTURE_METALLIC}) {
            const Ref<Texture2D> tex = mat->get_texture(slot);
            if (tex.is_null() || tex->get_width() != size || tex->get_height() != size) return false;
        }
        const Ref<Texture2D> glow = mat->get_texture(BaseMaterial3D::TEXTURE_EMISSION);
        if (glow.is_valid() && (glow->get_width() != size || glow->get_height() != size)) return false;
        painted = true;
    }
    return painted;
}

// Resolve on first placement, including after damage. The cache belongs to
// the map, so changing missions releases it and missing models cost one probe.
Ref<ArrayMesh> scenery_mesh(const Ref<ArrayMesh> &stock) {
    if (stock->has_meta("scenery_mesh")) return stock->get_meta("scenery_mesh");
    if (!stock->has_meta("scenery_path")) return stock;
    const String path = stock->get_meta("scenery_path");
    stock->remove_meta("scenery_path");
    const Ref<ArrayMesh> detail = tftd::load_glb_mesh(path, Transform3D());
    if (!compatible_scenery(stock, detail)) return stock;
    detail->set_meta("scenery_key", path.get_file().get_basename());
    stock->set_meta("scenery_mesh", detail);
    return detail;
}

bool painted_set(const std::string &part) {
    for (const char *set : {"TRITON_", "HAMMER_", "LEVIATH_"}) {
        if (part.rfind(set, 0) == 0) return true;
    }
    return false;
}

// The alien subs' sets, worn as the game's pictures of them are (shaders/terrain_worn.gdshader).
bool worn_set(const std::string &part) { return part.rfind("UEXT", 0) == 0 || part.rfind("UINT", 0) == 0; }

// How a worn material wears, from its name: -1 not at all (glass, screens, lamps), 0 a panel, 1 raised trim
// (rims, rivets, ribs, beams: lit unevenly), 2 a seam or recess (dirt gathers).
int wear_role(const String &name) {
    for (const char *k : {"glass", "crystal", "screen", "lamp", "glow", "core", "light_off", "light_orange"}) {
        if (name.contains(k)) return -1;
    }
    for (const char *k : {"seam", "groove", "dark", "slot", "shadow", "deep", "crack", "scorch", "navy", "back", "track"}) {
        if (name.contains(k)) return 2;
    }
    for (const char *k : {"rivet", "rib", "beam", "stud", "rim", "edge", "lip", "light", "bright", "trim", "post", "ring", "jamb", "sill"}) {
        if (name.contains(k)) return 1;
    }
    return 0;
}

// A palette step darker and lighter along a colour's own hue, as the game's pictures mottle it: gold goes brown,
// teal and blue go navy, greys go khaki; the roof's pale plates ("hull") go khaki-grey, as in the pictures.
std::pair<Color, Color> wear_steps(const Color &c, const String &name) {
    float h = c.get_h(), s = c.get_s(), v = c.get_v();
    // (Its step darker stays close in value, so the plates read as dithered, not peppered with dirt.)
    if (name == "hull") return {Color(164 / 255.0f, 190 / 255.0f, 176 / 255.0f), Color(208 / 255.0f, 242 / 255.0f, 242 / 255.0f)};
    const bool warm = h < 0.2f || h > 0.92f, cool = h > 0.4f && h < 0.75f;
    float hd = h + (warm ? -0.012f : (cool ? 0.018f : 0.0f));
    float sd = s * 0.9f;
    if (s < 0.15f) { // a grey: its dirt is khaki
        hd = 0.12f;
        sd = std::max(s, 0.14f);
    }
    hd = hd - std::floor(hd);
    const Color dark = Color::from_hsv(hd, std::clamp(sd, 0.0f, 1.0f), v * 0.8f);
    const Color light = Color::from_hsv(h + (warm ? 0.006f : 0.0f) - std::floor(h + (warm ? 0.006f : 0.0f)), s * 0.92f, std::min(1.0f, v * 1.08f + 0.02f));
    return {dark, light};
}
} // namespace

void TftdMapNode::apply_wear() const {
    RenderingServer *rs = RenderingServer::get_singleton();
    if (!rs) return;
    const float value = _textures_enhanced ? _wear : 0.0f; // the original pictures: the models plain
    static bool added = false; // the server keeps it for the run (its list may only be read in the editor)
    if (!added) {
        rs->global_shader_parameter_add("terrain_wear", RenderingServer::GLOBAL_VAR_TYPE_FLOAT, value);
        added = true;
    } else {
        rs->global_shader_parameter_set("terrain_wear", value);
    }
}

void TftdMapNode::set_wear(float v) {
    _wear = std::clamp(v, 0.0f, 1.0f);
    apply_wear();
}

// A pen can be shown as one XBASES16..19 quadrant, joined, or inside a larger base.
// The pen's bow (8..10,10..12) matches TRITON.MAP (3..5,9..11) at 1:1 scale.
void TftdMapNode::load_docked_tritons() {
    std::vector<Vector3i> origins;
    for (int y=0; y<_map_data.rows; ++y) for (int x=0; x<_map_data.cols; ++x) {
        const auto id = _map_data.at(x,y,0).object;
        if (!id || id>=_mcd_names.size()) continue;
        const auto &key = _mcd_names[id];
        Vector3i origin(x,y,0);
        if (key=="XBASES01_25") origin-=Vector3i(5,2,0);
        else if (key=="XBASES01_12") origin-=Vector3i(11,3,0);
        else if (key=="XBASES01_08") origin-=Vector3i(8,10,0);
        else if (key=="XBASES01_02") origin-=Vector3i(10,10,0);
        else continue;
        if (std::find(origins.begin(),origins.end(),origin)==origins.end()) origins.push_back(origin);
    }
    if (origins.empty()) return;
    // Same assembly path as the strategy pen. Keep the meshes separate for deck cuts and fog.
    auto *source=craft_map(String(_tftd_root.c_str()), "TRITON");
    if (!source) return;
    std::vector<std::pair<Vector3i,DockPiece>> pieces;
    for (auto *level:source->_level_roots) {
        for (int i=0; i<level->get_child_count(); ++i) {
            Node *chunk=level->get_child(i);
            if (!String(chunk->get_name()).begins_with("Models_")) continue;
            for (int j=0; j<chunk->get_child_count(); ++j) {
                auto *mi=Object::cast_to<MeshInstance3D>(chunk->get_child(j));
                if (!mi || !mi->has_meta("tile")) continue;
                pieces.push_back({mi->get_meta("tile"), {mi->get_mesh(), mi->get_transform()}});
            }
        }
    }
    memdelete(source);
    if (pieces.empty()) return;
    const int w=_map_data.cols, h=_map_data.rows;
    auto inside=[&](Vector3i p) { return p.x>=0 && p.x<w && p.y>=0 && p.y<h && p.z<_map_data.levels; };
    auto index=[&](Vector3i p) { return (p.z*h+p.y)*w+p.x; };
    for (const auto &origin:origins) {
        std::vector<Vector3i> anchors;
        for (int z=0; z<=1; ++z) for (int y=2; y<=12; ++y) for (int x=5; x<=13; ++x) {
            const Vector3i pos=origin+Vector3i(x,y,z);
            if (!inside(pos)) continue;
            const auto &t=_map_data.at(pos.x,pos.y,pos.z);
            // Two open cells inside the cabin have a base grille instead of a hull object.
            const bool grille=z==0 && x==9 && (y==4 || y==5) && t.floor<_mcd_names.size()
                    && _mcd_names[t.floor]=="XBASES01_52";
            const int slot=(z || grille) ? 0 : 3;
            const uint16_t part=slot==0 ? t.floor : t.object;
            if (!part || part>=_mcd_names.size()) continue;
            const auto &key=_mcd_names[part];
            if (!grille && (!key.starts_with("XBASES01_") || key>"XBASES01_29")) continue;
            anchors.push_back(pos);
            _dock_cells[index(pos)]={slot,part,{}};
        }
        const auto offset=origin+Vector3i(5,1,0);
        for (const auto &[tile,mesh]:pieces) {
            const Vector3i pos=tile+offset;
            if (!inside(pos)) continue;
            // The base has fewer damage records than the transport. Mount trim, seats and
            // wing tips on the nearest hull record without moving their geometry.
            int best=-1, distance=1000;
            for (const auto &a:anchors) {
                if (a.z!=pos.z) continue;
                const int d=(a-pos).length_squared();
                if (d<distance) { best=index(a); distance=d; }
            }
            // When just the NE quadrant is previewed, the roof's NW attachment
            // points are outside this map. Use the east roof edge on that deck.
            if (best<0 && pos.z==1 && origin.x<0) {
                const Vector3i edge(0,pos.y,1);
                best=index(edge);
                _dock_cells.try_emplace(best,DockCell{0,_map_data.at(0,pos.y,1).floor,{}});
            }
            if (best<0) continue;
            DockPiece placed=mesh;
            placed.transform.origin+=Vector3(offset.x*tftd::TILE_XY,0,offset.y*tftd::TILE_XY);
            _dock_cells[best].pieces.push_back(placed);
        }
    }
    UtilityFunctions::print("Docked Triton: ",int64_t(pieces.size())," battle pieces, ",int64_t(origins.size())," pen(s)");
}

void TftdMapNode::load_terrain_models() {
    _dock_cells.clear();
    if (_grain_bumps.is_null()) {
        _grain_bumps = grain(true);
        _grain_shine = grain(false);
    }
    const Ref<Texture2D> &bumps = _grain_bumps, &shine = _grain_shine;
    // The craft are painted as the game's tiles (shaders/terrain_model.gdshader); other sets keep the worked grain.
    const Ref<Shader> sand_shader = ResourceLoader::get_singleton()->load("res://shaders/terrain_sand.gdshader");
    const Ref<Shader> paint_shader = ResourceLoader::get_singleton()->load("res://shaders/terrain_model.gdshader");
    apply_wear(); // the worn shader's strength must be there before it compiles
    const Ref<Shader> worn_shader = ResourceLoader::get_singleton()->load("res://shaders/terrain_worn.gdshader");
    PackedVector3Array ramps;
    for (int k = 0; k < RAMP_COUNT; ++k) {
        for (int i = 0; i < 16; ++i) ramps.push_back(Vector3(RAMPS[k][i][0], RAMPS[k][i][1], RAMPS[k][i][2]) / 255.0f);
    }
    _part_models.assign(_mcd_table.size(), Ref<ArrayMesh>());
    _part_lift.assign(_mcd_table.size(), 0.0f);
    const String dir = ProjectSettings::get_singleton()->globalize_path("res://../cache/terrain/models");
    const String scenery_dir = dir.get_base_dir().path_join("scenery");
    const bool use_scenery = OS::get_singleton()->get_environment("TFTD_SCENERY") != "stock";
    // Freighter models are isolated so its fittings never replace other maps' shared SEA/XBITS.
    // Keep using game data when the set is absent or comparing the same map in the viewer.
    const bool cargo = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("CARGO1_");
    });
    const bool liner = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("LINERA_");
    });
    Ref<Shader> scenery_shader;
    if (!has_meta("cargo_original"))
        scenery_shader = ResourceLoader::get_singleton()->load("res://shaders/mission_scenery.gdshader");
    Ref<Shader> pipe_shader;
    if (!has_meta("cargo_original"))
        pipe_shader = ResourceLoader::get_singleton()->load("res://shaders/pipe_station.gdshader");
    Ref<Shader> deck_shader;
    if ((cargo || liner) && !has_meta("cargo_original")) {
        deck_shader = ResourceLoader::get_singleton()->load("res://shaders/freighter.gdshader");
    }
    const bool base_tiles = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("XBASES01_");
    });
    // Upper colonies mix sub hull, sand and the interior's organic bank.
    const bool colony = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("PSYNOM_") || key.starts_with("ENTRY_");
    });
    Ref<Shader> colony_shader;
    if (colony && !has_meta("cargo_original"))
        colony_shader = ResourceLoader::get_singleton()->load("res://shaders/alien_base.gdshader");
    Ref<Shader> base_shader;
    if (base_tiles && !has_meta("cargo_original"))
        base_shader = ResourceLoader::get_singleton()->load("res://shaders/xcom_base.gdshader");
    if (base_tiles && !has_meta("cargo_original")) load_docked_tritons();
    int found = 0;
    // A door's open record: the game draws what is left of the door there (a sliding door's jamb, the end of its leaf,
    // the sill it ran on), though nothing of it is solid.
    std::vector<uint8_t> open_door(_mcd_table.size(), 0);
    for (const auto &m : _mcd_table) {
        const size_t alt = m.mcd_offset + m.rec.alt_mcd;
        if ((m.rec.ufo_door || m.rec.door) && alt < open_door.size()) open_door[alt] = 1;
    }
    for (size_t i = 1; i < _mcd_table.size() && i < _mcd_names.size(); ++i) {
        if (i >= _tile_shapes.size()) continue;
        // Nothing drawn (or the craft's own), unless it is a piece of the craft drawn from its Blender pieces that the
        // rules raise units on though it has no solid (the Triton's wing slat, TRITON 11, T -4): its model carries them.
        const bool craft = is_craft_part(static_cast<uint16_t>(i));
        if (!craft && has_meta("cargo_original")) continue;
        // The airlock and pen are a shared physical surface, not solid blocks.
        const auto &name = _mcd_names[i];
        if (base_tiles && ((name.starts_with("XBASES03_") && name >= "XBASES03_33") ||
                           (name.starts_with("XBASES04_") && name <= "XBASES04_04"))) {
            _part_models[i].instantiate();
            _part_models[i]->set_meta("base_pool", true);
            _tile_shapes[i].modelled = true;
            continue;
        }
        const bool colony_part = colony && !craft && (name.starts_with("ORGANIC") ||
                name.starts_with("PSYNOM_") || name.starts_with("ENTRY_"));
        const bool stood_on = _craft_model == "blender" && craft && _mcd_table[i].rec.t_level < 0;
        const bool shows_open = open_door[i] && (!craft || _craft_model == "blender");
        // Grilles, water and lift marks in this set can be decorative even without a collision volume.
        const bool base_part = base_tiles && _mcd_names[i].starts_with("XBASES");
        if (_tile_shapes[i].voxels.empty() && !stood_on && !shows_open && !base_part && !colony) continue;
        const String model_dir = colony_part ? dir.path_join("alien_base") :
                base_tiles && !craft ? dir.path_join("xcom_base") :
                (cargo || liner) && !craft ? dir.path_join(liner ? "liner" : "freighter") : dir;
        const Ref<ArrayMesh> mesh = tftd::load_glb_mesh(model_dir.path_join(String(_mcd_names[i].c_str()) + ".glb"), Transform3D());
        if (mesh.is_null()) continue;
        // Under water there is nothing bright for metal to mirror, so a metal surface goes black where the game's
        // painted tiles are bright and flat: the terrain takes its colour from the light instead, as the rest of the map.
        const bool painted = paint_shader.is_valid() && painted_set(_mcd_names[i]);
        const bool worn = worn_shader.is_valid() && worn_set(_mcd_names[i]);
        const bool sub_outside = _mcd_names[i].rfind("UEXT", 0) == 0;
        for (int s = 0; s < mesh->get_surface_count(); ++s) {
            Ref<BaseMaterial3D> m = mesh->surface_get_material(s);
            if (m.is_null()) continue;
            const bool island = name.starts_with("ISLAND");
            if (scenery_shader.is_valid() && (island || name.starts_with("PLANE_") || name.starts_with("MSUNK")
                    || name.starts_with("ASUNK_") || name.starts_with("ATLANTIS_") || name.starts_with("MU_")
                    || name.starts_with("PYRAMID_") || name.starts_with("DEBRIS_") || name.starts_with("CRYPT")
                    || name.starts_with("GRUNGE"))) {
                Ref<ShaderMaterial> finish;
                finish.instantiate();
                finish->set_shader(scenery_shader);
                finish->set_shader_parameter("island", island);
                finish->set_shader_parameter("foliage", island && (name.starts_with("ISLAND2_") || name.starts_with("ISLAND3_")));
                finish->set_shader_parameter("powered", name.starts_with("GRUNGE") || name.starts_with("CRYPT") || name.starts_with("PYRAMID_"));
                mesh->surface_set_material(s,finish);
                continue;
            }
            if (pipe_shader.is_valid() && name.starts_with("PIPES_")) {
                Ref<ShaderMaterial> enamel;
                enamel.instantiate();
                enamel->set_shader(pipe_shader);
                enamel->set_shader_parameter("lamp", name == "PIPES_48");
                mesh->surface_set_material(s, enamel);
                continue;
            }
            if (colony_part && colony_shader.is_valid()) {
                Ref<ShaderMaterial> skin;
                skin.instantiate();
                skin->set_shader(colony_shader);
                // Use bank-local indices since the shared bank starts at 56 on ENTRY, 2 below.
                const int local = int(i) - int(_mcd_table[i].mcd_offset);
                const int entry_records[] = {98,99,100,203,204,103,104,207,208,209,210,211};
                const int record = name.starts_with("ENTRY_") && local>=0 && local<12 ? entry_records[local] :
                        name.starts_with("ORGANIC1_") ? 2 + local : int(i);
                skin->set_shader_parameter("record", record);
                mesh->surface_set_material(s, skin);
                mesh->set_meta("colony", true);
                continue;
            }
            if (!craft && base_shader.is_valid()) {
                Ref<ShaderMaterial> finish;
                finish.instantiate();
                finish->set_shader(base_shader);
                if (_mcd_names[i]=="XBASES03_26" || _mcd_names[i]=="XBASES03_31")
                    finish->set_shader_parameter("workstation", true);
                const auto &key = _mcd_names[i];
                // These two records also form the shield's radial power feeds.
                if (key == "XBASES04_15" || key == "XBASES04_17") {
                    const String path = model_dir.path_join(String(key.c_str()) + "_feed.glb");
                    Ref<ArrayMesh> feed = tftd::load_glb_mesh(path, Transform3D());
                    if (feed.is_valid() && feed->get_surface_count()) {
                        feed->surface_set_material(0, finish);
                        mesh->set_meta("shield_feed", feed);
                    }
                }
                mesh->surface_set_material(s, finish);
                continue;
            }
            if (!craft && deck_shader.is_valid() && (mesh->surface_get_format(s) & Mesh::ARRAY_FORMAT_COLOR)) {
                Ref<ShaderMaterial> paint;
                paint.instantiate();
                paint->set_shader(deck_shader);
                const auto &key = _mcd_names[i];
                paint->set_shader_parameter("deck", key == "CARGO1_55" || key == "CARGO1_46" || key == "CARGO1_78" ||
                    key == "CARGO1_85" || key == "CARGO1_92" || key == "CARGO3_05" ||
                    key == "LINERA_49" || key == "LINERA_50" || key == "LINERA_52" || key == "LINERA_53" ||
                    key == "LINERA_62" || key == "LINERA_67" || key == "LINERA_87" || key == "LINERB_01" ||
                    key == "LINERD_00" || key == "LINERD_02" || key == "LINERD_08");
                if (liner) {
                    const bool teak = key == "LINERA_49" || key == "LINERA_50" || key == "LINERA_68" ||
                        key == "LINERA_89" || key == "LINERA_90" || key == "LINERA_91" || key == "LINERA_98";
                    paint->set_shader_parameter("liner_finish", teak ? 1 : key == "LINERA_62" ? 2 :
                        (key == "LINERD_00" || key == "LINERD_01" || key == "LINERA_63") ? 3 : 0);
                }
                const bool diesel = key == "CARGO2_09" || key == "CARGO2_11" || key == "LINERB_11" || key == "LINERB_12";
                paint->set_shader_parameter("diesel", diesel);
                if (diesel) {
                    // The last paired modules carry the turbocharger and reduction gear.
                    const String path = model_dir.path_join(String(key.c_str()) + "_drive.glb");
                    Ref<ArrayMesh> drive = tftd::load_glb_mesh(path, Transform3D());
                    if (drive.is_valid() && drive->get_surface_count()) {
                        drive->surface_set_material(0, paint);
                        mesh->set_meta("drive_end", drive);
                    }
                }
                paint->set_shader_parameter("fabric", key == "CARGO1_58" || key == "CARGO1_60" || key == "CARGO1_96" || key == "LINERA_56" || key == "LINERA_58" || key == "LINERA_76" || key == "LINERD_03" || key == "LINERD_20" || key == "LINERD_21");
                paint->set_shader_parameter("timber", key == "CARGO1_61" || key == "CARGO1_63" || key == "CARGO1_66" || key == "CARGO1_68" || key == "LINERA_59" || key == "LINERA_61" || key == "LINERC_03" || key == "LINERC_00" || key == "LINERC_01");
                mesh->surface_set_material(s, paint);
                continue;
            }
            // The coral generator supplies a coloured sand bed. Map ripples in
            // world space so identical adjacent tiles don't repeat their relief.
            if (sand_shader.is_valid() && _mcd_names[i].rfind("SAND_", 0) == 0 &&
                    (mesh->surface_get_format(s) & Mesh::ARRAY_FORMAT_COLOR)) {
                Ref<ShaderMaterial> sand;
                sand.instantiate();
                sand->set_shader(sand_shader);
                mesh->surface_set_material(s, sand);
                continue;
            }
            const bool glows = m->get_feature(BaseMaterial3D::FEATURE_EMISSION) && m->get_emission_energy_multiplier() > 0.0f;
            const String name = m->get_name();
            if (_mcd_names[i].starts_with("TRITON_") && name.begins_with("canopy@flat")) {
                Ref<Shader> glass = ResourceLoader::get_singleton()->load("res://shaders/triton_glass.gdshader");
                if (glass.is_valid()) {
                    Ref<ShaderMaterial> pane;
                    pane.instantiate();
                    pane->set_shader(glass);
                    mesh->surface_set_material(s, pane);
                    continue;
                }
            }
            if (painted && !glows && name.find("@flat") < 0) {
                // Painted: the colour's ramp and place, how far it walks down the ramp as a face turns from the
                // light ("@w" in its name, steps), how much darker an upright face's foot is ("@f") and how wide its checks
                // between two steps are ("@d", of a step).
                const Color c = m->get_albedo();
                const auto [ramp, pos] = on_ramp(c.r * 255.0f, c.g * 255.0f, c.b * 255.0f);
                Ref<ShaderMaterial> p;
                p.instantiate();
                p->set_shader(paint_shader);
                p->set_shader_parameter("ramps", ramps);
                p->set_shader_parameter("base", Color(c.r, c.g, c.b));
                p->set_shader_parameter("ramp", ramp);
                p->set_shader_parameter("ramp_pos", ramp >= 0 ? pos : 0.0f);
                p->set_shader_parameter("walk", name_tag(name, "@w", 3.0f));
                p->set_shader_parameter("foot", name_tag(name, "@f", 1.5f));
                p->set_shader_parameter("dither", name_tag(name, "@d", 0.25f));
                p->set_shader_parameter("rough", std::max(m->get_roughness(), 0.6f));
                p->set_shader_parameter("metal", std::min(m->get_metallic(), 0.12f));
                mesh->surface_set_material(s, p);
                continue;
            }
            if (worn && !glows) {
                // Worn: the alien sub's paint mottled, dirtied and scuffed in the game's own steps (terrain_worn).
                String plain = name.get_slice("@", 0).get_slice(".", 0);
                const int role = wear_role(plain);
                if (role >= 0) {
                    const Color c = m->get_albedo();
                    const auto [dark, light] = wear_steps(Color(c.r, c.g, c.b), plain);
                    const bool walked = plain.contains("deck") || plain.contains("tread") || plain.contains("floor");
                    const bool inner = plain.begins_with("wall") || walked || plain.contains("casing") || plain.contains("stair");
                    const bool outside = sub_outside && !inner;
                    Ref<ShaderMaterial> p;
                    p.instantiate();
                    p->set_shader(worn_shader);
                    p->set_shader_parameter("base", Color(c.r, c.g, c.b));
                    p->set_shader_parameter("dark", dark);
                    p->set_shader_parameter("light", light);
                    p->set_shader_parameter("role", role);
                    p->set_shader_parameter("mottle", outside ? 1.0f : (walked ? 0.6f : 0.35f));
                    p->set_shader_parameter("outside", outside ? 1.0f : 0.0f);
                    p->set_shader_parameter("deck", walked ? 1.0f : 0.0f);
                    p->set_shader_parameter("wet", _depth > 0 ? 1.0f : 0.0f);
                    p->set_shader_parameter("bumps", bumps);
                    p->set_shader_parameter("shine", shine);
                    p->set_shader_parameter("rough", std::max(m->get_roughness(), 0.5f));
                    p->set_shader_parameter("metal", std::min(m->get_metallic(), 0.12f));
                    mesh->surface_set_material(s, p);
                    continue;
                }
            }
            m = m->duplicate();
            m->set_metallic(std::min(m->get_metallic(), 0.12f));
            m->set_roughness(std::max(m->get_roughness(), 0.5f));
            if (!glows && !painted) {
                m->set_feature(BaseMaterial3D::FEATURE_NORMAL_MAPPING, true);
                m->set_texture(BaseMaterial3D::TEXTURE_NORMAL, bumps);
                m->set_normal_scale(0.35f);
                m->set_texture(BaseMaterial3D::TEXTURE_ROUGHNESS, shine);
                m->set_flag(BaseMaterial3D::FLAG_UV1_USE_TRIPLANAR, true);
                m->set_flag(BaseMaterial3D::FLAG_UV1_USE_WORLD_TRIPLANAR, true);
                m->set_uv1_scale(Vector3(1.6f, 1.6f, 1.6f)); // a few grains to a tile's width
                m->set_uv1_triplanar_blend_sharpness(4.0f);
            }
            mesh->surface_set_material(s, m);
        }
        const auto &record = _mcd_table[i].rec;
        if (use_scenery && !craft && !record.door && !record.ufo_door && !open_door[i] &&
                !record.grav_lift && record.t_level == 0 && scenery_set(name)) {
            const String path = scenery_dir.path_join(String(name.c_str()) + ".glb");
            if (FileAccess::file_exists(path)) mesh->set_meta("scenery_path", path);
        }
        _part_models[i] = mesh;
        _tile_shapes[i].modelled = true;
        // A flat part (a floor, a deck plate set in a wall's place) is one layer thick in the game, and units stand on
        // it; its model lies at the tile's bottom, so it goes up onto that layer - a hair over the seabed laid there.
        int top = -1;
        for (size_t v = 0; v < _tile_shapes[i].voxels.size(); ++v) {
            if (_tile_shapes[i].voxels[v] != tftd::TileShape::EMPTY) top = std::max(top, static_cast<int>(v / 256));
        }
        // (Only a part modelled thin: the Triton's wings look flat to their pictures, but their models are solid from
        // the seabed up to where units stand on them, at the game's heights.)
        // Island slabs already span the wall cap to the walking surface.
        // The sprite floor offset would float them above their walls.
        if (!_mcd_names[i].starts_with("ISLAND") && (top == 0 || ((base_part || colony_part) && _mcd_table[i].rec.tile_type == 0)) && mesh->get_aabb().size.y < 0.6f) _part_lift[i] = tftd::VOXEL_Z + 0.012f;
        ++found;
    }
    if (found > 0) UtilityFunctions::print("Terrain parts modelled in Blender: ", found);
}

void TftdMapNode::place_chunk_models(int cx, int cy, int level) {
    const size_t idx = (static_cast<size_t>(level) * _chunks_y + cy) * _chunks_x + cx;
    if (idx >= _chunk_models.size() || level >= static_cast<int>(_level_roots.size())) return;
    Node3D *&root = _chunk_models[idx];
    if (root) {
        root->queue_free();
        root = nullptr;
    }
    TftdPool *pool=TftdPool::find(_level_roots[level]);
    if (pool) {
        for (int y=cy*tftd::CHUNK_TILES; y<(cy+1)*tftd::CHUNK_TILES; ++y)
            for (int x=cx*tftd::CHUNK_TILES; x<(cx+1)*tftd::CHUNK_TILES; ++x) pool->mark(x,y,false);
    }
    bool any = false;
    for (int ty = cy * tftd::CHUNK_TILES; ty < std::min<int>(_map_data.rows, (cy + 1) * tftd::CHUNK_TILES) && !any; ++ty) {
        for (int tx = cx * tftd::CHUNK_TILES; tx < std::min<int>(_map_data.cols, (cx + 1) * tftd::CHUNK_TILES) && !any; ++tx) {
            const tftd::MapTile &t = _map_data.at(tx, ty, level);
            if (!_dock_cells.empty() && _dock_cells.count((level*_map_data.rows+ty)*_map_data.cols+tx)) any = true;
            for (const uint16_t part : {t.floor, t.west_wall, t.north_wall, t.object}) {
                if (part != 0 && part < _part_models.size() && _part_models[part].is_valid()) any = true;
            }
        }
    }
    if (!any) return;
    root = memnew(Node3D);
    root->set_name(String("Models_") + String::num_int64(cx) + "_" + String::num_int64(cy));
    _level_roots[level]->add_child(root);
    for (int ty = cy * tftd::CHUNK_TILES; ty < std::min<int>(_map_data.rows, (cy + 1) * tftd::CHUNK_TILES); ++ty) {
        for (int tx = cx * tftd::CHUNK_TILES; tx < std::min<int>(_map_data.cols, (cx + 1) * tftd::CHUNK_TILES); ++tx) {
            const tftd::MapTile &t = _map_data.at(tx, ty, level);
            const Vector3i tile(tx,ty,level);
            const auto dock=_dock_cells.find((level*_map_data.rows+ty)*_map_data.cols+tx);
            const DockCell *cell=dock==_dock_cells.end() ? nullptr : &dock->second;
            if (cell && (cell->slot==0 ? t.floor : t.object)==cell->part) {
                for (const auto &piece:cell->pieces) {
                    auto *mi=memnew(MeshInstance3D);
                    mi->set_mesh(piece.mesh);
                    mi->set_transform(piece.transform);
                    mi->set_meta("dock_triton",true);
                    mi->set_meta("tile",tile);
                    mi->set_meta("slot",cell->slot);
                    mi->set_meta("part",cell->part);
                    show_as_seen(this,mi,part_seen(tile,cell->slot,cell->part));
                    root->add_child(mi);
                    cut_at_ceiling(mi,level);
                }
            } else cell=nullptr;
            int slot = -1; // 0 floor, 1 west wall, 2 north wall, 3 object
            for (const uint16_t part : {t.floor, t.west_wall, t.north_wall, t.object}) {
                ++slot;
                if (part == 0 || part >= _part_models.size() || _part_models[part].is_null()) continue;
                // Preserve the pool below the craft, but not the old shell or its inset grilles.
                if (cell && !_part_models[part]->has_meta("base_pool")) continue;
                auto *mi = memnew(MeshInstance3D);
                Ref<ArrayMesh> placed = scenery_mesh(_part_models[part]);
                if (slot == 3 && placed->has_meta("drive_end") &&
                        (ty + 1 >= _map_data.rows || _map_data.at(tx, ty + 1, level).object != part)) {
                    placed = placed->get_meta("drive_end");
                }
                if (slot == 3 && placed->has_meta("shield_feed")) {
                    for (const auto &off : {Vector3i(1,0,0), Vector3i(-1,0,0), Vector3i(0,1,0), Vector3i(0,-1,0)}) {
                        const int nx = tx + off.x, ny = ty + off.y;
                        if (nx < 0 || ny < 0 || nx >= _map_data.cols || ny >= _map_data.rows) continue;
                        const auto id = _map_data.at(nx, ny, level).object;
                        if (id >= _mcd_names.size()) continue;
                        const auto &name = _mcd_names[id];
                        if (name.starts_with("XBASES05_") && name >= "XBASES05_11" && name <= "XBASES05_14") {
                            placed = placed->get_meta("shield_feed");
                            break;
                        }
                    }
                }
                if (placed->has_meta("base_pool")) {
                    if (!pool) pool=TftdPool::attach(_level_roots[level],_map_data.cols,_map_data.rows);
                    // The submerged hull displaces water. Waves reflect at solid cells.
                    pool->mark(tx,ty,t.object==0);
                    mi->set_mesh(pool->patch);
                    mi->set_extra_cull_margin(.25f);
                    mi->set_position(Vector3((tx+.5f)*tftd::TILE_XY,level*tftd::TILE_Z+.104f,(ty+.5f)*tftd::TILE_XY));
                    mi->set_meta("tile", Vector3i(tx,ty,level));
                    mi->set_meta("slot", slot);
                    mi->set_meta("part", part);
                    show_as_seen(this,mi,part_seen(Vector3i(tx,ty,level),slot,part));
                    root->add_child(mi);
                    continue;
                }
                mi->set_mesh(placed);
                // Keep the light attached to the equipment so damage removes it too.
                const auto &id = _mcd_names[part];
                if (placed->has_meta("colony")) {
                    // Lit organs are children of their tile, so damage, cutaways and
                    // deck changes also remove their pools of coloured light.
                    const bool lift = id=="ORGANIC1_91";
                    const bool core = id=="PSYNOM_01";
                    const bool amber = core || id=="ORGANIC2_09" || id=="ORGANIC1_15";
                    const bool vat = id=="ORGANIC2_06";
                    const bool blue = id=="ORGANIC1_13" || id=="ORGANIC1_46" || id=="ORGANIC2_00";
                    const bool rose = id=="ORGANIC2_03" || id=="ORGANIC1_95";
                    if (lift || amber || vat || blue || rose) {
                        auto *light = memnew(OmniLight3D);
                        light->set_name("Bioluminescence");
                        light->set_position(Vector3(1, lift ? .81f : (core ? 2.22f : 1.94f), 1));
                        light->set_color(amber ? Color(1,.42f,.065f) : vat ? Color(.22f,1,.44f) :
                                rose ? Color(.95f,.12f,.48f) : Color(.046f,.83f,1));
                        light->set_param(Light3D::PARAM_RANGE,core ? 6.6f : 3.95f);
                        light->set_param(Light3D::PARAM_ENERGY,core ? 3.8f : lift ? .92f : 1.42f);
                        mi->add_child(light);
                    }
                }
                // The two-sided light strips are offset towards one end of the wall.
                // Parent the spill to the panel so a destroyed wall loses its light.
                const bool west_panel = id=="XBASES02_04" || id=="XBASES02_06";
                if (west_panel || id=="XBASES02_23" || id=="XBASES02_25") {
                    const float along = (id=="XBASES02_04" || id=="XBASES02_23") ? 1.57f : .43f;
                    auto *strip = memnew(OmniLight3D);
                    strip->set_name("PanelLight");
                    strip->set_position(west_panel ? Vector3(.085f,1.18f,along) : Vector3(along,1.18f,.085f));
                    strip->set_color(Color(.52f,.87f,1.f));
                    strip->set_param(Light3D::PARAM_RANGE,2.95f);
                    strip->set_param(Light3D::PARAM_ENERGY,1.6f);
                    strip->set_param(Light3D::PARAM_SPECULAR,.25f);
                    mi->add_child(strip);
                }
                const bool monitor = id=="XBASES03_26" || id=="XBASES03_31";
                if (monitor || id=="XBASES03_20" || id=="XBASES03_21") {
                    auto *spill = memnew(OmniLight3D);
                    spill->set_name("EquipmentGlow");
                    spill->set_position(Vector3(1,1.55f,monitor ? 1.45f : 1.f));
                    spill->set_color(monitor ? Color(.23f,.93f,1.f) : Color(.5f,1.f,.22f));
                    spill->set_param(Light3D::PARAM_RANGE,3.6f);
                    spill->set_param(Light3D::PARAM_ENERGY,monitor ? 1.6f : .85f);
                    mi->add_child(spill);
                }
                mi->set_position(Vector3(tx * tftd::TILE_XY, level * tftd::TILE_Z + _part_lift[part], ty * tftd::TILE_XY));
                // A wall that stands a level high under a modelled roof reaches up to it (the roof lies on the floor
                // layer of the level above), so no gap shows between them.
                const float top = placed->get_aabb().get_end().y;
                if (_part_lift[part] == 0.0f && top > 0.8f * tftd::TILE_Z && top < tftd::TILE_Z && level + 1 < _map_data.levels) {
                    float lift = 0.0f; // the roof above, or beside above: the hull stands at the roof's edge
                    for (int dy = -1; dy <= 1; ++dy) {
                        for (int dx = -1; dx <= 1; ++dx) {
                            const int ax = tx + dx, ay = ty + dy;
                            if (ax < 0 || ay < 0 || ax >= _map_data.cols || ay >= _map_data.rows) continue;
                            const tftd::MapTile &above = _map_data.at(ax, ay, level + 1);
                            for (const uint16_t a : {above.floor, above.west_wall, above.north_wall}) {
                                if (a != 0 && a < _part_lift.size() && _part_models[a].is_valid()) lift = std::max(lift, _part_lift[a]);
                            }
                        }
                    }
                    if (lift > 0.0f) mi->set_scale(Vector3(1.0f, (tftd::TILE_Z + lift - 0.01f) / top, 1.0f));
                }
                mi->set_meta("tile", Vector3i(tx, ty, level));
                mi->set_meta("slot", slot);
                mi->set_meta("part", part);
                // PIPES04 places a curved hull section in the north wall slot behind a stair.
                // Leave the stair exposed without changing the saved parts or collision data.
                if (slot == 2 && _mcd_names[part] == "PIPES_14" && t.object != 0)
                    mi->set_scale(Vector3(1, 1, .065f));
                show_as_seen(this, mi, part_seen(Vector3i(tx, ty, level), slot, part));
                root->add_child(mi);
                cut_at_ceiling(mi, level); // nothing above the level on show
            }
        }
    }
}

void TftdMapNode::show_terrain_models() {
    for (Node3D *root : _chunk_models) {
        if (!root) continue;
        for (int i = 0; i < root->get_child_count(); ++i) {
            auto *gi = Object::cast_to<GeometryInstance3D>(root->get_child(i));
            if (gi) show_as_seen(this, gi, part_seen(gi->get_meta("tile"), int(gi->get_meta("slot", 3)), static_cast<uint16_t>(int(gi->get_meta("part", 0)))));
        }
    }
}
