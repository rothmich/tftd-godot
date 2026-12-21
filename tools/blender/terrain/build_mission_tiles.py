"""blender -b -P build_mission_tiles.py -- <data root> <model folder> [library.blend]
Build original modular scenery. Only structural and gameplay metadata is read.
One object per record in the library, one vertex-painted draw surface per GLB.
"""
import bpy, json, math, random, struct, sys
from pathlib import Path
from math import sin,cos,pi,tau
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,str(Path(__file__).parent))
import pipe_tiles, mission_scenery
custom_banks = ('PLANE', 'ASUNK', 'MSUNK1', 'MSUNK2', 'ISLAND1', 'ISLAND2', 'ISLAND3', 'ATLANTIS', 'MU', 'DEBRIS', 'PYRAMID', 'GRUNGE1', 'GRUNGE2', 'GRUNGE3', 'GRUNGE4', 'GRUNGE5', 'CRYPT1', 'CRYPT2', 'CRYPT3', 'CRYPT4')
requested={a[7:] for a in args if a.startswith('--bank=')}
root,out=map(Path,args[:2])
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
banks=json.loads(Path(__file__).with_name('banks.json').read_text())
preserve=set('BLANKS CORAL SAND ROCKS WEEDS VOLC PORT01 PORT02 UEXT2 UEXT3'.split())
lofts=(root/'GEODATA/LOFTEMPS.DAT').read_bytes()
palette={
 'ruins':'2b3440 6f817c a7b4a1 cb9653 58bcc6','brass':'272934 725843 b78d60 dab361 69d3c1',
 'wood':'241f24 654331 aa7749 d2a565 79a39b','cargo':'1b2b39 395166 869dac eb8939 f4d668',
 'liner':'19364a 526b7c d2cbbb c38542 82dfed','island':'354533 9a7957 e2c696 a44d39 78aa4f',
 'abyss':'15213c 434079 7c80ad 99e6c3 e76b87','bio':'261e39 64385c a96984 f6ba8b 63f3d1',
 'base':'132b43 36566f 8299aa e2b75d 65e5ef','rust':'172e3d 40535a 988778 c36139 76cfc8',
 'sea':'163b55 18627a 4aa4aa 88d6ca d7ede0'}
def theme(n):
 for key,starts in [('sea','SEA'),('ruins','ATLANTIS MU'),('brass','PYRAMID CRYPT'),('island','ISLAND'),('wood','ASUNK'),('liner','LINER DECKC'),('cargo','CARGO'),('base','XBASE XBITS'),('bio','ORGANIC PSYNOM'),('abyss','GRUNGE ENTRY UFOBITS')]:
  if n.startswith(tuple(starts.split())):return key
 return 'rust'
def color(h):
 return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
def face(points,idx,f=1,stiffness=None):
 start=len(v);v.extend(points);
 if stiffness is not None:wind_weights.update(enumerate(stiffness,start))
 faces.append(tuple(range(start,len(v))))
 c=pal[idx];q=f*R.uniform(.92,1.04)
 paints.append(tuple(min(1,a*q) for a in c)+(1.,))
def block(x,y,z,w,d,h,c,bevel=.026,angle=0):
 if min(w,d,h)<.001:return
 b=min(bevel,w*.21,d*.21,h*.36)
 def ring(inset,Z):
  W,D=w/2-inset,d/2-inset
  k=min(b,W*.42,D*.42)
  return [(x+u*cos(angle)-t*sin(angle),y+t*cos(angle)+u*sin(angle),Z) for u,t in [(-W+k,-D),(W-k,-D),(W,-D+k),(W,D-k),(W-k,D),(-W+k,D),(-W,D-k),(-W,-D+k)]]
 rings=[ring(0,z),ring(0,z+h-b),ring(b,z+h)] if b else [[(x+u*cos(angle)-t*sin(angle),y+t*cos(angle)+u*sin(angle),Z) for u,t in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]] for Z in [z,z+h]]
 face(rings[0][::-1],c,.58);face(rings[-1],c,1.08)
 for j,(a,e) in enumerate(zip(rings,rings[1:])):
  for k in range(len(a)):face([a[k-1],a[k],e[k],e[k-1]],c,1.13 if j else .88)
def tube(p,q,r,c,n=10,end=None):
 a,b=Vector(p),Vector(q);u=(b-a).normalized()
 t=u.orthogonal().normalized();s=u.cross(t)
 off=[t*cos(tau*j/n)+s*sin(tau*j/n) for j in range(n)]
 A=[a+o*r for o in off];B=[b+o*(r if end is None else end) for o in off]
 face(A[::-1],c,.72);face(B,c)
 for j in range(n):face([A[j-1],A[j],B[j],B[j-1]],c,.94+.11*sin(tau*j/n))
def panel(west,h,door,opened):
 def part(x,z,w,H,c,depth=.16,off=.1):
  if west:block(off,x,z,depth,w,H,c,.012)
  else:block(x,off,z,w,depth,H,c,.012)
 for x in [.073,1.927]:part(x,0,.146,h,0,.22,.12)
 part(1,h-.13,2,.13,2,.21,.12)
 if opened:return
 part(1,0,1.8,h-.1,1,.12)
 for j in range(2 if door else 3):
  count=2 if door else 3
  x=.15+1.7*(j+.5)/count
  part(x,.13,1.7/count-.036,h-.34,2,.15)
  if h>1.35:
   part(x,h*.49,1.7/count-.09,h*.24,0,.18)
   part(x,h*.515,1.7/count-.14,h*.185,4 if door else 1,.19)
 for z in [.05,h*.8]:part(1,z,1.82,.068,3 if door else 1,.2)
 if door:part(1,h*.38,.1,.22,3,.24)
def surface(kind,i):
 block(1,1,-.173,2,2,.156,0,0)
 if kind=='sea':
  block(1,1,-.04,2,2,.04,1,0)
  for j in range(7):
   x,y=R.uniform(.28,1.72),R.uniform(.1,1.9)
   block(x,y,.002,.3,.024,.003,R.choice([1,2]),0,.13)
 elif kind in ['wood','liner','island']:
  for j in range(7):
   block(1,(j+.5)*2/7,-.022,2,2/7-.008,.022,2 if kind!='wood' or (i+j)%3 else 1,.004)
   for x in [.09,1.91]:block(x,(j+.5)*2/7,0,.021,.021,.002,0,0)
 elif kind in ['ruins','brass']:
  for j in range(3):
   for k in range(2):block(.5+k,(j+.5)*2/3,-.029,.986,.652,.029,R.choice([1,2,2]),.009)
 elif kind in ['bio','abyss']:
  block(1,1,-.03,2,2,.03,1,0)
  for r,c in [(.94,0),(.87,2),(.81,1),(.32,0),(.265,3)]:tube((1,1,-.015),(1,1,.003+.01*(1-r)),r,c,8)
 else:
  block(1,1,-.03,1.98,1.98,.03,1,0)
  for j in range(4):
   block(.5+j%2,.5+j//2,-.018,.98,.98,.018,2 if i%4 else 1,.006)
  for x in [.1,1.9]:
   for y in [.1,1.9]:block(x,y,0,.05,.05,.004,0,0)
def prop(kind,i,r):
 pts=[]
 for k,sl in enumerate(r[8:20]):
  if not sl or sl*32+32>len(lofts):continue
  for y,row in enumerate(struct.unpack_from('<16H',lofts,sl*32)):
   for x in range(16):
    if row&(1<<(15-x)):pts.append((x,15-y,k))
 if not pts:return
 X,Y,Z=zip(*pts);x=(min(X)+max(X)+1)/16;y=(min(Y)+max(Y)+1)/16
 w=(max(X)-min(X)+1)/8;d=(max(Y)-min(Y)+1)/8
 z=min(Z)*.2;h=(max(Z)-min(Z)+1)*.2
 if z==0 and h>.3:z=.16;h-=.16
 if r[33] and all(abs(a-b)<6 for a,b,k in pts) or r[33] and all(abs(a+b-15)<6 for a,b,k in pts):
  a=pi/4 if all(abs(a-b)<6 for a,b,k in pts) else -pi/4
  block(1,1,z,2.69,.19,h,1,.03,a)
  for l in [.1,.81]:block(1,1,z+l*h,2.68,.244,.062,3,.015,a)
 elif r[48]>224 and r[39]!=255 and len(set(r[8:20]))>3:
  # Stair treads follow the rise direction; endpoints coincide with adjacent cells.
  sx=sum((a-7.5)*k for a,b,k in pts);sy=sum((b-7.5)*k for a,b,k in pts)
  for j in range(8):
   u=.125+.25*j
   if abs(sx)>abs(sy):block(u if sx>0 else 2-u,1,0,.25,2,(j+1)*h/8,2,.008)
   else:block(1,u if sy>0 else 2-u,0,2,.25,(j+1)*h/8,2,.008)
 elif kind in ['ruins','brass'] and h>.4:
  if min(w,d)<1.13 or i%5==1:
   R0=min(w,d)*.46
   for p,q,t,c in [(0,.12,1,1),(.12,.2,.87,3),(.2,.83,.72,2),(.83,.90,.85,3),(.9,1,1,1)]:
    tube((x,y,z+h*p),(x,y,z+h*q),R0*t,c,10)
  else:
   n=max(1,round(h/.45))
   for j in range(n):
    for k in range(2):block(x+(k-.5)*w/2,y,z+j*h/n,w*.5-.014,d-.01,h/n-.012,R.choice([1,2,2]),.04)
   if h>1.2:block(x,y,z+h*.74,w+.004,d+.004,.08,3,.008)
 elif kind in ['bio','abyss'] and h>.45:
  rad=min(w,d)*.45
  for a,b,c,e,f in [(0,.15,0,1,.94),(.15,.64,1,.94,.77),(.64,.84,2,.77,.89),(.84,.92,0,.89,.72),(.92,1,4,.72,.31)]:
   tube((x,y,z+h*a),(x,y,z+h*b),rad*e,c,12,rad*f)
  for j in range(7):
   a=tau*j/7
   tube((x+rad*cos(a),y+rad*sin(a),z),(x+rad*.77*cos(a+.3),y+rad*.77*sin(a+.3),z+h*.8),.07,3,6,.024)
 elif name=='DEBRIS' or h<.39 and r[39]==255:
  for j in range(7):
   block(x+R.uniform(-.26,.26)*w,y+R.uniform(-.26,.26)*d,z,min(w,d)*R.uniform(.17,.48),min(w,d)*.15,h*R.uniform(.35,1),R.choice([1,2,3]),.02,R.uniform(-pi,pi))
 elif kind=='island' and name=='ISLAND2' and h>1.45:
  tube((x,y,z),(x,y,z+h*.82),.115,1,9,.065)
  for j in range(10):
   a=tau*j/10;t=(x+.42*cos(a),y+.42*sin(a),z+h*.94);end=(x+.85*cos(a),y+.85*sin(a),z+h*(.7+.1*sin(5*a)))
   for sign in [-1,1]:
    mid=(t[0]+sign*.15*sin(a),t[1]-sign*.15*cos(a),t[2]-.09)
    face([(x,y,z+h*.82),t,mid],4);face([t,end,mid],4)
 elif kind=='wood':
  for j in range(5):block(x,y+(j-2)*d/5,z,w,d/5-.01,h*(1-R.random()*.09),R.choice([1,2]),.012)
  for a in [-1,1]:block(x+a*w*.35,y,z,w*.062,d+.018,h+.012,0,.015)
 elif i%4==0 and min(w,d)>.7 and h>.65:
  rad=min(w,d)*.405
  tube((x,y,z),(x,y,z+h),rad,2,12)
  for a in [.07,.31,.78,.92]:tube((x,y,z+h*a),(x,y,z+h*(a+.06)),rad*1.07,3 if a==.78 else 0,12)
  tube((x,y,z+h),(x,y,z+h+.03),rad*.48,1,10)
 else:
  block(x,y,z,w,d,h,1,.036)
  if h>.4:
   for a in [-1,1]:
    block(x+a*w*.42,y,z,w*.075,d+.008,h,2,.013)
   for a in [.1,.86]:block(x,y,z+a*h,w+.01,d+.02,h*.05,3 if i%3==0 else 0,.008)
   if w>.75:
    block(x,y,z+.47*h,w*.63,d+.03,h*.31,0,.012)
    for j in range(4):block(x+(j-1.5)*w*.126,y,z+h*.57,w*.073,d+.045,h*.12,4 if j==0 else 2,.004)
  block(x,y,z+h-.015,w*.76,d*.81,.026,2,.009)
def export(key,idx):
 me=bpy.data.meshes.new(key);me.from_pydata([(x,-y,z) for x,y,z in v],[],[f[::-1] for f in faces]);me.update()
 obj=bpy.data.objects.new(key,me);col.objects.link(obj)
 obj.location=((idx%12)*2.8,-(idx//12)*2.8-row,0)
 attr=me.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
 pos=[];norm=[];rgb=[]
 for poly,paint in zip(me.polygons,paints):
  for j in poly.vertices:
   rgba=paint[:3]+(wind_weights[j],) if j in wind_weights else paint
   attr.data[j].color=rgba
   co=me.vertices[j].co;N=poly.normal
   pos.extend((co.x,co.z,-co.y));norm.extend((N.x,N.z,-N.y));rgb.extend(rgba)
 me.materials.append(material)
 # Explicit glTF arrays keep the names stable and avoid re-evaluating the full library per tile.
 tris=[j for tri in me.loop_triangles for j in tri.vertices]
 data=bytearray();views=[];acc=[]
 for values,typ,n in [(pos,'VEC3',3),(norm,'VEC3',3),(rgb,'VEC4',4),(tris,'SCALAR',1)]:
  raw=struct.pack('<%d%s'%(len(values),'I' if n==1 else 'f'),*values)
  views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw)))
  acc.append(dict(bufferView=len(views)-1,componentType=5125 if n==1 else 5126,count=len(values)//n,type=typ))
  data.extend(raw)
 acc[0].update(min=[min(pos[j::3]) for j in range(3)],max=[max(pos[j::3]) for j in range(3)])
 doc=dict(asset={'version':'2.0','generator':'Blender / Mission tiles'},scene=0,scenes=[{'nodes':[0]}],nodes=[dict(mesh=0,name=key)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2),indices=3,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.76))],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(data))])
 js=json.dumps(doc,separators=(',',':')).encode()
 js+=b' '*(-len(js)%4)
 (out/(key+'.glb')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data)
material=bpy.data.materials.new('Marine enamel and stone');material.use_nodes=True
nodes=material.node_tree.nodes;vc=nodes.new('ShaderNodeVertexColor');vc.layer_name='Color'
material.node_tree.links.new(vc.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
row=0;total=0
for name in sorted(set(sum(banks.values(),[]))-preserve):
 if requested and name not in requested:continue
 if '--pipes-only' in args and name!='PIPES':continue
 col=bpy.data.collections.new(name);scene.collection.children.link(col)
 kind=theme(name);pal=list(map(color,palette[kind].split()))
 if name=='PIPES':pal=list(map(color,pipe_tiles.COLORS.split()))
 raw=(root/'TERRAIN'/(name+'.MCD')).read_bytes()
 records=[raw[j:j+62] for j in range(0,len(raw),62)]
 opened={r[46] for r in records if (r[30] or r[35]) and r[46]}
 count=0
 for i,r in enumerate(records):
  wind_weights={}
  v=[];faces=[];paints=[];R=random.Random(name+str(i));key='%s_%02d'%(name,i)
  if name=='PIPES':pipe_tiles.build(i,block,tube,face,R)
  elif name in custom_banks:
   pal=list(map(color,mission_scenery.palette_for(name,i)))
   mission_scenery.build(name,i,r,block,tube,face,R,lofts)
  elif i in opened and not any(r[8:20]):
   panel(r[53]==1,2.4,False,True)
  elif r[53]==0:
   if r[32] and kind!='sea':continue
   surface(kind,i)
  elif r[53] in [1,2]:
   height=max([0]+[(j+1)*.2 for j,sl in enumerate(r[8:20]) if sl])
   if height:panel(r[53]==1,max(.35,height),r[30] or r[35],False)
  else:prop(kind,i,r)
  if v:export(key,count);count+=1
 row+=math.ceil(count/12)*2.8+3;total+=count
 print(name,count,flush=True)
print('TOTAL',total,flush=True)
if len(args)>2 and not args[2].startswith('--'):
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   view=area.spaces.active;view.overlay.show_overlays=False;view.shading.color_type='VERTEX'
   view.region_3d.view_location=(15,-11,0);view.region_3d.view_distance=32;view.clip_end=3000
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[2]).resolve()),compress=True)
