#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace tftd {

struct RGBA8 {
    uint8_t r, g, b, a;
};

using Palette = std::array<RGBA8, 256>;

struct Sprite32x40 {
    static constexpr int WIDTH = 32;
    static constexpr int HEIGHT = 40;
    std::array<RGBA8, WIDTH * HEIGHT> pixels{};
};

struct LoftSlice {
    std::array<uint16_t, 16> rows;

    bool is_solid(int x, int y) const {
        return (rows[y] & (1u << (15 - x))) != 0;
    }
};

#pragma pack(push, 1)
struct McdRecord {
    uint8_t frame[8];
    uint8_t loft[12];
    uint16_t scan_g;
    uint8_t u23[8];
    uint8_t ufo_door;
    uint8_t stop_los;
    uint8_t no_floor;
    uint8_t big_wall;
    uint8_t grav_lift;
    uint8_t door;
    uint8_t block_fire;
    uint8_t block_smoke;
    uint8_t u39;
    uint8_t tu_walk;
    uint8_t tu_slide;
    uint8_t tu_fly;
    uint8_t armor;
    uint8_t he_block;
    uint8_t die_mcd;
    uint8_t flammable;
    uint8_t alt_mcd;
    uint8_t u48;
    int8_t t_level;
    uint8_t p_object;
    uint8_t u51;
    uint8_t light_block;
    int8_t footstep;
    uint8_t tile_type;
    uint8_t he_type;
    uint8_t he_strength;
    uint8_t smoke_blockage;
    uint8_t fuel;
    uint8_t light_source;
    uint8_t special;
    uint8_t base_object;
    uint8_t u62;
};

struct RmpLink {
    uint8_t dest;
    uint8_t distance;
    uint8_t unit_type;
};

struct RmpRecord {
    uint8_t row;        // Y
    uint8_t col;        // X
    uint8_t level;      // Z (counts from top, like .MAP)
    uint8_t unused;
    RmpLink links[5];
    uint8_t type;       // 0 = small unit, 1 = large unit
    uint8_t rank;
    uint8_t flags;
    uint8_t reserved;
    uint8_t priority;
};
#pragma pack(pop)

static_assert(sizeof(McdRecord) == 62, "McdRecord must be exactly 62 bytes");
static_assert(sizeof(RmpRecord) == 24, "RmpRecord must be exactly 24 bytes");

struct RmpNode {
    int x = 0;
    int y = 0;
    int z = 0; // Flipped so 0 = ground floor
    uint8_t type = 0;
    uint8_t rank = 0;
    uint8_t priority = 0;
};

struct ResolvedMcd {
    McdRecord rec;
    uint32_t sprite_offset = 0;
    uint32_t mcd_offset = 0; // first index of this MCD set in the combined table
    // Our departure from the original (game/pathfinder.cpp, EXTRA_CLIMBS): a slanting step onto this part from a part
    // climb_from may go past the big wall climb_past on its corner. Numbers in the combined table; 0: none.
    uint16_t climb_from = 0;
    uint16_t climb_past = 0;
};

struct MapTile { // numbers in the combined table of all MCD sets; 0 = nothing
    uint16_t floor;
    uint16_t west_wall;
    uint16_t north_wall;
    uint16_t object;
};

struct MapData {
    uint8_t rows = 0;
    uint8_t cols = 0;
    uint8_t levels = 0;
    std::vector<MapTile> tiles;

    MapTile &at(int x, int y, int z) {
        return tiles[(z * rows + y) * cols + x];
    }
    const MapTile &at(int x, int y, int z) const {
        return tiles[(z * rows + y) * cols + x];
    }
};

Palette load_lbm_palette(const std::string &lbm_path);

// Inventory pictures of all items, muzzle up.
struct BigPicture {
    static constexpr int WIDTH = 32;
    static constexpr int HEIGHT = 48;
    std::array<RGBA8, WIDTH * HEIGHT> pixels{};
};

std::vector<BigPicture> load_bigobs(
    const std::string &pck_path,
    const std::string &tab_path,
    const Palette &palette
);
std::vector<LoftSlice> load_loftemps(const std::string &loftemps_dat_path);
std::vector<McdRecord> load_mcd(const std::string &mcd_path);
std::vector<Sprite32x40> load_pck(
    const std::string &pck_path,
    const std::string &tab_path,
    const Palette &palette
);
MapData load_map(const std::string &map_path);
std::vector<RmpNode> load_rmp(const std::string &rmp_path, int map_levels);

} // namespace tftd
