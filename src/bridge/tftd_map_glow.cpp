// Alien gear that shines: consoles, screens, power sources, lamps. Each glows where its picture is lit (terrain.gdshader
// and tftd_fog.gdshader through shaders/terrain_glow.gdshaderinc; the Blender models carry their own glowing paint) and
// the brighter ones throw a soft, short coloured light on the floor and walls round them
// (scripts/terrain_glow.gd places and pulses those lights).
//
// The original's rule (worked out from a decompile of the game, which is kept outside the project): a part whose MCD
// light-source byte is not 0 lights the tiles round it, the floor or the object of a tile only (never a wall), with the
// same light as a chemical flare whatever the byte's value: 15 tiles, one shade a tile, every level. That rule is
// tftd_map_light.cpp's and counts for sight at night; it goes out with the part when the part is destroyed (the
// game works the light out again). All the glow here, and the parts we add that the original gives no light, is
// only for the eye: it changes nobody's sight.
#include "bridge/tftd_map_node.h"
#include "mesh/voxel_mesh_builder.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <godot_cpp/classes/base_material3d.hpp>

using namespace godot;

namespace {

enum Kind { LAMP = 0, SCREEN = 1, POWER = 2, EMBER = 3, PANEL = 4 };

// What glows: set, records first..last, the colour of its light (sRGB), how strongly, how it moves, whether it throws a
// real light (the rest glow in the shader only), and why. "Lit": the original's light-source byte is set.
struct Row {
    const char *set;
    int first, last;
    uint32_t rgb;
    float strength;
    int kind;
    bool light;
    const char *why;
};
const Row GLOW[] = {
    // The alien subs (UFO01..04)
    {"UEXT1", 0, 3, 0xffd848, 0.9f, LAMP, true, "lit (2): posts with yellow beacon lamps"},
    {"UEXT2", 0, 0, 0x30c8ff, 0.8f, LAMP, true, "the lift pad's lens"},
    {"UEXT2", 5, 8, 0x40b8f0, 0.5f, PANEL, false, "door windows lit from within"},
    {"UEXT3", 8, 10, 0x9ad4ff, 0.7f, LAMP, true, "lit (5): portholes, the cabin's light coming through"},
    {"UEXT3", 19, 21, 0x60d8ff, 0.8f, LAMP, true, "a band of lamps round the hull"},
    {"UINT1", 0, 0, 0xff6010, 0.6f, PANEL, false, "wall with a row of orange lamps"},
    {"UINT1", 2, 2, 0xff6010, 0.6f, PANEL, false, "wall with a row of orange lamps"},
    {"UINT1", 7, 8, 0xff6010, 0.6f, PANEL, false, "wall with an orange light slot"},
    {"UINT1", 9, 10, 0xffdc50, 1.0f, PANEL, true, "wall light panel, glowing yellow"},
    {"UINT1", 23, 23, 0xff8a30, 0.9f, POWER, true, "power sphere on its stand"},
    {"UINT1", 25, 25, 0x90ff60, 0.5f, LAMP, false, "pod with its lights"},
    {"UINT1", 37, 37, 0xfff090, 1.2f, LAMP, true, "crystal lamp"},
    {"UINT1", 38, 38, 0xffc060, 0.6f, EMBER, true, "crystal lamp, broken: still glowing"},
    {"UINT2", 0, 0, 0x40dcff, 1.0f, POWER, true, "power column, its orbs lit"},
    {"UINT2", 2, 2, 0xff7020, 0.6f, PANEL, false, "conduit column with lamps"},
    {"UINT2", 4, 4, 0x40dcff, 0.9f, POWER, true, "column with a glowing orb"},
    {"UINT2", 5, 5, 0xffbe50, 1.0f, SCREEN, true, "navigation console, its screen"},
    {"UINT2", 6, 6, 0xffa070, 0.8f, EMBER, true, "console opened by fire: sparking"},
    {"UINT2", 7, 7, 0xff7020, 1.0f, SCREEN, true, "control desk: screen and buttons"},
    {"UINT2", 8, 8, 0xff6020, 0.7f, EMBER, true, "lit (2): wrecked console, embers"},
    {"UINT2", 9, 9, 0xffaa30, 1.0f, SCREEN, true, "monitor station"},
    {"UINT2", 10, 10, 0xffb040, 0.8f, POWER, true, "coil drum, its lamps"},
    {"UINT3", 0, 0, 0xffeb40, 1.4f, POWER, true, "the sub's power source: glowing crystals"},
    {"UINT3", 1, 1, 0xffe050, 0.8f, LAMP, true, "lit (1): the power source's pad, glowing studs"},
    {"UINT3", 8, 8, 0x5adcff, 0.6f, EMBER, false, "sparks"},
    // The alien colonies and T'leth (ORGANIC, PSYNOM)
    {"ORGANIC1", 9, 10, 0x5aa0ff, 0.8f, PANEL, true, "lit (4): wall with a blue light panel"},
    {"ORGANIC1", 13, 13, 0x96dcff, 1.0f, LAMP, true, "lit (4): domed lamp"},
    {"ORGANIC1", 46, 46, 0x8cd2ff, 0.8f, LAMP, true, "glass globe on a stand"},
    {"ORGANIC1", 48, 48, 0x8cd2ff, 0.6f, LAMP, false, "glowing glass dome"},
    {"ORGANIC1", 53, 54, 0x3caaff, 1.0f, SCREEN, true, "lit (3): picture screens"},
    {"ORGANIC1", 83, 84, 0x6e96ff, 0.7f, PANEL, true, "lit (3): walls with a light strip"},
    {"ORGANIC1", 86, 87, 0x6e96ff, 0.7f, PANEL, true, "lit (3): walls with a light strip"},
    {"ORGANIC1", 89, 90, 0x6e96ff, 0.6f, PANEL, true, "lit (3): wall pieces with a light strip"},
    {"ORGANIC1", 91, 91, 0x50e6dc, 0.8f, LAMP, true, "lit (4): glowing floor pool"},
    {"ORGANIC1", 92, 93, 0x6e96ff, 0.6f, PANEL, true, "lit (3): wall pieces with a light strip"},
    {"ORGANIC2", 0, 0, 0x3cc8ff, 0.9f, SCREEN, true, "lit (3): tank with a creature in it"},
    {"ORGANIC2", 6, 6, 0x78ff78, 0.7f, LAMP, true, "lit (2): vat of green growth"},
    {"ORGANIC2", 8, 8, 0x5adcff, 0.6f, EMBER, true, "lit (2): sparks"},
    {"ORGANIC2", 9, 9, 0xffe650, 1.0f, LAMP, true, "lit (4): glowing floor"},
    {"PSYNOM", 0, 0, 0x3cdcc8, 0.7f, PANEL, true, "lit (3): glowing grid floor"},
    {"PSYNOM", 1, 1, 0x8ce6ff, 1.3f, POWER, true, "lit (6): the synonium device"},
    // The great alien ship (GRUNGE)
    {"GRUNGE1", 18, 21, 0x64b4ff, 0.9f, SCREEN, true, "consoles with screens"},
    {"GRUNGE1", 22, 22, 0x5adcff, 1.0f, POWER, true, "column ringed with lights"},
    {"GRUNGE1", 28, 29, 0xbef0ff, 1.0f, LAMP, true, "lit (10): open casket, lit within"},
    {"GRUNGE1", 32, 33, 0xbef0ff, 1.0f, LAMP, true, "lit (10): open casket, lit within"},
    {"GRUNGE2", 1, 1, 0x82dcff, 1.2f, POWER, true, "lit (5): glowing tube"},
    {"GRUNGE2", 3, 4, 0x82dcff, 0.7f, PANEL, false, "walls with light strips"},
    {"GRUNGE2", 5, 5, 0x64b4ff, 0.8f, SCREEN, true, "cabinet of screens"},
    {"GRUNGE3", 0, 1, 0x78dcff, 0.8f, LAMP, true, "lit (4): couch with a glowing tube"},
    {"GRUNGE3", 4, 4, 0x78dcff, 0.8f, LAMP, true, "lit (4): couch with a glowing tube"},
    {"GRUNGE3", 9, 9, 0x78dcff, 0.8f, LAMP, true, "lit (4): couch with a glowing tube"},
    {"GRUNGE4", 26, 26, 0x64b4ff, 0.9f, SCREEN, true, "console with a screen"},
    {"GRUNGE4", 32, 32, 0x78e6ff, 0.8f, LAMP, true, "glowing lens in the floor"},
    {"GRUNGE4", 33, 33, 0x8ce6ff, 1.3f, POWER, true, "lit (10): the synonium device"},
    {"GRUNGE4", 34, 34, 0x5adcff, 0.6f, EMBER, true, "lit (3): sparks"},
    {"GRUNGE4", 35, 35, 0xffe650, 1.0f, LAMP, true, "lit (10): glowing floor"},
    {"GRUNGE4", 36, 36, 0x3cdcc8, 0.7f, PANEL, true, "lit (5): glowing grid floor"},
    {"GRUNGE5", 0, 0, 0x78e6ff, 0.8f, LAMP, true, "glowing lens in the floor"},
    {"GRUNGE5", 3, 3, 0xffe650, 1.0f, LAMP, true, "lit (5): glowing floor"},
};

// The squad's own craft light themselves (tftd_map_craft.cpp).
bool own_craft(const std::string &set) { return set == "TRITON" || set == "HAMMER" || set == "LEVIATH"; }

float lum_of(const Color &c) { return std::max(c.r, std::max(c.g, c.b)); }

// The colour of a picture's lit part: the mean of its brightest, most coloured texels (linear).
Color lit_colour(const tftd::Sprite32x40 &s) {
    std::vector<std::pair<float, Color>> px;
    for (const tftd::RGBA8 &p : s.pixels) {
        if (p.a < 128) continue;
        const Color c = Color(p.r / 255.0f, p.g / 255.0f, p.b / 255.0f).srgb_to_linear();
        px.push_back({lum_of(c), c});
    }
    if (px.empty()) return Color(1.0f, 0.85f, 0.6f);
    std::sort(px.begin(), px.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
    Color sum(0, 0, 0);
    const size_t n = std::max<size_t>(1, px.size() / 10);
    for (size_t i = 0; i < n; ++i) sum += px[i].second;
    sum /= static_cast<float>(n);
    const float m = std::max(1e-3f, lum_of(sum));
    return Color(sum.r / m, sum.g / m, sum.b / m);
}

// Where in a picture the glow is: texels near the glow's colour that are among the brighter of those (linear).
float glow_threshold(const tftd::Sprite32x40 &s, const Color &colour) {
    const Vector3 g = Vector3(colour.r, colour.g, colour.b).normalized();
    std::vector<float> near;
    for (const tftd::RGBA8 &p : s.pixels) {
        if (p.a < 128) continue;
        const Color c = Color(p.r / 255.0f, p.g / 255.0f, p.b / 255.0f).srgb_to_linear();
        const Vector3 v(c.r, c.g, c.b);
        if (v.length() < 1e-3f || v.normalized().dot(g) < 0.88f) continue;
        near.push_back(lum_of(c));
    }
    if (near.empty()) return 2.0f; // nothing of its colour: the light alone
    std::sort(near.begin(), near.end());
    return std::max(0.05f, near[near.size() * 2 / 5]); // the brighter three fifths
}

} // namespace

void TftdMapNode::make_glow(const std::vector<tftd::Sprite32x40> &sprites) {
    _part_glow.assign(_mcd_table.size(), PartGlow());
    for (size_t i = 1; i < _mcd_table.size() && i < _mcd_names.size(); ++i) {
        const std::string &name = _mcd_names[i];
        const size_t cut = name.rfind('_');
        if (cut == std::string::npos) continue;
        const std::string set = name.substr(0, cut);
        const int record = std::atoi(name.c_str() + cut + 1);
        PartGlow &g = _part_glow[i];
        for (const Row &r : GLOW) {
            if (set == r.set && record >= r.first && record <= r.last) {
                g.colour = Color::hex((r.rgb << 8) | 0xff).srgb_to_linear();
                g.strength = r.strength;
                g.kind = r.kind;
                g.light = r.light;
                break;
            }
        }
        // Any other part the original lights (a liner's lamps, an X-COM base's lights, lava): its picture's colour.
        if (g.strength == 0.0f && _mcd_table[i].rec.light_source > 0 && !own_craft(set)) {
            const size_t sprite = _mcd_table[i].sprite_offset + _mcd_table[i].rec.frame[0];
            g.colour = sprite < sprites.size() ? lit_colour(sprites[sprite]) : Color(1.0f, 0.85f, 0.6f);
            g.strength = 0.7f;
            g.kind = LAMP;
            g.light = true;
        }
        // The original's light sources light a floor or an object only; a lit wall throws our light still, for the eye.
        if (g.strength > 0.0f && _mcd_table[i].rec.light_source > 0) g.light = true;
    }

    // Per picture: colour and strength; where in it the glow is (threshold), and how it moves.
    if (sprites.empty() || _terrain_mat.is_null()) return;
    Ref<Image> tex = Image::create(2, static_cast<int>(sprites.size()), false, Image::FORMAT_RGBAF);
    tex->fill(Color(0, 0, 0, 0));
    int glowing = 0;
    for (size_t i = 1; i < _part_glow.size(); ++i) {
        const PartGlow &g = _part_glow[i];
        if (g.strength <= 0.0f) continue;
        ++glowing;
        for (int f = 0; f < 8; ++f) {
            const size_t sprite = _mcd_table[i].sprite_offset + _mcd_table[i].rec.frame[f];
            if (sprite >= sprites.size()) continue;
            tex->set_pixel(0, static_cast<int>(sprite), Color(g.colour.r, g.colour.g, g.colour.b, g.strength));
            tex->set_pixel(1, static_cast<int>(sprite), Color(glow_threshold(sprites[sprite], g.colour), static_cast<float>(g.kind), 0, 1));
        }
    }
    _terrain_mat->set_shader_parameter("glow_tex", ImageTexture::create_from_image(tex));
    _terrain_mat->set_shader_parameter("glow_on", glowing > 0);
}

// Every glowing part on the map now: tile, part, where its light is, colour, strength, kind, whether it throws light,
// and whether the original counts it as a light source.
Array TftdMapNode::get_glow_sources() const {
    Array out;
    if (_part_glow.empty()) return out;
    for (int z = 0; z < _map_data.levels; ++z) {
        for (int y = 0; y < _map_data.rows; ++y) {
            for (int x = 0; x < _map_data.cols; ++x) {
                const tftd::MapTile &t = _map_data.at(x, y, z);
                const uint16_t parts[4] = {t.floor, t.west_wall, t.north_wall, t.object};
                for (int s = 0; s < 4; ++s) {
                    const uint16_t part = parts[s];
                    if (part == 0 || part >= _part_glow.size() || _part_glow[part].strength <= 0.0f) continue;
                    const PartGlow &g = _part_glow[part];
                    // A floor's glow lies low; a wall's stands off it into the tile, where the room is.
                    Vector3 at((x + 0.5f) * tftd::TILE_XY, (z + (s == 0 ? 0.25f : 0.6f)) * tftd::TILE_Z, (y + 0.5f) * tftd::TILE_XY);
                    if (s == 1) at.x -= 0.25f * tftd::TILE_XY;
                    if (s == 2) at.z -= 0.25f * tftd::TILE_XY;
                    Dictionary d;
                    d["tile"] = Vector3i(x, y, z);
                    d["part"] = static_cast<int>(part);
                    d["slot"] = s;
                    d["position"] = at;
                    d["colour"] = g.colour.linear_to_srgb();
                    d["strength"] = g.strength;
                    d["kind"] = g.kind;
                    d["light"] = g.light;
                    d["original"] = _mcd_table[part].rec.light_source > 0 && (s == 0 || s == 3);
                    d["name"] = String(part < _mcd_names.size() ? _mcd_names[part].c_str() : "");
                    out.append(d);
                }
            }
        }
    }
    return out;
}

// The glowing paint of a part's Blender model (to pulse it); empty for a part drawn from its picture.
Array TftdMapNode::get_part_glow_materials(int part) const {
    Array out;
    if (part <= 0 || part >= static_cast<int>(_part_models.size()) || _part_models[part].is_null()) return out;
    const Ref<ArrayMesh> &mesh = _part_models[part];
    for (int s = 0; s < mesh->get_surface_count(); ++s) {
        Ref<BaseMaterial3D> m = mesh->surface_get_material(s);
        if (m.is_valid() && m->get_feature(BaseMaterial3D::FEATURE_EMISSION) && m->get_emission_energy_multiplier() > 0.0f &&
                lum_of(m->get_emission()) > 0.25f) {
            if (!out.has(m)) out.append(m);
        }
    }
    return out;
}
