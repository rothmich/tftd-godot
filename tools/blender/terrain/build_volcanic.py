import bpy,math,random,os,bmesh
from math import sin,cos,pi,tau
from mathutils import Vector
from pathlib import Path
import sys
from mathutils import noise
# blender -b --factory-startup -P build_volcanic.py -- <models_dir> [library.blend] [--stock-vents]
args=sys.argv[sys.argv.index('--')+1:]
# Retain --fissured for existing export commands.
if '--stock-vents' in args and '--fissured' in args:
    raise SystemExit('Choose one vent profile')
FISSURED='--stock-vents' not in args
args=[arg for arg in args if arg not in ('--fissured','--stock-vents')]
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
SEA_FLOOR=.177
FLOOR_LIFT=.212
def bed(x,y):
    # Neighbouring records share height and tangent at each boundary.
    # The finer, directional ripple pattern is shaded in world space.
    w=((1-x*x)*(1-y*y))**2
    return .004*sin(pi*(x+2*y))+.003*cos(pi*(2*x-y))+.006*w*sin(4*x+3*y+i)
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
white=bpy.data.materials.new('Seabed pigment')
white.diffuse_color=(1,1,1,1)
white.use_backface_culling=False
def export(name,lift,index):
    flush()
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
        factors.append(max(0,min(1,.53+noise.noise(p*3.6)*.69+noise.noise(p*18)*.29)))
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
            if mat==sulfur:
                x,y,z=verts[data.loops[l].vertex_index]
                w=sin(28*z+2*sin(x*pi)+cos(y*pi))
                t=max(.06,min(1,.40+.24*w+.57*(t-.5)+.17*noise.noise(Vector((x,y,i*.11)))))
            gain=1.0 if mat==sand else 1.02 if mat==sulfur else 1.04
            attr.data[l].color=tuple(min(1,(x*(1-t)+y*t)*gain) for x,y in zip(a,b))+(1,)
    tmp.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(dest/(name+'.glb')),use_selection=True,export_format='GLB',export_vertex_color='ACTIVE',export_all_vertex_colors=True)
    bpy.data.objects.remove(tmp,do_unlink=True)
    bpy.data.meshes.remove(data)
# Blender terrain study, dimensions in the engine's two-metre grid.
sulfur=material('Native sulfur','64331a','ffa424',7,130,.52)
ochre=material('Iron oxide','4b221a','d9791b',6,85,.42)
basalt=material('Pillow basalt','211d29','8a7056',5,75,.58)
pyrite=material('Pyrite','594430','edb347',10,108,.4)
ash=material('Vent anhydrite','514444','ae9272',3,53,.46)
sed=material('Cooled strata','2a2332','846248',5,87,.6)
def chimney(x,y,h,r,active):
    phase=U(0,tau);n=19
    dx,dy=U(-.13,.13)*h,U(-.09,.09)*h
    def loop(z,w,flute):
        row=[]
        for j in range(n):
            a=tau*j/n
            rad=r*w*(1+.16*cos(5*a+phase)+.085*sin(9*a+z)+U(-.055,.055))
            row.append((x+z*dx+rad*cos(a),y+z*dy+rad*sin(a),.15+h*z+flute*r*(.22*sin(3*a+phase)+.10*cos(7*a))))
        return row
    rows=[loop(z,w,f) for z,w,f in [(0,1.15,0),(.19,.86,.4),(.24,.94,.4),(.32,.68,.6),(.53,.53,.9),(.58,.62,.75),(.65,.49,.7),(.87,.38,.52),(.96,.44,.6),(1,.35,.6),(.98,.24,.55),(.58,.17,0)]]
    rings('Broken fumarole',rows,[basalt,ochre,ash,sulfur,pyrite],[0,1,4,0,2,0,0,2,3 if active else 2,4,0])
    for j in range(18):
        a=U(0,tau);t=U(.1,.72);rad=r*(1-t)*.86
        q=r*U(.08,.24)
        peb((x+dx*t+rad*cos(a),y+dy*t+rad*sin(a),.15+h*t),(q,q,q*1.6),random.choice([basalt,ash,pyrite]))
def scatter(n,h,rad=.91):
    for k in range(n):
        x,y=U(-rad,rad),U(-rad,rad)
        size=U(.025,.13)
        peb((x,y,h(x,y)),(size,size*U(.6,1.2),size*U(.3,.8)),random.choice([sulfur,pyrite,ochre,basalt]))
def vent_architecture(seed):
    """Optional fractured basalt buttresses around the volcanic chimneys."""
    points=[];faces=[];palette=[]
    count=12
    for index in range(count):
        theta=tau*index/count+U(-.018,.018)
        sweep=tau/count-U(.065,.085)
        inner=U(.755,.79);outer=U(.925,.96)
        height=U(.075,.12);slope=U(-.012,.012)
        offset=len(points)
        middle=theta+sweep*.5
        footprint=[(inner,theta),(outer,theta),(outer+U(-.015,.008),middle),
                   (outer,theta+sweep),(inner,theta+sweep),
                   (inner+U(-.008,.015),middle)]
        for level in range(2):
            for edge,(radius,angle) in enumerate(footprint):
                x=radius*cos(angle);y=radius*sin(angle)
                ground=.178+.008*sin(3*x+2*y+seed)
                lift=0. if level==0 else height+slope*cos(tau*edge/6+seed)
                points.append((x,y,ground+lift))
        for edge in range(6):
            faces.append((offset+edge,offset+(edge+1)%6,
                          offset+6+(edge+1)%6,offset+6+edge))
            palette.append(0 if index%3 else 1)
        # The footprint pinches inward at vertex 5. Split the top into
        # four non-overlapping triangles so every face stays inside it.
        top_triangles=((0,1,2),(0,2,5),(5,2,3),(5,3,4))
        for tri in top_triangles:
            faces.append(tuple(offset+6+idx for idx in tri))
            palette.append(2 if index%4==0 else 0 if index%2 else 1)
        for tri in top_triangles:
            faces.append(tuple(offset+idx for idx in reversed(tri)))
            palette.append(0)
    mesh('Fractured basalt vent ring',points,faces,[basalt,ash,pyrite],palette,smooth=False)
    for j in range(8):
        theta=tau*j/8+.11;radius=U(.80,.84);length=U(.065,.105)
        peb((radius*cos(theta),radius*sin(theta),.246),(.018,length,.012),ochre if j%2 else pyrite)
        start=U(.93,.96);end=U(.975,.985);angle=theta+U(-.12,.12);v=[]
        for radial,a,w,z in [(start,angle,.014,.205),((start+end)*.5,angle+.035,.029,.218),(end,angle+.07,.006,.211)]:
            v.extend([(radial*cos(a)-sin(a)*w,radial*sin(a)+cos(a)*w,z),
                      (radial*cos(a)+sin(a)*w,radial*sin(a)-cos(a)*w,z)])
        mesh('Cooling fissure',v,[(0,1,2),(1,3,2),(2,3,4),(3,5,4)],[sed,pyrite],[0,0,1,0],False)


def volcano(i):
    if i in (29,47,48,50,51,52,53,54):
        # Striated edge of a volcanic shelf. Keep the wall on its owning boundary.
        west=i in (47,48,53,54)
        a,b={29:(2.4,2.4),47:(1,.04),48:(1.8,1),50:(2.4,2.4),51:(.04,.8),52:(.8,1.8),53:(2.4,1.8),54:(2.4,2.4)}[i]
        rows=[]
        for k in range(10):
            row=[]
            for j in range(48):
                t=tau*j/48
                u=cos(t)
                d=.105+.085*sin(t)+.018*sin(15*u+2*k/9)
                z=(a+(b-a)*(.5+.5*u))*k/9
                row.append((-1+d,u,z) if west else (u,1-d,z))
            rows.append(row)
        rings('Basalt seam',rows,[ochre,sulfur,pyrite],[0,0,2,1,0,1,1,0,1])
        return
    if i in (18,34,35,36,37,38,39,42,44,45,46,49,55,56,57):
        high={18:2,34:.8,35:.4,36:.4,37:.8,38:.8,39:1.6,42:.4,44:.2,45:.2,46:.2,49:2.4,55:.17,56:.17,57:.8}[i]
        def shelf(x,y):
            t={35:y,36:x,37:x-y,38:-x,44:y,45:x,46:-y}.get(i,0.)
            return high*(1-.35*max(0,t))+.018*cos(3*pi*x)*cos(2*pi*y)+.024*(1-x*x)*(1-y*y)*sin(11*x+7*y)
        patch('Striated shelf',20,shelf,ash if i in (42,44,45) else sulfur,-.02)
        scatter(12,shelf)
        return
    if i in [58,59,60,61,62]:
        for k in range([3,5,8,10,13][i-58]):
            x,y=U(-.72,.72),U(-.72,.72)
            size=U(.13,.27)
            peb((x,y,.168),(size*1.32,size*1.12,.087),ochre)
            for j in range(9):
                q=size*U(.33,.83)
                peb((x+U(-size,size),y+U(-size,size),U(.162,.227)),(q,q*.9,q*1.18),random.choice([pyrite,sulfur,sulfur,ochre]))
        return
    if i in [15,16,17,20,31,40,41,43]:
        if i in (15,31):
            patch('Vent apron',18,lambda x,y:.21+.018*cos(pi*x)*cos(pi*y),sand if i==31 else sulfur,.002)
        high={15:.88,16:1.06,17:2.07,19:1.82,20:.66,31:2.23,40:1.83,41:.81,43:.65}[i]
        chimney(0,0,high,.61 if high<1.3 else .49,i in [15,16,19])
        for k in range(5):
            a=k*1.256+.12*i
            chimney(.54*cos(a),.54*sin(a),high*U(.21,.68),U(.16,.32),False)
        scatter(33,lambda x,y:.218)
        return
    if i in [23,26,28,30,32]:
        patch('Ripples',16,lambda x,y:SEA_FLOOR-FLOOR_LIFT+bed(x,y),sand,-.21)
        return
    if i in [21,22]:
        def ground(x,y):
            return .76*bed(x,y)
        patch('Mineral bed',20,ground,sand if i in [23,26,28,30,32] else sulfur,-.21)
        scatter(6 if i in [21,22] else 3,ground)
        return
    tier=0 if i<63 else 1+(i-63)//8
    kind=i if i<63 else (i-63)%8
    kind={19:5,24:6,25:5,27:7}.get(kind,kind)
    code=['0100','0110','0010','0011','0001','1100','1000','1001','1111','1111','1111','1110','1011','1101','0111'][kind]
    if i in (9,10):tier=i-8
    nw,ne,se,sw=map(int,code)
    def surface(x,y):
        u,v=(x+1)*.5,(1-y)*.5
        rise=(nw*(1-u)+ne*u)*(1-v)+(sw*(1-u)+se*u)*v
        # Equal traces shared by all four orientations. Roughness vanishes at joins.
        inner=(1-x*x)*(1-y*y)
        z=.8*tier+(.212 if tier==0 else 0)+(.588 if tier==0 else .8)*rise
        return z+.013*cos(3*pi*x)*cos(2*pi*y)+inner*(.044*sin(14*rise+2*cos(6*y))+.046*noise.noise(Vector((x*6,y*6,i))))
    patch('Sulfur crust',24,surface,sulfur,.002)
    if i==19:
        chimney(.02,.14,1.83,.56,False)
        chimney(-.45,.18,1.03,.23,True)
    scatter(9,surface)
# The animated plume at 33 is a sprite with no solid volume.
tiles=[i for i in range(79) if i!=33]
for index,i in enumerate(tiles):
    random.seed(836+i)
    name='VOLC_%02d'%i
    group(name)
    volcano(i)
    if FISSURED and i in (15,16,17,19,20,31,40,41,43):
        vent_architecture(i)
    export(name,0,index)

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
