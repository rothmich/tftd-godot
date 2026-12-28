import bpy,math,random,os,bmesh
from math import sin,cos,pi,tau
from mathutils import Vector
from pathlib import Path
import sys
from mathutils import noise
# blender -b --factory-startup -P build_coral.py -- <models_dir> [library.blend] [--stock-relief | --relief]
# The detailed relief is the standard export. Pass --stock-relief for the earlier contour.
args=sys.argv[sys.argv.index('--')+1:]
REEF_RELIEF='--stock-relief' not in args
args=[arg for arg in args if arg not in ('--relief','--stock-relief')]
dest=Path(args[0]).resolve()
dest.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=10
s.cycles.use_denoising=True
s.cycles.max_bounces=4
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Lagoon')
s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(0.085,0.23,0.32,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=0.55
random.seed(894)
U=random.uniform
def color(c):
    return tuple((int(c[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def material(name,a,b,scale=6,grain=70,relief=.18):
    m=bpy.data.materials.new(name)
    m.diffuse_color=color(b)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    wire=m.node_tree.links.new
    def node(t,x,y):
        n=nodes.new('ShaderNode'+t);n.location=(x,y);return n
    p=nodes['Principled BSDF']
    p.location=(410,60)
    nodes['Material Output'].location=(750,50)
    p.inputs['Roughness'].default_value=.63
    coord=node('TexCoord',-1030,0).outputs['Object']
    def noise(sc,y):
        n=node('TexNoise',-800,y)
        n.inputs['Scale'].default_value=sc
        n.inputs['Detail'].default_value=4
        n.inputs['Roughness'].default_value=.69
        wire(coord,n.inputs[0]);return n.outputs[0]
    n=noise(scale,360)
    ramp=node('ValToRGB',-520,340)
    for e,v,c in zip(ramp.color_ramp.elements,(.29,.70),(a,b)):
        e.position=v;e.color=color(c)
    wire(n,ramp.inputs[0])
    fine=noise(grain,-190)
    bump=node('Bump',100,-180)
    bump.inputs['Strength'].default_value=relief
    bump.inputs['Distance'].default_value=.022
    wire(fine,bump.inputs['Height']);wire(bump.outputs[0],p.inputs['Normal'])
    mix=node('MixRGB',70,240);mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.36
    wire(ramp.outputs[0],mix.inputs[1]);wire(fine,mix.inputs[2])
    wire(mix.outputs[0],p.inputs['Base Color'])
    return m
sand=material('Shell sand','ad9672','ffebbd',4,180,.32)
sed=material('Cut sediment','424d50','aaa488',12,95,.38)
rock=material('Reef limestone','333674','c3b9cd',3.7,54,.56)
chalk=material('Sunlit reef','384e82','89b6c7',5,83,.46)
algae=material('Encrusting algae','1c2562','6481b2',7,70,.38)
pink=material('Coralline crust','6d3c60','d88691',6,55,.32)
gold=material('Elkhorn • ochre','d15a09','ffb124',9,110,.32)
tip=material('Elkhorn • growing tips','ffc24b','fff2b7',14,110,.28)
polyp=material('Radial corallites','ca6410','ffe085',13,72,.25)
red=material('Tube sponge','a82c11','ff8135',6,96,.52)
lip=material('Osculum rim','ea6021','ffc16d',8,76,.42)
inside=material('Interior','310f19','8a2b1b',6,69,.2)
shelf=material('Plate coral','673445','e36f60',8,100,.38)
rim=material('Growth edge','eb8a63','ffdab2',8,66,.25)
green=material('Seagrass','145449','9cb941',9,52,.2)
back=material('Deep water studio','102937','153744',.45,5,.02)
def group(name):
    global col
    col=bpy.data.collections.new(name);s.collection.children.link(col);return col
def mesh(name,v,f,m,ids=None,smooth=True):
    data=bpy.data.meshes.new(name);data.from_pydata(v,[],f);data.update()
    ob=bpy.data.objects.new(name,data);col.objects.link(ob)
    for mat in m:data.materials.append(mat)
    for i,face in enumerate(data.polygons):
        face.use_smooth=smooth
        if ids:face.material_index=ids[i]
    return ob
def rings(name,rows,m,mi,cap=True):
    n=len(rows[0]);faces=[];ids=[]
    for i in range(len(rows)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n));ids.append(mi[i])
    if cap:
        faces.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))]);ids.extend([mi[0],mi[-1]])
    return mesh(name,sum(rows,[]),faces,m,ids)
# Batch small shells, accretions and corallites into one mesh per tile.
bm=bmesh.new()
bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
bm.verts.index_update()
unit=[v.co.copy() for v in bm.verts]
tri=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free()
V=[];F=[];M=[];I=[]
def peb(pos,size,mat):
    if mat not in M:M.append(mat)
    off=len(V)
    V.extend([(pos[0]+q.x*size[0],pos[1]+q.y*size[1],pos[2]+q.z*size[2]) for q in unit])
    F.extend([tuple(off+i for i in t) for t in tri]);I.extend([M.index(mat)]*len(tri))
def flush():
    if V:mesh('Surface details',V,F,M,I)
    V.clear();F.clear();M.clear();I.clear()

def shape_reef_relief(obj,tile_name):
    """Add shallow wall erosion and retain the shared, flat edge envelope."""
    import zlib
    import numpy as np

    mesh_data=obj.data
    mesh_data.update()
    verts=mesh_data.vertices
    coords=np.empty((len(verts),3),dtype=np.float32)
    normals=np.empty_like(coords)
    verts.foreach_get('co',coords.ravel())
    verts.foreach_get('normal',normals.ravel())
    x,y,z=coords.T
    bounds=(x.min(),x.max(),y.min(),y.max(),z.min())
    seam=np.minimum.reduce((x-bounds[0],bounds[1]-x,y-bounds[2],bounds[3]-y))
    edge=np.clip((seam-.025)/.225,0.,1.)
    edge=edge*edge*(3.-2.*edge)
    foundation=np.clip((z-bounds[4])/.18,0.,1.)
    foundation=foundation*foundation*(3.-2.*foundation)
    strength=np.clip((np.linalg.norm(normals[:,:2],axis=1)-.38)/.52,0.,1.)
    # Average orientation into a position-space field so distinct smooth fans
    # sharing one point deform together and cannot open cracks.
    points=(coords.astype('d')-coords.min(0))/.12+2.
    base=np.floor(points).astype(np.int32)
    blend=points-base
    shape=tuple(base.max(0)+4)
    value=np.zeros(shape,dtype=np.float64)
    weight=np.zeros(shape,dtype=np.float64)
    for off in np.ndindex(2,2,2):
        index=tuple((base+off).T)
        k=np.prod(np.where(off,blend,1.-blend),axis=1)
        np.add.at(weight,index,k)
        np.add.at(value,index,k*strength)
    for axis in range(3):
        value[:]=(np.roll(value,1,axis)+2.*value+np.roll(value,-1,axis))*.25
        weight[:]=(np.roll(weight,1,axis)+2.*weight+np.roll(weight,-1,axis))*.25
    field=value/np.maximum(weight,1.e-12)
    wall=np.zeros(len(coords),dtype=np.float64)
    for off in np.ndindex(2,2,2):
        wall+=field[tuple((base+off).T)]*np.prod(np.where(off,blend,1.-blend),axis=1)
    seed=zlib.crc32(f'{tile_name}:{obj.name}'.encode('ascii'))
    phase_x=x*4.9+y*3.7+np.sin(z*5.4+x*1.2)*.82+(seed%997)*.013
    phase_y=y*5.7-z*3.2+np.sin(x*6.6+y*2.)*.72+((seed//997)%997)*.017
    grain_x=np.sin(x*13.1+y*8.7+z*7.4+np.sin(y*6.1)*.45)
    grain_y=np.sin(y*12.4-z*8.3+x*5.6+np.sin(x*7.2)*.40)
    amp=.078 if tile_name.startswith('CORAL_') else .108
    mask=edge*wall*foundation
    proposed=coords.copy()
    proposed[:,0]+=amp*mask*(np.sin(phase_x)*.74+grain_x*.26)
    proposed[:,1]+=amp*mask*(np.sin(phase_y)*.74+grain_y*.26)
    proposed[:,0]=np.clip(proposed[:,0],bounds[0],bounds[1])
    proposed[:,1]=np.clip(proposed[:,1],bounds[2],bounds[3])
    mesh_data.calc_loop_triangles()
    tri=np.empty((len(mesh_data.loop_triangles),3),dtype=np.int32)
    mesh_data.loop_triangles.foreach_get('vertices',tri.ravel())
    def area_vectors(points):
        a,b,c=points[tri[:,0]],points[tri[:,1]],points[tri[:,2]]
        return np.cross(b-a,c-a)

    # Back off the entire tile if a triangle flips or loses more than
    # 80 percent of its area projected onto its original plane.
    original=area_vectors(coords)
    area2=(original*original).sum(1)
    valid=area2>1.e-16
    scale=1.
    for _ in range(10):
        if not valid.any():
            break
        moved=area_vectors(proposed)
        ratio=(original[valid]*moved[valid]).sum(1)/area2[valid]
        if float(ratio.min()) >= .20:
            break
        scale*=.5
        proposed=coords+(proposed-coords)*.5
    else:
        raise ValueError(f'{obj.name}: relief could fold the stone shell')
    verts.foreach_set('co',proposed.ravel())
    mesh_data.update()
    return len(verts),float(np.linalg.norm(proposed-coords,axis=1).max()),scale
# Native terrain adds 0.212 to low floors, including the four half-decks.
# Reserve 35 mm for shallow relief, buried shells and depth-buffer clearance.
SEA_FLOOR=.177
FLOOR_LIFT=.212
def bed(x,y):
    # Neighbouring records share height and tangent at each boundary.
    # The finer, directional ripple pattern is shaded in world space.
    w=((1-x*x)*(1-y*y))**2
    return .004*sin(pi*(x+2*y))+.003*cos(pi*(2*x-y))+.006*w*sin(4*x+3*y+i)
def tuft(x,y,h):
    for j in range(12):
        a=U(0,tau);r=U(.03,.21);height=h*U(.5,1.2)
        pts=[]
        for i in range(7):
            t=i/6
            for sign in [-1,1]:
                w=sign*.016*(1-t*t)
                pts.append((x+r*cos(a)*(.32+t*t)+.07*t,y+r*sin(a)*(.32+t*t)+sin(a+.9)*w+w*.5,height*t-.032))
        mesh('Eelgrass',pts,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(6)],[green])
def rubble(radius):
    for i in range(24):
        a=U(0,tau);d=U(.04,radius);r=U(.03,.16)*(1.18-d)
        peb((cos(a)*d,sin(a)*d,.028),(r*1.5,r,r*.9),random.choice([rock,chalk,algae]))
def branch(p,q,r,level):
    axis=q-p;length=axis.length;z=axis.normalized()
    x=z.orthogonal().normalized();y=z.cross(x)
    bend=x*U(-.12,.12)*length+y*U(-.11,.11)*length
    def pt(t):return p+axis*t+bend*sin(pi*t)
    rows=[]
    for t,scale in [(0,1.12),(.24,1),(.55,.88),(.79,.77),(.94,.63),(1,.39),(1.018,.08)]:
        rows.append([pt(t)+(cos(a)*x+sin(a)*y)*r*scale*U(.94,1.06) for a in [tau*j/5 for j in range(5)]])
    rings('Branch',rows,[gold,tip],[0,0,0,0 if level else 1,0 if level else 1,0 if level else 1])
    for j in range(int(length*3)):
        t=U(.05,.9);a=j*2.4
        v=pt(t)+(cos(a)*x+sin(a)*y)*r*(1.02-.43*t)
        rad=min(.012,r*.26)
        peb(v,(rad,rad,rad*1.24),polyp)
    if level:
        for j in range(3 if level==2 else 2):
            t=.93 if j==0 else U(.35,.74)
            a=U(0,tau);direction=(z*.45+Vector((cos(a)*.74,sin(a)*.74,U(.56,1.12)))).normalized()
            dest=pt(t)+direction*length*U(.49,.79)
            if dest.xy.length<.92:branch(pt(t),dest,r*.65,level-1)
def antlers():
    rubble(.75)
    for i in range(18):
        a=i*2.4;d=U(.48,.79) if i<13 else U(.08,.43)
        branch(Vector((.31*cos(a),.31*sin(a),.01)),Vector((d*cos(a),d*sin(a),U(.42,.71))),U(.075,.113),2)
    tuft(-.56,.22,.35);tuft(.38,-.5,.19);flush()
def tubes():
    rubble(.78)
    for i,(x,y,h,r) in enumerate([(-.33,.29,.82,.163),(.04,.26,.94,.19),(.40,.24,.66,.143),(-.41,-.12,.60,.155),(-.08,-.14,.51,.16),(.32,-.11,.72,.17),(.1,-.46,.39,.132),(-.26,-.43,.33,.102),(.54,-.32,.42,.084),(-.57,.12,.51,.101),(.48,.02,.47,.12),(-.23,.51,.6,.11),(.25,.49,.48,.13),(-.49,-.36,.42,.12)]):
        rows=[];phase=U(0,tau)
        def tube(t,a,scale):
            rad=r*scale*(1+.044*sin(a*5+phase)+.032*sin(9*a+t*6))
            return (x*(.76+.54*t)+rad*cos(a), y*(.76+.54*t)+rad*sin(a),h*t+.042*t*sin(a+phase)+.012*t*sin(a*6))
        for t,scale in [(0,.90),(.24,.85),(.58,1),(.79,.91),(.92,.98),(.98,1.02),(1,.95),(.995,.81),(.965,.73),(.83,.70),(.5,.64),(.22,.3)]:
            rows.append([tube(t,tau*j/12,scale) for j in range(12)])
        rings('Fluted sponge',rows,[red,lip,inside],[0,0,0,0,0,1,1,1,0,2,2])
        for j in range(9):
            t=U(.12,.94);a=U(0,tau);b=U(.004,.017)
            peb(tube(t,a,.95),(b,b,b),random.choice([red,lip,red]))
    tuft(-.62,-.22,.39);tuft(.4,.52,.49);flush()

violet=material('Lavender corallites','593c78','de9ec6')
rust=material('Ironstone','693a36','e39e74')
sea=material('Air pearls','307c98','d7fffd')
umber=material('Old fan','38232e','9e6242')
def patch(name,n,h,mat,base,stone=False):
    # CCW outline. Opposite edge samples are identical even across variants.
    v=[(x,y,h(x,y)) for j in range(n+1) for i in range(n+1)
       for x,y in [(2*i/n-1,2*j/n-1)]]
    f=[(a,a+1,a+n+2,a+n+1) for j in range(n) for i in range(n) for a in [j*(n+1)+i]]
    mesh(name,v,f,[mat])
    edge=list(range(n))+[i*(n+1)+n for i in range(n)]+[len(v)-1-i for i in range(n)]+[(n-i)*(n+1) for i in range(n)]
    border=[v[i] for i in edge]
    if not stone:
        rings('Sediment section',[[(x,y,base) for x,y,z in border],border],[sed],[0],False)
        return
    # Broken ledges follow a common bedding plane. Recesses and vertical
    # fractures vary by course. The cap perimeter is shared by neighbours.
    rows=[];ids=[]
    nedge=len(border)
    for k in range(steps):
        ledge=[]
        for j in range(nedge):
            a=tau*j/nedge
            slab=math.floor((j+2*k)/4)
            depth=.047+.035*sin(7.7*slab+2.31*k+i)+U(-.014,.014)
            fault=.105 if (j+3*k+2*i)%11 in (0,1) else 0
            drift=.075*sin(5*a+k)+.045*sin(2*a+2*k)+U(-.044,.044)
            ledge.append((depth,fault,drift))
        for t,inset,m in [(0,.135,0),(.11,.068,1),(.21,.024,1),(.54,.041,2),(.72,.006,2),(.82,.008,1),(.91,.096,0)]:
            row=[]
            for j,(x,y,z) in enumerate(border):
                depth,fault,drift=ledge[j]
                if k==steps-1 and t==.91:inset=.038;fault*=.35
                rad=min(.998,1-inset-depth*(.40 if t>.7 else .88)-fault+U(-.014,.014))
                f=k+t+drift*min(1.,(1-t)*4,t*5)
                row.append((x*rad,y*rad,base+(z-base)*f/steps))
            rows.append(row);ids.append(m)
    face=rings('Eroded strata',rows+[border],[algae,rock,chalk],ids,False)
    for poly in face.data.polygons:poly.use_smooth=False
    mesh('Underside',rows[0],[tuple(reversed(range(len(border))))],[rock])
def bank(i):
    flat=i in (13,14,15,16,18,19)
    codes=['0100','0110','0010','0011','0001','1100','1000','1001','1111','1110','1011','1101','0111']
    nw,ne,se,sw=map(int,codes[i] if i<13 else '1111')
    def h(x,y):
        if flat:return SEA_FLOOR-FLOOR_LIFT+bed(x,y)
        u=(1+x)/2;v=(1-y)/2
        a=(nw*(1-u)+ne*u)*(1-v)+(sw*(1-u)+se*u)*v
        return SEA_FLOOR+(.8-SEA_FLOOR)*a+bed(x,y)+.014*(1-a)*(1-x*x)*(1-y*y)
    patch('Tidal ripples',16,h,sand,-.21 if flat else .02)
    for j in range([3,8,5,7,3,11,6][i%7]):
        x,y=U(-.91,.91),U(-.91,.91);r=U(.008,.032)
        peb((x,y,h(x,y)),(r,r*.74,r*.35),random.choice([sed,chalk,sand]))
def limestone(i):
    global steps
    if i in (25,26):
        # Original west/north movement barriers have no art. Place a
        # tiny marker for the record in the library only.
        mesh('Collision only',[(0,0,-.01),(.0001,0,-.01),(0,.0001,-.01)],[(0,1,2)],[rock])
        return
    if i==27:
        for j in range(13):
            z=(j+U(.1,.9))*2.4/13;r=U(.013,.054)
            peb((.09*sin(z*6),.11*cos(z*3),z),(r,r,r*1.17),sea)
        return
    H=.4 if i<9 or i==24 else 1.2 if i<15 or i==23 else 2.
    steps=round((H+.4)/.57)
    def h(x,y):
        fade=(1-x*x)*(1-y*y)
        # Shared edge heights, including the supporting floor records.
        relief=.012*sin(3*pi*x+cos(pi*y))+.009*cos(4*pi*y+sin(pi*x))
        relief+=.009*sin(7*pi*x+5*pi*y)
        return H+relief+fade*(-.032 if i==24 else .013*sin(3*x+4*y+i))
    patch('Reef pavement',24,h,chalk,-.42,True)
    for side in range(4):
        a=side*pi/2
        for j in range(int(H*1.25)):
            d=U(-.72,.72);z=U(.19,H-.18);r=U(.08,.19)
            for k in range(3):
                x=.91*cos(a)-(d+.04*k)*sin(a);y=.91*sin(a)+(d+.04*k)*cos(a)
                peb((x,y,z+.043*k),(.08 if side%2==0 else r,r if side%2==0 else .08,.037),[algae,rock,chalk][k])
def garden(i):
    # An outer skirt of broad curved blades fills the space between stems.
    for j in range(36):
        a=j*2.4
        d=U(.37,.65);height=U(.23,.53) if i<=2 else U(.13,.36)
        width=U(.038,.088);v=[]
        for k in range(6):
            t=k/5;r=d+.22*t*t;angle=a+.28*t
            for side in (-1,0,1):
                w=side*width*(.3+.7*sin(pi*t))*(1-t**5)
                v.append((r*cos(angle)-w*sin(angle),r*sin(angle)+w*cos(angle),height*t-.02*abs(side)))
        mesh('Ribbon leaves',v,[(n,n+1,n+4,n+3) for n in range(15) if n%3!=2],[green])

    if i<=2:antlers()
    elif 5<=i<=7:tubes()
    else:
        for j in range(136):
            a=j*2.4;d=.84*math.sqrt(j/136);r=U(.078,.16)
            x,y=d*cos(a),d*sin(a)
            z=(.45 if i>=8 else .32)*(1-d)+U(0,.09)
            peb((x,y,z*.44),(r,r,z*.67),green if i>=8 else violet)
            peb((x,y,z),(r*.62,r*.62,.035),green if i>=8 else pink)
        if i>=8:
            for j in range(16):tuft(.42*cos(j*2.4),.42*sin(j*2.4),.56)
    return [.19,.38,1.18,.19,1.18,.19,.38,1.18,.19,1.18][i]
def stones(i):
    if i<3:
        for j in range([6,4,2][i]):
            r=U(.18,.39);x,y=U(-.44,.44),U(-.38,.38)
            peb((x,y,.26),(r*1.31,r,r*.96),rust)
    elif i<=10:
        # Each quartet samples a single polar dome, split on cardinal rays.
        sx,sy={5:(1,-1),4:(-1,-1),3:(1,1),6:(-1,1),9:(1,-1),8:(-1,-1),7:(1,1),10:(-1,1)}[i]
        rows=[]
        for t in [0,.16,.34,.53,.70,.87,1]:
            row=[]
            for j in range(13):
                a=j*pi/24;dx=-sx*cos(a);dy=-sy*sin(a)
                r=(1.18 if i<7 else 1.04)*sin(t*1.66)*(1+.09*sin(5*dx+4*dy)+.05*cos(12*dy))
                z=.09+(1.10 if i<7 else .99)*cos(t*1.52)+.062*sin(7*dx*r+dy*r)*sin(t*pi)
                row.append((sx+dx*r,sy+dy*r,z))
            rows.append(row)
        faces=[]
        for k in range(6):
            for j in range(12):
                a=k*13+j
                f=(a,a+13,a+14,a+1) if k else (a,a+13,a+14)
                faces.append(f if sx*sy>0 else f[::-1])
        mesh('Shared boulder crown',sum(rows,[]),faces,[rust])
        for j in [0,-1]:
            side=[row[j] for row in rows]+[(sx,sy,.075)]
            mesh('Fracture plane',side,[tuple(range(8)) if (j==0)==(sx*sy>0) else tuple(reversed(range(8)))],[rust])
    else:
        for k in range(11 if i<13 else 7):
            p=Vector((0,0,.14));a=k*2.4
            for j in range(6 if i<13 else 4):
                q=p+Vector((.135*cos(a)+U(-.076,.076),.13*sin(a)+U(-.053,.053),U(.19,.34)))
                def twig(p,q,r):
                    axis=(q-p).normalized();u=axis.orthogonal().normalized();v=axis.cross(u)
                    rings('Sea fan',[[c+rr*(u*cos(t)+v*sin(t)) for t in [n*tau/6 for n in range(6)]] for c,rr in [(p,r),(q,r*.79)]],[gold if i<13 else umber],[0])
                twig(p,q,.068-.008*j)
                if j>0:twig(p,p+Vector((.23*sin(a+j),.16*cos(a+j),.18)),.026)
                p=q
        return .61 if i in (12,13) else 0
    return 0

white=bpy.data.materials.new('Reef pigment')
white.diffuse_color=(1,1,1,1)
white.use_backface_culling=False
def export(name,lift,index):
    flush()
    objects=list(col.objects)
    if REEF_RELIEF:
        wanted=()
        if name.startswith('CORAL_') and i<25:
            wanted=('Eroded strata',)
        elif name.startswith('ROCKS_') and i<3:
            wanted=('Surface details',)
        elif name.startswith('ROCKS_') and i<11:
            wanted=('Shared boulder crown','Fracture plane')
        relief_objects=[obj for obj in objects if obj.name.startswith(wanted)]
        # The crown and both fracture planes need a common displacement field.
        if 'Shared boulder crown' in wanted and len(relief_objects)>1:
            bpy.ops.object.select_all(action='DESELECT')
            for obj in relief_objects:obj.select_set(True)
            bpy.context.view_layer.objects.active=relief_objects[0]
            bpy.ops.object.join()
            relief_objects=[bpy.context.view_layer.objects.active]
        for obj in relief_objects:
            count,max_shift,scale=shape_reef_relief(obj,name)
            print(f'REEF_RELIEF {name}/{obj.name}: {count} vertices, max horizontal shift {max_shift:.4f} m, fold-safe scale {scale:.3f}')
        objects=list(col.objects)
    verts=[];faces=[];mats=[];palette={}
    for obj in objects:
        data=obj.data;offset=len(verts)
        if name.startswith('WEEDS'):
            for v in data.vertices:
                v.co.z*=1.49 if i<=2 else 1.43
                v.co.x*=1.08
                v.co.y*=1.08
        verts.extend([(v.co.x+1,v.co.y-1,v.co.z+lift) for v in data.vertices])
        for p in data.polygons:
            faces.append(tuple(offset+i for i in p.vertices))
            mat=data.materials[p.material_index]
            mats.append(mat)
            if mat not in palette:
                ramp=next(n for n in mat.node_tree.nodes if n.type=='VALTORGB').color_ramp
                palette[mat]=[tuple(e.color[:3]) for e in ramp.elements]
        obj.location=Vector(((index%10)*2.6,-(index//10)*2.6,lift+(.212 if name.startswith('SAND') and i in [13,14,15,16,18,19] else 0)))
    tmp=mesh(name,verts,faces,[white]);data=tmp.data
    if name.startswith('CORAL') and i<25:
        for poly in data.polygons:
            if poly.index>=24*24:poly.use_smooth=False
    attr=data.color_attributes.new(name='Color',domain='CORNER',type='BYTE_COLOR')
    data.color_attributes.active_color=attr
    factors=[]
    for x,y,z in verts:
        p=Vector((x%2,y%2,z))
        grain=.53+noise.noise(p*3.6)*.69+noise.noise(p*18)*.29
        if REEF_RELIEF and name.startswith('ROCKS_') and i<11:
            # Use the same periodic field across all four pieces of a boulder.
            # Dark iron deposits collect near its base, leaving paler upper bands.
            warp=noise.noise(Vector((sin(pi*x),cos(pi*y),z*1.7)))
            grain=.27+1.5*(grain-.5)+.46*z+.20*sin(14*z+4*warp)
        factors.append(max(0,min(1,grain)))
    for p,mat in zip(data.polygons,mats):
        a,b=palette[mat]
        for l in p.loop_indices:
            t=factors[data.loops[l].vertex_index]
            if mat==sand:
                x,y,z=verts[data.loops[l].vertex_index]
                # Break up the shared grain inside each sand variant.
                u,v=x-1,y+1
                blend=.74*(1-u*u)*(1-v*v)
                grain=(1-blend)*(t-.5)+blend*noise.noise(Vector((4*u,4*v,i+.42)))
                t=max(0,min(1,.59+3.0*bed(u,v)+.29*grain))
            pavement=name.startswith('CORAL') and i<25 and p.index<24*24
            if pavement:
                x,y,z=verts[data.loops[l].vertex_index]
                u,v=x-1,y+1
                # Broad mineral staining and fine grains. Elevated, exposed
                # platforms are paler than the dark lower reef.
                cloud=noise.noise(Vector((u*1.6,v*1.6,i*.71)))
                grit=noise.noise(Vector((u*17,v*17,i+.17)))
                t=.64+.34*cloud+.30*grit+.19*(t-.5)
                # Broken dark tongues feather into selected edges only.
                edge=(1-u,1-v,1+u,1+v)[i%4]
                along=v if i%2==0 else u
                tooth=max(0,sin(12*along+i)+.43*cos(25*along+i))
                vein=max(0,min(1,(.055+.16*tooth-edge)*11)) if i not in (0,8,14,23,24) else 0
                t=max(.03,min(1,t-.36*vein))
                if 15<=i<=22:
                    a,b=color('6683ab')[:3],color('caebfa')[:3]
                if vein:
                    a=tuple(c*(1-vein)+d*vein for c,d in zip(a,color('542e72')))
            elif name.startswith('CORAL') and mat in (chalk,rock,algae):
                t=max(0,min(1,.57+1.25*(t-.5)))
                if mat==chalk:a,b=color('7091ba')[:3],color('f3ffff')[:3]
                if mat==rock:a,b=color('302d76')[:3],color('adacc9')[:3]
            gain=1.0 if mat==sand else 1.32 if mat==gold else 1.82 if mat in (gold,tip,lip,green,red,violet) else .94
            if REEF_RELIEF and name.startswith('CORAL_') and i<25:
                x,y,z=verts[data.loops[l].vertex_index]
                if pavement:
                    # Keep the cap's shared edge colours. Fine mineral streaks
                    # vary only toward the middle of the walking surface.
                    weight=(1-u*u)*(1-v*v)
                    band=abs(sin(6*u+2*v+2.6*cloud))
                    t=max(0,min(1,t+weight*(.52*grit-.42*max(0,1-4*band))))
                else:
                    # Emphasize recesses below the lip, independent of cast shadows.
                    inset=max(0,1-max(abs(x-1),abs(y+1)))
                    gain*=max(.43,1.13-3.7*inset)
            attr.data[l].color=tuple(min(1,(x*(1-t)+y*t)*gain) for x,y in zip(a,b))+(1,)
    # Two collision markers and animated bubble columns are native engine
    # records. Keep references in the Blender library only.
    if name in ('CORAL_25','CORAL_26','CORAL_27'):
        bpy.data.objects.remove(tmp,do_unlink=True)
        bpy.data.meshes.remove(data)
        return
    if REEF_RELIEF:
        bpy.ops.object.select_all(action='DESELECT')
    tmp.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(dest/(name+'.glb')),use_selection=True,export_format='GLB',export_vertex_color='ACTIVE',export_all_vertex_colors=True)
    bpy.data.objects.remove(tmp,do_unlink=True)
    bpy.data.meshes.remove(data)
index=0
for key,num,fn in [('SAND',20,bank),('WEEDS',10,garden),('CORAL',28,limestone),('ROCKS',15,stones)]:
    for i in range(num):
        random.seed(943+index)
        name=f'{key}_{i:02}'
        group(name)
        lift=fn(i) or 0
        export(name,lift,index)
        index+=1
if len(args)>1:
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.shading.color_type='MATERIAL'
            view.region_3d.view_location=(11.7,-9,.5)
            view.region_3d.view_distance=31
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()),compress=True)
