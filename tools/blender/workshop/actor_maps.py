"""Standalone UV chart packing and geometric curvature helpers for the 4K baker."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

F = np.float32
N = 4096
PAD = 6


def charts(pos, tri, depth_slice, per_face=False):
    # Cut on dominant plane changes and open boundaries. Flood through shared
    # edges only. A vertex contact alone must never fuse two unrelated islands.
    corners = pos[tri]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    axis = np.abs(normal).argmax(1)
    slot = 2 * axis + (normal[np.arange(len(tri)), axis] < 0)
    depth = corners.mean(1)[np.arange(len(tri)), axis]
    # Limit island depth so overlapping fins cannot fold onto the trunk.
    layer = np.floor((depth - depth.min()) / depth_slice).astype(np.int64)
    slot = slot + layer * 6
    src = tri.astype(np.int64)
    dst = src[:, [1, 2, 0]]
    ids = (
        (np.minimum(src, dst) * len(pos) + np.maximum(src, dst)) * (slot.max() + 1)
        + slot[:, None]
    ).ravel()
    order = np.argsort(ids)
    twins = ids[order[:-1]] == ids[order[1:]]
    a, b = order[:-1][twins] // 3, order[1:][twins] // 3
    g = coo_matrix(
        (np.ones(len(a), dtype=np.uint8), (a, b)), shape=(len(tri), len(tri))
    )
    n, group = connected_components(g, directed=False)
    if per_face:
        n, group = len(tri), np.arange(len(tri))
    uv = np.empty((len(tri), 3, 2), F)
    for i, pair in enumerate(((2, 1), (0, 2), (0, 1))):
        ix = axis == i
        uv[ix] = corners[ix][:, :, pair]
    lo = np.full((n, 2), np.inf, F)
    hi = -lo.copy()
    np.minimum.at(lo, group, uv.min(1))
    np.maximum.at(hi, group, uv.max(1))
    uv -= lo[group, None]
    # Rotate long islands upright for tighter deterministic shelf packing.
    turn = (hi[:, 0] - lo[:, 0]) > (hi[:, 1] - lo[:, 1])
    uv[turn[group]] = uv[turn[group]][:, :, ::-1]
    size = hi - lo
    size[turn] = size[turn, ::-1]
    return uv, group, size


def layout(size):
    # Best-height shelf, with fragmented rows reused by small islands.
    order = np.lexsort((-size[:, 0], -size[:, 1]))
    sizes = size[order]

    def place(scale):
        wh = (np.ceil(sizes * scale).astype(int) + 2 * PAD + 1).tolist()
        rows = []
        bottom = 0
        xy = []
        for w, h in wh:
            if h > N or w > N:
                return None
            for row in reversed(rows):
                if row[0] + w <= N:
                    xy.append((row[0] + PAD + 0.5, row[1] + PAD + 0.5))
                    row[0] += w
                    break
            else:
                if bottom + h > N:
                    return None
                rows.append([w, bottom])
                xy.append((PAD + 0.5, bottom + PAD + 0.5))
                bottom += h
        return np.asarray(xy, F)

    low = 0.0
    high = N / max(np.max(sizes), 1e-6)
    xy = None
    for _ in range(14):
        mid = (low + high) * 0.5
        q = place(mid)
        if q is None:
            high = mid
        else:
            low, xy = mid, q
    if xy is None:
        raise ValueError("Too many charts for 4K")
    start = np.empty_like(xy)
    start[order] = xy
    return start, low


def curvature(pos, tri):
    # Signed normal displacement from the neighbour ring: a scale-normalized
    # mask for highlights and for dirt trapped in crevices. Welded mesh only.
    a = tri.ravel()
    b = tri[:, [1, 2, 0]].ravel()
    p = pos[tri]
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])

    def sum_vec(v):
        return np.stack([np.bincount(a, weights=q, minlength=len(pos)) for q in v.T], 1)

    n = sum_vec(np.repeat(normal, 3, axis=0))
    delta = pos[a] - pos[b]
    length = np.bincount(a, weights=np.linalg.norm(delta, axis=1), minlength=len(pos))
    d = (sum_vec(delta) * n).sum(1) / np.maximum(
        np.linalg.norm(n, axis=1) * length, 1e-16
    )
    return np.clip(d * 4.7, 0, 1), np.clip(-d * 5.6, 0, 1)
