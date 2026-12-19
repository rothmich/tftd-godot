#include "game/terrain_damage.h"

#include "game/dice.h"

#include <algorithm>
#include <cstring>
#include <fstream>
#include <iterator>

using namespace godot;

namespace tftd {

namespace {

// Where TACTICAL.EXE keeps the table (a linear address of its LE image, DOS version 2.1 as sold on Steam).
constexpr uint32_t MODIFIERS_ADDRESS = 0x74df8;

uint32_t u32(const std::vector<uint8_t> &d, size_t at) {
    if (at + 4 > d.size()) return 0;
    return d[at] | d[at + 1] << 8 | d[at + 2] << 16 | static_cast<uint32_t>(d[at + 3]) << 24;
}

// Reads `n` bytes at a linear address of an LE executable (the DOS/4GW format). Empty if it is not there.
std::vector<uint8_t> read_le(const std::vector<uint8_t> &d, uint32_t address, size_t n) {
    size_t le = u32(d, 0x3c);
    if (le + 0x84 > d.size() || d[le] != 'L' || d[le + 1] != 'E') return {};
    const uint32_t page_size = u32(d, le + 0x28);
    const size_t objects = le + u32(d, le + 0x40), pages = le + u32(d, le + 0x48);
    const uint32_t count = u32(d, le + 0x44), data = u32(d, le + 0x80);
    if (page_size == 0) return {};
    for (uint32_t i = 0; i < count; ++i) {
        const size_t o = objects + 24 * i;
        const uint32_t size = u32(d, o), base = u32(d, o + 4), first_page = u32(d, o + 12);
        if (address < base || address + n > base + size) continue;
        std::vector<uint8_t> out;
        for (size_t k = 0; k < n; ++k) {
            const uint32_t at = address + static_cast<uint32_t>(k) - base;
            const size_t entry = pages + 4 * (first_page - 1 + at / page_size);
            if (entry + 4 > d.size()) return {};
            const uint32_t page = d[entry] << 16 | d[entry + 1] << 8 | d[entry + 2];
            const size_t file = data + static_cast<size_t>(page - 1) * page_size + at % page_size;
            if (page == 0 || file >= d.size()) return {};
            out.push_back(d[file]);
        }
        return out;
    }
    return {};
}

uint16_t *slot_of(MapTile &t, int part) {
    switch (part) {
        case 0: return &t.floor;
        case 1: return &t.west_wall;
        case 2: return &t.north_wall;
        case 3: return &t.object;
        default: return nullptr;
    }
}

bool inside(const MapData &map, const Vector3i &p) {
    return p.x >= 0 && p.y >= 0 && p.z >= 0 && p.x < map.cols && p.y < map.rows && p.z < map.levels;
}

// The part breaks: it leaves its die part, in the place that part belongs to (or nothing), and may explode. Returns the
// die part's number, 0 if none is left or the ground level kept its floor.
uint16_t break_into_die(MapData &map, const std::vector<ResolvedMcd> &mcd, const Vector3i &tile, int part, const ResolvedMcd &was,
    std::vector<SecondaryBlast> *secondary, bool explode_ends_it) {
    MapTile &t = map.at(tile.x, tile.y, tile.z);
    *slot_of(t, part) = 0;
    if (explode_ends_it) { // a shot: a part with an HE strength goes off as its HE type says and leaves nothing behind
        if (was.rec.he_strength) {
            if (secondary) secondary->push_back({tile, was.rec.he_strength, was.rec.he_type});
            return 0;
        }
    } else if (was.rec.he_type && secondary) {
        // A blast only queues the parts whose HE type is not 0, and those go off as smoke (00021948): a high explosive
        // part broken by a blast does not explode.
        secondary->push_back({tile, was.rec.he_strength, was.rec.he_type});
    }
    uint16_t next = 0;
    if (was.rec.die_mcd) {
        const uint32_t n = was.mcd_offset + was.rec.die_mcd; // die_mcd is local to its own MCD file
        if (n < mcd.size()) {
            next = static_cast<uint16_t>(n);
            const int into = mcd[n].rec.tile_type <= 3 ? mcd[n].rec.tile_type : part;
            *slot_of(t, into) = next;
        }
    }
    if (part == 0 && tile.z == 0 && t.floor == 0 && mcd.size() > 1) { // the ground keeps a floor (BLANKS 1, scorched earth)
        t.floor = 1;
        return 0;
    }
    return next;
}

} // namespace

DamageModifiers::DamageModifiers() {
    for (auto &row : pct) row.fill(100);
}

int DamageModifiers::get(int damage_type, int material) const {
    if (damage_type < 0 || damage_type >= TYPES || material < 0 || material >= MATERIALS) return 100;
    return pct[damage_type][material];
}

DamageModifiers load_damage_modifiers(const std::string &tactical_exe_path) {
    DamageModifiers m;
    std::ifstream f(tactical_exe_path, std::ios::binary);
    if (!f) return m;
    const std::vector<uint8_t> exe((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    const std::vector<uint8_t> raw = read_le(exe, MODIFIERS_ADDRESS, 2 * DamageModifiers::TYPES * DamageModifiers::MATERIALS);
    if (raw.empty()) return m;
    DamageModifiers read;
    for (int t = 0; t < DamageModifiers::TYPES; ++t) {
        for (int c = 0; c < DamageModifiers::MATERIALS; ++c) {
            const size_t at = 2 * (t * DamageModifiers::MATERIALS + c);
            const int v = static_cast<int16_t>(raw[at] | raw[at + 1] << 8);
            if (v < 0 || v > 255) return m; // not the table: another version of the file
            read.pct[t][c] = v;
        }
    }
    if (read.pct[0][0] != 100) return m;
    read.from_game = true;
    return read;
}

bool blast_part(MapData &map, const std::vector<ResolvedMcd> &mcd, const Vector3i &tile, int part, int power,
    std::vector<SecondaryBlast> *secondary) {
    if (!inside(map, tile) || part < 0 || part > 3) return false;
    uint16_t slot = *slot_of(map.at(tile.x, tile.y, tile.z), part);
    bool any = false;
    while (slot && slot < mcd.size()) {
        const ResolvedMcd &r = mcd[slot];
        const int armor = r.rec.armor;
        if (armor == 255 || power < 2 * armor) break;
        any = true;
        power -= 2 * armor;
        slot = break_into_die(map, mcd, tile, part, r, secondary, false);
        if (slot) part = mcd[slot].rec.tile_type <= 3 ? mcd[slot].rec.tile_type : part;
    }
    return any;
}

bool hit_part(MapData &map, const std::vector<ResolvedMcd> &mcd, const Vector3i &tile, int part, int damage, int modifier_pct,
    std::vector<SecondaryBlast> *secondary) {
    if (!inside(map, tile) || part < 0 || part > 3 || damage < 0) return false;
    uint16_t slot = *slot_of(map.at(tile.x, tile.y, tile.z), part);
    if (!slot || slot >= mcd.size()) return false;
    // The first part has no exception for armour 255 (the game's test for it can never be true), only the 510 it needs.
    bool any = false;
    while (true) {
        const ResolvedMcd &r = mcd[slot];
        const int armor = r.rec.armor;
        if (damage < 2 * armor) break;
        any = true;
        slot = break_into_die(map, mcd, tile, part, r, secondary, true);
        if (!slot || mcd[slot].rec.armor == 255) break;
        part = mcd[slot].rec.tile_type <= 3 ? mcd[slot].rec.tile_type : part;
        damage = (damage - 2 * armor) * modifier_pct / 100;
    }
    return any;
}

int roll_terrain_hit(int power, int modifier_pct) {
    if (modifier_pct == 255) return -1;
    return (power / 2 + roll(0, std::max(0, power))) * modifier_pct / 100;
}

} // namespace tftd
