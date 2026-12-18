#include "mesh/tile_shape.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>

namespace tftd {

namespace {

constexpr int W = Sprite32x40::WIDTH, H = Sprite32x40::HEIGHT, LAYERS = 12;

struct Mask {
    std::array<bool, W * H> on{};
    int count = 0, left = W, right = -1, first = H, last = -1; // extent: columns, rows

    void add(int u, int v) {
        if (u < 0 || u >= W || v < 0 || v >= H || on[v * W + u]) return;
        on[v * W + u] = true;
        ++count;
        left = std::min(left, u);
        right = std::max(right, u);
        first = std::min(first, v);
        last = std::max(last, v);
    }
    bool has(int u, int v) const { return u >= 0 && u < W && v >= 0 && v < H && on[v * W + u]; }
};

Mask opaque(const Sprite32x40 &s) {
    Mask m;
    for (int v = 0; v < H; ++v) {
        for (int u = 0; u < W; ++u) {
            if (s.pixels[v * W + u].a > 0) m.add(u, v);
        }
    }
    return m;
}

// Connected pieces of a picture, specks left out.
std::vector<Mask> pieces(const Mask &all) {
    std::vector<Mask> out;
    Mask seen;
    std::vector<int> stack;
    for (int start = 0; start < W * H; ++start) {
        if (!all.on[start] || seen.on[start]) continue;
        Mask piece;
        stack.assign(1, start);
        seen.add(start % W, start / W);
        while (!stack.empty()) {
            const int u = stack.back() % W, v = stack.back() / W;
            stack.pop_back();
            piece.add(u, v);
            for (int dv = -1; dv <= 1; ++dv) {
                for (int du = -1; du <= 1; ++du) {
                    if (!all.has(u + du, v + dv) || seen.has(u + du, v + dv)) continue;
                    seen.add(u + du, v + dv);
                    stack.push_back((v + dv) * W + u + du);
                }
            }
        }
        if (piece.count >= 10) out.push_back(piece);
    }
    return out;
}

// The collision layers, stretched or squeezed to `height`.
const LoftSlice *layer_at(const std::vector<const LoftSlice *> &stack, int z, int height) {
    const int n = static_cast<int>(stack.size());
    return stack[std::min(n - 1, static_cast<int>((z + 0.5f) * n / height))];
}

// How well that solid covers the picture: shared pixels / all pixels, less a little per row its top is off.
float fit(const Mask &art, const std::vector<const LoftSlice *> &stack, int height) {
    Mask shade;
    for (int z = 0; z < height; ++z) {
        const LoftSlice *slice = layer_at(stack, z, height);
        for (int y = 0; y < 16; ++y) {
            for (int x = 0; x < 16; ++x) {
                if (!slice->is_solid(x, y)) continue;
                const int v = static_cast<int>(24.5f + 0.5f * (x + y) - 2.0f * (z + 1));
                for (int dv = 0; dv < 3; ++dv) {
                    shade.add(15 + x - y, v + dv);
                    shade.add(16 + x - y, v + dv);
                }
            }
        }
    }
    int both = 0;
    for (int i = 0; i < W * H; ++i) both += shade.on[i] && art.on[i] ? 1 : 0;
    return static_cast<float>(both) / std::max(1, shade.count + art.count - both) - 0.03f * std::abs(shade.first - art.first);
}

void put(TileShape &s, int x, int y, int z, uint16_t value) {
    if (x < 0 || x > 15 || y < 0 || y > 15 || z < 0 || z >= LAYERS) return;
    uint16_t &cell = s.voxels[(z * 16 + y) * 16 + x];
    if (cell == TileShape::EMPTY) cell = value;
}

// A lump on the ground: half an ellipsoid whose outline is that of the picture, cut to the picture.
void add_lump(TileShape &s, const Mask &art, int start) {
    const float root2 = 1.41421f;
    const float middle_u = (art.left + art.right + 1) * 0.5f;
    const float radius = (art.right - art.left + 1) * 0.5f / root2; // in voxels
    const float depth = radius * root2 * 0.5f;                       // half of its rows on the ground
    const float middle_v = art.last + 1.0f - depth;
    const float rise = std::max(0.0f, middle_v - art.first);
    const float height = std::clamp(0.5f * std::sqrt(std::max(0.0f, rise * rise - depth * depth)), radius * 0.35f, 10.0f);
    const float sum = 2.0f * (middle_v - 24.5f), difference = middle_u - 16.0f;
    const float cx = (sum + difference) * 0.5f, cy = (sum - difference) * 0.5f;
    for (int z = 0; z < LAYERS - start; ++z) {
        for (int y = 0; y < 16; ++y) {
            for (int x = 0; x < 16; ++x) {
                const float dx = (x + 0.5f - cx) / (radius + 0.3f), dy = (y + 0.5f - cy) / (radius + 0.3f), dz = (z + 0.4f) / height;
                if (dx * dx + dy * dy + dz * dz > 1.0f) continue;
                const int u = 16 + x - y, v = static_cast<int>(24.5f + 0.5f * (x + y + 1) - 2.0f * (z + 0.5f));
                bool seen = false;
                for (int dv = -1; dv <= 1 && !seen; ++dv) seen = art.has(u, v + dv) || art.has(u - 1, v + dv);
                if (seen) put(s, x, y, start + z, TileShape::PAINTED);
            }
        }
    }
}

// Something branching: the picture cut out and stood up twice, crosswise.
void add_branches(TileShape &s, const Mask &art, int start) {
    const float tall = (art.last - art.first + 1) * 0.5f;
    const float scale = std::min(1.0f, (LAYERS - start) / tall), wide = std::max(scale, 0.7f);
    const int foot = [&] { // the column its lowest rows stand in
        int sum = 0, n = 0;
        for (int v = art.last - 3; v <= art.last; ++v) {
            for (int u = 0; u < W; ++u) {
                if (art.has(u, v)) {
                    sum += u;
                    ++n;
                }
            }
        }
        return n ? sum / n : (art.left + art.right) / 2;
    }();
    for (int v = art.last; v >= art.first; --v) {
        const int z = start + static_cast<int>((art.last - v) * 0.5f * scale);
        for (int u = 0; u < W; ++u) {
            if (!art.has(u, v)) continue;
            const int off = static_cast<int>(std::lround((u - foot) * wide));
            const int a = static_cast<int>(std::ceil(off * 0.5f)), b = static_cast<int>(std::floor(off * 0.5f));
            const uint16_t texel = static_cast<uint16_t>(v * W + u);
            put(s, 8 + a, 8 - b, z, texel);
            put(s, 8 + a, 8 + b, z, texel);
        }
    }
}

// Whatever does not hang together with the bottom goes.
void drop_loose(TileShape &s, int start) {
    std::vector<uint8_t> held(s.voxels.size(), 0);
    std::vector<int> stack;
    for (int i = start * 256; i < (start + 1) * 256; ++i) {
        if (s.voxels[i] != TileShape::EMPTY) {
            held[i] = 1;
            stack.push_back(i);
        }
    }
    while (!stack.empty()) {
        const int i = stack.back(), x = i % 16, y = i / 16 % 16, z = i / 256;
        stack.pop_back();
        for (int dz = -1; dz <= 1; ++dz) {
            for (int dy = -1; dy <= 1; ++dy) {
                for (int dx = -1; dx <= 1; ++dx) {
                    const int nx = x + dx, ny = y + dy, nz = z + dz;
                    if (nx < 0 || nx > 15 || ny < 0 || ny > 15 || nz < 0 || nz >= LAYERS) continue;
                    const int n = (nz * 16 + ny) * 16 + nx;
                    if (held[n] || s.voxels[n] == TileShape::EMPTY) continue;
                    held[n] = 1;
                    stack.push_back(n);
                }
            }
        }
    }
    for (size_t i = 0; i < held.size(); ++i) {
        if (!held[i]) s.voxels[i] = TileShape::EMPTY;
    }
}

TileShape build_shape(const McdRecord &rec, const std::vector<LoftSlice> &loftemps, const Sprite32x40 &sprite) {
    TileShape s;
    const Mask art = opaque(sprite);
    if (art.count <= 16) { // a dot that only marks the place: bubbles if it moves, an invisible barrier otherwise
        s.bubbles = art.count > 2 && rec.tile_type == 3 && rec.frame[0] != rec.frame[1];
        return s;
    }
    std::vector<const LoftSlice *> stack;
    int from = -1;
    for (int z = 0; z < LAYERS; ++z) {
        if (rec.loft[z] == 0 || rec.loft[z] >= loftemps.size()) continue;
        if (from < 0) from = z;
        stack.push_back(&loftemps[rec.loft[z]]);
    }
    if (stack.empty()) return s;
    s.voxels.assign(16 * 16 * LAYERS, TileShape::EMPTY);

    int plan = 0;
    for (int i = 0; i < 256; ++i) plan += stack[0]->is_solid(i % 16, i / 16) ? 1 : 0;
    const bool flat = rec.tile_type == 0 && art.first >= 23; // a floor painted as a bare diamond
    // A slanted or corner piece of a hull is an object in the files, but it is a wall: full height, thin in plan, and
    // marked as one. Its collision layers are its shape; as a free-standing thing it would be rounded into a mound.
    const bool wall = rec.tile_type == 1 || rec.tile_type == 2 ||
        (rec.tile_type == 3 && rec.big_wall != 0 && stack.size() == LAYERS && plan <= 64);

    int height = static_cast<int>(stack.size());
    float best = -1.0f, fits[LAYERS + 1] = {};
    for (int h = 1; h <= LAYERS; ++h) {
        fits[h] = fit(art, stack, h);
        if (fits[h] > best + 0.005f) {
            best = fits[h];
            height = h;
        }
    }
    // Ground is painted in steps of a third of a level. Where that fits nearly as well it is what was meant, and only
    // so do neighbouring slopes and shelves meet.
    float step_best = best - 0.25f;
    for (int h : {4, 8, 12}) {
        if (fits[h] > step_best) {
            step_best = fits[h];
            height = h;
        }
    }
    if (stack.size() == LAYERS) height = LAYERS; // reaches the next level: no gap below what stands on it

    const bool raised = rec.t_level <= -4; // weeds may start with a full layer too, but nobody stands on them
    // A floor whose picture moves (a hatch in a sub's roof): one frame of it cannot be sculpted; it is as flat as its
    // collision layers say.
    const bool hatch = rec.tile_type == 0 && stack.size() <= 2 && plan >= 250 && rec.frame[0] != rec.frame[1];
    if (hatch) height = static_cast<int>(stack.size());
    if (flat || wall || hatch || (raised && from == 0 && plan >= 250 && best > 0.6f)) {
        if (flat) height = 1;
        s.ground = !wall && from == 0 && plan >= 250;
        s.art_row = flat ? 26.5f : 24.5f; // the floor's picture lies on its surface, one layer up
        const int base = flat || wall ? from : 0;
        if (wall) height = static_cast<int>(stack.size());
        for (int z = 0; z < height && base + z < LAYERS; ++z) {
            const LoftSlice *slice = layer_at(stack, z, height);
            for (int i = 0; i < 256; ++i) {
                if (slice->is_solid(i % 16, i / 16)) put(s, i % 16, i / 16, base + z, TileShape::PAINTED);
            }
        }
    } else {
        // p_object: how many pixels higher than its tile the picture is drawn, because it stands on something.
        const int start = std::clamp(rec.p_object > 0 ? rec.p_object / 2 : 1, 0, LAYERS - 3);
        s.art_row = 24.5f + 2.0f * start;
        const float box = (art.right - art.left + 1) * (art.last - art.first + 1) * 0.785f;
        if (art.count < box * 0.55f) {
            add_branches(s, art, start);
        } else {
            for (const Mask &piece : pieces(art)) add_lump(s, piece, start);
        }
        drop_loose(s, start);
        s.firm = rec.tu_walk != 255 && rec.p_object == 0 && rec.t_level <= -3 && (plan < 250 || rec.t_level <= -12);
    }
    for (int z = 0; z < LAYERS; ++z) {
        for (int i = 0; i < 256; ++i) {
            if (s.voxels[z * 256 + i] != TileShape::EMPTY) s.top[i] = static_cast<uint8_t>(z + 1);
        }
    }
    s.bushy = !s.ground && !s.firm && !wall && rec.p_object == 0 &&
        std::count_if(s.top.begin(), s.top.end(), [](uint8_t h) { return h >= 3; }) >= 150;
    s.flat_top = s.ground && *std::min_element(s.top.begin(), s.top.end()) + 1 >= *std::max_element(s.top.begin(), s.top.end());
    return s;
}

} // namespace

std::vector<TileShape> build_tile_shapes(
    const std::vector<ResolvedMcd> &mcd_table,
    const std::vector<LoftSlice> &loftemps,
    const std::vector<Sprite32x40> &sprites
) {
    std::vector<TileShape> shapes(mcd_table.size());
    for (size_t i = 0; i < mcd_table.size(); ++i) {
        const size_t sprite = mcd_table[i].sprite_offset + mcd_table[i].rec.frame[0];
        if (sprite < sprites.size()) shapes[i] = build_shape(mcd_table[i].rec, loftemps, sprites[sprite]);
    }
    return shapes;
}

} // namespace tftd
