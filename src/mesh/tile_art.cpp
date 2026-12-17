#include "mesh/tile_art.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <initializer_list>
#include <utility>

namespace tftd {

namespace {

// An RGB picture of floats whose edges can be read past.
struct Picture {
    int w = 0, h = 0;
    std::vector<float> v;

    Picture(int width, int height) : w(width), h(height), v(static_cast<size_t>(width) * height * 3) {}
    float *at(int x, int y) { return &v[(static_cast<size_t>(y) * w + x) * 3]; }
    const float *at(int x, int y) const {
        return &v[(static_cast<size_t>(std::clamp(y, 0, h - 1)) * w + std::clamp(x, 0, w - 1)) * 3];
    }
};

float apart(const float *a, const float *b) {
    return std::abs(a[0] - b[0]) + std::abs(a[1] - b[1]) + std::abs(a[2] - b[2]);
}

// The game shades by dithering two close colours: average each pixel with neighbours of nearly its own colour.
Picture undither(const Picture &in) {
    Picture out(in.w, in.h);
    for (int y = 0; y < in.h; ++y) {
        for (int x = 0; x < in.w; ++x) {
            const float *c = in.at(x, y);
            float sum[3] = {c[0], c[1], c[2]}, weight = 1.0f;
            for (int dy = -1; dy <= 1; ++dy) {
                for (int dx = -1; dx <= 1; ++dx) {
                    if (!dx && !dy) continue;
                    const float *n = in.at(x + dx, y + dy);
                    float d = 0.0f;
                    for (int k = 0; k < 3; ++k) d += (n[k] - c[k]) * (n[k] - c[k]);
                    const float w = std::exp(-d / 0.012f) * (dx && dy ? 0.5f : 0.8f);
                    for (int k = 0; k < 3; ++k) sum[k] += n[k] * w;
                    weight += w;
                }
            }
            for (int k = 0; k < 3; ++k) out.at(x, y)[k] = sum[k] / weight;
        }
    }
    return out;
}

// Scale2x with a soft notion of "equal": a corner takes the colour of its two sides where an edge runs past it.
Picture twice(const Picture &in) {
    Picture out(in.w * 2, in.h * 2);
    for (int y = 0; y < in.h; ++y) {
        for (int x = 0; x < in.w; ++x) {
            const float *c = in.at(x, y);
            const float *side_y[2] = {in.at(x, y - 1), in.at(x, y + 1)}, *side_x[2] = {in.at(x - 1, y), in.at(x + 1, y)};
            for (int j = 0; j < 2; ++j) {
                for (int i = 0; i < 2; ++i) {
                    const float *a = side_y[j], *b = side_x[i];
                    const float other = std::min({apart(a, c), apart(b, c), apart(a, side_x[1 - i]), apart(b, side_y[1 - j])});
                    const bool edge = apart(a, b) < other * 0.75f;
                    for (int k = 0; k < 3; ++k) out.at(x * 2 + i, y * 2 + j)[k] = edge ? (a[k] + b[k]) * 0.5f : c[k];
                }
            }
        }
    }
    return out;
}

Picture blur(const Picture &in, float sigma) {
    const int r = static_cast<int>(3.0f * sigma + 0.5f);
    std::vector<float> kernel(2 * r + 1);
    float sum = 0.0f;
    for (int i = -r; i <= r; ++i) sum += kernel[i + r] = std::exp(-i * i / (2.0f * sigma * sigma));
    for (float &k : kernel) k /= sum;
    Picture across(in.w, in.h), out(in.w, in.h);
    for (int y = 0; y < in.h; ++y) {
        for (int x = 0; x < in.w; ++x) {
            float s[3] = {};
            for (int i = -r; i <= r; ++i) {
                const float *p = in.at(x + i, y);
                for (int k = 0; k < 3; ++k) s[k] += p[k] * kernel[i + r];
            }
            std::copy(s, s + 3, across.at(x, y));
        }
    }
    for (int y = 0; y < in.h; ++y) {
        float *to = out.at(0, y);
        for (int i = -r; i <= r; ++i) {
            const float w = kernel[i + r], *p = std::as_const(across).at(0, y + i);
            for (int n = 0; n < in.w * 3; ++n) to[n] += p[n] * w;
        }
    }
    return out;
}

uint8_t byte_of(float v) { return static_cast<uint8_t>(std::clamp(v, 0.0f, 1.0f) * 255.0f + 0.5f); }

uint32_t hash(uint32_t x, uint32_t y, uint32_t seed) {
    uint32_t h = x * 374761393u + y * 668265263u + seed * 2246822519u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}

// Gradient noise of `cells` per side, repeating. About -0.7 .. 0.7.
float noise(float u, float v, int cells, uint32_t seed) {
    const float x = u * cells, y = v * cells;
    const int xi = static_cast<int>(std::floor(x)), yi = static_cast<int>(std::floor(y));
    const float fx = x - xi, fy = y - yi;
    auto corner = [&](int i, int j) {
        const uint32_t h = hash(static_cast<uint32_t>((xi + i) % cells), static_cast<uint32_t>((yi + j) % cells), seed);
        const float turn = (h & 0xFFFF) * (6.2831853f / 65536.0f);
        return std::cos(turn) * (fx - i) + std::sin(turn) * (fy - j);
    };
    auto ease = [](float t) { return t * t * t * (t * (t * 6.0f - 15.0f) + 10.0f); };
    const float ex = ease(fx), ey = ease(fy);
    const float top = corner(0, 0) + (corner(1, 0) - corner(0, 0)) * ex, low = corner(0, 1) + (corner(1, 1) - corner(0, 1)) * ex;
    return top + (low - top) * ey;
}

} // namespace

Sprite32x40 bleed_opaque_edges(const Sprite32x40 &src, int passes) {
    Sprite32x40 cur = src;
    constexpr int W = Sprite32x40::WIDTH;
    constexpr int H = Sprite32x40::HEIGHT;

    for (int pass = 0; pass < passes; ++pass) {
        Sprite32x40 next = cur;
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                if (cur.pixels[y * W + x].a > 0) continue;

                static constexpr int dx[4] = {-1, 1, 0, 0};
                static constexpr int dy[4] = {0, 0, -1, 1};
                int r = 0, g = 0, b = 0, count = 0;
                for (int d = 0; d < 4; ++d) {
                    const int nx = x + dx[d];
                    const int ny = y + dy[d];
                    if (nx < 0 || nx >= W || ny < 0 || ny >= H) continue;
                    const RGBA8 &nb = cur.pixels[ny * W + nx];
                    if (nb.a > 0) {
                        r += nb.r;
                        g += nb.g;
                        b += nb.b;
                        ++count;
                    }
                }
                if (count > 0) {
                    next.pixels[y * W + x] = {
                        static_cast<uint8_t>(r / count),
                        static_cast<uint8_t>(g / count),
                        static_cast<uint8_t>(b / count),
                        255
                    };
                }
            }
        }
        cur = next;
    }
    return cur;
}

std::vector<uint8_t> upscale_tile(const Sprite32x40 &sprite) {
    std::vector<uint8_t> out(static_cast<size_t>(ART_W) * ART_H * 4, 0);
    if (std::none_of(sprite.pixels.begin(), sprite.pixels.end(), [](const RGBA8 &c) { return c.a > 0; })) return out;
    const Sprite32x40 full = bleed_opaque_edges(sprite, Sprite32x40::WIDTH + Sprite32x40::HEIGHT);
    Picture p(Sprite32x40::WIDTH, Sprite32x40::HEIGHT);
    for (size_t i = 0; i < full.pixels.size(); ++i) {
        p.v[i * 3] = full.pixels[i].r / 255.0f;
        p.v[i * 3 + 1] = full.pixels[i].g / 255.0f;
        p.v[i * 3 + 2] = full.pixels[i].b / 255.0f;
    }
    p = undither(p);
    for (int s = 1; s < ART_SCALE; s *= 2) p = blur(twice(p), 0.55f);
    p = blur(p, 1.6f);
    const Picture soft = blur(p, 5.0f);
    for (size_t i = 0; i < p.v.size(); ++i) p.v[i] = std::clamp(p.v[i] + (p.v[i] - soft.v[i]) * 0.55f, 0.0f, 1.0f);
    for (size_t i = 0; i < out.size() / 4; ++i) {
        const float *c = &p.v[i * 3];
        for (int k = 0; k < 3; ++k) out[i * 4 + k] = byte_of(c[k]);
        out[i * 4 + 3] = static_cast<uint8_t>(55.5f + 200.0f * (0.3f * c[0] + 0.6f * c[1] + 0.1f * c[2]));
    }
    return out;
}

Surface surface_of(const std::string &set) {
    auto is = [&](std::initializer_list<const char *> names) {
        return std::any_of(names.begin(), names.end(), [&](const char *n) { return set.rfind(n, 0) == 0; });
    };
    if (is({"SAND", "BLANKS"})) return {0.75f, 0.95f, 0.16f, true};
    if (is({"CORAL", "ROCKS", "VOLC"})) return {1.0f, 0.85f, 0.16f, true};
    if (is({"ISLAND", "WEEDS"})) return {0.8f, 0.95f, 0.14f, true};
    if (is({"ATLANTIS", "PYRAMID", "MU", "CRYPT", "GRUNGE", "DEBRIS"})) return {0.65f, 0.85f, 0.12f, false}; // masonry, rubble
    if (is({"ORGANIC"})) return {0.4f, 0.45f, 0.14f, false}; // wet
    if (is({"PORT", "PLANE", "ASUNK", "MSUNK"})) return {0.35f, 0.8f, 0.08f, false}; // concrete, wood, rust
    return {0.12f, 0.55f, 0.06f, false}; // hulls, decks, bases
}

std::vector<uint8_t> make_grain() {
    constexpr int N = GRAIN_SIZE;
    std::vector<float> height(static_cast<size_t>(N) * N);
    for (int y = 0; y < N; ++y) {
        for (int x = 0; x < N; ++x) {
            float u = (x + 0.5f) / N, v = (y + 0.5f) / N;
            const float bend = noise(u, v, 7, 1) * 0.02f; // so that it does not line up with the axes
            u = u + bend + 1.0f;
            v = v + noise(u, v, 7, 2) * 0.02f + 1.0f;
            const float pits = std::abs(noise(u, v, 15, 3)); // rounded lumps with creases between them
            height[y * N + x] = 0.30f + 0.55f * pits + 0.30f * noise(u, v, 31, 4) + 0.20f * noise(u, v, 73, 5) + 0.14f * noise(u, v, 151, 6);
        }
    }
    std::vector<uint8_t> out(height.size() * 4);
    auto at = [&](int x, int y) { return height[((y + N) % N) * N + (x + N) % N]; };
    for (int y = 0; y < N; ++y) {
        for (int x = 0; x < N; ++x) {
            uint8_t *o = &out[(static_cast<size_t>(y) * N + x) * 4];
            o[0] = byte_of(0.5f + (at(x + 1, y) - at(x - 1, y)) * 1.6f);
            o[1] = byte_of(0.5f + (at(x, y + 1) - at(x, y - 1)) * 1.6f);
            o[2] = byte_of(at(x, y));
            o[3] = 255;
        }
    }
    return out;
}

} // namespace tftd
