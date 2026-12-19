#pragma once

#include "loaders/tftd_formats.h"

#include <godot_cpp/variant/vector3i.hpp>
#include <array>
#include <string>
#include <vector>

namespace tftd {

// How hard terrain is, by the original's rules (docs/original_terrain_damage.md).

// Percent of a direct hit's damage that a part takes, by damage type (rows, items.h's DamageType) and the part's
// material (McdRecord::u51, columns). The game keeps this table in its TACTICAL.EXE; it is read from the player's own
// copy. 255: the part takes nothing.
struct DamageModifiers {
    static constexpr int TYPES = 7, MATERIALS = 14;
    std::array<std::array<int, MATERIALS>, TYPES> pct{};
    bool from_game = false; // false: the file could not be read and everything is 100 %

    DamageModifiers();
    int get(int damage_type, int material) const;
};
DamageModifiers load_damage_modifiers(const std::string &tactical_exe_path);

// An explosion that a destroyed part sets off: of a part with an HE strength struck by a shot (high explosive if its HE
// type is 0), or, of a part a blast breaks, only if its HE type is not 0 (smoke, as the original queues it).
struct SecondaryBlast {
    godot::Vector3i tile;
    int power;
    int kind; // McdRecord::he_type: 0 high explosive, else smoke
};

// A blast of `power` on one part of a tile (0 floor, 1 west wall, 2 north wall, 3 object): the part breaks when the
// power is at least twice its armour (255 never breaks), turns into its die part, and what is left of the power goes on
// into that. A part of HE type other than 0 is queued in `secondary` (smoke); a high explosive one does not go off.
// Returns whether anything broke.
bool blast_part(MapData &map, const std::vector<ResolvedMcd> &mcd, const godot::Vector3i &tile, int part, int power,
    std::vector<SecondaryBlast> *secondary = nullptr);

// A direct hit that does `damage` (already scaled by `modifier_pct`) to one part: it breaks at twice its armour; what
// is left over, scaled by the same percentage again, goes on into its die part. A part that explodes ends it there.
bool hit_part(MapData &map, const std::vector<ResolvedMcd> &mcd, const godot::Vector3i &tile, int part, int damage,
    int modifier_pct, std::vector<SecondaryBlast> *secondary = nullptr);

// The damage of one direct hit on terrain by a shot of `power`: 50 to 150 %, then the modifier. -1: none at all.
int roll_terrain_hit(int power, int modifier_pct);

// Every part a blast reaches, in the original's order: for each tile with power, the floor above it, the west wall of
// its east neighbour, the north wall of its south neighbour, then its own floor, walls and object. A wall between two
// tiles of the blast is struck twice. `power_at(x, y, z)` is the power of the blast there.
template <typename PowerAt, typename Hit>
void for_each_blasted_part(const MapData &map, PowerAt power_at, Hit hit) {
    for (int z = 0; z < map.levels; ++z) {
        for (int y = 0; y < map.rows; ++y) {
            for (int x = 0; x < map.cols; ++x) {
                const int p = power_at(x, y, z);
                if (p <= 0) continue;
                if (z + 1 < map.levels) hit(godot::Vector3i(x, y, z + 1), 0, p);
                if (x + 1 < map.cols) hit(godot::Vector3i(x + 1, y, z), 1, p);
                if (y + 1 < map.rows) hit(godot::Vector3i(x, y + 1, z), 2, p);
                for (int part = 0; part < 4; ++part) hit(godot::Vector3i(x, y, z), part, p);
            }
        }
    }
}

} // namespace tftd
