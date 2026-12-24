#pragma once
// Items: what they are (GEODATA/OBDATA.DAT, read from the player's game), where a unit carries them and what moving
// them costs. The layout and costs are the game's own (TACTICAL: the slot lists and the cost table of the inventory).

#include <godot_cpp/variant/vector2i.hpp>
#include <godot_cpp/variant/vector3i.hpp>

#include <array>
#include <string>
#include <vector>

namespace tftd {

enum class DamageType : int { AP = 0, Phosphor = 1, HE = 2, Gauss = 3, Sonic = 4, Stun = 5, Melee = 6, None = 255 };

struct ItemType {
    int index = 0;
    std::string name;     // in English, from GEODATA/ENGLISH2.DAT
    int bigobs = 0;       // picture in UNITS/BIGOBS.PCK
    int floorob = 0;
    int priority = 0;     // the item with the most is the one drawn on its tile
    int power = 0;        // of ammo, grenades and self-powered weapons
    int width = 1, height = 1; // in inventory cells
    int ammo[3] = {-1, -1, -1};
    DamageType damage = DamageType::None;
    int accuracy_auto = 0, accuracy_snap = 0, accuracy_aimed = 0; // percent
    int tu_auto = 0, tu_snap = 0, tu_aimed = 0;                     // percent of the full TUs; 0: no such shot
    int rounds = 0;       // of a clip
    int melee_power = 0, melee_accuracy = 0, melee_tu = 0;
    DamageType melee_damage = DamageType::None;
    int armour = 0;
    int weight = 0;
    int grenade = 0;      // 1 timed, 2 proximity, 3 dye
    bool melee = false, firearm = false, clip = false, two_handed = false, guided = false;
    bool corpse = false;

    bool takes(int ammo_type) const { return ammo_type >= 0 && (ammo[0] == ammo_type || ammo[1] == ammo_type || ammo[2] == ammo_type); }
    bool needs_ammo() const { return ammo[0] >= 0; }
};

// Reads the 80 records of OBDATA.DAT and their names; empty when the files are missing.
std::vector<ItemType> load_item_types(const std::string &obdata_path, const std::string &english2_path);

// Where on a unit an item can be. The numbers are the game's.
enum Container : int { GROUND = 0, RIGHT_HAND = 2, LEFT_HAND = 3, RIGHT_LEG = 4, LEFT_LEG = 5,
                       RIGHT_SHOULDER = 6, LEFT_SHOULDER = 7, BACKPACK = 8, BELT = 9, CONTAINERS = 10 };

inline bool is_hand(int c) { return c == RIGHT_HAND || c == LEFT_HAND; }

// The cells of a container, in cells from its corner; a hand is one place that takes an item of any size.
const std::vector<godot::Vector2i> &container_cells(int container);
// Where the container lies on the game's 320 x 200 inventory screen, in pixels.
godot::Vector2i container_origin(int container);
const char *container_name(int container);

// Time units for moving an item from one container to another (the game's table, rows "from").
int move_cost(int from, int to);
inline constexpr int LOAD_TU = 15;   // a clip into a weapon in hand
inline constexpr int UNLOAD_TU = 8;
// Sounds of the inventory, as the game's (TACTICAL 00032aa0): an item put down, a clip loaded. Unloading is silent.
inline constexpr int ITEM_MOVE_SOUND = 44;
inline constexpr int ITEM_LOAD_SOUND = 45;
inline constexpr int PRIME_TU_PCT = 50; // of the full time units, as the game
inline constexpr int THROW_TU_PCT = 25;

struct Item {
    int type = -1;         // -1: gone (fired away, destroyed)
    void *owner = nullptr; // the unit carrying it; nobody: on the ground at `tile`
    int container = GROUND;
    int x = 0, y = 0;      // cell in the container
    godot::Vector3i tile;
    int clip = -1;         // a weapon: the item loaded in it
    int loaded_in = -1;    // a clip: the weapon it is in
    int rounds = 0;        // a clip: what is left in it
    godot::Vector3i doses{10, 10, 10}; // Medi-Kit: stimulant, heal, painkiller
    int fuse = -1;         // a primed grenade: turns left (0: goes off at the end of this turn); -1: not primed
};

} // namespace tftd
