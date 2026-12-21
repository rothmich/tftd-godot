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
#include <godot_cpp/classes/standard_material3d.hpp>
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

void TftdMapNode::load_terrain_models() {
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
    // Freighter models are isolated so its fittings never replace other maps' shared SEA/XBITS.
    // Keep using game data when the set is absent or comparing the same map in the viewer.
    const bool cargo = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("CARGO1_");
    });
    const bool liner = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("LINERA_");
    });
    Ref<Shader> deck_shader;
    if ((cargo || liner) && !has_meta("cargo_original")) {
        deck_shader = ResourceLoader::get_singleton()->load("res://shaders/freighter.gdshader");
    }
    const bool original_scenery = std::any_of(_mcd_names.begin(), _mcd_names.end(), [](const std::string &key) {
        return key.starts_with("XBASES01_");
    });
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
        if (!craft && (original_scenery || ((cargo || liner) && has_meta("cargo_original")))) continue;
        const bool stood_on = _craft_model == "blender" && craft && _mcd_table[i].rec.t_level < 0;
        const bool shows_open = open_door[i] && (!craft || _craft_model == "blender");
        if (_tile_shapes[i].voxels.empty() && !stood_on && !shows_open) continue;
        const String model_dir = (cargo || liner) && !craft ? dir.path_join(liner ? "liner" : "freighter") : dir;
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
        if (top == 0 && mesh->get_aabb().size.y < 0.6f) _part_lift[i] = tftd::VOXEL_Z + 0.012f;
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
    bool any = false;
    for (int ty = cy * tftd::CHUNK_TILES; ty < std::min<int>(_map_data.rows, (cy + 1) * tftd::CHUNK_TILES) && !any; ++ty) {
        for (int tx = cx * tftd::CHUNK_TILES; tx < std::min<int>(_map_data.cols, (cx + 1) * tftd::CHUNK_TILES) && !any; ++tx) {
            const tftd::MapTile &t = _map_data.at(tx, ty, level);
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
            int slot = -1; // 0 floor, 1 west wall, 2 north wall, 3 object
            for (const uint16_t part : {t.floor, t.west_wall, t.north_wall, t.object}) {
                ++slot;
                if (part == 0 || part >= _part_models.size() || _part_models[part].is_null()) continue;
                auto *mi = memnew(MeshInstance3D);
                Ref<ArrayMesh> placed = _part_models[part];
                if (slot == 3 && placed->has_meta("drive_end") &&
                        (ty + 1 >= _map_data.rows || _map_data.at(tx, ty + 1, level).object != part)) {
                    placed = placed->get_meta("drive_end");
                }
                mi->set_mesh(placed);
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
