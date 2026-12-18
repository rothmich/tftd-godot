#include "game/items.h"

#include <algorithm>
#include <cstring>
#include <fstream>
#include <iterator>

namespace tftd {

namespace {

std::vector<uint8_t> read_all(const std::string &path) {
    std::ifstream f(path, std::ios::binary);
    if (!f) return {};
    return std::vector<uint8_t>(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>());
}

// Which string of ENGLISH2.DAT names each item (the game keeps this table in TACTICAL.EXE, by item type).
int name_string(int type) {
    if (type <= 26) return 123 + type;
    switch (type) {
        case 27: return 176;
        case 28: return 188;
        case 29: return 189;
        case 30: return 190;
        case 47: return 191;
        case 48: return 192;
        case 49: return 193;
        default: break;
    }
    if (type >= 34 && type <= 46) return 150 + (type - 34);
    if (type >= 50 && type <= 57) return 163 + (type - 50);
    return 174; // "Corpse"
}

} // namespace

std::vector<ItemType> load_item_types(const std::string &obdata_path, const std::string &english2_path) {
    constexpr size_t RECORD = 54;
    const std::vector<uint8_t> data = read_all(obdata_path);
    if (data.size() < RECORD) return {};
    std::vector<std::string> strings;
    {
        const std::vector<uint8_t> text = read_all(english2_path);
        std::string cur;
        for (const uint8_t c : text) {
            if (c == 0) {
                strings.push_back(cur);
                cur.clear();
            } else {
                cur.push_back(static_cast<char>(c));
            }
        }
    }
    std::vector<ItemType> types;
    for (size_t i = 0; i + RECORD <= data.size(); i += RECORD) {
        const uint8_t *r = data.data() + i;
        ItemType t;
        t.index = static_cast<int>(types.size());
        const int s = name_string(t.index);
        t.name = s < static_cast<int>(strings.size()) ? strings[s] : std::string(reinterpret_cast<const char *>(r), strnlen(reinterpret_cast<const char *>(r), 20));
        if (t.name.empty()) t.name = "Item " + std::to_string(t.index);
        t.bigobs = r[0x14];
        t.floorob = r[0x15];
        t.priority = r[0x17];
        t.power = r[0x16];
        t.width = std::max<int>(1, r[0x18]);
        t.height = std::max<int>(1, r[0x19]);
        for (int k = 0; k < 3; ++k) t.ammo[k] = r[0x1A + k] == 0xFF ? -1 : r[0x1A + k];
        t.damage = static_cast<DamageType>(r[0x1F]);
        t.accuracy_auto = r[0x20], t.accuracy_snap = r[0x21], t.accuracy_aimed = r[0x22];
        t.tu_auto = r[0x23], t.tu_snap = r[0x24], t.tu_aimed = r[0x25];
        t.melee = r[0x2F] != 0;
        t.firearm = r[0x30] != 0;
        t.clip = r[0x31] != 0;
        t.two_handed = r[0x32] != 0;
        t.guided = r[0x33] != 0;
        if (t.melee) {
            t.melee_power = r[0x26];
            t.melee_damage = static_cast<DamageType>(r[0x27]);
            t.melee_accuracy = r[0x28];
            t.melee_tu = r[0x29];
        } else {
            t.rounds = r[0x26];
        }
        t.armour = r[0x2A];
        t.weight = r[0x2B];
        t.grenade = r[0x2C];
        t.corpse = (t.index >= 31 && t.index <= 33) || t.index >= 50;
        types.push_back(t);
    }
    return types;
}

const std::vector<godot::Vector2i> &container_cells(int container) {
    using V = godot::Vector2i;
    static const std::vector<V> none;
    static const std::vector<V> hand = {V(0, 0)};
    static const std::vector<V> two = {V(0, 0), V(1, 0)};
    static const std::vector<V> pack = {V(0, 0), V(1, 0), V(2, 0), V(0, 1), V(1, 1), V(2, 1), V(0, 2), V(1, 2), V(2, 2)};
    static const std::vector<V> belt = {V(0, 0), V(1, 0), V(2, 0), V(3, 0), V(0, 1), V(3, 1)};
    switch (container) {
        case RIGHT_HAND:
        case LEFT_HAND: return hand;
        case RIGHT_LEG:
        case LEFT_LEG:
        case RIGHT_SHOULDER:
        case LEFT_SHOULDER: return two;
        case BACKPACK: return pack;
        case BELT: return belt;
        default: return none;
    }
}

godot::Vector2i container_origin(int container) {
    switch (container) {
        case RIGHT_HAND: return {0, 64};
        case LEFT_HAND: return {128, 64};
        case RIGHT_LEG: return {0, 120};
        case LEFT_LEG: return {128, 120};
        case RIGHT_SHOULDER: return {16, 40};
        case LEFT_SHOULDER: return {112, 40};
        case BACKPACK: return {192, 40};
        case BELT: return {192, 104};
        default: return {0, 152}; // the ground strip
    }
}

const char *container_name(int container) {
    static const char *names[CONTAINERS] = {"Ground", "", "Right Hand", "Left Hand", "Right Leg", "Left Leg",
                                            "Right Shoulder", "Left Shoulder", "Back Pack", "Belt"};
    return container >= 0 && container < CONTAINERS ? names[container] : "";
}

int move_cost(int from, int to) {
    static constexpr std::array<std::array<int, CONTAINERS>, CONTAINERS> COST = {{
        //  ground  1  R hand L hand R leg L leg R sh L sh  pack belt
        {{0, 16, 8, 8, 10, 10, 12, 12, 20, 12}}, // ground
        {{10, 0, 6, 6, 10, 10, 10, 10, 18, 10}},
        {{2, 4, 0, 4, 8, 10, 10, 10, 14, 8}},    // right hand
        {{2, 4, 4, 0, 10, 8, 10, 10, 14, 8}},    // left hand
        {{6, 10, 4, 6, 0, 10, 10, 10, 18, 10}},  // right leg
        {{6, 10, 6, 4, 10, 0, 10, 10, 18, 10}},  // left leg
        {{4, 9, 3, 3, 12, 12, 0, 8, 16, 10}},    // right shoulder
        {{4, 9, 3, 3, 12, 12, 8, 0, 16, 10}},    // left shoulder
        {{10, 14, 8, 8, 16, 16, 14, 14, 0, 12}}, // backpack
        {{6, 6, 4, 4, 10, 10, 12, 12, 16, 0}},   // belt
    }};
    if (from < 0 || from >= CONTAINERS || to < 0 || to >= CONTAINERS) return 0;
    return COST[from][to];
}

} // namespace tftd
