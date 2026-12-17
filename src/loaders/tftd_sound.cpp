#include "loaders/tftd_sound.h"

#include <fstream>

namespace tftd {

namespace {

inline uint32_t read_u32_le(const uint8_t *p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}

} // namespace

std::vector<std::vector<uint8_t>> load_sample_cat(const std::string &path) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f) {
        return {};
    }

    const std::streamsize file_size = f.tellg();
    if (file_size < 8) {
        return {};
    }

    f.seekg(0, std::ios::beg);
    std::vector<uint8_t> raw(static_cast<size_t>(file_size));
    if (!f.read(reinterpret_cast<char *>(raw.data()), file_size)) {
        return {};
    }

    const uint32_t first_offset = read_u32_le(raw.data());
    if (first_offset < 8 || first_offset > raw.size() || (first_offset % 8) != 0) {
        return {};
    }

    const size_t count = first_offset / 8;
    std::vector<std::vector<uint8_t>> entries(count);

    for (size_t i = 0; i < count; ++i) {
        const uint32_t off = read_u32_le(raw.data() + i * 8);
        const uint32_t sz  = read_u32_le(raw.data() + i * 8 + 4);
        if (sz <= 1 || off >= raw.size()) {
            continue;
        }

        const uint8_t name_len = raw[off];
        const size_t data_start = static_cast<size_t>(off) + 1u + static_cast<size_t>(name_len);
        const size_t pcm_len = static_cast<size_t>(sz) - 1u; // Drop trailing padding byte
        if (data_start + pcm_len > raw.size()) {
            continue;
        }

        entries[i].assign(raw.begin() + data_start, raw.begin() + data_start + pcm_len);
    }

    return entries;
}

} // namespace tftd
