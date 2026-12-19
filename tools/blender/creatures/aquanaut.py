# The aquanauts, after the original's inventory pictures: a man and a woman, each in the diving suit, in Plastic Aqua-Armour and
# in Ion Armour. Suits are sculpted over the ready-made bodies; the head keeps its own fine mesh behind the glass.
# The scripts tdxcom_*.py run build_with(). Skin (material SKIN) and hair (CLAW) are painted pale: the game tints them.
# land: the same suit without its helmet, for battles above water (tdxcom_*l.py), as the inventory pictures show them:
# the whole head with its hair out in the open, the neck coming out of the suit's collar. The game itself keeps the
# helmets on in battle everywhere; this look is ours.
# build_rude_hands(): the same suit once more with the rude hand (a fist with the middle finger up), of which only the two
# hands are kept, for the gesture at an alien (tools/blender/rude_hands.py; tftd_unit_gesture.cpp).
from creature_lib import *

CELL, FAR = 0.0066, 2.9
RUDE = False  # build_rude_hands(): the fingers make the rude sign instead of curling round a grip


class Suit:
    """A body with its field, and shapes that are fitted to it."""

    def __init__(self, cell, woman, puff):
        self.far = cell > 0.012
        H = self.H = Human(woman)
        self.w = H.shoulder_x / 0.335
        if not woman:
            H.trunk([1.3, 1.6, 1.9, 2.05, 2.2, 2.6], [1.0, 1.0, 1.06, 1.06, 1.0, 1.0], [1.0, 1.0, 1.05, 1.03, 1.0, 1.0])
        H.arms([0, 0.2, 0.5, 0.8, 1.0, 1.3], [1.08, 1.12, 1.12, 1.12, 1.08, 1.06] if not woman else [1.02, 1.06, 1.06, 1.06, 1.04, 1.02])
        rude_fingers(H) if RUDE else curl_fingers(H, 95)
        spread_arms(H, 9)
        H.spread_legs(2.5 if woman else 1.5)
        y, at = H.V0[:, 1], H.arm_t
        hand = H.arm * step(0.96, 1.04, at)
        cloth = (1 - hand) * step(2.22, 2.10, y)
        foot = step(0.16, 0.10, y) * (1 - H.arm)
        H.soften(26, cloth)          # muscles under thick cloth, and no toes
        H.soften(60, np.maximum(foot, step(0.06, 0.14, H.V0[:, 2]) * step(1.66, 1.74, y) * step(2.02, 1.96, y) * (1 - H.arm)))
        H.V = H.V + H.normals() * (puff * cloth + 0.003 * hand)[:, None]
        self.F = F = Field((-0.85, -0.02, -0.60), (0.85, 2.80, 0.52), cell)
        F.add_mesh(*H.mesh(), color="#888888", mat=CLOTH)
        if RUDE:  # the inside of the fist filled, so that it shows no hole between the bent fingers and the palm
            sh, wr = H.J["shoulder"], H.J["wrist"]
            ax = (wr - sh) / np.linalg.norm(wr - sh)
            n = V3(-1, 0, 0) + ax[0] * ax
            n /= np.linalg.norm(n)
            M = np.stack([ax, n, np.cross(ax, n)])
            lo, hi = V3(H.rude_fill[0]), V3(H.rude_fill[1])
            c, half = (lo + hi) / 2, (hi - lo) / 2 - 0.020

            def room(P):
                q = np.abs((P - wr) @ M.T - c) - half
                return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - 0.020
            corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ M + wr
            F.add(custom(room, corners.min(0), corners.max(0)), 0.010, "#888888", CLOTH, both=True, tag="body")
        F.cut(box((0, 2.46, 0), (0.30, 0.24, 0.35)), 0.004)  # the head comes later, finer
        F.cut(box((0, -0.11, 0), (2, 0.20, 2)), 0.004)        # nor the feet: the boots have their own
        self.body = F.d.copy()

    # ---- measuring ----
    def arm(self, t):
        """Middle, direction (to the hand) and radius of the right arm at t (0 shoulder, 0.55 elbow, 1 wrist)."""
        H = self.H
        def mid(t):
            m = (H.arm > 0.5) & (H.V[:, 0] > 0) & (np.abs(H.arm_t - t) < 0.04)
            return H.V[m]
        if t > 1.1:  # past the wrist: the hand
            c, ax, r = self.arm(1.0)
            return c + ax * (t - 1.0) * np.linalg.norm(H.J["wrist"] - H.J["shoulder"]), ax, 0.10
        q = mid(t)
        a, b = ("shoulder", "elbow") if t < 0.5 else ("elbow", "wrist")
        ax = H.J[b] - H.J[a]
        ax = ax / np.linalg.norm(ax)
        c = q.mean(0)
        r = q - c
        r = r - (r @ ax)[:, None] * ax
        return c, ax, float(np.percentile(np.linalg.norm(r, axis=1), 90))

    def leg(self, y):
        H = self.H
        m = (H.leg > 0.5) & (H.V[:, 0] > 0) & (np.abs(H.V0[:, 1] - y) < 0.025)
        lo, hi = H.V[m].min(0), H.V[m].max(0)
        return V3((lo[0] + hi[0]) / 2, y, (lo[2] + hi[2]) / 2), (hi[0] - lo[0]) / 2, (hi[2] - lo[2]) / 2

    def hit(self, o, d, reach=1.0):
        """Where a ray from outside meets what is sculpted so far, and the way the surface faces there."""
        o, d = V3(o), V3(d) / np.linalg.norm(d)
        ts = np.arange(0, reach, 0.002)
        s = self.F.sample(o + ts[:, None] * d)
        i = int(np.argmax(s < 0)) if (s < 0).any() else len(ts) - 1
        p = o + ts[i] * d
        return p, self.F.gradient(p[None])[0]

    # ---- shapes ----
    def hug(self, region, thick, bevel=0.008):
        """A layer of cloth or armour on the body, where the region is."""
        B, F = self.body, self.F
        return Prim(lambda P: smax(F.sample(P, B) - thick, region(P), bevel), region.lo, region.hi)

    def band(self, y0, y1, legs=False):
        """Everything between two heights: of the trunk, or of the right leg."""
        x = (0.0, 0.50) if legs else (-0.34 * self.w - 0.03, 0.34 * self.w + 0.03)
        return custom(lambda P: np.maximum(np.maximum(y0 - P[:, 1], P[:, 1] - y1), np.maximum(x[0] - P[:, 0], P[:, 0] - x[1])),
                      (x[0], y0, -0.45), (x[1], y1, 0.35))

    def sleeve(self, t0, t1, slope=0.0):
        """The right arm between two places."""
        (c0, a0, r0), (c1, a1, r1) = self.arm(t0), self.arm(t1)
        ax = (c1 - c0) / np.linalg.norm(c1 - c0)
        R = max(r0, r1) + 0.055
        def f(P):
            h = (P - c0) @ ax + slope * (P[:, 0] - c0[0])
            rad = np.linalg.norm(P - c0 - ((P - c0) @ ax)[:, None] * ax, axis=1)
            return np.maximum(np.maximum(-h, h - np.linalg.norm(c1 - c0)), rad - R)
        return custom(f, np.minimum(c0, c1) - R, np.maximum(c0, c1) + R)

    def add(self, prim, color, mat=HARD, k=0.004, **more):
        more.setdefault("soft", 0.0015)
        self.F.add(prim, k, color, mat, **more)

    def ring(self, t, r, color, mat=METAL, out=0.0, bone=FORE_R):
        c, ax, R = self.arm(t)
        self.add(torus(c, ax, R + out, r), color, mat, bone=bone, both=True)

    def boots(self, top, thick, color, mat, sole, cuff=None):
        """Boots over the right and left foot, with a sole."""
        F, V, y = self.F, self.H.V, self.H.V0[:, 1]
        self.sole = sole
        self.add(self.hug(self.band(-0.1, top, True), thick, 0.006), color, mat, bone=None, both=True)
        m = (self.H.leg > 0.5) & (y < 0.06) & (V[:, 0] > 0)
        q = V[m]
        heel, toe = q[q[:, 2] < q[:, 2].min() + 0.05].mean(0), q[q[:, 2] > q[:, 2].max() - 0.06].mean(0)
        heel[1] = toe[1] = 0
        L = np.linalg.norm(toe - heel)
        d = (toe - heel) / L
        ball = toe - d * 0.055 + V3(0.006, 0, 0)

        def outline(P):
            """Distance from the footprint, and the place along the foot (0 heel .. 1 toe)."""
            q = P * (1, 0, 1)
            def stump(a, b, ra, rb):
                ab = b - a
                t = np.clip((q - a) @ ab / (ab @ ab), 0, 1)
                return np.linalg.norm(q - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
            g = smin(stump(heel, ball, 0.050, 0.062), stump(ball, toe, 0.062, 0.052), 0.02)
            return g, np.clip((q - heel) @ d / L, -0.3, 1.3)

        def upper(P):
            g, u = outline(P)
            top = np.interp(u, [-0.3, 0.12, 0.38, 0.62, 0.9, 1.25], [0.175, 0.165, 0.135, 0.104, 0.084, 0.062])
            return smax(g, (P[:, 1] - top) * 0.9, 0.055)
        lo, hi = np.minimum(heel, toe) - (0.09, 0.02, 0.09), np.maximum(heel, toe) + (0.09, 0.19, 0.09)
        self.add(custom(upper, lo, hi), color, mat, 0.030, bone=SHIN_R, both=True)
        def tread(P):
            g, u = outline(P)
            return smax(g - 0.011, np.abs(P[:, 1] - 0.006) - 0.024 - 0.008 * step(0.42, 0.36, u), 0.005)
        self.add(custom(tread, lo, hi), sole, RUBBER, 0.001, bone=SHIN_R, both=True)
        def welt(P):
            return smax(outline(P)[0] - 0.006, np.abs(P[:, 1] - 0.046) - 0.008, 0.004)
        self.add(custom(welt, lo, hi), sole, mat, 0.002, bone=SHIN_R, both=True)
        if cuff:
            self.add(self.hug(self.band(top - cuff[0], top + 0.006, True), thick + cuff[1], 0.012), cuff[2], mat, bone=None, both=True)


def curl_fingers(H, degrees):
    """Half closed hands, so that they hold a weapon instead of patting it."""
    sh, wr = H.J["shoulder"].copy(), H.J["wrist"].copy()
    ax = (wr - sh) / np.linalg.norm(wr - sh)
    n = V3(-1, 0, 0) + ax[0] * ax  # toward the palm, which faces the thigh
    n /= np.linalg.norm(n)
    L = np.linalg.norm(wr - sh)

    def f(P, p0, arm, leg, at):
        s = np.where(P[:, 0] < 0, -1.0, 1.0)
        q = P * np.stack([s, np.ones(len(P)), np.ones(len(P))], 1)
        u, v = (q - sh) @ ax - 1.145 * L, (q - sh) @ n
        u = np.where(arm > 0.5, u, 0)
        k = math.radians(degrees) / 0.115
        a = np.clip(u, 0, 0.2) * k
        mid = float(np.median(v[(u > 0) & (u < 0.05)])) if ((u > 0) & (u < 0.05)).sum() > 9 else 0.0
        w = v - mid
        du = np.where(u > 0, np.sin(a) / k + w * -np.sin(a), u)
        dv = np.where(u > 0, mid + (1 - np.cos(a)) / k + w * np.cos(a), v)
        q = q + (du - u)[:, None] * ax + (dv - v)[:, None] * n
        return q * np.stack([s, np.ones(len(P)), np.ones(len(P))], 1)
    H._all(f)


def rude_fingers(H, fist=(90, 110, 80), thumb=(55, 80), longer=1.15, thicker=1.30):
    """The rude sign: a fist with the middle finger straight (and `longer`, `thicker`). The fingers are found on the plain hand (where they part,
    their tips, the thumb's tip); index, ring and little finger then bend at their three joints toward the palm, and the
    thumb swings in front of them. In the hand's frame: u from the wrist toward the finger tips, v toward the palm,
    w across, the thumb's side negative."""
    sh, wr = H.J["shoulder"].copy(), H.J["wrist"].copy()
    ax = (wr - sh) / np.linalg.norm(wr - sh)
    n = V3(-1, 0, 0) + ax[0] * ax
    n /= np.linalg.norm(n)
    b = np.cross(ax, n)
    L = np.linalg.norm(wr - sh)
    R = (H.arm > 0.5) & (H.V0[:, 0] > 0)
    q = H.V0[R] - sh
    u, v, w = q @ ax - L, q @ n, q @ b
    lines = []
    for u0 in (0.19, 0.25):  # where the fingers part, at two places along them
        ws = np.sort(w[(u > u0) & (u < u0 + 0.025)])
        lines.append((u0 + 0.0125, [(ws[i] + ws[i + 1]) / 2 for i in range(len(ws) - 1) if ws[i + 1] - ws[i] > 0.003][-3:]))
    (ua, ga), (ub, gb) = lines
    gaps = [(ga[k], (gb[k] - ga[k]) / (ub - ua), ua) for k in range(3)]

    def shares(u0, w0, k=0.004):
        e = [g[0] + g[1] * (u0 - g[2]) for g in gaps]
        return [step(e[0] + k, e[0] - k, w0), step(e[0] - k, e[0] + k, w0) * step(e[1] + k, e[1] - k, w0),
                step(e[1] - k, e[1] + k, w0) * step(e[2] + k, e[2] - k, w0), step(e[2] - k, e[2] + k, w0)]
    zone = shares(u, w, 0.0)
    tips = [float(u[(z > 0.5) & (u > 0.15)].max()) for z in zone]
    mids = [float(np.median(v[(z > 0.5) & (u > 0.15)])) for z in zone]
    base = (u < 0.17) & (u > -0.05)
    i = np.flatnonzero(base)[np.argmin(w[base])]  # the thumb's tip
    A, B = V3(0.025, w[i] + 0.095), V3(u[i] - 0.003, w[i] + 0.013)  # its line, root to tip, in (u, w)
    root = V3(A[0], v[i] - 0.026, A[1] + 0.002)
    knuckle = (0.130, 0.130, 0.128, 0.118)
    slope = [gaps[0][1], (gaps[0][1] + gaps[1][1]) / 2, (gaps[1][1] + gaps[2][1]) / 2, gaps[2][1]]
    mv = float(np.mean(mids))  # the room inside the fist, from the palm to the bent fingers: lo and hi in (u, v, w)
    H.rude_fill = ((knuckle[0] - 0.035, mv + 0.012, gaps[0][0] - 0.030), (knuckle[0] + 0.070, mv + 0.088, gaps[2][0] + 0.018))

    def turn(X, axis, deg, wgt):
        axis = V3(axis) / np.linalg.norm(axis)
        a = np.radians(deg) * wgt
        c, s = np.cos(a)[:, None], np.sin(a)[:, None]
        return X * c + np.cross(axis, X) * s + axis * (X @ axis)[:, None] * (1 - c)

    def f(P, p0, arm, leg, at):
        s = np.where(p0[:, 0] < 0, -1.0, 1.0)[:, None]
        flip = np.hstack([s, np.ones_like(s), np.ones_like(s)])
        q, q0 = P * flip - sh, p0 * flip - sh
        u, v, w = q @ ax - L, q @ n, q @ b
        u0, v0, w0 = q0 @ ax - L, q0 @ n, q0 @ b
        hand = (arm > 0.5) & (u0 > -0.05)
        share = shares(u0, w0)
        d = (B - A) / np.linalg.norm(B - A)
        rel = np.stack([u0 - A[0], w0 - A[1]], 1)
        t = rel @ d / np.linalg.norm(B - A)
        th = hand * step(0.05, 0.30, t) * step(0.026, 0.012, rel @ V3(-d[1], d[0], 0)[:2]) * step(-0.012, 0.004, v0)
        curl = hand * (1 - th) * (1 - share[1])
        for k in range(4):  # each finger first straightened along the hand (they fan out), so that it bends in one plane
            w = w - hand * (1 - th) * share[k] * slope[k] * np.clip(u0 - knuckle[k], 0, None)
        # the middle finger a little longer and thicker than life, so that it reads from the game's high camera
        mm = hand * (1 - th) * share[1] * step(knuckle[1] - 0.010, knuckle[1] + 0.020, u0)
        mw = sum(g[0] + g[1] * (u0 - g[2]) for g in gaps[:2]) / 2
        u = u + mm * np.clip(u0 - knuckle[1], 0, None) * (longer - 1)
        v = v + mm * (v - mids[1]) * (thicker - 1)
        w = w + mm * (w - mw) * (thicker - 1)
        for j in (2, 1, 0):  # tip joint, middle joint, knuckle: each turns all beyond it
            uj = sum(share[k] * (knuckle[k] + (0.0, 0.47, 0.76)[j] * (tips[k] - knuckle[k])) for k in range(4))
            vj = sum(share[k] * mids[k] for k in range(4)) + 0.012
            a = np.radians(fist[j]) * curl * step(uj - 0.010, uj + 0.010, u0)
            du, dv = u - uj, v - vj
            u, v = uj + du * np.cos(a) - dv * np.sin(a), vj + du * np.sin(a) + dv * np.cos(a)
        X = np.stack([u, v, w], 1) - root
        X = turn(X, (1, 0, 0), thumb[0], th)   # about the hand's length: in front of the palm
        X = turn(X, (0, 1, 0), -thumb[1], th)  # about the palm's normal: across the fingers
        u, v, w = (X + root).T
        out = sh + (u + L)[:, None] * ax + v[:, None] * n + w[:, None] * b
        return np.where((arm > 0.5)[:, None], out * flip, P)
    H._all(f)


def spread_arms(H, degrees):
    """Arms further from the body, or they would grow together with it."""
    sh = H.J["shoulder"].copy()

    def f(P, p0, arm, leg, at):
        s = np.where(P[:, 0] < 0, -1.0, 1.0)
        a = np.radians(degrees) * arm
        x, y = P[:, 0] * s - sh[0], P[:, 1] - sh[1]
        q = P.copy()
        q[:, 0] = s * (sh[0] + x * np.cos(a) - y * np.sin(a))
        q[:, 1] = sh[1] + x * np.sin(a) + y * np.cos(a)
        return q
    H._all(f)


# ---- the head ----
def head(H, far, front_only):
    """The fine head with a painted face and the hair of its kind."""
    K = H if far else Human(H.woman, 2)
    above = 2.165
    P, T, eye = K.head_mesh(above)
    if front_only:  # the rest is inside the helmet
        T = T[(P[T][:, :, 2] > -0.06).all(1)]
        used = np.unique(T); back = np.full(len(P), -1); back[used] = np.arange(len(used))
        P, T, eye = P[used], back[T], eye[used]
    p = Piece("skinned", P, T, 0.005)
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    skin = mix(lin("#dda98c"), lin("#c98a70"), step(0.35, 0.65, fbm(P, 18, 3)))
    def spot(cx, cy, cz, r):
        return np.exp(-((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / (r * r))
    c = mix(skin, lin("#c4614f"), 0.28 * spot(0.075, 2.375, 0.105, 0.035) + 0.30 * spot(0, 2.375, 0.185, 0.022) + 0.35 * spot(0.135, 2.40, -0.03, 0.04))
    c = mix(c, lin("#8d5648"), 0.35 * spot(0.048, 2.428, 0.125, 0.022) * (1 - eye))  # about the eyes
    lips = step(1.15, 0.75, np.hypot(x / (0.043 if H.woman else 0.041), (y - 2.317 - 0.10 * x * (x < 0.02)) / (0.0150 if H.woman else 0.0125))) * step(0.11, 0.13, z)
    c = mix(c, lin("#b8534c" if H.woman else "#a8604f"), lips * (0.85 if H.woman else 0.6))
    if not H.woman:
        beard = step(2.385, 2.345, y - 0.25 * np.maximum(x - 0.05, 0)) * step(2.235, 2.265, y) * step(-0.01, 0.04, z)
        c = mix(c, lin("#7d6a62"), beard * (1 - lips) * 0.28)
    # brows along the bone above the eyes
    by = 2.468 + 0.10 * (x - 0.02) - 2.4 * np.maximum(x - 0.058, 0) ** 1.35 + (0.004 if H.woman else 0.0)
    brow = step(0.0062 if H.woman else 0.0085, 0.0025, np.abs(y - by)) * step(0.012, 0.022, x) * step(0.088, 0.076, x) * step(0.06, 0.08, z) * (1 - eye)
    # hair
    a = np.abs(np.arctan2(P[:, 0], z + 0.01))
    line = np.interp(a, [0, 0.9, 1.25, 1.55, 2.1, 3.15], [2.522, 2.512, 2.415, 2.37, 2.35, 2.30])
    line = line + 0.016 * np.exp(-((a - 0.62) / 0.16) ** 2) + 0.022 * (fbm(np.stack([a, y * 0, y * 0], 1), 9, 3, 5) - 0.5)
    hair = step(-0.006, 0.022, y - line) * (1 - eye)
    ear = ((x - 0.122) / 0.04) ** 2 + ((y - 2.40) / 0.065) ** 2 + ((z + 0.028) / 0.045) ** 2
    hair = hair * step(1.0, 1.6, ear)
    lock = fbm(np.stack([a * 0.16, (y - 0.5 * z) * 0.16, z * 0.02], 1), 95, 2) * 0.6 + 0.4 * fbm(np.stack([a * 0.15, y * 0.05, z * 0.05], 1), 190, 2)
    shade = mix(lin("#8a7866"), lin("#f0e2cc"), step(0.28, 0.72, lock))
    c = mix(mix(c, shade, hair), lin("#b8a48c"), brow * 0.75 * (1 - hair))
    p.mats[:] = 0
    h = np.maximum(hair, brow * 0.85) * (1 - eye)
    p.mats[:, SKIN], p.mats[:, CLAW] = (1 - h) * (1 - eye), h
    # eyes: white, a grey-blue iris with a dark rim, the pupil; wet
    if (eye > 0).any():
        for s in (-1, 1):
            m = np.flatnonzero((eye > 0) & (P[:, 0] * s > 0))
            mid = (P[m].min(0) + P[m].max(0)) / 2
            f = P[m].copy(); f[:, 2] = f[:, 2]
            R = np.ptp(P[m][:, 1]) / 2
            r = np.hypot(P[m, 0] - mid[0], P[m, 1] - mid[1]) / R
            front = P[m, 2] > mid[2]
            e = mix(np.tile(lin("#e6dfd8"), (len(m), 1)), lin("#3f6f86"), step(0.52, 0.46, r) * front)
            e = mix(e, lin("#14242c"), step(0.34, 0.46, r) * step(0.54, 0.48, r) * front)
            e = mix(e, lin("#050505"), step(0.24, 0.18, r) * front)
            c[m] = e
            p.mats[m] = 0
            p.mats[m, GLASS] = 1
    p.P = P + p.N * (hair * step(-0.01, 0.06, y - line) * (0.007 + 0.015 * lock))[:, None]
    p.rgb = np.clip(c, 0, 1)
    p.renormal()
    W = np.zeros((len(P), 10)); W[:, HEAD] = 1
    p.W = W
    out = [p]
    if H.woman:  # swept back from the forehead and over the ears, a knot low at the back
        F = Field((-0.22, 2.12, -0.30), (0.22, 2.72, 0.22), 0.0115 if far else 0.0048)
        cap = ellipsoid((0, 2.452, -0.020), (0.156, 0.180, 0.176))
        face = custom(lambda P: 0.75 * (np.interp(P[:, 2], [-0.12, -0.05, 0.02, 0.07, 0.115, 0.16], [2.30, 2.335, 2.385, 2.462, 2.505, 2.525]) - P[:, 1]), (-0.3, 2.0, -0.3), (0.3, 2.8, 0.3))
        F.add(Prim(lambda P: smax(cap(P), face(P), 0.022), cap.lo, cap.hi), 0, "#ffffff", CLAW, HEAD)
        if not front_only:
            F.add(ellipsoid((0, 2.36, -0.168), (0.058, 0.060, 0.045)), 0.02, "#ffffff", CLAW, HEAD)
        q = F.mesh("skinned")
        X = q.P
        turn = np.arctan2(X[:, 0], X[:, 1] - 2.36)  # combed back: strands run from the forehead to the nape
        s1 = fbm(np.stack([turn * 0.16 + 0.1 * X[:, 2] * X[:, 0], X[:, 2] * 0.05, X[:, 1] * 0.02], 1), 80, 2)
        s2 = fbm(np.stack([turn * 0.15, X[:, 2] * 0.06, X[:, 1] * 0.03], 1), 190, 2, 4)
        lock = 0.55 * s1 + 0.45 * s2
        q.relief(lambda P, N: 0.011 * (lock - 0.5) * step(2.30, 2.40, P[:, 1]))
        q.rgb = mix(lin("#7d6a58"), lin("#f0e2cc"), step(0.28, 0.72, lock))
        q.mats[:] = 0; q.mats[:, CLAW] = 1
        out.append(q)
    return out


def glass(prim, cell):
    """The pane or bubble of a helmet."""
    F = Field(prim.lo - 0.02, prim.hi + 0.02, cell)
    F.add(prim, 0, "#ffffff", GLASS, HEAD)
    return F.mesh("shell")


def finish(S, p, worn=1.0):
    """Wear and dirt on everything: bright edges, dark creases, dust on the boots."""
    P = p.P
    k = p.curvature()
    c = p.rgb
    c = c * (1 + 0.45 * worn * np.clip(k, 0, 1))[:, None] * (1 + 0.6 * np.clip(k, -1, 0))[:, None]
    c = c * (0.90 + 0.2 * fbm(P, 6, 3, 4))[:, None]
    c = mix(c, lin("#4d4a3c"), 0.35 * step(0.30, 0.02, P[:, 1]) * step(0.35, 0.65, fbm(P, 9, 3, 2)))
    p.rgb = np.clip(c, 0, 1)


def throat(top, r):
    """Fills the hollow between the breast and a collar of radius r that starts at the height top."""
    y0 = 1.95
    def f(P):
        t = np.clip((P[:, 1] - y0) / (top - y0), 0, 1)
        g = np.hypot(P[:, 0], P[:, 2] - (-0.060 + 0.060 * t)) - (0.120 + (r - 0.120) * t)
        return 0.75 * np.maximum(g, np.abs(P[:, 1] - (y0 + top) / 2) - (top - y0) / 2)
    return custom(f, (-r, y0, -r), (r, top, r))


def neck_seal(S, color, mat, base=2.165, front=2.243, back=2.262, r0=0.128, r1=0.108):
    """Without a helmet: a soft ring that closes the suit round the neck, low under the chin, higher at the nape."""
    zc = -0.034  # the middle of the neck, a little behind the middle of the body
    def f(P):
        top = np.interp(P[:, 2], [zc - 0.10, zc + 0.10], [back, front])
        t = np.clip((P[:, 1] - base) / (front - base), 0, 1)
        g = np.hypot(P[:, 0], (P[:, 2] - zc) * 1.03) - (r0 + (r1 - r0) * t)
        h = np.maximum(base - P[:, 1], P[:, 1] - top)
        return smax(g, h, 0.010)
    S.add(custom(f, (-r0 - 0.01, base - 0.01, zc - r0 - 0.01), (r0 + 0.01, back + 0.01, zc + r0 + 0.01)), color, mat, 0.012, bone=None)


def gloves(p, S, color, mat):
    """Colours the hands to the finger tips."""
    H = S.H
    tree = KDTree(len(H.V))
    for i, v in enumerate(H.V):
        tree.insert(v, i)
    tree.balance()
    hand = np.zeros(len(p.P))
    for i in np.flatnonzero((np.abs(p.P[:, 0]) > 0.3) & (p.P[:, 1] < 1.45) & (p.P[:, 1] > 0.95)):
        k = tree.find(p.P[i])[1]
        hand[i] = step(0.96, 0.99, H.arm_t[k]) * (H.arm[k] > 0.5)
    sole = p.tag("body") * step(0.20, 0.16, p.P[:, 1])  # of the bare foot nothing may show
    p.rgb = mix(p.rgb, lin(S.sole), sole)
    p.mats = p.mats * (1 - sole)[:, None]
    p.mats[:, RUBBER] += sole
    p.tags["body"] = p.tag("body") * (1 - sole)
    hand = hand * p.tag("body")
    p.rgb = mix(p.rgb, lin(color), hand)
    p.mats = p.mats * (1 - hand)[:, None]
    p.mats[:, mat] += hand
    p.tags["body"] = p.tag("body") * (1 - hand)


def folds(p, where, amp=0.009):
    """Creases of thick cloth: across the limb at the joints, loose elsewhere."""
    def f(P, N):
        y = P[:, 1] + 0.35 * np.abs(P[:, 0] * 0.6) + 0.030 * (fbm(P, 7, 2, 3) - 0.5) * 4
        joint = np.exp(-((y - 0.80) / 0.11) ** 2) + 0.7 * np.exp(-((y - 1.30) / 0.07) ** 2) + 0.8 * np.exp(-((y - 1.66) / 0.10) ** 2) * 1.0
        ridge = 1 - np.abs(np.sin(y * 52 + 4 * fbm(P, 5, 2, 6)))
        return amp * (joint * (ridge ** 1.5 - 0.35) + 0.9 * (fbm(P * (1, 0.55, 1), 13, 2, 8) - 0.5))
    p.relief(f, where)


def backpack(S, tank, frame, hose, r=0.062, land=False):
    """Two bottles on a frame, hoses to the helmet."""
    z = S.hit((0, 1.85, -0.6), (0, 0, 1))[0][2]
    S.add(box((0, 1.79, z - 0.022), (0.105, 0.185, 0.030), 0.015), frame, HARD, 0.01, bone=TORSO)
    for s in (1, -1):
        a, b = V3(s * 0.068, 1.585, z - 0.085), V3(s * 0.068, 1.945, z - 0.085)
        S.add(cone(a, b, r, r), tank, HARD, 0.004, bone=TORSO)
        for y in (1.63, 1.79, 1.93):
            S.add(torus((s * 0.068, y, z - 0.085), (0, 1, 0), r, 0.007), "#a9b4bb", METAL, 0.002, bone=TORSO)
        S.add(cylinder(b + (0, r - 0.01, 0), b + (0, r + 0.03, 0), 0.018, 0.004), "#a9b4bb", METAL, 0.003, bone=TORSO)
        S.add(sphere(b + (0, r + 0.035, 0), 0.022), "#c8612b", HARD, 0.003, bone=TORSO)
        S.add(tube([b + (0, r + 0.02, 0), b + (s * 0.045, r + 0.055, 0.015), (s * 0.165, 2.13, z - 0.005), (s * 0.168, 2.195 if land else 2.235, -0.070 if land else -0.055)], [0.013] * 4), hose, RUBBER, 0.003, bone=TORSO)


def buckles(S, spots, y, color="#cdd3d6", size=(0.026, 0.021)):
    for x in spots:
        q, n = S.hit((x, y, 0.5), (0, 0, -1))
        yaw = math.degrees(math.atan2(n[0], n[2]))
        S.add(box(q, (size[0], size[1], 0.010), 0.004).cut_by(box(q + (0, 0, 0.008), (size[0] - 0.009, size[1] - 0.008, 0.008))).turned((0, 1, 0), yaw, q), color, METAL, 0.001, bone=TORSO)


# ---- the diving suit ----
def diving_suit(cell, woman, land=False):
    BLUE, CYAN, DEEP, TEAL, CREAM, BOOT, HELM = "#1a86b8", "#25b4d6", "#163f7e", "#2cb79c", "#e6e2c6", "#7590ab", "#19b5cc"
    S = Suit(cell, woman, 0.014)
    F, H, w = S.F, S.H, S.w
    F.cut(cylinder((0, 2.13, 0.0), (0, 2.6, 0.02), 0.125), 0.01)
    # the cream yoke with its piping
    yoke = ellipsoid((0, 2.20, -0.02), (0.205 * w + 0.01, 0.235, 0.34))
    S.add(S.hug(yoke, 0.012), CREAM, CLOTH, bone=None)
    S.add(S.hug(Prim(lambda P: np.abs(yoke(P)) - 0.010, yoke.lo - 0.02, yoke.hi + 0.02), 0.019), CYAN, RUBBER, bone=None)
    # harness over the shoulders, down to the belt
    for s in (1, -1):
        strap = custom(lambda P, s=s: np.maximum(np.abs(P[:, 0] - s * (0.135 * w + 0.06 * np.clip(P[:, 1] - 1.75, 0, 0.3))) - 0.021, np.maximum(1.46 - P[:, 1], P[:, 1] - 2.16)), (s * 0.15 * w - 0.06, 1.46, -0.4), (s * 0.15 * w + 0.06, 2.16, 0.3))
        S.add(S.hug(strap, 0.011, 0.004), DEEP, CLOTH, 0.002, bone=None)
    # gloves, knee pads, boots
    S.add(S.hug(S.sleeve(0.74, 1.6), 0.006), TEAL, RUBBER, bone=None, both=True)
    S.add(S.hug(S.sleeve(0.70, 0.80), 0.016), TEAL, RUBBER, bone=FORE_R, both=True)
    S.ring(0.71, 0.0075, "#b9c4c8", METAL, 0.010)
    S.boots(0.565, 0.010, BOOT, RUBBER, "#2c3a4c", (0.085, 0.020, "#8fa5bb"))
    kc, kx, kz = S.leg(0.755)
    S.add(S.hug(ellipsoid(kc + (0, 0, kz), (0.070, 0.085, 0.075)), 0.017), TEAL, RUBBER, bone=None, both=True)
    tc, tx, tz = S.leg(1.03)
    S.add(S.hug(ellipsoid(tc + (0.035, 0.01, tz), (0.085, 0.165, 0.10)), 0.011), CYAN, CLOTH, bone=None, both=True)   # thigh pad
    S.add(S.hug(box(tc + (tx, -0.03, -0.01), (0.07, 0.085, 0.060)), 0.030, 0.012), BLUE, CLOTH, bone=THIGH_R, both=True)   # pocket
    S.add(S.hug(box(tc + (tx, 0.030, -0.01), (0.07, 0.030, 0.064)), 0.037, 0.008), DEEP, CLOTH, 0.002, bone=THIGH_R, both=True)
    backpack(S, TEAL, DEEP, "#20303c", land=land)
    # belt
    S.add(S.hug(S.band(1.425, 1.485), 0.017, 0.005), DEEP, RUBBER, 0.002, bone=TORSO)
    buckles(S, (0.0, 0.085 * w, -0.085 * w, 0.165 * w, -0.165 * w), 1.455)
    c, ax, r = S.arm(0.26)  # a badge on the left arm, a light on the shoulder strap
    q, n = S.hit((0.135 * w + 0.02, 1.93, 0.5), (0, 0, -1))
    S.add(cylinder(q - n * 0.01, q + n * 0.030, 0.018, 0.004), "#3a4650", HARD, 0.002, bone=TORSO)
    S.add(sphere(q + n * 0.026, 0.0145), "#fff2c0", LAMP, 0.001, bone=TORSO)
    S.add(throat(2.10, 0.215 * w ** 0.5), CREAM, CLOTH, 0.03, bone=TORSO)
    # a breastplate of brass-grey metal carries the helmet
    S.add(cylinder((0, 2.075, -0.008), (0, 2.215, -0.008), 0.225 * w ** 0.5, 0.012, 0.162), "#8fa3ad", METAL, 0.030, bone=TORSO)
    for a in range(20, 360, 40):
        q, n = S.hit((0.245 * w ** 0.5 * math.sin(math.radians(a)), 2.115, 0.245 * w ** 0.5 * math.cos(math.radians(a))), (-math.sin(math.radians(a)), 0, -math.cos(math.radians(a))))
        S.add(sphere(q, 0.012), "#c0692f", METAL, 0.001, bone=TORSO)
    # collar ring
    S.add(torus((0, 2.196, 0.004), (0, 1, 0), 0.152, 0.022), "#9fb0b8", METAL, 0.006, bone=TORSO)
    if land:  # the cream collar of the picture closes round the bare neck
        neck_seal(S, CREAM, CLOTH)
        return finish_diving_suit(S, None, None, None, BLUE, CYAN, DEEP, TEAL)
    S.add(torus((0, 2.222, 0.006), (0, 1, 0), 0.158, 0.015), DEEP, RUBBER, 0.003, bone=HEAD)
    # helmet: a ball with a round port
    C, R = V3(0, 2.435, 0.008), 0.238
    ball = ellipsoid(C, (R, R, R))
    F.add(ball.cut_by(ellipsoid(C, (R - 0.020,) * 3)).cut_by(box((0, 2.06, 0), (0.4, 0.15, 0.4))), 0.004, HELM, HARD, HEAD, tag="helmet")
    d = V3(0, -0.05, 1.0) / np.linalg.norm((0, -0.05, 1.0))
    port = 0.138
    F.cut(cylinder(C, C + d * 0.4, port), 0.002, "#123a5c", RUBBER)
    z = math.sqrt(R * R - port * port)
    S.add(torus(C + d * (z + 0.002), d, port + 0.010, 0.024), "#3fdcec", HARD, 0.004, bone=HEAD)
    for k in range(6):  # bolts round the port
        a = math.radians(60 * k + 30)
        q = C + d * (z + 0.020) + V3(math.cos(a), math.sin(a), 0.05 * math.sin(a)) * (port + 0.016)
        S.add(cylinder(q - d * 0.01, q + d * 0.014, 0.0135, 0.004), "#d2622a", METAL, 0.0015, bone=HEAD)
    for s in (1, -1):  # ear pieces
        S.add(cylinder(C + (s * (R - 0.014), -0.01, -0.025), C + (s * (R + 0.026), -0.01, -0.025), 0.056, 0.010), "#0f6f92", HARD, 0.004, bone=HEAD)
        S.add(cylinder(C + (s * (R + 0.02), -0.01, -0.025), C + (s * (R + 0.034), -0.01, -0.025), 0.036, 0.004), "#9fb0b8", METAL, 0.002, bone=HEAD)
    S.add(tube([C + (0, 0.232, 0.09), C + (0, 0.245, 0), C + (0, 0.21, -0.12), C + (0, 0.10, -0.225)], [0.010, 0.014, 0.014, 0.010]), "#0f6f92", HARD, 0.010, bone=HEAD)  # crest
    S.add(cone(C + (-R - 0.022, 0.0, -0.035), C + (-R - 0.030, 0.235, -0.065), 0.0080, 0.0060), "#c3ccd0", METAL, 0.002, bone=HEAD)
    S.add(sphere(C + (-R - 0.030, 0.240, -0.066), 0.010), "#d2622a", HARD, 0.001, bone=HEAD)
    return finish_diving_suit(S, C, R, d, BLUE, CYAN, DEEP, TEAL, port)


def finish_diving_suit(S, C, R, d, BLUE, CYAN, DEEP, TEAL, port=0.0):
    F, H = S.F, S.H
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.002)

    p = F.mesh("skinned", H)
    gloves(p, S, TEAL, RUBBER)
    P, N = p.P, p.N
    x, y, zz = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    suit = p.tag("body")
    arm = np.clip(p.W[:, ARM_L:FORE_R + 1].sum(1) * 1.3, 0, 1)
    chest = suit * (1 - arm) * step(0.0, 0.5, N[:, 2]) * step(1.70, 1.76, y) * step(2.02, 1.96, y)
    if not S.far:
        folds(p, suit * step(2.0, 1.9, y))
        p.relief(lambda P, N: chest * 0.0028 * np.sin(P[:, 0] * 2 * math.pi / 0.040))
        ribs = np.exp(-((y - 1.62) / 0.07) ** 2) * arm * suit
        p.relief(lambda P, N: 0.004 * ribs * np.sin(P[:, 1] * 2 * math.pi / 0.030))
    # bright in front, blue at the sides and behind, as in the picture
    light = np.clip(0.35 + 0.5 * N[:, 2] + 0.35 * step(1.6, 1.95, y), 0, 1)
    col = mix(mix(lin(DEEP), lin(BLUE), step(0.05, 0.45, light + 0.25 * (fbm(P, 4) - 0.5))), lin(CYAN), step(0.55, 1.0, light))
    inner = (1 - arm) * step(0.075, 0.03, np.abs(x - 0.10 * (y < 1.3))) * step(1.32, 1.25, y) * step(0.6, 0.7, y)
    col = mix(col, lin(DEEP), np.clip(inner, 0, 1) * 0.7)
    p.rgb = mix(p.rgb, col, suit)
    if C is None:  # on land: no glass, and the whole head shows
        return S, p, None, False, {}, [0.25, 0.55, 0.75], 2.69
    return S, p, glass(ellipsoid(C, (R + 0.006,) * 3).within(cylinder(C, C + d * 0.4, port + 0.004)), 0.010 if not S.far else 0.02), True, {"shell_gloss": 0.7}, [0.25, 0.55, 0.75], 2.69


# ---- what both armours wear underneath, and their bubble ----
def undersuit(p, S, light, dark, quilt):
    """Padded cloth: stitched rolls across limbs and waist."""
    P, N = p.P, p.N
    suit = p.tag("body")
    if not S.far:
        folds(p, suit * step(2.0, 1.9, P[:, 1]) * 0.5)
        y = P[:, 1] + 0.12 * np.abs(P[:, 0]) + 0.25 * np.maximum(P[:, 2], 0) * (P[:, 1] < 1.3)
        wave = np.abs(np.sin(y * math.pi / quilt))
        p.relief(lambda P, N: suit * 0.0055 * (wave ** 0.6 - 0.6))
    c = mix(lin(dark), lin(light), np.clip(0.45 + 0.4 * N[:, 2] + 0.5 * (fbm(P, 5) - 0.5) + 0.2 * N[:, 1], 0, 1))
    p.rgb = mix(p.rgb, c, suit)


def bubble(S, C, R):
    return glass(ellipsoid(C, (R, R, R)).within(box(C + (0, 0.5 - 0.185, 0), (0.5, 0.5, 0.5))), 0.012 if not S.far else 0.025)


# ---- Plastic Aqua-Armour ----
def plastic_armour(cell, woman, land=False):
    BLUE, DARK, WHITE, GREY, GOLD = "#1d5896", "#0f2f64", "#cbd8d3", "#7fa3a8", "#d9a51f"
    S = Suit(cell, woman, 0.012)
    F, H, w = S.F, S.H, S.w
    F.cut(cylinder((0, 2.13, 0.0), (0, 2.6, 0.02), 0.125), 0.01)
    # the collar: broad, over both shoulders to a point, its lower edge a V; three ribs along it
    def low(P):
        return 1.895 + 0.42 * np.abs(P[:, 0]) / w + 0.10 * step(0, -0.1, P[:, 2])
    side = 0.385 * w + 0.012
    collar = custom(lambda P: np.maximum(np.maximum((low(P) - P[:, 1]) * 0.9, P[:, 1] - 2.18), np.abs(P[:, 0]) - side), (-side, 1.86, -0.42), (side, 2.34, 0.32))
    S.add(cone((0.20 * w, 2.085, -0.07), (0.400 * w, 2.085, -0.075), 0.085, 0.030), WHITE, HARD, 0.03, bone=TORSO, both=True)
    S.add(S.hug(collar, 0.024, 0.010), WHITE, HARD, bone=TORSO)
    for d in (0.040, 0.085):
        S.add(S.hug(Prim(lambda P, d=d: np.maximum(np.abs(low(P) + d - P[:, 1]) - 0.009, np.abs(P[:, 0]) - side), collar.lo, collar.hi), 0.034, 0.007), "#eef0df", HARD, 0.004, bone=TORSO)
    # the gold disc on the breast, a bar down its middle and a strip to the belt
    strip = box((0, 1.60, 0.15), (0.030, 0.17, 0.14))
    S.add(S.hug(strip, 0.015, 0.005), GREY, HARD, 0.002, bone=TORSO)
    q, n = S.hit((0, 1.835, 0.5), (0, 0, -1))
    n = V3(0, 0.05, 1) / np.linalg.norm((0, 0.05, 1))
    S.add(cylinder(q - n * 0.05, q + n * 0.022, 0.080, 0.008), GOLD, METAL, 0.003, bone=TORSO)
    F.cut(torus(q + n * 0.024, n, 0.060, 0.006), 0.002, "#5a3f0c", METAL)
    S.add(box(q + (0, 0, 0.008), (0.023, 0.084, 0.030), 0.006), WHITE, HARD, 0.002, bone=TORSO)
    for yy in (0.045, 0, -0.045):
        S.add(sphere(q + (0, yy, 0.037), 0.0085), "#8fe8ff", LAMP, 0.001, bone=TORSO)
    for s in (1, -1):  # pectoral pads
        S.add(S.hug(ellipsoid((s * 0.165 * w, 1.80, 0.12), (0.085 * w, 0.075, 0.12)), 0.012, 0.010), BLUE, HARD, 0.004, bone=TORSO)
    # belt of plates, and the plate below it
    S.add(S.hug(S.band(1.415, 1.505), 0.018, 0.006), WHITE, HARD, 0.003, bone=TORSO)
    for k in range(-5, 6):
        F.cut(box((0.052 * k + 0.026, 1.46, 0.0), (0.0035, 0.06, 0.5)).within(S.hug(S.band(1.40, 1.52), 0.03)), 0.001, "#3c5560", HARD)
    cod = custom(lambda P: np.maximum(np.maximum(1.275 - P[:, 1], P[:, 1] - 1.42), (np.abs(P[:, 0]) - 0.022 - 0.42 * np.clip(P[:, 1] - 1.275, 0, 1)) * 0.9), (-0.10, 1.27, 0.0), (0.10, 1.42, 0.3))
    S.add(S.hug(cod, 0.020, 0.008), GREY, HARD, 0.003, bone=TORSO)
    # thigh plates, gauntlets, boots
    tc, tx, tz = S.leg(1.02)
    S.add(S.hug(ellipsoid(tc + (0.030, 0.02, tz), (0.088, 0.175, 0.11)), 0.014, 0.010), BLUE, HARD, 0.003, bone=THIGH_R, both=True)
    S.add(S.hug(S.sleeve(0.62, 1.6), 0.008), WHITE, HARD, bone=None, both=True)
    S.add(S.hug(S.sleeve(0.58, 0.92), 0.020, 0.012), WHITE, HARD, 0.003, bone=FORE_R, both=True)
    S.add(S.hug(S.sleeve(0.55, 0.63), 0.034, 0.012), "#eef0df", HARD, 0.004, bone=FORE_R, both=True)
    S.add(S.hug(S.sleeve(0.95, 1.0), 0.022, 0.008), GREY, RUBBER, 0.002, bone=FORE_R, both=True)
    S.boots(0.560, 0.016, WHITE, HARD, "#54747e", (0.070, 0.018, "#eef0df"))
    sc, sx, sz = S.leg(0.36)
    S.add(S.hug(ellipsoid(sc + (0, 0, sz), (0.030, 0.17, 0.07)), 0.032, 0.012), "#eef0df", HARD, 0.010, bone=SHIN_R, both=True)
    kc, kx, kz = S.leg(0.74)
    S.add(S.hug(ellipsoid(kc + (0, 0, kz), (0.066, 0.080, 0.07)), 0.022, 0.012), GREY, HARD, 0.003, bone=SHIN_R, both=True)
    # the pack: a hard case with two bottles let into it
    z = S.hit((0, 1.80, -0.6), (0, 0, 1))[0][2]
    S.add(box((0, 1.79, z - 0.045), (0.150 * w, 0.200, 0.055), 0.03), WHITE, HARD, 0.006, bone=TORSO)
    for s in (1, -1):
        S.add(cone((s * 0.070 * w, 1.66, z - 0.085), (s * 0.070 * w, 1.91, z - 0.085), 0.046, 0.046), BLUE, HARD, 0.003, bone=TORSO)
        S.add(tube([(s * 0.070 * w, 1.95, z - 0.08), (s * 0.085, 2.05, z - 0.06), (s * 0.11, 2.14, z + 0.01), (s * 0.12, 2.21, -0.10)], [0.016] * 4), "#22303a", RUBBER, 0.003, bone=TORSO)
    for k in range(4):
        F.cut(box((0, 1.69 + 0.028 * k, z - 0.10), (0.018, 0.006, 0.02), 0.002), 0.001, "#22303a", HARD)
    # neck ring and bubble
    S.add(throat(2.15, 0.203), WHITE, HARD, 0.03, bone=TORSO)
    if land:  # the neck ring without the bubble on it, lower, and the bare neck out of it
        S.add(cylinder((0, 2.12, 0.0), (0, 2.205, 0.0), 0.212, 0.012, 0.192), GREY, METAL, 0.015, bone=TORSO)
        S.add(torus((0, 2.205, 0.0), (0, 1, 0), 0.170, 0.016), "#eef0df", HARD, 0.003, bone=TORSO)
        neck_seal(S, DARK, RUBBER, base=2.17)
        F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.002)
        p = F.mesh("skinned", H)
        gloves(p, S, WHITE, HARD)
        undersuit(p, S, BLUE, DARK, 0.062)
        return S, p, None, False, {}, [0.22, 0.42, 0.80], 2.69
    S.add(cylinder((0, 2.12, 0.0), (0, 2.240, 0.0), 0.212, 0.012, 0.186), GREY, METAL, 0.015, bone=TORSO)
    S.add(torus((0, 2.240, 0.0), (0, 1, 0), 0.188, 0.018), "#eef0df", HARD, 0.003, bone=HEAD)
    F.cut(cylinder((0, 2.10, 0.0), (0, 2.6, 0.02), 0.150), 0.004, "#1a2a3c", RUBBER)
    C, R = V3(0, 2.425, 0.005), 0.262
    for s in (1, -1):
        S.add(cylinder(C + (s * 0.225, -0.135, -0.03), C + (s * 0.262, -0.135, -0.03), 0.042, 0.008), WHITE, HARD, 0.003, bone=HEAD)
        S.add(tube([C + (s * 0.235, -0.15, 0.0), C + (s * 0.205, -0.180, 0.11), C + (s * 0.10, -0.185, 0.185)], [0.011, 0.009, 0.007]), "#3a4650", RUBBER, 0.004, bone=HEAD)  # microphone
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.002)
    p = F.mesh("skinned", H)
    gloves(p, S, WHITE, HARD)
    undersuit(p, S, BLUE, DARK, 0.062)
    return S, p, bubble(S, C, R), False, {"shell_gloss": 0.75, "shell_bumps": 0.25}, [0.22, 0.42, 0.80], 2.69


# ---- Ion Armour ----
def ion_armour(cell, woman, land=False):
    GOLD, LIGHT, BROWN, SILVER, BLUE, DARK = "#dca51a", "#f0c93a", "#7d5a10", "#a9bac4", "#1d5aa0", "#0f2f66"
    S = Suit(cell, woman, 0.013)
    F, H, w = S.F, S.H, S.w
    F.cut(cylinder((0, 2.13, 0.0), (0, 2.6, 0.02), 0.125), 0.01)
    # breast and back plate, two swellings across the breast, ribbed straps over the shoulders
    side = 0.300 * w + 0.01
    plate_ = custom(lambda P: np.maximum(np.maximum(1.835 - 0.10 * step(0.05, 0.25, np.abs(P[:, 0])) - P[:, 1], P[:, 1] - 2.13), np.abs(P[:, 0]) - side), (-side, 1.70, -0.42), (side, 2.13, 0.32))
    S.add(S.hug(plate_, 0.030, 0.012), GOLD, HARD, 0.004, bone=TORSO)
    q, n = S.hit((0.10 * w, 1.925, 0.5), (0, 0, -1))
    S.add(tube([(-0.205 * w, 1.945, q[2] - 0.040), (-0.10 * w, 1.925, q[2] - 0.006), (0, 1.915, q[2] - 0.004), (0.10 * w, 1.925, q[2] - 0.006), (0.205 * w, 1.945, q[2] - 0.040)],
               [0.036, 0.052, 0.034, 0.052, 0.036]), LIGHT, HARD, 0.010, bone=TORSO)
    strap = custom(lambda P: np.maximum(np.abs(P[:, 0] - 0.185 * w) - 0.060 * w, np.maximum(1.985 - P[:, 1], P[:, 1] - 2.165)), (0.10 * w, 1.97, -0.4), (0.26 * w, 2.30, 0.3))
    ribs = Prim(lambda P: np.maximum(strap(P), 0.5 * (np.abs(np.mod(P[:, 2] + 0.35 * P[:, 0] + 0.4, 0.042) - 0.021) - 0.0150)), strap.lo, strap.hi)
    S.add(S.hug(strap, 0.040, 0.010), GOLD, HARD, 0.003, bone=TORSO, both=True)
    S.add(S.hug(ribs, 0.055, 0.008), LIGHT, HARD, 0.003, bone=TORSO, both=True)
    # shoulder discs, standing out like wings
    pc = V3(0.385 * w, 2.115, -0.075)
    disc = ellipsoid(pc, (0.150, 0.062, 0.135)).turned((0, 0, 1), -6, pc)
    S.add(disc, GOLD, HARD, 0.012, bone=TORSO, both=True)
    S.add(Prim(lambda P: smax(disc(P) - 0.010, np.abs(P[:, 1] - pc[1] + 0.10 * (P[:, 0] - pc[0])) - 0.013, 0.005), disc.lo - 0.02, disc.hi + 0.02), BROWN, HARD, 0.003, bone=TORSO)
    S.add(Prim(lambda P: smax(disc(P * (-1, 1, 1)) - 0.010, np.abs(P[:, 1] - pc[1] + 0.10 * (-P[:, 0] - pc[0])) - 0.013, 0.005), disc.lo * (-1, 1, 1) - 0.32, disc.hi * (-1, 1, 1) + 0.32), BROWN, HARD, 0.003, bone=TORSO)
    # upper arms, gauntlets with silver edges, gloves
    c, ax, r = S.arm(0.33)
    S.add(S.hug(ellipsoid(c + (0.05, 0, 0.01), (0.10, 0.105, 0.085)), 0.030, 0.012), GOLD, HARD, 0.003, bone=ARM_R, both=True)
    S.add(S.hug(S.sleeve(0.93, 1.6), 0.008), GOLD, HARD, bone=None, both=True)
    S.add(S.hug(S.sleeve(0.64, 0.97), 0.030, 0.012), GOLD, HARD, 0.003, bone=FORE_R, both=True)
    S.add(S.hug(S.sleeve(0.60, 0.665), 0.040, 0.010), SILVER, METAL, 0.002, bone=FORE_R, both=True)
    S.add(S.hug(S.sleeve(0.945, 0.985), 0.038, 0.008), SILVER, METAL, 0.002, bone=FORE_R, both=True)
    # the port in the breast, ribs of the belly, belt with slots and a knob, stacked plates below
    q, n = S.hit((0, 1.80, 0.5), (0, 0, -1))
    S.add(box(q + (0, 0, 0.002), (0.052, 0.050, 0.026), 0.010), GOLD, HARD, 0.004, bone=TORSO)
    F.cut(box(q + (0, 0, 0.030), (0.034, 0.033, 0.014), 0.008), 0.002, "#2a2410", HARD)
    S.add(box(q + (0, 0, 0.018), (0.032, 0.031, 0.006), 0.006), "#4fc8ff", LAMP, 0.001, bone=TORSO)
    for yy in (1.565, 1.615, 1.665):
        S.add(S.hug(S.band(yy, yy + 0.034), 0.014, 0.010), "#244f86", RUBBER, 0.003, bone=None)
    S.add(S.hug(S.band(1.425, 1.530), 0.032, 0.012), GOLD, HARD, 0.003, bone=TORSO)
    front = S.hit((0, 1.49, 0.5), (0, 0, -1))[0][2]
    S.add(box((0, 1.480, front - 0.02), (0.098, 0.047, 0.035), 0.010), LIGHT, HARD, 0.004, bone=TORSO)
    for k in range(-2, 3):
        F.cut(box((0.034 * k, 1.482, front + 0.014), (0.009, 0.026, 0.012), 0.003), 0.001, "#241a06", HARD)
    q, n = S.hit((-0.165 * w, 1.485, 0.5), (0, 0, -1))
    n = V3(-0.35, 0, 1) / np.linalg.norm((0.35, 0, 1))
    S.add(cylinder(q - n * 0.03, q + n * 0.030, 0.047, 0.008), LIGHT, HARD, 0.002, bone=TORSO)
    F.cut(box(q + n * 0.032, (0.008, 0.05, 0.008)).turned(n, 45, q + n * 0.032), 0.001, "#241a06", HARD)
    for k in range(3):
        y0, half = 1.395 - 0.044 * k, 0.098 - 0.026 * k
        lap = custom(lambda P, y0=y0, half=half: np.maximum(np.abs(P[:, 1] - y0) - 0.023, np.abs(P[:, 0]) - half), (-half, y0 - 0.03, 0.0), (half, y0 + 0.03, 0.3))
        S.add(S.hug(lap, 0.034 - 0.005 * k, 0.010), GOLD, HARD, 0.002, bone=TORSO)
    # thighs: big egg-shaped shields with a raised middle
    tc, tx, tz = S.leg(1.06)
    egg = ellipsoid(tc + (0.036, 0.0, tz * 0.8), (0.125, 0.205, 0.150))
    S.add(S.hug(egg, 0.030, 0.014), GOLD, HARD, 0.003, bone=THIGH_R, both=True)
    egg2 = ellipsoid(tc + (0.036, 0.0, tz * 0.8), (0.092, 0.160, 0.145))
    S.add(S.hug(egg2, 0.046, 0.016), LIGHT, HARD, 0.004, bone=THIGH_R, both=True)
    q, n = S.hit(tc + (0.05, 0.115, 0.5), (0, 0, -1))
    S.add(sphere(q, 0.011), BROWN, METAL, 0.001, bone=THIGH_R, both=True)
    # knees: a ball in front and a hinge on the outside
    kc, kx, kz = S.leg(0.745)
    S.add(sphere(kc + (0, 0, kz - 0.012), 0.056), LIGHT, HARD, 0.006, bone=SHIN_R, both=True)
    S.add(cylinder(kc + (kx - 0.03, 0, 0), kc + (kx + 0.020, 0, 0), 0.052, 0.010), GOLD, HARD, 0.004, bone=SHIN_R, both=True)
    S.add(cylinder(kc + (kx, 0, 0), kc + (kx + 0.027, 0, 0), 0.026, 0.004), BROWN, METAL, 0.002, bone=SHIN_R, both=True)
    # greaves and boots
    S.boots(0.600, 0.020, GOLD, HARD, BROWN, (0.055, 0.014, SILVER))
    sc, sx, sz = S.leg(0.38)
    S.add(S.hug(ellipsoid(sc + (0.0, 0, sz), (0.056, 0.185, 0.085)), 0.044, 0.014), LIGHT, HARD, 0.005, bone=SHIN_R, both=True)
    S.add(S.hug(S.band(0.135, 0.175, True), 0.034, 0.010), SILVER, METAL, 0.003, bone=SHIN_R, both=True)
    S.add(S.hug(box(sc + (-sx, -0.01, 0.0), (0.05, 0.17, 0.018)), 0.030, 0.006), SILVER, METAL, 0.002, bone=SHIN_R, both=True)
    # the drive on the back: a case with two round intakes and nozzles
    z = S.hit((0, 1.85, -0.6), (0, 0, 1))[0][2]
    S.add(box((0, 1.83, z - 0.050), (0.175 * w, 0.195, 0.065), 0.035), GOLD, HARD, 0.008, bone=TORSO)
    for s in (1, -1):
        q = V3(s * 0.085 * w, 1.90, z - 0.105)
        S.add(cylinder(q, q - (0, 0, 0.030), 0.062, 0.008), SILVER, METAL, 0.003, bone=TORSO)
        F.cut(cylinder(q - (0, 0, 0.016), q - (0, 0, 0.05), 0.048), 0.001, "#15130c", METAL)
        for a in (0, 60, 120):
            S.add(box(q - (0, 0, 0.020), (0.052, 0.0065, 0.006), 0.002).turned((0, 0, 1), a, q), BROWN, METAL, 0.001, bone=TORSO)
        S.add(cylinder((s * 0.085 * w, 1.60, z - 0.065), (s * 0.085 * w, 1.70, z - 0.065), 0.050, 0.006, 0.034), SILVER, METAL, 0.004, bone=TORSO)
        F.cut(cylinder((s * 0.085 * w, 1.55, z - 0.065), (s * 0.085 * w, 1.64, z - 0.065), 0.038), 0.001, "#15130c", METAL)
    S.add(throat(2.12, 0.213), GOLD, HARD, 0.03, bone=TORSO)
    # collar, and the helmet: a bubble held by a gold shell behind and a rail over the top
    if land:  # the collar without the bubble and its hood: the gold rises round the bare neck, as in the picture
        S.add(cylinder((0, 2.09, 0.0), (0, 2.205, 0.0), 0.222, 0.014, 0.194), SILVER, METAL, 0.015, bone=TORSO)
        S.add(torus((0, 2.205, 0.0), (0, 1, 0), 0.172, 0.018), GOLD, HARD, 0.003, bone=TORSO)
        neck_seal(S, DARK, RUBBER, base=2.17)
        F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.002)
        p = F.mesh("skinned", H)
        gloves(p, S, GOLD, HARD)
        undersuit(p, S, BLUE, DARK, 0.050)
        return S, p, None, False, {"lamp_color": [0.15, 0.60, 1.0], "lamp_power": 1.0}, [0.25, 0.60, 0.85], 2.70
    S.add(cylinder((0, 2.09, 0.0), (0, 2.240, 0.0), 0.222, 0.014, 0.188), SILVER, METAL, 0.015, bone=TORSO)
    S.add(torus((0, 2.240, 0.0), (0, 1, 0), 0.190, 0.019), GOLD, HARD, 0.003, bone=HEAD)
    F.cut(cylinder((0, 2.10, 0.0), (0, 2.6, 0.02), 0.150), 0.004, "#1a2a3c", RUBBER)
    C, R = V3(0, 2.425, 0.005), 0.258
    hood = ellipsoid(C, (R + 0.010,) * 3).cut_by(ellipsoid(C, (R - 0.012,) * 3))
    edge = custom(lambda P: 0.8 * np.minimum(P[:, 2] + 0.075 - 0.55 * np.clip(C[1] - 0.06 - P[:, 1], 0, 1), np.where(np.abs(P[:, 0]) < 0.2, 9.0, 9.0)), (-0.3, 2.22, -0.3), (0.3, 2.75, 0.1))
    cover = Prim(lambda P: smax(smax(hood(P), edge(P), 0.004), 2.225 - P[:, 1], 0.004), hood.lo, hood.hi)
    S.add(cover, GOLD, HARD, 0.003, bone=HEAD)
    rim = Prim(lambda P: smax(hood(P) - 0.008, np.abs(edge(P)) - 0.010, 0.004), hood.lo - 0.02, hood.hi + 0.02)
    S.add(Prim(lambda P: smax(rim(P), 2.225 - P[:, 1], 0.003), rim.lo, rim.hi), SILVER, METAL, 0.002, bone=HEAD)
    for s in (1, -1):
        S.add(cylinder(C + (s * 0.225, -0.085, -0.07), C + (s * 0.290, -0.085, -0.07), 0.046, 0.010), LIGHT, HARD, 0.003, bone=HEAD)
        S.add(sphere(C + (s * 0.290, -0.085, -0.07), 0.015), "#c0552a", HARD, 0.001, bone=HEAD)
        S.add(sphere(C + (s * 0.16, -0.188, 0.118), 0.014), "#c0552a", HARD, 0.001, bone=HEAD)
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.002)
    p = F.mesh("skinned", H)
    gloves(p, S, GOLD, HARD)
    undersuit(p, S, BLUE, DARK, 0.050)
    return S, p, bubble(S, C, R), False, {"shell_gloss": 0.85, "shell_bumps": 0.2, "lamp_color": [0.15, 0.60, 1.0], "lamp_power": 1.0}, [0.25, 0.60, 0.85], 2.70


BUILD = {"0": diving_suit, "1": plastic_armour, "2": ion_armour}


def build_with(cell, armour, woman, land=False):
    S, p, pane, front_only, uniforms, tint, height = BUILD[armour](cell, woman, land)
    H = S.H
    heads = head(H, S.far, front_only)
    p.shade(heads, reach=0.35)
    for h in heads:
        h.shade([p] + [o for o in heads if o is not h], reach=0.12)
    finish(S, p)
    body = join("skinned", [p] + heads)
    m = H.meta(height=height, hold=[0.17, 1.50, 0.40], two_legs=True, shell_tint=tint,
               uniforms=dict({"gloss": 0.12, "pore_depth": 0.03, "pore_size": 0.007, "skin_glow": 0.05}, **uniforms))
    k = H.tall
    for q in (body, pane) if pane else (body,):
        q.P = q.P * k
    for key in ("shoulder", "elbow", "palm", "hip", "knee", "neck", "hold"):
        m[key] = [v * k for v in m[key]]
    m["height"] *= k
    return ([body, pane] if pane else [body]), m


def build_rude_hands(cell, armour, woman, land=False, past=0.010, overlap=0.003):
    """The suit with the rude hands; of it only the hands, from just past the wrist, each a piece of its own
    (rude_hand_r, rude_hand_l), in the same place as the hands of build_with(). meta: wrist (right; `past` the wrist,
    beyond the cuffs and rings of the suits), the arm's axis there (toward the finger tips) and hide: the body hides what
    lies beyond that place along the axis, less far than hide[0] and nearer the axis than hide[1] (the hand reaches 0.20
    from it, the thigh comes no nearer than 0.28); the hand piece starts `overlap` before it."""
    global RUDE
    RUDE = True
    try:
        S, p, *_ = BUILD[armour](cell, woman, land)
    finally:
        RUDE = False
    H = S.H
    finish(S, p)
    sh = H.J["shoulder"]
    ax = (H.J["wrist"] - sh) / np.linalg.norm(H.J["wrist"] - sh)
    wr = H.J["wrist"] + ax * past
    pieces = []
    for side, slot in ((1, "rude_hand_r"), (-1, "rude_hand_l")):
        m = V3(side, 1, 1)
        u = (p.P - wr * m) @ (ax * m)
        fore = p.W[:, FORE_R if side > 0 else FORE_L] > 0.5
        keep = (u > -overlap) & (np.linalg.norm(p.P - wr * m, axis=1) < 0.36) & fore
        tri = p.T[keep[p.T].all(1)]
        idx = np.unique(tri)
        back = -np.ones(len(p.P), int)
        back[idx] = np.arange(len(idx))
        h = Piece(slot, p.P[idx], back[tri], p.h)
        h.rgb, h.mats, h.W = p.rgb[idx], p.mats[idx], p.W[idx]
        h.shade(reach=0.12)
        pieces.append(h)
    k = H.tall
    for h in pieces:
        h.P = h.P * k
    return pieces, {"height": 2.69 * k, "wrist": [float(v) * k for v in wr], "axis": [float(v) for v in ax], "hide": [0.40 * k, 0.24 * k]}
