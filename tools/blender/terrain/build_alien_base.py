"""Build organic alien base terrain from TFTD MCD banks. Arguments: data_root glb_directory [library.blend]."""
import bpy, json, math, random, struct, sys
from pathlib import Path
from math import sin,cos,pi,tau
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root,out=map(Path,args[:2])
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def color(h):
 return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
def face(points,idx,f=1):
 start=len(v);v.extend(points);faces.append(tuple(range(start,len(v))))
 c=pal[idx];q=f if idx in (0,1,2,3,4,5,6,7) and len(points)==4 else f*R.uniform(.96,1.03)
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
def export(key,idx):
 me=bpy.data.meshes.new(key);me.from_pydata([(x,-y,z) for x,y,z in v],[],[f[::-1] for f in faces]);me.update()
 obj=bpy.data.objects.new(key,me);col.objects.link(obj)
 obj.location=((idx%12)*2.8,-(idx//12)*2.8-row,0)
 attr=me.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
 pos=[];norm=[];rgb=[]
 for poly,paint in zip(me.polygons,paints):
  for j in reversed(poly.vertices[:]):
   attr.data[j].color=paint
   co=me.vertices[j].co;N=poly.normal
   pos.extend((co.x,co.z,-co.y));norm.extend((N.x,N.z,-N.y));rgb.extend(paint)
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
 doc=dict(asset={'version':'2.0','generator':'Blender / Alien colony'},scene=0,scenes=[{'nodes':[0]}],nodes=[dict(mesh=0,name=key)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2),indices=3,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.76))],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(data))])
 js=json.dumps(doc,separators=(',',':')).encode()
 js+=b' '*(-len(js)%4)
 (out/(key+'.glb')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data)
material=bpy.data.materials.new('Alien colony | Nacre, brass and phosphor');material.use_nodes=True
nodes=material.node_tree.nodes;vc=nodes.new('ShaderNodeVertexColor');vc.layer_name='Color'
material.node_tree.links.new(vc.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
B=block
T=tube
def rod(a,b,r,c):T(a,b,r,c,8)
def disc(x,y,z,r,h,c,n=14):T((x,y,z),(x,y,z+h),r,c,n)
def ring(center,u,v,rad,width,c,n=16):
 def pt(i):return Vector(center)+(Vector(u)*cos(i*tau/n)+Vector(v)*sin(i*tau/n))*rad
 for j in range(n):rod(pt(j),pt(j+1),width,c)
def cushion(x,y,z,w,d,h,c):
 rings=[]
 for f,g in [(0,.78),(.25,.99),(.65,1),(.92,.84),(1,.5)]:
  def power(a):return math.copysign(abs(a)**.45,a)
  rings.append([(x+w*g*.5*power(cos(j*tau/16)),y+d*g*.5*power(sin(j*tau/16)),z+f*h) for j in range(16)])
 face(rings[0][::-1],c);face(rings[-1],c)
 for a,b in zip(rings,rings[1:]):
  for j in range(16):face([a[j-1],a[j],b[j],b[j-1]],c)


# Model coordinates are east, south, up. Each tile is 2 x 2 x 2.4 m.
pal=list(map(color,"bb748d d89e9b 884e73 533657 30243e 151728 936439 c79049 e2b16a 25526d 126b86 54f8ff 91ffe5 93ed60 ffd759 ff789f 54371e 9f7040 c9b0bd 423451 283044 454f64 122b40 87414d".split()))
flesh,pearl,mauve,plum,ink,dark,brass,gold,rim,blue,sea,cyan,ice,acid,sun,rose,umber,ochre,bone,purple,rock,stone,abyss,vein=range(len(pal))
def bulb(x,y,z,a,b,h,c,n=16,m=9):
 last=None
 for k in range(m+1):
  t=pi*(k/m-.5)
  cur=[(x+a*cos(t)*cos(j*tau/n),y+b*cos(t)*sin(j*tau/n),z+h*sin(t)) for j in range(n)]
  if last:
   for j in range(n):
    pts=[last[j-1],last[j],cur[j],cur[j-1]]
    face(pts if k not in [1,m] else pts[1:] if k==1 else pts[:3],c,.85+.14*k/m)
  last=cur
def line(points,r,c):
 for a,b in zip(points,points[1:]):rod(a,b,r,c)
def halo(x,y,z,r,t,c,n=20):ring((x,y,z),(1,0,0),(0,1,0),r,t,c,n)
def arc(x,y,z,r,h,t,c):
 line([(x+r*cos(j*pi/14),y,z+h*sin(j*pi/14)) for j in range(15)],t,c)
def flip():v[:]=[(y,2-x,z) for x,y,z in v]
def plinth(r=.75,h=.59):
 disc(1,1,.05,r,.14,plum,20)
 T((1,1,.17),(1,1,h),r*.97,flesh,20,r*.56)
 halo(1,1,.21,r*.92,.034,gold)
 for j in range(8):
  a=j*pi/4
  rod((1+r*.93*cos(a),1+r*.93*sin(a),.22),(1+r*.57*cos(a),1+r*.57*sin(a),h),.049,pearl)
 halo(1,1,h,r*.56,.052,rim)
def deck(i):
 if i in (81,82):
  a=[(0,0,0),(2,0,0),(0,2,0)] if i==81 else [(2,0,0),(2,2,0),(0,2,0)]
  face(a,ochre);return
 high=i in [38,68,69,70,71,72]
 B(1,1,-.14,2,2,.94 if high else .14,ochre,0)
 z=.8 if high else 0
 if high:
  for side in range(4):
   B(1,.06,0,2,.12,.73,mauve,.02)
   for k in range(5):B(1,.018,.09+k*.132,1.98,.04,.061,flesh,.012)
   flip()
 if i==12:
  halo(1,1,.015,.87,.051,gold)
  for a in range(8):disc(1+.63*cos(a*pi/4),1+.63*sin(a*pi/4),0,.102,.02,umber,9)
 if i in [68,70,71,80]:
  for a,b in [(0,0),(2,2)]:bulb(.27+.73*a,.27+.73*b,z,.27,.27,.047,flesh,10,4)
 if i in [69,70,72]:
  for a,b in [(0,2),(2,0)]:bulb(.27+.73*a,.27+.73*b,z,.27,.27,.047,flesh,10,4)
 if i==91:
  for r,c in [(.93,brass),(.82,ink),(.75,sea),(.65,cyan),(.56,sea)]:disc(1,1,.018+(1-r)*.076,r,.024,c,24)
  for a in range(12):
   t=a*pi/6
   bulb(1+.84*cos(t),1+.84*sin(t),.071,.051,.051,.038,ice,8,4)
def wall(i):
 door=i in [83,84,86,87,89,90,92,93]
 low=i in (66,67)
 h=.8 if low else 2.4
 if door:
  for x in (.041,1.959):B(x,.097,0,.082,.19,h,brass)
  B(1,.09,h-.08,2,.18,.08,gold)
  if i in [83,86,89,92]:
   for d in [-1,1]:
    if i<89:
     B(1+d*.461,.091,0,.92,.133,2.325,mauve,.04)
     bulb(1+d*.46,.098,1.19,.45,.111,1.14,flesh)
    else:
     B(1,.091,1.16+d*.58,1.87,.15,1.16,flesh,.05)
     B(1,.17,1.15+d*.045,1.8,.026,.025,rose,.007)
 elif i in (42,44,35,37):
  for k in range(9):
   B(.11+k*.22,.1,0,.209,.16,R.uniform(.17,1.44),R.choice([brass,mauve,flesh]))
 elif i in [7,8]:
  for x in (.14,1.86):T((x,.12,.045),(x,.12,h),.17,pearl,12,.055)
 else:
  membrane(h)
  if i in [0,2,9,10,66,67]:
   bulb(1,.22,.24,.91,.53,.27,mauve)
   for x,d in [(.14,1),(1.86,-1)]:
    line([(x+d*.23*(1-j/9)**2,.22+.64*(1-j/9)**4,.095+(h-.14)*j/9) for j in range(10)],.08,gold)
   if i in (9,10):
    bulb(1,.23,1.56,.814,.216,.723,ink)
    bulb(1,.29,1.56,.751,.226,.657,sea)
    for j in range(4):B(1,.508,1.39+.09*j,.63-.09*j,.019,.023,cyan,.005)
 if raw[53]==1:flip()
def specimen(i):
 plinth(.91,.53)
 bulb(1,1,1.224,.88,.88,.79,blue,22,14)
 bulb(1,1,1.245,.84,.85,.776,sea,24,14)
 halo(1,1,1.16,.883,.039,brass)
 if i==13:
  bulb(.814,1.61,1.74,.188,.103,.091,cyan)
  for j in range(5):
   a=j*tau/5
   T((1+.64*cos(a),1+.64*sin(a),.24),(1+.88*cos(a),1+.88*sin(a),1.2),.122,pearl,9,.037)
 else:
  for a in range(2):
   t=a*pi
   bulb(1+.27*cos(t),1.829,1.24+.16*sin(t),.18,.115,.31,rose if i!=54 else gold)
   for k in range(3):
    line([(1+.29*cos(t)+.14*sin(j*.59+k),1.866-.006*j,1.25-.075*j+.06*k) for j in range(9)],.023,ice if i!=54 else sun)
  ring((1,1.616,1.218),(1,0,0),(0,0,1),.649,.033,cyan)
def debris():
 for j in range(13):
  x,y=R.uniform(.22,1.78),R.uniform(.2,1.8)
  bulb(x,y,.118,R.uniform(.1,.24),R.uniform(.09,.21),R.uniform(.06,.22),R.choice([flesh,plum,brass,vein]),7,4)

def membrane(h):
 # A continuous bellows with veins converging at the septa. The phase and
 # depth agree at either side of a wall, including the reverse face.
 def pt(t,u,side):
  w=sin(pi*t)**2
  phase=6.5*pi*u+.58*sin(2*pi*t)+.53*cos(4*pi*t)
  thickness=.102+w*(.068+.049*sin(phase)+.022*cos(phase*2))
  return (2*t,.118+side*thickness,.018+u*(h-.047))
 for side in [1,-1]:
  for j in range(22):
   for k in range(12):
    a,b=k/12,(k+1)/12;lo,hi=j/22,(j+1)/22
    pts=[pt(a,lo,side),pt(a,hi,side),pt(b,hi,side),pt(b,lo,side)]
    face(pts if side==1 else pts[::-1],flesh,.81+.22*sin(9*lo+4*a))
  for root in [0,1]:
   sign=1-2*root
   line([(2*root+sign*(.037+.083*sin(j*.37)**2),.118+side*.105,.032+j*(h-.08)/14) for j in range(15)],.059,pearl)
   for j in range(5):
    u=.13+.18*j
    def strand(t,fork):
     a=root+sign*(.035+t*.421)
     x,y,z=pt(a,u+.079*sin(3.42*t+j*.9)+fork*.053*max(0,t-.5)*2,side)
     return x,y+.015*side,z
    line([strand(t/9,0) for t in range(10)],.024,vein)
    line([strand(t/9,1) for t in range(5,10)],.014,pearl)
    if j%2==0:bulb(*strand(.21,0),.055,.044,.049,rose,8,5)
 for z in [.03,h-.056]:rod((0,.11,z),(2,.11,z),.104,mauve)
def nacre(i):
 # A folded mantle around a recessed, tapered aperture, oriented into the room.
 bulb(1,.524,1.12,1.007,.423,1.205,mauve,24,14)
 bulb(1,.802,1.29,.47,.252,.905,abyss,22,13)
 for side in [-1,1]:
  for layer in range(4):
   rings=[]
   for j in range(19):
    a=j*pi/18
    g=sin(a)**.73
    x=1+side*(.165+.181*layer)*g*(1+.17*cos(a))
    y=.693+(.461-.092*layer)*g
    z=1.262+(.825+.083*layer)*cos(a)
    r=.03+(.097+.017*layer)*g
    rings.append([(x+cos(k*pi/5)*r,y+sin(k*pi/5)*r,z) for k in range(10)])
   for a,b in zip(rings,rings[1:]):
    for j in range(10):face([a[j-1],a[j],b[j],b[j-1]],[flesh,mauve,pearl,flesh][layer],.8+.16*cos(j*pi/5))
  for j in range(7):
   z=.33+j*.272
   line([(1+side*(.61+.47*t/8),.85-.57*t/8,z+.14*sin(t*.44+j)) for t in range(9)],.076,flesh)
  line([(1+side*.112*sin(pi*j/12),1.081,1.19+.68*cos(j*pi/12)) for j in range(13)],.025,sea if i!=73 else rose)
 for j in range(4):
  bulb(1,.93,1.11+j*.111,.065,.146,.056,cyan if i==5 else rose,10,5)
 f=.86/math.sqrt(2)
 v[:]=[(1.23+f*(x+y-2),1.23+f*(y-x),z) for x,y,z in v]
 # Fleshy roots close the gap between the diagonal mantle and the two adjoining walls.
 for side in [0,1]:
  for j in range(6):
   z=.18+j*.385
   def root_point(t):
    point=(.084+.37*t,1.99-.53*t,z+.086*sin(t*pi+j))
    return point if side==0 else (point[1],point[0],point[2])
   line([root_point(t/6) for t in range(7)],.182,flesh if j%2 else mauve)
   line([tuple(v+.107 if n<2 else v for n,v in enumerate(root_point(t/6))) for t in range(7)],.038,pearl)
 bulb(1,1,.278,.811,.811,.351,flesh,24,9)
 for j in range(9):
  a=j*tau/9
  line([(1+(.33+.063*t)*cos(a+.12*t),1+(.33+.063*t)*sin(a+.12*t),.46-.04*t) for t in range(9)],.058,mauve)
def chamber(i):
 i=45-i if i>=25 else i
 if i==20:
  bulb(1,.88,.463,.83,.794,.41,mauve)
  bulb(1,.926,.643,.711,.73,.314,acid)
  arc(1,1.47,.76,.736,.798,.116,plum)
  arc(1,1.483,.76,.715,.762,.046,rim)
  T((1,1.43,.907),(1,2,.907),.508,plum,20)
  for j in range(4):bulb(.64+.246*j,.691,.929,.075,.075,.079,ice,9,5)
 else:
  # Narrow collars cross the tile boundary, with a full curved silhouette between.
  if i!=17:T((1,0,.907),(1,2,.907),.494,plum,20)
  else:T((1,0,.907),(1,.89,.907),.494,plum,20)
  bulb(1,1,.943,.922,.965,.898,mauve,30,22)
  for y in ([.04,.16] if i==17 else [.04,.16,1.84,1.96]):
   ring((1,y,.907),(1,0,0),(0,0,1),.515,.045,sea if y in [.04,1.96] else plum,24)
  for j in range(8):
   a=j*tau/8+.24
   def cord(k):
    t=k*pi/16
    return (1+.916*sin(t)*cos(a+.25*sin(2*t)),1+.955*cos(t),.943+.899*sin(t)*sin(a+.25*sin(2*t)))
   line([cord(k) for k in range(3,14)],.026,vein)
   line([cord(k) for k in range(10,14)],.058,sea)
   bulb(*cord(10),.068,.068,.068,sea,10,6)
   if j in [0,2]:bulb(*cord(5),.045,.053,.065,ice,8,5)
  for side in [-1,1]:
   bulb(1+.49*side,1,.189,.247,.53,.175,plum)
  if i==17:
   for j in range(3):
    bulb(1,1.927+j*.015,.951,.246-j*.062,.042,.222-j*.054,[plum,sea,cyan][j],14,7)
 if raw_i>=25:flip()

def organic(i):
 if raw[53]==0:deck(i)
 elif raw[53] in (1,2):wall(i)
 elif i in (5,33,73):nacre(i)
 elif i in (6,45,75,76,77):
  x,y=.108,.108
  rod((x,y,0),(x,y,2.4),.077,rim)
  if i==6:bulb(.16,.16,.22,.238,.238,.3,flesh)
 elif i in [13,53,54]:specimen(i)
 elif i in (15,16,95):
  plinth(.57,.41)
  for k in range(5):
   a=k*tau/5
   T((1+.29*cos(a),1+.29*sin(a),.18),(1+.2*cos(a),1+.2*sin(a),1.99 if i==15 else .72),.118,flesh,10,.025)
  rod((1,1,.19),(1,1,2.22 if i!=16 else .54),.034,sun if i==15 else cyan)
  bulb(1,1,.61,.104,.104,.14,sun)
 elif 17<=i<=20 or 25<=i<=28:chamber(i)
 elif i in (34,36,39,40):
  plinth(.864,.42)
  if i==39:B(1,1,1.77,1.75,1.75,.15,brass)
  if i==40:disc(1,1,.52,.69,.117,flesh)
  if i in [34,36]:rod((.087,.087,0),(.087,.087,2.4),.055,gold)
 elif i in (46,47):
  # One shell bridges two successive cells along the north/south axis.
  end=0 if i==46 else 2
  y=.72 if i==46 else 1.28
  for x in [.34,1.66]:
   bulb(x,y,.15,.259,.239,.11,mauve)
   rod((x,y,.11),(x,y,1.42),.071,pearl)
  T((1,end,1.44),(1,y,1.44),.781,sea,24)
  bulb(1,y,1.44,.78,.67,.78,blue if i==47 else sea,24,12)
  for d in [.18,.35,.52]:
   arc(1,end+(.97*d if i==46 else -.97*d),1.44,.784,.795,.031,cyan if i==46 else rim)
  if i==46:bulb(1,1.33,1.44,.26,.086,.21,cyan)
 elif i in (50,51):
  plinth(.622,1.33)
  T((1,.05,1.66),(1,1.94,1.66),.458,plum,16)
  for j in range(6):
   y=.1+j*.344
   ring((1,y,1.66),(1,0,0),(0,0,1),.47,.047,gold)
  bulb(1,1.95,1.66,.25,.041,.25,sun)
  if i==51:flip()
 elif 60<=i<=65:
  def fence(a,b):
   x,y=a;u,w=b
   for z in [.08,.84]:rod((x,y,z),(u,w,z),.039,gold)
   for j in range(9):
    t=j/8
    rod((x+(u-x)*t,y+(w-y)*t,.08),(x+(u-x)*t,y+(w-y)*t,.84),.021,sea if j%4 else rim)
   for z in [.26,.47,.65]:rod((x,y,z),(u,w,z),.013,ink)
  if i in [60,61]:fence((0,.06),(2,.06))
  else:
   fence((0,.05),(1.95,.05));fence((1.95,.05),(1.95,2))
  for j in range([0,1,0,1,3,2][i-60]):flip()
 elif i==78:
  B(1,1,-.01,2,2,2.402,rock,0)
  for j in range(3):
   bulb(.48+.5*j,1.03,2.29,.5,.83,.246,stone,8,5)
 else:debris()
def secondary(i):
 if i==0:specimen(0)
 elif i in (1,2):
  base=.8*(i-1)
  for j in range(4):
   y=1.75-.5*j
   B(1,y,0,2,.5,base+.2*(j+1),mauve,.012)
   B(1,y,base+.2*(j+1)-.062,2,.5,.062,pearl,.015)
   B(1,y+.249,base+.2*(j+1)-.089,1.76,.012,.026,cyan,.004)
 elif i==3:
  plinth(.88,.44)
  disc(1,1,.43,.31,1.31,mauve,20)
  bulb(1,1,1.74,.312,.312,.29,pearl)
  for j in range(6):
   halo(1,1,.54+j*.169,.434,.096,flesh if j%2 else gold)
  bulb(1,1,2.03,.127,.127,.073,rose)
 elif i==5:
  for j in range(24):
   a,b=tau*j/24,tau*(j+1)/24
   face([(1+r*cos(t),1+r*sin(t),.01) for r,t in [(1/max(abs(cos(a)),abs(sin(a))),a),(1/max(abs(cos(b)),abs(sin(b))),b),(.77,b),(.77,a)]],ochre)
   face([(1+.77*cos(a),1+.77*sin(a),0),(1+.77*cos(b),1+.77*sin(b),0),(1,1,0)],brass)
  halo(1,1,.02,.794,.047,gold)
 elif i==6:
  T((1,1,.024),(1,1,1.56),.32,flesh,20,.897)
  for j in range(12):
   a=j*tau/12
   rod((1+.34*cos(a),1+.34*sin(a),.09),(1+.89*cos(a),1+.89*sin(a),1.55),.037,pearl)
  halo(1,1,1.56,.869,.084,mauve)
  disc(1,1,1.554,.792,.021,ink,20)
  for j in range(14):
   a=j*2.4;r=.16+.45*j/14
   bulb(1+r*cos(a),1+r*sin(a),1.599,.104,.129,R.uniform(.064,.208),acid if j%2 else sea,9,5)
 elif i==8:
  for j in range(22):
   x,y,z=R.uniform(.24,1.76),R.uniform(.24,1.76),R.uniform(.18,2.2)
   bulb(x,y,z,.029,.029,.062,cyan,6,4)
 elif i==9:
  B(1,1,-.12,2,2,.12,brass,0)
  disc(1,1,.011,.86,.021,sun,24)
  for j in range(16):
   a=j*tau/16
   bulb(1+.79*cos(a),1+.79*sin(a),.12,.044,.044,.11,sun,7,4)
 else:debris()
def third(i):
 if i>=2:wall(i);return
 disc(1,1,.09,.93,.126,plum,28)
 halo(1,1,.228,.883,.081,rose)
 if i==0:
  disc(1,1,.208,.863,1.89,plum,24)
  for j in range(24):
   a=j*tau/24
   rod((1+.864*cos(a),1+.864*sin(a),.26),(1+.864*cos(a),1+.864*sin(a),2.1),.073,flesh)
  for z in [.37,.85,1.33,1.81]:halo(1,1,z,.925,.021,sea)
  bulb(1,1,2.102,.942,.942,.261,mauve,24,9)
  bulb(1,1,2.345,.141,.141,.04,sun)
def psionic(i):
 if not i:
  B(1,1,-.132,2,2,.132,blue,0)
  for j in range(9):
   B(1,.11+.222*j,.009,2,.033,.012,cyan,0)
   B(.11+.222*j,1,.008,.033,2,.012,sea,0)
  return
 plinth(.97,.498)
 bulb(1,1,.815,.938,.938,.624,blue,24,12)
 for j in range(12):
  a=j*tau/12
  bulb(1+.858*cos(a),1+.858*sin(a),.809,.142,.142,.212,sun if j%2 else brass)
 for z,r in [(.51,.883),(1.059,.9),(1.319,.601)]:halo(1,1,z,r,.043,gold,28)
 for j in range(2):
  line([(1+.524*cos(k*.19+pi*j),1+.524*sin(k*.19+pi*j),1.33+.028*k) for k in range(36)],.031,ice if j else sun)
def entry(i):
 # Same technology as the lower colony. These records have a distinct
 # animation sequence and different local ids, including two particle-only cells.
 if i in (0,1,2,6):
  secondary(i)
 elif i==3:
  # Telescoping central spine surrounded by two contractile collars.
  B(1,1,0,1.82,1.82,.14,brass,.09)
  cushion(1,1,.105,1.79,1.79,.46,mauve)
  for z,r,c in [(.37,.82,flesh),(.53,.72,pearl),(.60,.63,plum),(.76,.62,flesh),(.89,.57,mauve),(1.06,.48,gold)]:
   disc(1,1,z,r,.135,c,24)
   halo(1,1,z+.08,r,.047,c,24)
  for j in range(16):
   a=tau*j/16
   line([(1+r*cos(a),1+r*sin(a),z) for z,r in [(.22,.83),(.49,.77),(.66,.588),(.9,.57),(1.12,.46)]],.036,pearl)
  T((1,1,1.13),(1,1,2.04),.285,flesh,24,.201)
  bulb(1,1,2.035,.204,.204,.222,pearl,20,10)
  for j in range(6):halo(1,1,1.17+.136*j,.281-.012*j,.019,rose,20)
 elif i==4:
  plinth(.87,.44)
  for j in range(6):
   bulb(1+.094*j,1-.07*j,.38+.126*j,.51-.053*j,.46-.041*j,.17,flesh if j%2 else mauve)
 elif i==5:
  secondary(5)
 elif i==7:
  bulb(1,1,.11,.91,.72,.13,mauve)
  for j in range(7):
   bulb(.38+.20*j,1+.16*sin(j*4),.21,.10,.25,.12,acid if j%2 else sea)
 elif i in (8,11):
  # The shader moves a bubble as a rigid cluster using its height band.
  for j in range(9 if i==11 else 18):
   a=j*2.399;r=R.uniform(.075,.235) if i==11 else R.uniform(.30,.81)
   x,y=1+r*cos(a),1+r*sin(a)
   z=.12+.24*(j%9)
   size=R.uniform(.028,.054) if i==11 else R.uniform(.041,.075)
   bulb(x,y,z,size,size,size,sea if i==11 else cyan,9,5)
   bulb(x+.24*size,y+.46*size,z+.73*size,.34*size,.34*size,.26*size,ice,7,4)
 elif i==9:
  B(1,1,-.14,2,2,.14,brass,0)
  cushion(1,1,.002,1.90,1.90,.041,gold)
  disc(1,1,.044,.83,.012,sun,32)
  for r,c in [(.82,rim),(.67,gold),(.44,rim)]:halo(1,1,.059,r,.016,c,24)
  for j in range(9):
   a=j*2.4;r=.69*((j+.5)/9)**.5
   bulb(1+r*cos(a),1+r*sin(a),.11,.034,.034,.052+.052*(j%3),sun,8,5)
 elif i==10:
  B(1,1,-.12,2,2,.12,sea,0)
  for j in range(8):
   B(1,.125+.25*j,.003,2,.022,.014,ice,0)
   B(.125+.25*j,1,.004,.022,2,.013,ice,0)


row=0
for name,make in [('ORGANIC1',organic),('ORGANIC2',secondary),('ORGANIC3',third),('PSYNOM',psionic),('ENTRY',entry)]:
 col=bpy.data.collections.new(name);scene.collection.children.link(col)
 records=(root/'TERRAIN'/(name+'.MCD')).read_bytes()
 for raw_i in range(len(records)//62):
  key='%s_%02d'%(name,raw_i);v=[];faces=[];paints=[];R=random.Random(key)
  raw=records[62*raw_i:62*raw_i+62]
  make(raw_i)
  export(key,raw_i)
 row+=math.ceil(len(records)/62/12)*2.8+4
print('COLONY',len(scene.objects),flush=True)
if len(args)>2:
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[2]).resolve()),compress=True)
