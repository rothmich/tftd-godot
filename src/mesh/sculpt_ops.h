#pragma once

// Distance functions and material joins shared by all sculptures.

#include "mesh/unit_sculpt.h"

#include <algorithm>
#include <cmath>

namespace tftd {

using godot::AABB;
using godot::Vector3;

inline float clampf(float v, float lo, float hi) {
    return (v < lo) ? lo : ((v > hi) ? hi : v);
}

inline float mixf(float a, float b, float t) {
    return a + (b - a) * t;
}

inline float sd_sphere(const Vector3 &p, const Vector3 &c, float r) {
    return (p - c).length() - r;
}

inline float sd_ellipsoid(const Vector3 &p, const Vector3 &c, const Vector3 &r) {
    const Vector3 q = p - c;
    const Vector3 k0v(q.x / r.x, q.y / r.y, q.z / r.z);
    const float k0 = k0v.length();
    if (k0 < 1e-6f) return -std::min({r.x, r.y, r.z});
    const Vector3 k1v(q.x / (r.x * r.x), q.y / (r.y * r.y), q.z / (r.z * r.z));
    const float k1 = k1v.length();
    return k0 * (k0 - 1.0f) / k1;
}

inline float sd_box(const Vector3 &p, const Vector3 &c, const Vector3 &b, float r = 0.0f) {
    const Vector3 q(
        std::abs(p.x - c.x) - b.x + r,
        std::abs(p.y - c.y) - b.y + r,
        std::abs(p.z - c.z) - b.z + r
    );
    const Vector3 pos(std::max(q.x, 0.0f), std::max(q.y, 0.0f), std::max(q.z, 0.0f));
    return pos.length() + std::min(std::max({q.x, q.y, q.z}), 0.0f) - r;
}

inline float sd_capsule(const Vector3 &p, const Vector3 &a, const Vector3 &b, float r) {
    const Vector3 pa = p - a;
    const Vector3 ba = b - a;
    const float h = clampf(pa.dot(ba) / std::max(ba.dot(ba), 1e-8f), 0.0f, 1.0f);
    return (pa - ba * h).length() - r;
}

inline float sd_round_cone(const Vector3 &p, const Vector3 &a, const Vector3 &b, float r1, float r2) {
    const Vector3 ba = b - a;
    const float l2 = ba.dot(ba);
    if (l2 < 1e-8f) return (p - a).length() - std::max(r1, r2);
    const float rr = r1 - r2;
    const float a2 = l2 - rr * rr;
    const float il2 = 1.0f / l2;

    const Vector3 pa = p - a;
    const float y = pa.dot(ba);
    const float z = y - l2;
    const Vector3 x_vec = pa * l2 - ba * y;
    const float x2 = x_vec.dot(x_vec);
    const float y2 = y * y * l2;
    const float z2 = z * z * l2;

    const float k = (rr >= 0.0f ? 1.0f : -1.0f) * rr * rr * x2;
    if ((z >= 0.0f ? 1.0f : -1.0f) * a2 * z2 > k) {
        return std::sqrt(x2 + z2) * il2 - r2;
    }
    if ((y >= 0.0f ? 1.0f : -1.0f) * a2 * y2 < k) {
        return std::sqrt(x2 + y2) * il2 - r1;
    }
    return (std::sqrt(x2 * a2 * il2) + y * rr) * il2 - r1;
}

// Torus in XZ plane centred at c, major radius R, tube radius r
inline float sd_torus_y(const Vector3 &p, const Vector3 &c, float R, float r) {
    const Vector3 q = p - c;
    const float qxz = std::sqrt(q.x * q.x + q.z * q.z) - R;
    return std::sqrt(qxz * qxz + q.y * q.y) - r;
}

// Cylinder along Y axis centred at c, radius r, half-height h
inline float sd_cylinder_y(const Vector3 &p, const Vector3 &c, float r, float h, float bevel = 0.0f) {
    const Vector3 q = p - c;
    const float dx = std::sqrt(q.x * q.x + q.z * q.z) - (r - bevel);
    const float dy = std::abs(q.y) - (h - bevel);
    return std::min(std::max(dx, dy), 0.0f) +
           std::sqrt(std::max(dx, 0.0f) * std::max(dx, 0.0f) + std::max(dy, 0.0f) * std::max(dy, 0.0f)) - bevel;
}

inline float smin(float a, float b, float k) {
    if (k <= 1e-6f) return std::min(a, b);
    const float h = clampf(0.5f + 0.5f * (b - a) / k, 0.0f, 1.0f);
    return mixf(b, a, h) - k * h * (1.0f - h);
}

inline float smax(float a, float b, float k) {
    return -smin(-a, -b, k);
}

// Result of two shapes meeting: `d` is the joined distance, the nearer one gives the material.
inline SculptSample op_join(const SculptSample &a, const SculptSample &b, float d) {
    const SculptSample &n = (a.dist <= b.dist) ? a : b;
    const SculptSample &o = (a.dist <= b.dist) ? b : a;
    SculptSample r{d, n.mat, n.mat2, n.gap};
    if (o.mat != n.mat && o.dist - n.dist < r.gap) {
        r.mat2 = o.mat;
        r.gap = o.dist - n.dist;
    }
    return r;
}

inline SculptSample op_union(const SculptSample &a, const SculptSample &b) {
    return op_join(a, b, std::min(a.dist, b.dist));
}

inline SculptSample op_smooth_union(const SculptSample &a, const SculptSample &b, float k) {
    return op_join(a, b, smin(a.dist, b.dist, k));
}

inline SculptSample op_subtract(const SculptSample &base, float cut_d, uint8_t cut_mat, float k = 0.0f) {
    const float d = (k > 1e-6f) ? smax(base.dist, -cut_d, k) : std::max(base.dist, -cut_d);
    const float diff = -cut_d - base.dist; // above zero inside the cut
    SculptSample r{d, diff > 0.0f ? cut_mat : base.mat, base.mat2, base.gap};
    if (cut_mat != base.mat && std::abs(diff) < r.gap) {
        r.mat2 = diff > 0.0f ? base.mat : cut_mat;
        r.gap = std::abs(diff);
    }
    return r;
}

// Rounded rectangle seen along z, for things laid onto a curved front.
inline float sd_rect2(float x, float y, float hx, float hy, float r) {
    const float qx = std::abs(x) - hx + r, qy = std::abs(y) - hy + r;
    const float ox = std::max(qx, 0.0f), oy = std::max(qy, 0.0f);
    return std::sqrt(ox * ox + oy * oy) + std::min(std::max(qx, qy), 0.0f) - r;
}

// A strip or plate of `height` lying on a surface: `area` is the distance to its outline.
inline float sd_laid_on(float surface, float area, float height, float bevel) {
    return smax(surface - height, area, bevel);
}

// Distance to a line in a side or front view, for straps.
inline float line2(float x, float y, float ax, float ay, float bx, float by) {
    const float dx = bx - ax, dy = by - ay;
    const float t = clampf(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0.0f, 1.0f);
    const float ex = x - ax - dx * t, ey = y - ay - dy * t;
    return std::sqrt(ex * ex + ey * ey);
}

// Soft irregular creases, about -1..1.
inline float creases(const Vector3 &p, float f) {
    const float a = std::sin(p.x * f + 1.7f * std::sin(p.y * f * 0.6f + p.z * f * 0.4f));
    const float b = std::sin(p.y * f * 1.3f + 1.9f * std::sin(p.z * f * 0.7f - p.x * f * 0.5f) + 1.3f);
    const float g = std::sin(p.z * f * 0.9f + 1.6f * std::sin(p.x * f * 0.8f + p.y * f * 0.3f) + 2.1f);
    return (a * b + b * g + g * a) * 0.5f;
}

// Organic brain lobes: 0 in the narrow grooves, 1 on the round crests. Costly, so only call it near the surface.
inline float brain_folds(const godot::Vector3 &p, float size) {
    // A slow bend of space makes the lobes turn; a faster or stronger one would tear them into fur.
    const float f = 1.5f / size, a = 0.42f * size;
    const godot::Vector3 q = (p + godot::Vector3(
        std::sin(p.y * f + 1.3f * std::sin(p.z * f * 0.6f)),
        std::sin(p.z * f * 1.1f + 1.1f * std::sin(p.x * f * 0.7f)),
        std::sin(p.x * f * 0.9f + 1.2f * std::sin(p.y * f * 0.5f))) * a) / size;
    const godot::Vector3 s(q.x * 1.15f, q.y * 0.80f, q.z * 0.95f);
    const int ix = static_cast<int>(std::floor(s.x)), iy = static_cast<int>(std::floor(s.y)), iz = static_cast<int>(std::floor(s.z));
    float d1 = 1e9f, d2 = 1e9f;
    for (int z = iz - 1; z <= iz + 1; ++z) {
        for (int y = iy - 1; y <= iy + 1; ++y) {
            for (int x = ix - 1; x <= ix + 1; ++x) {
                uint32_t h = static_cast<uint32_t>(x) * 374761393u + static_cast<uint32_t>(y) * 668265263u + static_cast<uint32_t>(z) * 2147483647u;
                h = (h ^ (h >> 13)) * 1274126177u;
                h ^= h >> 16;
                const godot::Vector3 c(x + 0.15f + 0.70f * (h & 1023u) / 1023.0f, y + 0.15f + 0.70f * ((h >> 10) & 1023u) / 1023.0f,
                    z + 0.15f + 0.70f * ((h >> 20) & 1023u) / 1023.0f);
                const float d = (c - s).length_squared();
                if (d < d1) {
                    d2 = d1;
                    d1 = d;
                } else if (d < d2) {
                    d2 = d;
                }
            }
        }
    }
    const float t = clampf((std::sqrt(d2) - std::sqrt(d1)) / 0.42f, 0.0f, 1.0f);
    return std::sqrt(t * (2.0f - t));
}

// Torus around an arbitrary unit axis `axis_unit`, centred at `c`, major radius `R`, tube radius `r`.
inline float sd_ring(
    const godot::Vector3 &p,
    const godot::Vector3 &c,
    const godot::Vector3 &axis_unit,
    float R,
    float r
) {
    const godot::Vector3 q = p - c;
    const float h = q.dot(axis_unit);
    const godot::Vector3 radial_v = q - axis_unit * h;
    const float dr = radial_v.length() - R;
    return std::sqrt(dr * dr + h * h) - r;
}

} // namespace tftd
