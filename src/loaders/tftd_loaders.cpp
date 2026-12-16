#include "loaders/tftd_formats.h"

#include <cstring>
#include <fstream>
#include <stdexcept>

namespace tftd {

static std::vector<uint8_t> read_file(const std::string &path) {
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    if (!file) {
        throw std::runtime_error("Failed to open TFTD file: " + path);
    }
    const auto size = file.tellg();
    file.seekg(0, std::ios::beg);
    std::vector<uint8_t> buf(static_cast<size_t>(size));
    if (size > 0) {
        file.read(reinterpret_cast<char *>(buf.data()), size);
    }
    return buf;
}

Palette load_lbm_palette(const std::string &lbm_path) {
    auto data = read_file(lbm_path);
    if (data.size() < 12 || std::memcmp(data.data(), "FORM", 4) != 0) {
        throw std::runtime_error("Not a valid IFF/LBM file: " + lbm_path);
    }

    size_t pos = 12;
    while (pos + 8 <= data.size()) {
        const uint32_t chunk_len =
            (static_cast<uint32_t>(data[pos + 4]) << 24) |
            (static_cast<uint32_t>(data[pos + 5]) << 16) |
            (static_cast<uint32_t>(data[pos + 6]) << 8)  |
            (static_cast<uint32_t>(data[pos + 7]));

        if (std::memcmp(data.data() + pos, "CMAP", 4) == 0) {
            if (pos + 8 + 768 > data.size() || chunk_len < 768) {
                throw std::runtime_error("CMAP chunk truncated in: " + lbm_path);
            }
            Palette pal{};
            const size_t base = pos + 8;
            for (int i = 0; i < 256; ++i) {
                pal[i] = {
                    data[base + i * 3 + 0],
                    data[base + i * 3 + 1],
                    data[base + i * 3 + 2],
                    static_cast<uint8_t>(i == 0 ? 0 : 255)
                };
            }
            return pal;
        }

        pos += 8 + chunk_len + (chunk_len & 1u);
    }

    throw std::runtime_error("No CMAP chunk found in: " + lbm_path);
}

std::vector<LoftSlice> load_loftemps(const std::string &loftemps_dat_path) {
    auto data = read_file(loftemps_dat_path);
    const size_t count = data.size() / 32;
    std::vector<LoftSlice> slices(count);

    for (size_t i = 0; i < count; ++i) {
        for (int row = 0; row < 16; ++row) {
            size_t off = i * 32 + row * 2;
            slices[i].rows[row] = static_cast<uint16_t>(data[off] | (data[off + 1] << 8));
        }
    }
    return slices;
}

std::vector<McdRecord> load_mcd(const std::string &mcd_path) {
    auto data = read_file(mcd_path);
    const size_t count = data.size() / sizeof(McdRecord);
    std::vector<McdRecord> records(count);
    std::memcpy(records.data(), data.data(), count * sizeof(McdRecord));
    return records;
}

std::vector<Sprite32x40> load_pck(
    const std::string &pck_path,
    const std::string &tab_path,
    const Palette &palette
) {
    auto pck = read_file(pck_path);
    auto tab = read_file(tab_path);

    if (tab.size() < 2) {
        return {};
    }

    const bool is_32bit = (tab.size() >= 4) && (tab.size() % 4 == 0) &&
                          (tab[0] == 0 && tab[1] == 0 && tab[2] == 0 && tab[3] == 0);
    const size_t entry_size = is_32bit ? 4 : 2;
    const size_t sprite_count = tab.size() / entry_size;

    std::vector<Sprite32x40> sprites(sprite_count);
    constexpr size_t MAX_PIXELS = Sprite32x40::WIDTH * Sprite32x40::HEIGHT;

    for (size_t s = 0; s < sprite_count; ++s) {
        uint32_t offset = 0;
        if (is_32bit) {
            offset = static_cast<uint32_t>(tab[s * 4 + 0]) |
                     (static_cast<uint32_t>(tab[s * 4 + 1]) << 8) |
                     (static_cast<uint32_t>(tab[s * 4 + 2]) << 16) |
                     (static_cast<uint32_t>(tab[s * 4 + 3]) << 24);
        } else {
            offset = static_cast<uint32_t>(tab[s * 2 + 0]) |
                     (static_cast<uint32_t>(tab[s * 2 + 1]) << 8);
        }

        if (offset >= pck.size()) {
            continue;
        }

        Sprite32x40 &spr = sprites[s];
        spr.pixels.fill({0, 0, 0, 0});

        size_t pos = offset;
        const uint8_t skip_rows = pck[pos++];
        size_t px = static_cast<size_t>(skip_rows) * Sprite32x40::WIDTH;

        while (pos < pck.size()) {
            const uint8_t b = pck[pos++];
            if (b == 0xFF) {
                break;
            } else if (b == 0xFE) {
                if (pos >= pck.size()) break;
                px += pck[pos++];
            } else {
                if (px < MAX_PIXELS) {
                    spr.pixels[px] = palette[b];
                }
                ++px;
            }
        }
    }

    return sprites;
}

MapData load_map(const std::string &map_path) {
    auto data = read_file(map_path);
    if (data.size() < 3) {
        throw std::runtime_error(".MAP file too small");
    }

    MapData map;
    map.rows = data[0];
    map.cols = data[1];
    map.levels = data[2];

    const size_t total_tiles = static_cast<size_t>(map.rows) * map.cols * map.levels;
    const size_t expected_size = 3 + total_tiles * 4;
    if (data.size() < expected_size) {
        throw std::runtime_error(".MAP file truncated: expected at least " +
                                 std::to_string(expected_size) + " bytes, got " +
                                 std::to_string(data.size()));
    }
    map.tiles.resize(total_tiles);

    size_t idx = 3;
    for (int z = map.levels - 1; z >= 0; --z) {
        for (int y = 0; y < map.rows; ++y) {
            for (int x = 0; x < map.cols; ++x) {
                MapTile &t = map.tiles[(z * map.rows + y) * map.cols + x];
                t.floor      = data[idx++];
                t.west_wall  = data[idx++];
                t.north_wall = data[idx++];
                t.object     = data[idx++];
            }
        }
    }
    return map;
}

std::vector<RmpNode> load_rmp(const std::string &rmp_path, int map_levels) {
    auto data = read_file(rmp_path);
    const size_t count = data.size() / sizeof(RmpRecord);
    std::vector<RmpNode> nodes;
    nodes.reserve(count);

    for (size_t i = 0; i < count; ++i) {
        RmpRecord rec{};
        std::memcpy(&rec, data.data() + i * sizeof(RmpRecord), sizeof(RmpRecord));

        RmpNode node;
        node.x = rec.col;
        node.y = rec.row;
        // Flip Z so 0 is ground floor, matching MapData
        node.z = (map_levels - 1) - static_cast<int>(rec.level);
        node.type = rec.type;
        node.rank = rec.rank;
        node.priority = rec.priority;
        nodes.push_back(node);
    }
    return nodes;
}

std::vector<BigPicture> load_bigobs(
    const std::string &pck_path,
    const std::string &tab_path,
    const Palette &palette
) {
    auto pck = read_file(pck_path);
    auto tab = read_file(tab_path);

    if (tab.size() < 2) {
        return {};
    }

    // BIGOBS.TAB uses 16-bit little-endian offsets
    const size_t count = tab.size() / 2;
    std::vector<BigPicture> pics(count);
    constexpr size_t MAX_PIXELS = BigPicture::WIDTH * BigPicture::HEIGHT;

    for (size_t s = 0; s < count; ++s) {
        const uint16_t offset = static_cast<uint16_t>(tab[s * 2 + 0]) |
                                (static_cast<uint16_t>(tab[s * 2 + 1]) << 8);
        if (offset >= pck.size()) {
            continue;
        }

        BigPicture &pic = pics[s];
        pic.pixels.fill({0, 0, 0, 0});

        size_t pos = offset;
        const uint8_t skip_rows = pck[pos++];
        size_t px = static_cast<size_t>(skip_rows) * BigPicture::WIDTH;

        while (pos < pck.size()) {
            const uint8_t b = pck[pos++];
            if (b == 0xFF) {
                break;
            } else if (b == 0xFE) {
                if (pos >= pck.size()) break;
                px += pck[pos++];
            } else {
                if (px < MAX_PIXELS) {
                    pic.pixels[px] = palette[b];
                }
                ++px;
            }
        }
    }

    return pics;
}

} // namespace tftd
