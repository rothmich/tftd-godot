"""Barracuda interceptor, UP004. Metres, bow +Y. All lateral details reflect across x=0."""
from math import cos, sin, pi, sqrt
from craft_kit import section, ring_materials, ramp

NAME = "BARRACUDA"


def paint(k):
    for name, rgb, metal, rough in [
        ("hull", (30, 82, 88), .60, .32), ("deck", (45, 104, 111), .62, .32),
        ("plate", (39, 92, 98), .55, .36), ("edge", (76, 137, 141), .68, .29),
        ("keel", (21, 54, 63), .48, .39), ("liner", (15, 33, 39), .52, .38),
        ("void", (5, 15, 20), .20, .52), ("glass", (12, 38, 51), .46, .105),
        ("titanium", (93, 116, 119), .75, .29), ("gold", (215, 152, 40), .38, .38)]:
        k.material(name, rgb, metal, rough)
    for name, rgb, strength in [("amber", (255, 108, 8), .92), ("lemon", (255, 204, 43), 1.25),
                                ("lime", (89, 244, 39), .96), ("drive", (43, 214, 160), .72)]:
        k.material(name, rgb, .12, .29, strength)


def station(y):
    # Width, deck, keel. The broad nose sweeps up to meet the lower emitter.
    w = 1.17 + .61*ramp(y, -3.1, -.45, 0, 1) - .51*ramp(y, .9, 5.65, 0, 1)
    w *= sqrt(max(.006, 1 - (max(0, y-5.6)/1.41)**2))
    top = 1.93 - .69*ramp(y, .5, 7.2, 0, 1)
    low = .04 + .58*ramp(y, 1.0, 7, 0, 1) + .29*ramp(y, -5, -6.98, 0, 1)
    return w, top, low


def pressure_hull(k):
    def ring(y):
        w, z, b = station(y)
        shape = [(0,1),(.57,1),(.68,.98),(.91,.81),(.985,.70),(1,.66),
                 (1,.60),(.977,.575),(.977,.52),(1,.5),(.97,.37),(.73,.12),(.52,.025),(.36,0),(0,0)]
        return section([(w*x,b+(z-b)*t) for x,t in shape],y)
    mats = ["deck","deck","plate","hull","edge","hull","liner","void","liner","hull","hull","keel","liner","keel"]
    ys = [-6.94 + i*13.14/76 for i in range(77)] + [6.36,6.48,6.59,6.7,6.8,6.88,6.94,6.98,7]
    for start, end, glow in [(0,-10,False),(-10,None,True)]:
        part = ys[start:end]
        if not glow:
            part.append(ys[-10])
        colors = mats if not glow else mats[:6]+["liner","amber","amber","lemon","lemon","amber","liner","keel"]
        k.loft([ring(y) for y in part], ring_mats=ring_materials(colors), name="Chine",
               cap0=not glow, cap1=False, cap_mat="keel", sharp=36)
    # Close the bow horizontally, carrying the emitter across the centreline.
    face = ring(7)
    for j in range(14):
        a,b=face[j],face[j+1]
        quad=[a,(-a.x,7,a.z),(-b.x,7,b.z),b]
        k.mesh("Bow",list(dict.fromkeys(tuple(v) for v in quad)),
               [tuple(reversed(range(3 if j in (0,13) else 4)))],colors[j],flat=True)
    # Inset sonar and its retaining bezel, normal to the sloping foredeck.
    with k.at(0,5.13,station(5.13)[1],pitch=-7.7):
        for r,z,m in [(.405,.036,"liner"),(.36,.057,"edge"),(.315,.069,"void")]:
            k.cyl((0,0,-.05),(0,0,z),r,m,segs=40)
        k.ball(0,0,.058,.27,"glass",scale=(1,1,.34),segs=32)
    # Twin longitudinal runners, inspection covers and flood ports under the spine.
    k.boxc(.63,-2.5,.1,.21,6.96,.24,"keel",bevel=.09,segments=3,mirror=True)
    for y in (-4.88,-2.81,-.74):
        k.boxc(0,y,.05,.98,1.89,.15,"liner",bevel=.07,segments=3)
        k.boxc(0,y,.016,.88,1.78,.117,"plate",bevel=.045,segments=2)
        for j in range(4):
            k.boxc(0,y-.6+.15*j,-.043,.52,.064,.016,"void")
    for y in (1.7,3.82):
        w,z,b=station(y)
        with k.at(w*.79,y,z-.12*(z-b),yaw=8,pitch=-6,roll=33):
            k.boxc(0,0,0,.31,.8,.086,"liner",.04,True,segments=3)
            for i in range(5):
                k.boxc(0,-.29+.145*i,.044,.25,.045,.047,"edge",.015,True)


def cockpit(k):
    # Each laminated canopy is a continuous set of closed sections. The arch and
    # gasket share the glass profile, so they stay seated on the sloping deck.
    for mid, height in ((3.39,.46),(1.26,.54)):
        def hood(t, extra=0):
            y=mid+.99*t
            z=station(y)[1]-.045
            a=sqrt(max(.001,1-t*t))*(1+.14*t)
            pts=[((.542*a+extra)*sin(j*pi/28),z+(height*a+extra)*cos(j*pi/28)) for j in range(15)]
            return section(pts+[(0,z-.08)],y)
        for size, lift, mat in [(.671,.076,"edge"),(.618,.102,"liner")]:
            rings=[]
            for i in range(-24,25):
                t=i/24
                y=mid+1.055*t
                w=size*sqrt(max(.001,1-t*t))*(1+.14*t)
                z=station(y)[1]
                rings.append(section([(0,z+lift),(w*.87,z+lift*.85),(w,z+.01),(w,z-.12),(0,z-.12)],y))
            k.loft(rings,mat,name="Coaming")
        k.loft([hood(i/32) for i in range(-32,33)],"glass",name="Canopy")
        for t in (-.54,.64):
            k.loft([hood(t-.023,.013),hood(t+.023,.013)],"liner",name="Arch")
        for y in (mid-.53,mid+.43):
            k.boxc(.673,y,station(y)[1]-.005,.11,.26,.082,"titanium",.035,True,segments=3)


def machinery(k):
    # Two rounded nacelles, with a recessed central channel and replaceable covers.
    for y0,y1 in [(-6.91,-4.81),(-4.775,-2.84),(-2.805,-.21)]:
        def shell(y,inset):
            f=ramp(y,-2.15,-.21,0,1)
            outer=2.19-.62*f-inset
            top=2.68-.82*f-inset
            bottom=1.31-.21*f
            outline=[(.09,top-.18),(.21,top-.035),(.34,top),(outer-.51,top),
                     (outer-.26,top-.045),(outer-.09,top-.16),(outer,top-.34),
                     (outer,bottom+.24),(outer-.09,bottom+.075),(outer-.27,bottom),(.09,bottom)]
            return [(x,y,z) for x,z in outline]
        seq=[(y0,.046),(y0+.06,0)]+[(y0+(y1-y0)*i/14,0) for i in range(1,14)]+[(y1-.06,0),(y1,.046)]
        k.loft([shell(y,b) for y,b in seq],"hull",mirror=True,name="Nacelle",sharp=38,
               ring_mats=["liner","edge","deck","plate","plate","hull","hull","hull","keel","keel","liner"])
    k.boxc(0,-4.36,2.025,.45,5.06,.84,"liner",.12,segments=3)
    for y in (-4.793,-2.823):
        k.boxc(0,y,1.98,4.21,.14,1.28,"liner",.068,segments=2)
    for y in (-5.99,-3.84):
        k.boxc(.993,y,2.665,1.15,1.27,.07,"liner",.034,True,segments=3)
        k.boxc(.993,y,2.691,1.074,1.2,.036,"plate",.016,True)
        for i in range(6):
            k.boxc(.993,y-.4+.154*i,2.714,.76,.081,.022,"void",.009,True)
        k.boxc(2.178,y,1.99,.055,1.31,.54,"liner",.024,True)
        k.boxc(2.2,y,1.99,.039,1.22,.45,"plate",.019,True)
        for i in range(3):
            k.boxc(2.225,y-.33+i*.135,2,.025,.06,.27,"keel",.01,True)
    x=.98
    k.boxc(x,-6.91,1.994,1.76,.18,1.01,"titanium",.085,True,segments=3)
    k.boxc(x,-6.985,1.994,1.64,.075,.88,"void",.034,True,segments=3)
    for j in range(8):
        k.boxc(x-.651+j*.186,-7.03,1.99,.095,.044,.65,"drive",.021,True,segments=2)
    for h in (1.82,2.16):
        k.boxc(x,-7.055,h,1.56,.055,.065,"liner",.023,True)
    k.marker("Engine_1",(0,-7.09,1.98))


def wing_point(x, t, side=1):
    f=(x-1.05)/4.28
    y=-1.34-3.12*f-t*(4.56-2.83*f)
    z=.235-.35*f
    return (x,y,z+side*(.019+(.215-.126*f)*sqrt(max(0,4*t*(1-t)))*(1.26-.62*t)))


def planes(k):
    # Paint the service panels and checker stripe directly into the foil skin.
    xs=[1.05,1.5,2.23,2.6,2.635,3.49,3.52,4.25,4.47,4.69,4.76,5.33]
    rings=[]
    for x in xs:
        rings.append([wing_point(x,i/24) for i in range(25)]+[wing_point(x,i/24,-1) for i in range(24,-1,-1)])
    k.loft(rings,"deck",mirror=True,name="Hydroplane",sharp=38)
    for ob in k.parts[-2:]:
        mesh=ob.data
        for m in ("keel","liner","gold","plate","edge"):
            mesh.materials.append(k.mat(m))
        for p in mesh.polygons[:50*(len(xs)-1)]:
            col,j=divmod(p.index,50)
            if j>=24:
                p.material_index=1
            elif col in (7,8) and 2<=j<22:
                p.material_index=2+(col+j//4)%2
            elif col in (3,5) or j==19:
                p.material_index=2
            elif j>19:
                p.material_index=4
            elif j==0:
                p.material_index=5
    for y,r,m in [(-5.40,.262,"liner"),(-5.19,.223,"edge")]:
        k.ball(5.28,y,-.11,r,m,scale=(1,4,1),segs=28,rings=14,mirror=True)
    k.ball(5.28,-4.54,-.11,.196,"amber",scale=(1,1.84,1),segs=28,rings=14,mirror=True)
    k.ball(5.28,-4.37,-.11,.135,"lemon",scale=(1,1.68,1),segs=24,rings=12,mirror=True)
    x,y,z=wing_point(3.1,.337,-1)
    k.boxc(x,y,z+.024,.66,1.54,.19,"keel",.084,True,segments=3)
    for i,s in enumerate((1,-1),1):
        k.marker(f"Hardpoint_{i}",(s*x,y,z-.066))
        k.marker(f"Engine_{i+1}",(s*1.8,-5.62,.84))
    # Recessed glowing vanes run between the wing roots and the power units.
    k.boxc(1.43,-4.22,.92,.56,3.23,1.22,"void",.12,True,segments=3)
    for j in range(4):
        y=-5.28+.72*j
        with k.at(1.86,y,.876,pitch=-14):
            k.boxc(0,0,0,.47,.48,1.16,"keel",.085,True,segments=3)
            k.boxc(.23,0,0,.046,.294,.85,"lime",.022,True,segments=2)
            k.boxc(.245,0,0,.036,.316,.045,"liner",.016,True)
    k.foil([((1.41,1.04,1.17),(1.41,-1.61,1.17),.22,(0,0,1)),
            ((3.31,-1.02,.94),(3.31,-1.68,.94),.085,(0,0,1))],
           "deck",mirror=True,name="Canard",under="keel")
    k.ball(3.275,-1.31,.94,.106,"liner",scale=(1,4,1),mirror=True)
    k.ball(3.29,-1.21,.94,.089,"amber",scale=(1,4,1),mirror=True)
    for j in range(3):
        k.boxc(1.782,-.58+j*.29,.87,.14,.106,.37,"lime",.044,True,segments=2)
    k.foil([((.88,2.15,.39),(.88,-.34,.24),.19,(1,0,0)),
            ((1.09,.15,-.66),(1.09,-.73,-.57),.07,(1,0,0))],
           "keel",mirror=True,name="Skeg")


def build(k):
    paint(k)
    pressure_hull(k)
    cockpit(k)
    machinery(k)
    planes(k)
    k.waterline(1.61)
