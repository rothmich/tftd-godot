# The Coelacanth SWS after its painting and battle sprites: a yellow bumper with two square headlights, behind it a huge
# black lens in a grey ring, a short yellow barrel of a hull with a round grille at the back, and one fat ribbed roller
# with a perforated hub on each side. The gun is a small box on top, right above the lens; it is the right arm of the rig
# and turns about the shoulder.
from creature_lib import *

CELL = 0.0098
YELLOW, STEEL, DARK, RUBBERY, HOSE = "#eba72b", "#8d9ca2", "#23292c", "#303c43", "#bd5824"
AXLE, RAD = V3(0, 0.50, -0.14), 0.49   # the rollers
BODY_Y, BODY_R = 0.66, 0.43           # the barrel of the hull


def around(P, c):
    """Angle and radius about an axle along x."""
    return np.arctan2(P[:, 1] - c[1], P[:, 2] - c[2]), np.hypot(P[:, 1] - c[1], P[:, 2] - c[2])


def finish(p, others=(), rust=0.25):
    p.shade(others, reach=0.6)
    P, N = p.P, p.N
    k = p.curvature(1)
    yellow = step(0.16, 0.05, np.abs(p.rgb - lin(YELLOW)).max(1))
    c = p.rgb * (0.82 + 0.36 * fbm(P, 4, 4, 2))[:, None]
    chips = step(0.25, 0.55, k) * step(0.45, 0.62, fbm(P, 18, 3, 4)) * (p.mat(HARD) + p.mat(METAL) * 0.5)
    c = mix(c, lin("#8c8f8a"), chips * 0.8)
    grime = step(0.75, 0.35, p.ao) * 0.65 + step(0.45, 0.02, P[:, 1]) * 0.35 * step(0.35, 0.65, fbm(P, 6, 4, 11))
    c = mix(c, lin("#1c1a15"), np.clip(grime, 0, 0.85) * (1 - p.mat(LAMP)) * (1 - p.mat(GLASS)))
    streak = step(0.58, 0.75, fbm(P * (1, 0.15, 1), 22, 3, 7)) * step(0.2, 0.9, fbm(P, 3, 2, 5)) * rust
    c = mix(c, lin("#7a3d14"), streak * yellow)
    port = (np.hypot(P[:, 1] - 0.27, P[:, 2] - 0.455) < 0.098) & (np.abs(P[:, 0]) > 0.72) & (p.slot == "torso")
    c[port] = lin("#0a1830")
    p.mats[port] = np.eye(9)[GLASS]
    p.rgb = np.clip(c * (1 + 0.35 * np.clip(k, 0, 1))[:, None], 0, 1)
    return p


def hull(cell):
    F = Field((-0.92, -0.02, -0.90), (0.92, 1.30, 0.95), cell)
    # the bumper: a thick blade across the whole width, higher at the headlights, scooped out under the lens
    blade = box((0, 0.30, 0.66), (0.80, 0.135, 0.16), 0.045)
    F.add(blade, 0.0, YELLOW, HARD)
    F.add(box((0, 0.175, 0.70), (0.84, 0.045, 0.16), 0.03), 0.03, YELLOW, HARD)
    F.add(box((0.575, 0.40, 0.64), (0.225, 0.165, 0.19), 0.05), 0.04, YELLOW, HARD, both=True)
    F.cut(cylinder((0, BODY_Y, 0.30), (0, BODY_Y, 0.95), 0.50, 0.0, 0.44), 0.03, YELLOW, HARD)
    F.cut(box((0.575, 0.415, 0.86), (0.135, 0.105, 0.07), 0.03), 0.008, "#14181a", METAL, both=True)
    F.add(box((0.575, 0.415, 0.785), (0.132, 0.102, 0.02), 0.02), 0.0, "#10151a", METAL, both=True)
    F.add(ellipsoid((0.575, 0.415, 0.790), (0.100, 0.088, 0.046)), 0.0, "#f2f6f2", LAMP, both=True)
    for x in (0.30, 0.755):
        F.add(sphere((x, 0.205, 0.855), 0.016), 0.004, "#8a8f8c", METAL, both=True)
    # the barrel along z, its ring and the lens
    F.add(cylinder((0, BODY_Y, -0.62), (0, BODY_Y, 0.36), BODY_R, 0.05), 0.0, YELLOW, HARD)
    for z in (-0.30, 0.06):
        F.add(torus((0, BODY_Y, z), (0, 0, 1), BODY_R, 0.020), 0.006, YELLOW, HARD)
    F.add(box((0, 0.36, -0.10), (0.36, 0.17, 0.52), 0.05), 0.02, DARK, METAL)
    F.add(cylinder((0, BODY_Y, 0.30), (0, BODY_Y, 0.50), 0.455, 0.035, 0.425), 0.0, STEEL, METAL)
    F.add(torus((0, BODY_Y, 0.50), (0, 0, 1), 0.385, 0.048), 0.01, STEEL, METAL)
    F.cut(cylinder((0, BODY_Y, 0.40), (0, BODY_Y, 0.70), 0.345), 0.01, DARK, METAL)
    F.add(torus((0, BODY_Y, 0.475), (0, 0, 1), 0.325, 0.020), 0.0, "#c07a10", METAL)
    F.add(ellipsoid((0, BODY_Y, 0.38), (0.325, 0.325, 0.185)), 0.0, "#030508", GLASS)
    # slots beside the gun, as on the painting, and bolts on the ring
    for sgn in (-1, 1):
        for i in range(3):
            a = math.radians(38 + i * 9)
            c = V3(sgn * math.sin(a) * BODY_R, BODY_Y + math.cos(a) * BODY_R, 0.17)
            F.cut(box(c, (0.014, 0.045, 0.075), 0.006).turned((0, 0, 1), -sgn * math.degrees(a), c), 0.003, "#0a0a0a", METAL)
    for i in range(16):
        a = (i + 0.5) / 16 * math.tau
        F.add(sphere((math.cos(a) * 0.437, BODY_Y + math.sin(a) * 0.437, 0.455), 0.016), 0.003, "#aab4b6", METAL)
    # the grille at the back
    F.add(torus((0, BODY_Y - 0.02, -0.62), (0, 0, 1), 0.325, 0.045), 0.015, STEEL, METAL)
    F.cut(cylinder((0, BODY_Y - 0.02, -0.80), (0, BODY_Y - 0.02, -0.55), 0.285), 0.004, "#060809", METAL)
    for i in range(-4, 5):
        x = i * 0.060
        h = math.sqrt(0.295 ** 2 - x * x)
        F.add(box((x, BODY_Y - 0.02, -0.605), (0.014, h, 0.022), 0.006), 0.0, "#93a0a4", METAL)
    # struts from the hull to the bumper
    F.add(box((0.40, 0.33, 0.42), (0.055, 0.075, 0.22), 0.02), 0.0, DARK, METAL, both=True)
    # round port low on each side, between roller and bumper, with its ring
    F.add(cylinder((0.50, 0.27, 0.455), (0.80, 0.27, 0.455), 0.150, 0.025), 0.0, STEEL, METAL, both=True)
    F.cut(cylinder((0.77, 0.27, 0.455), (0.95, 0.27, 0.455), 0.105), 0.006, "#0b1a2c", METAL, both=True)
    F.add(ellipsoid((0.765, 0.27, 0.455), (0.022, 0.100, 0.100)), 0.0, "#0a1830", GLASS, both=True)
    # the axles
    F.add(cylinder((0.30, AXLE[1], AXLE[2]), (0.60, AXLE[1], AXLE[2]), 0.13, 0.01), 0.0, DARK, METAL, both=True)
    # Protective pressure collar, brass locks and fluted wheel guards.
    for i in range(12):
        a=math.tau*(i+.5)/12
        x,y=.396*math.cos(a),BODY_Y+.396*math.sin(a)
        F.add(cylinder((x,y,.51),(x,y,.56),.023,.005),0,DARK,METAL)
        F.add(sphere((x,y,.561),.013),0,STEEL,METAL)
    for side in (-1,1):
        x=.594*side
        F.add(box((x,1.008,-.145),(.176,.056,.30),.052),0,YELLOW,HARD)
        F.add(box((x,1.055,-.126),(.123,.023,.17),.016),0,DARK,METAL)
        for j in range(6):
            F.add(box((x,1.082,-.266+j*.056),(.105,.012,.012),.005),0,STEEL,METAL)
        for z in [-.366,.093]:
            F.add(box((x,1.065,z),(.148,.012,.021),.005),0,"#ebe5c9",HARD)
        F.add(tube([(side*.33,.82,-.54),(side*.42,1.03,-.45),(x,1.032,-.41)],[.033]*3),.004,DARK,RUBBER)
        F.add(cylinder((x,.226,.863),(x,.226,.90),.046,.006),0,STEEL,METAL)
    # Tow sockets and replaceable front skid plates.
    for i in range(-3,4):
        F.add(box((i*.115,.205,.866),(.052,.049,.019),.009),0,DARK,METAL)
    # Hydraulic lines are fixed to the chassis and clear the rotating hubs.
    for s in [-1,1]:
        x1=.765
        X=lambda x,y,z: V3(s*x,AXLE[1]+y,AXLE[2]+z)
        F.add(tube([X(x1 + 0.02, -0.445, -0.02), X(x1 + 0.085, -0.425, 0.14), X(x1 + 0.095, -0.31, 0.32), X(x1 + 0.085, -0.10, 0.455), X(x1 + 0.02, 0.02, 0.50), X(x1 - 0.12, 0.03, 0.50)],
                    [0.026] * 6), 0.006, HOSE, RUBBER)
        F.add(cylinder(X(x1 - 0.06, -0.445, -0.02), X(x1 + 0.05, -0.445, -0.02), 0.038, 0.006), 0.004, STEEL, METAL)
    return F.mesh("torso")


def roller(cell, side):
    """One drum with slanting ribs and its studded, perforated hub; the hose in front of it."""
    s = 1 if side == "right" else -1
    x0, x1 = 0.455, 0.745
    xm, hw = (x0 + x1) / 2, (x1 - x0) / 2

    def tread(P):
        P = P * (s, 1, 1)
        a, r = around(P, AXLE)
        edge = np.abs(P[:, 0] - xm)
        crown = RAD - 0.030 * step(hw * 0.45, hw, edge)
        n = 22
        ph = (a / math.tau * n + (P[:, 0] - xm) / hw * 0.55) % 1.0
        rib = step(0.10, 0.20, ph) * step(0.74, 0.64, ph)
        d = np.maximum(r - (crown - 0.040 + 0.040 * rib), edge - hw)
        return np.maximum(d, (0.30 - r) * 1.0) * 0.8
    lo, hi = (x0 - 0.02, AXLE[1] - RAD - 0.02, AXLE[2] - RAD - 0.02), (0.96, AXLE[1] + RAD + 0.02, 0.62)
    if s < 0:
        lo, hi = (-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])
    F = Field(np.array(lo) - 0.02, np.array(hi) + 0.02, cell)
    X = lambda x, y=0.0, z=0.0: V3(s * x, AXLE[1] + y, AXLE[2] + z)
    F.add(custom(tread, (s * xm - hw, AXLE[1] - RAD, AXLE[2] - RAD), (s * xm + hw, AXLE[1] + RAD, AXLE[2] + RAD)), 0.0, RUBBERY, RUBBER)
    F.add(cylinder(X(x0 + 0.03), X(x1 - 0.02), 0.40, 0.01), 0.0, DARK, METAL)
    # hub: a stepped dome with a ring of holes and a ring of studs
    F.add(cylinder(X(x1 - 0.05), X(x1 + 0.045), 0.425, 0.018, 0.405), 0.004, STEEL, METAL)
    F.add(cylinder(X(x1), X(x1 + 0.095), 0.315, 0.022, 0.285), 0.004, "#8d9a9d", METAL)
    F.cut(cylinder(X(x1 + 0.065), X(x1 + 0.2), 0.215, 0.0, 0.235), 0.008, DARK, METAL)
    F.add(cylinder(X(x1), X(x1 + 0.105), 0.135, 0.022, 0.105), 0.006, STEEL, METAL)
    F.add(cylinder(X(x1 + 0.09), X(x1 + 0.135), 0.060, 0.012), 0.004, "#aeb8ba", METAL)
    for i in range(12):
        a = i / 12 * math.tau
        u = V3(0, math.sin(a), math.cos(a))
        F.cut(cylinder(X(x1 + 0.03) + u * 0.362, X(x1 + 0.12) + u * 0.362, 0.027), 0.003, "#07090a", METAL)
        b = a + math.tau / 24
        F.add(sphere(X(x1 + 0.047) + V3(0, math.sin(b), math.cos(b)) * 0.362, 0.016), 0.003, "#c3cbcc", METAL)
    for i in range(8):
        a = i / 8 * math.tau
        F.add(sphere(X(x1 + 0.096) + V3(0, math.sin(a), math.cos(a)) * 0.262, 0.014), 0.003, "#c3cbcc", METAL)
    # Two contrasting timing marks so that the rotating hub reads at map scale.
    F.add(box(X(x1+.094,.224,0),(.014,.080,.034),.009),0,YELLOW,HARD)
    F.add(box(X(x1+.094,-.224,0),(.014,.080,.022),.006),0,"#eee6c9",HARD)
    return F.mesh(side + "_leg")


TURRET = V3(0, BODY_Y + BODY_R - 0.02, 0.06)



def gun(cell, jet):
    y=TURRET[1]
    f=Field((-.57,y-.16,-.56),(.57,y+.54,1.28),cell)
    def block(x,h,z,a,b,c,col,mat=HARD,r=.02):
        f.add(box((x,y+h,z),(a,b,c),r),0,col,mat)
    def barrel(x,h,start,end,r,col,mat=METAL):
        f.add(cylinder((x,y+h,start),(x,y+h,end),r,.007),0,col,mat)
    for h,r,col in [(-.06,.315,DARK),(.006,.29,STEEL),(.046,.26,DARK)]:
        f.add(cylinder((0,y+h,-.035),(0,y+h+.073,-.035),r,.014),0,col,METAL)
    block(0,.174,-.051,.29,.137,.328,YELLOW,r=.066)
    block(0,.207,-.342,.22,.083,.052,DARK,METAL)
    for x in [-.146,0,.146]:block(x,.214,-.4,.046,.027,.011,"#ff5734",LAMP,r=.009)
    if jet:
        for side in [-1,1]:
            x=side*.231
            block(x,.23,.03,.208,.18,.398,STEEL,METAL,.056)
            block(x,.23,.02,.215,.188,.277,YELLOW,r=.049)
            for z in [-.205,.221]:
                block(x,.23,z,.224,.195,.022,DARK,METAL,.012)
            block(x,.23,.425,.193,.164,.021,DARK,METAL)
            for dx in [-.086,.086]:
                for dh in [-.077,.077]:
                    barrel(x+dx,.23+dh,.418,.48,.079,STEEL)
                    barrel(x+dx,.23+dh,.47,.49,.061,"#101a23")
                    f.add(ellipsoid((x+dx,y+.23+dh,.488),(.044,.044,.064)),0,"#c35029",HARD)
    else:
        # Recoil sleeve and stepped, bored muzzle.
        for z,z2,r,col in [(.16,.475,.14,DARK),(.3,.58,.111,STEEL),(.54,1.07,.075,"#394d55"),(.99,1.182,.102,DARK),(1.154,1.21,.108,STEEL)]:
            barrel(0,.207,z,z2,r,col)
        for z in [.31,.368,.426,.484,.542,.85,.925]:
            barrel(0,.207,z,z+.028,.133 if z<.6 else .087,YELLOW if z>.6 else DARK)
        f.cut(cylinder((0,y+.207,1.0),(0,y+.207,1.26),.063),0,"#070e15",METAL)
        for side in [-1,1]:
            x=side*.237
            block(x,.22,.037,.092,.12,.248,STEEL,METAL,.033)
            block(x,.21,.016,.102,.105,.192,YELLOW,r=.028)
            for z in [-.092,-.029,.034,.097]:
                block(side*.341,.218,z,.008,.057,.014,DARK,METAL,.005)
    block(0,.392,-.062,.12,.071,.152,DARK,METAL,.031)
    barrel(0,.393,.061,.124,.067,STEEL)
    barrel(0,.393,.12,.137,.05,"#41ebee",LAMP)
    return f.mesh("right_arm")


def build_variant(cell,jet):
    h,r,l,g=hull(cell),roller(cell,"right"),roller(cell,"left"),gun(cell,jet)
    for p,others in [(h,(r,l,g)),(r,(h,)),(l,(h,)),(g,(h,))]:finish(p,others,.17)
    # Fit the two by two bay in world units. Both wheel axes and the
    # turret socket stay aligned with the corresponding rig pivots.
    h.P *= (1.88,1.60,1.82)
    for wheel in (r,l):
        wheel.P -= AXLE
        wheel.P *= (1.88,1.60,1.60)
        wheel.P += AXLE*(1.88,1.60,1.82)
    t=list(map(float,TURRET*(1.88,1.60,1.82)))
    g.P[:] = (g.P-TURRET)*(1.69,1.0,1.57)+t
    return [h,r,l,g], {"height":2.18,"shoulder":t,"elbow":[0,t[1]+.21,.49],"palm":[0,t[1]+.21,.80],
        "hip":[1.128,.80,-.2548],"hold":[0,t[1]+.21,.895 if jet else 1.931],"has_neck":False,
        "uniforms":{"shell_gloss":.64,"shell_bumps":.24,"lamp_color":[.79,.95,1.],"lamp_power":.82,"rim_strength":.06}}

def build(cell):
    return build_variant(cell,False)
