"""blender -b -P build_liner.py -- <data root> <model folder> [library.blend]
Build original modular scenery. Cruise Liner models, keyed by terrain bank and record number.
One object per record in the library, one vertex-painted draw surface per GLB.
"""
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
 c=pal[idx];q=f if idx in (25,27,28,29) and len(points)==4 else f*R.uniform(.96,1.03)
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
 doc=dict(asset={'version':'2.0','generator':'Blender / Cruise Liner'},scene=0,scenes=[{'nodes':[0]}],nodes=[dict(mesh=0,name=key)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2),indices=3,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.76))],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(data))])
 js=json.dumps(doc,separators=(',',':')).encode()
 js+=b' '*(-len(js)%4)
 (out/(key+'.glb')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data)
material=bpy.data.materials.new('Cruise Liner | Enamel, canvas and steel');material.use_nodes=True
nodes=material.node_tree.nodes;vc=nodes.new('ShaderNodeVertexColor');vc.layer_name='Color'
material.node_tree.links.new(vc.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
# Distances are in Godot units. North is y=0. The deck datum is at z=.112.
ink,steel,silver,ivory,cream,gold,teal,glass,rust,red,wood,oak,cloth,linen,fern,black,green,blue,white,grey,water,foam=range(22)
pal=list(map(color,"18252e 496071 a0afb0 e2dbc0 b7ae94 eebb49 188782 21505f 904834 c13d23 995322 c08a4c c27e8e f2e6c8 709232 202327 246358 556f85 f5f7ee 777b78 156d76 52b3b0".split()))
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
def floor(c,trim):
 # Butt-jointed slab, with no inset, border or corner rivets.
 B(1,1,-.17,2,2,.17,c,0)
def stair(east,high):
 for j in range(6):
  t=2-(j+.5)/3;h=(j+1)*.2+1.2*high
  x,y=(t,1) if east else (1,t)
  B(x,y,h-.115,.35 if east else 1.84,1.84 if east else .35,.108,steel,.01)
  B(x+(.14 if east else 0),y+(0 if east else .14),h-.04,.043 if east else 1.83,1.83 if east else .043,.05,gold,.006)
 for d in [.17,1.83]:
  p=lambda x,z:(x,d,z) if east else (d,x,z)
  rod(p(2,.02+1.2*high),p(0,1.22+1.2*high),.076,silver)
def wall(i,west,c,style):
 def b(x,z,w,h,m,d=.16,y=.085):
  if west:B(y,x,z,d,w,h,m,.009)
  else:B(x,y,z,w,d,h,m,.009)
 def p(x,y,z):return (y,x,z) if west else (x,y,z)
 if style=='rail':
  slope=i in range(17,26)
  z=0 if i in [18,25] else 1.15
  for x in [.065,1.935]:
   low=(2-x)*.6 if slope else 0
   if i in [17,23]:low-=1.15
   b(x,low,.08,1.16,ivory,.09)
  for h in [.27,.67,1.12]:
   k= -1.15 if i in [17,23] else 0
   rod(p(0,.085,h+k+(1.2 if slope else 0)),p(2,.085,h+k),.054 if h>1 else .033,gold if h>1 else ivory)
  return
 if style in ['door','open']:
  for x in [.095,1.905]:b(x,0,.19,2.4,steel,.24,.12)
  b(1,2.18,1.62,.22,steel,.24,.12)
  b(1,.09,1.64,.045,gold,.25,.13)
  if style=='open':return
  b(1,.11,1.63,2.07,c)
  for side in [-1,1]:
   y=.085+side*.086
   b(1,1.32,1.62,.106,rust,.021,y)
   b(1,1.43,.78,.39,ink,.026,y)
   b(1,1.475,.68,.3,glass,.028,y+side*.007)
   b(1.57,.85,.09,.36,gold,.06,y+side*.04)
   b(1,.24,1.18,.24,steel,.03,y)
   for j in range(3):b(1,.283+j*.064,1.02,.019,ink,.034,y+side*.016)
  return
 if style=='sheet':
  b(1,0,2,2.4,c,.112)
  for j in range(8):b((j+.5)*.25,.12,.084,2.16,c,.19)
  for z in [.015,2.29]:b(1,z,2,.105,steel,.21)
  return
 if style=='window':
  b(1,0,2,1.02,c);b(1,2.01,2,.39,c)
  for x in [.13,1.87]:b(x,1.02,.26,.99,steel)
  for z in [1,1.96]:b(1,z,1.55,.08,steel,.23)
  b(1.0,1,.054,1.02,steel,.19)
  return
 b(1,0,2,2.25,c)
 for z,h,m in [(.09,.18,steel),(2.24,.16,cream),(.29,.034,teal)]:b(1,z,2,h,m,.192)
 for x in [.22,1.78]:
  for z in [.44,2.1]:
   rod(p(x,-.024,z),p(x,.191,z),.021,steel)
 for x in [.045,1.955]:b(x,.27,.06,1.97,cream,.184)
 for x in [.32,1.68]:
  b(x,1.93,.17,.052,silver,.216)
 b(1,.93,2,.043,cream,.185)
 if style=='port':
  for sign in [-1,1]:
   y=.085+sign*.084
   for r,l,m in [(.394,.036,steel),(.332,.046,ink),(.282,.05,glass)]:
    T(p(1,y,1.48),p(1,y+sign*l,1.48),r,m,18)
   for j in range(8):rod(p(1+.36*cos(j*pi/4),y,1.48+.36*sin(j*pi/4)),p(1+.36*cos(j*pi/4),y+sign*.052,1.48+.36*sin(j*pi/4)),.024,silver)
def hull(i):
 ends={0:((0,2),(2,0)),2:((0,2),(2,0)),3:((1.94,0),(1.94,2)),4:((1,0),(0,2)),5:((2,0),(1,2)),6:((2,0),(0,2)),7:((0,0),(1,2)),9:((0,0),(1,2)),10:((1,0),(2,2)),11:((0,0),(2,2)),12:((0,0),(2,2)),13:((1.94,0),(1.94,2))}
 (x,y),(a,b)=ends[i]
 for z,h,w,c in [(0,2.27,.135,ink),(.28,.083,.155,rust),(2.26,.14,.19,cream)]:
  B((x+a)/2,(y+b)/2,z,math.hypot(a-x,b-y)+.04,w,h,c,.008,math.atan2(b-y,a-x))
def bunk(head,broken):
 # Joined at the south edge of the head and north edge of the foot.
 y=.18 if head else 1.83
 for x in [.32,1.68]:
  B(x,y,.105,.095,.1,.5,steel)
  B(x,1,.34,.09,2,.22,wood,.012)
 B(1,1,.45,1.47,2,.105,wood)
 B(1,1,.54,1.4,2,.18,linen,.055)
 B(1,y,.43,1.52,.12,.63 if head else .34,oak)
 for x in [.295,1.705]:
  B(x,y,.115,.105,.133,.98 if head else .696,wood)
  disc(x,y,1.087 if head else .806,.07,.048,gold,8)
 for x in [.345,1.655]:
  B(x,1.53 if head else .887,.872,.021,.91 if head else 1.74,.009,rust,0)
 if head:
  cushion(1,.54,.7,1.18,.6,.26,white)
  B(1,1.49,.694,1.44,1.025,.18,cloth,.052)
  B(1,1.052,.834,1.43,.19,.078,linen,.028)
 else:
  B(1,.864,.696,1.44,1.74,.18,cloth,.035)
  for y0 in [1.31,1.42]:B(1,y0,.875,1.37,.043,.006,gold,0)
 for x in [.31,1.69]:B(x,1.48 if head else .85,.59,.084,1.04 if head else 1.7,.224,rust,.025)
 for j in range(3):
  yy=(1.25 if head else .24)+j*(.235 if head else .37)
  xx=.38 if j%2 else 1.62
  rod((xx,yy,.863),(xx+(.32 if j%2 else -.32),yy+.052,.877),.016,cloth)
 # A narrow strip of stitched binding down the edge of the blanket.
 for x in [.32,1.68]:
  B(x,1.51 if head else .858,.818,.024,.97 if head else 1.69,.038,gold,.005)
 if broken:B(1,1,.88,.32,1.35,.083,ink,.02,.43)
def cabinet(tall,c=oak):
 h=2.07 if tall else 1.02
 B(1,.91,.15,1.54,1.18,h,wood)
 for x in [.63,1.37]:
  B(x,1.527,.205,.694,.053,h-.116,c)
  B(x,1.561,.31,.565,.03,h-.33,wood)
  for j in range(3):B(x,1.587,h-.14-j*.082,.32,.033,.028,ink,.004)
  B(.94 if x<1 else 1.06,1.604,.17+h*.4,.038,.072,.25,gold,.01)
 B(1,.92,h+.15,1.61,1.27,.075,c)
def crate(i):
 h=1.12 if i==68 else 1.91
 B(1,1,.12,1.67,1.67,h,wood)
 for d in [.165,1.835]:
  for j in range(5):
   v=.385+j*.307
   B(v,d,.17,.3,.035,h-.1,oak,.006)
   B(d,v,.17,.035,.3,h-.1,oak,.006)
  for e in [.2,1.8]:
   B(d,e,.13,.14,.15,h,wood)
  for z in [.13,h-.005]:
   B(1,d,z,1.78,.123,.13,wood)
   B(d,1,z,.13,1.78,.13,wood)
  rod((.21,d,.21),(1.79,d,h-.016),.091,wood)
  rod((d,.21,.21),(d,1.79,h-.016),.091,wood)
 for j in range(5):B(.37+j*.314,1,h+.121,.3,1.58,.025,oak,.004)
 for x in [.39,1.61]:B(x,1,h+.12,.14,1.7,.045,oak,.009)
 if i==67:B(1.2,1.865,.6,.47,.02,.35,linen,.005)
def drum(c):
 disc(1,1,.12,.659,1.36,c,20)
 for z in [.12,.52,1,1.45]:disc(1,1,z,.687,.059,steel,20)
 disc(1,1,1.507,.61,.015,c,20)
 disc(.69,1.2,1.52,.093,.044,ink,10)
 disc(.69,1.2,1.56,.065,.027,silver,10)
 for z in [.21,1.37]:disc(1,1,z,.666,.025,cream,20)
 B(1,1.66,.69,.31,.023,.21,linen)
 for j in range(2):B(1,1.673,.74+.063*j,.204,.021,.025,rust,0)
def galley(i):
 if i==1:
  disc(1,1,.15,.18,.49,steel)
  for j in range(5):rod((1,1,.2),(1+.53*cos(j*tau/5),1+.53*sin(j*tau/5),.15),.051,ink)
  cushion(1,1,.62,1.21,1.11,.24,teal)
  B(.49,1,.82,.18,1.16,.77,teal,.08)
  B(.37,1,.44,.093,.11,.83,steel)
  for y in [.43,1.57]:
   B(.88,y,.74,.072,.068,.31,steel)
   B(.87,y,1.03,.69,.09,.062,ink)
 elif i in [2,3,20,21,22,23,24,25]:
  for x in [.35,1.65]:
   for y in [.34,1.66]: B(x,y,.11,.117,.117,.92,steel)
  B(1,1,.93,1.89,1.82,.15,wood if i>=20 else steel)
  B(1,1,1.08,1.95,1.88,.075,oak if i>=20 else silver)
  if i==2:
   for x in [.26,1.74]:
    B(x,1,1.16,.012,1.48,.008,grey,0)
    for y in [.26,1.74]:disc(x,y,1.157,.034,.009,steel,6)
  if i==22:B(1,1,1.156,.85,.42,.04,rust)
  if i in [23,24]:
   disc(.83,1,1.16,.17,.48,teal)
   for j in range(7):
    x=.83+.44*cos(tau*j/7);y=1+.38*sin(tau*j/7)
    rod((.83,1,1.52),(x,y,1.88),.023,green)
    disc(x,y,1.85,.123,.13,gold if j%2 else cloth,7)
 elif i==18:
  B(1,1,.13,1.75,1.59,.48,wood)
  B(1,.33,.56,1.75,.415,1.01,rust,.125)
  cushion(1,1.17,.52,1.34,1.21,.33,red)
  for x in [.26,1.74]:B(x,1,.54,.33,1.68,.68,rust,.112)
 else:
  h=1.97 if i in [0,5] else .93
  B(1,1,.12,1.74,1.47,h,steel)
  B(1,1,h+.12,1.81,1.56,.066,ivory if i==4 else silver)
  count=4 if i==0 else 2
  for j in range(count):
   z=.155+j*h/count
   B(1,1.763,z,1.62,.052,h/count-.046,silver)
   B(1,1.813,z+h/count-.177,.63,.057,.056,ink,.009)
  if i==4:
   for x in [.55,1.45]:
    for y in [.63,1.37]:
     disc(x,y,1.13,.32,.043,ink);disc(x,y,1.17,.21,.025,grey)
   B(1,1.82,.21,1.45,.047,.51,glass)
   for j in range(5):rod((.37+j*.31,1.82,.95),(.37+j*.31,1.93,.95),.077,ink)
  if i==6:
   B(1,1,1.121,1.28,.89,.04,steel,.015)
   for x in [.35,1.65]:B(x,1,1.14,.054,.95,.061,ivory)
   for y in [.51,1.49]:B(1,y,1.14,1.36,.055,.061,ivory)
   rod((1,.42,1.13),(1,.42,1.61),.054,silver);rod((1,.42,1.61),(1,.86,1.61),.054,silver)
   disc(1,1,1.16,.073,.016,ink)
  if i==9:
   disc(.81,1,1.12,.22,.59,fern);disc(.81,1,1.71,.127,.16,gold)
def equipment(i):
 if i<=9 or i in range(18,26):galley(i);return
 if i in [10,11]:
  for x in [.38,1.62]:
   B(x,1,.14,.14,1.95,.14,ink)
   B(x,.23,.16,.15,.16,2.2,steel)
  for z in [.37,2.17]:B(1,.25,z,1.35,.22,.12,steel)
  B(1,.29,.32,.44,.18,1.01,gold)
 elif 12<=i<=17:
  B(1,1,.26,1.67,1.68,.6,gold,.065)
  for x in [.25,1.75]:
   for y in [.42,1.58]:T((x-.13,y,.34),(x+.13,y,.34),.243,black,12)
  if i in [14,15]:
   B(1,1,.87,1.23,1.24,.12,ink)
   for y in [.25,1.75]:B(1,y,.83,1.72,.18,.37,gold)
   for x in [.25,1.75]:B(x,1,.83,.18,1.72,.37,gold)
  else:
   B(1,.51,.84,1.61,.71,.64,gold,.116)
   for j in range(6):B(.5+.2*j,.53,1.48,.09,.41,.018,black,.004)
   B(1,1.4,.88,1.12,.66,.23,ink)
   ring((1,1.1,1.38),(1,0,0),(0,.6,.8),.21,.029,black)
 elif i==26:
  for j in range(7):
   z=2.25-j*.192
   ring((1,1,z),(1-j%2,j%2,0),(0,0,1),.124,.028,steel,8)
  for a in [-1,1]:
   rod((1,1,1.03),(1+a*.51,1,.42),.051,steel)
   rod((1+a*.51,1,.42),(1,1,.17),.06,steel)
 elif i in [27,28]:
  wall(i,i==28,wood,'panel')
 elif i in [29,30]:
  for x in [.5,1.5]:
   for y in [.5,1.5]:
    B(x,y,0,.122,.122,2.4,cream)
    for j in range(2):
     rod((x,y,1.2*j),(2-x,y,1.2*j+1.2),.04,ivory)
     rod((x,y,1.2*j),(x,2-y,1.2*j+1.2),.04,ivory)
  for z in [.06,1.17,2.28]:B(1,1,z,1.23,1.23,.116,steel)
 elif i in [31,32,33,34]:
  along=i>=33
  def p(t,u,z):return (u,t,z) if along else (t,u,z)
  for u in [.53,1.47]:
   for z in [.52,2.06]:rod(p(0,u,z),p(2,u,z),.108,cream)
   for j in range(2):rod(p(j,u,.52 if not j else 2.06),p(j+1,u,2.06 if not j else .52),.054,ivory)
  for j in [.34,1.66]:rod(p(j,.53,.53),p(j,1.47,.53),.065,steel)
 else:
  B(1,1,.23,1.93,1.87,.32,cream)
  B(1,1,.55,1.59,1.64,1.36,glass if i==37 else steel)
  for x in [.18,1.82]:
   for y in [.18,1.82]:B(x,y,.53,.12,.12,1.53,ivory)
  B(1,1,1.93,1.92,1.96,.23,ivory)
  B(1,1.85,.5,1.84,.11,.24,gold)
  if i==37:
   # The trolley hangs from the adjoining gantry, not from empty space.
   for x in [.35,1.65]:
    B(x,.05,2.074,.17,2.22,.16,steel)
    rod((x,-.56,2.12),(x,.24,1.24),.053,gold)
    T((x-.115,-.55,2.2),(x+.115,-.55,2.2),.158,ink)
   for t in [.55,1.45]:
    B(t,1.842,.8,.049,.057,1.16,ivory)
    B(1.842,t,.8,.057,.049,1.16,ivory)
   B(1,1.85,1.89,1.78,.1,.081,gold)
def engine(i,drive=False):
 # Two tiles across, with a common bedplate and a continuous exhaust receiver.
 port=i in [9,10]
 def x(t):return 2-t if port else t
 def pipe(points,r,c):
  for a,b in zip(points,points[1:]):T(a,b,r,c,12)
 def line(t,z,r,c):
  T((x(t),0,z),(x(t),2,z),r,c,16)
  for y in [.08,1.87]:T((x(t),y,z),(x(t),y+.051,z),r+.028,silver,16)
 def bolts(cx,cy,z,rad,count):
  for j in range(count):disc(cx+rad*cos(tau*j/count),cy+rad*sin(tau*j/count),z,.043,.046,silver,6)
 B(x(.935),1,.12,1.87,2,.19,ink,0)
 B(x(.87),1,.31,1.74,2,.15,steel,0)
 B(x(.73),1,.46,1.46,2,.87,green,0)
 for y in [.11,1.89]:
  B(x(1.5),y,.32,.26,.13,.98,green,.036)
  disc(x(1.77),y,.31,.068,.085,grey,6)
 B(x(.81),1,1.27,1.62,2,.103,teal,0)
 for r,t,c in [(.385,1.52,ink),(.348,1.563,steel),(.286,1.595,green),(.123,1.621,silver)]:
  T((x(1.45),1,.86),(x(t),1,.86),r,c,16)
 for j in range(8):
  a=j*pi/4;y=1+.316*cos(a);z=.86+.316*sin(a)
  rod((x(1.54),y,z),(x(1.601),y,z),.033,silver)
 line(1.76,.465,.057,rust)
 if drive:
  # A flange, flywheel guard and short shaft facing the service aisle.
  B(x(.74),.49,1.34,1.47,.99,.41,green,.06)
  B(x(.56),1.16,.53,1.11,1.12,.99,steel,.16)
  if port:
   for rad,y,c in [(.94,1.71,ink),(.86,1.78,green),(.73,1.824,steel),(.62,1.85,ink),(.31,1.91,silver),(.208,1.99,steel)]:
    T((2,1.35,1.088),(2,y,1.088),rad,c,28)
   for j in range(14):
    a=j*tau/14;xx=2+.785*cos(a);z=1.088+.785*sin(a)
    rod((xx,1.77,z),(xx,1.823,z),.041,silver)
   for j in range(8):
    a=j*pi/4
    rod((2,1.856,1.088),(2+.58*cos(a),1.856,1.088+.58*sin(a)),.044,steel)
  else:
   T((.85,0,1.77),(.85,.61,1.77),.33,steel,20)
   for radius,xx,c in [(.544,1.35,steel),(.435,1.47,silver),(.35,1.52,black),(.18,1.59,grey)]:
    T((.46,.61,1.79),(xx,.61,1.79),radius,c,22)
   for j in range(10):
    a=j*tau/10
    rod((1.524,.61,1.79),(1.524,.61+.32*cos(a),1.79+.32*sin(a)),.021,silver)
  B(x(1.44),1.547,1.37,.54,.48,.35,red)
  for j in range(3):B(x(1.44),1.43+.11*j,1.72,.37,.048,.033,black)
  return
 if port:
  # Head casting, rocker covers, fuel line and four tie bolts.
  for r,z,h,c in [(.743,1.34,.133,black),(.698,1.462,.404,green),(.738,1.867,.104,steel),(.624,1.966,.103,grey),(.515,2.062,.087,ink)]:
   disc(1.28,1,z,r,h,c,20)
  bolts(1.28,1,1.974,.674,10)
  for y in [.78,1.22]:
   B(1.28,y,2.112,.815,.35,.14,steel,.065)
   for xx in [1,1.56]:disc(xx,y,2.25,.052,.044,silver,6)
  line(1.67,1.514,.119,steel)
  line(1.79,1.85,.052,gold)
  for y in [.62,1.38]:
   pipe([(.266,y,1.44),(.266,y,1.94),(.43,y,2.11),(.823,y,2.11)],.052,oak)
   disc(.266,y,1.72,.089,.147,silver,8)
  disc(.47,1,1.37,.146,.46,rust)
  disc(.47,1,1.83,.162,.082,gold)
 else:
  # Exhaust trunk with clamps, curved branch, oil filters and injection rail.
  line(.846,1.823,.333,steel)
  line(1.596,1.473,.10,gold)
  line(1.761,1.219,.048,red)
  for y in [.23,1.77]:
   T((.846,y-.043,1.823),(.846,y+.043,1.823),.373,silver,18)
   B(.85,y,1.32,.58,.139,.28,ink)
  pipe([(0,1,1.68),(.22,1,1.68),(.447,1,1.822),(.77,1,1.822)],.226,rust)
  T((0,1,1.68),(.082,1,1.68),.274,grey,14)
  for y in [.61,.99,1.37]:
   disc(1.39,y,1.39,.148,.483,ivory)
   disc(1.39,y,1.87,.159,.116,ink)
   disc(1.39,y,1.985,.063,.04,gold,6)
   pipe([(1.39,y,1.997),(1.17,y,2.06),(.98,y,2.02)],.028,grey)
  B(1.601,1,1.042,.08,.57,.172,ink)
  B(1.65,1,1.076,.03,.46,.094,cream)
 if i in [10,12]:
  for j in range(3):B(x(1.37),.4+j*.45,1.9,.62,.128,.11,rust,.022,j*.32)

def sea():
 def pt(a,b):
  x=a/5;y=b/5
  return (x*2,y*2,.013+.036*sin(tau*x)*sin(tau*y)+.022*cos(2*tau*y))
 for j in range(5):
  for k in range(5):face([pt(k,j),pt(k+1,j),pt(k+1,j+1),pt(k,j+1)],water if R.random()<.93 else foam)
rose,wine,jade,brass,walnut,carpet,biscuit,pearl,petrol,coral=range(22,32)
pal.extend(map(color,'c27e8e 772f40 197c68 c49246 653b2c 185d49 d7ad78 efe3d1 254657 b75533'.split()))
def wreck(c):
 for j in range(10):
  B(R.uniform(.33,1.67),R.uniform(.33,1.67),R.uniform(.015,.15),R.uniform(.16,.69),.16,R.uniform(.05,.24),R.choice([ink,grey,c,c]),.014,R.random()*pi)
def post(x,y):
 disc(x,y,0,.145,2.4,jade)
 for z,h,r in [(0,.16,.24),(.16,.07,.19),(.33,.04,.17),(2,.05,.17),(2.14,.1,.19),(2.24,.16,.24)]:disc(x,y,z,r,h,brass)
def joinery(west,door=False,opened=False,c=walnut):
 def b(x,z,w,h,col,d=.17):B(.092 if west else x,x if west else .092,z,d if west else w,w if west else d,h,col,.009)
 for x in [.076,1.924]:b(x,0,.15,2.4,walnut,.23)
 b(1,2.23,1.698,.17,walnut,.24)
 b(1,2.2,1.76,.036,brass,.245)
 if opened:return
 b(1,0,1.76,2.2,c,.13)
 for x in ([.59,1.41] if door else [1]):
  w=.7 if door else 1.56
  for z,h in [(.16,.61),(.91,1.16)]:
   b(x,z,w,h,brass,.15);b(x,z+.031,w-.063,h-.062,oak if door else c,.163)
  if door:b(x,1.43,.35,.47,petrol,.184)
 b(1,0,1.77,.135,walnut,.2)
 if door:
  for x in [.88,1.12]:b(x,.78,.048,.35,gold,.274)
 else:
  for z in [.79,.87,2.1]:b(1,z,1.79,.046,brass,.212)
def plant(x,y,z,s):
 T((x,y,z),(x,y,z+.44*s),.19*s,jade,14,.29*s)
 disc(x,y,z+.4*s,.3*s,.065*s,brass)
 for j in range(11):
  a=j*2.4;h=s*(.91+.6*(j%3)/2);r=s*(.34+.19*(j%3))
  p=Vector((x,y,z+.44*s));q=Vector((x+r*cos(a),y+r*sin(a),z+h));mid=(p+q)*.5+Vector((0,0,.22*s));side=Vector((-sin(a),cos(a),0))*.107*s
  rod(p,mid,.014*s,green)
  for k in [-1,1]:face([p,mid+side*k,q,mid+Vector((0,0,.055*s))],fern if j%2 else green)
def dinner():
 disc(1,1,0,.48,.08,walnut);disc(1,1,.08,.12,.86,brass)
 disc(1,1,.91,.83,.13,linen,32);disc(1,1,.93,.835,.034,brass,32)
 for j in range(4):
  x,y=cos(j*pi/2),sin(j*pi/2)
  def p(r,u,z):return (1+x*r-y*u,1+y*r+x*u,z)
  for u in [-.242,.242]:
   for r in [.56,.945]:rod(p(r,u,0),p(r,u,1.38 if r>.9 else .55),.031,walnut)
  for u in [-.12,0,.12]:rod(p(.945,u,.6),p(.945,u,1.32),.021,brass)
  rod(p(.945,-.25,1.34),p(.945,.25,1.34),.05,oak)
  cushion(*p(.76,0,.48),.54,.54,.14,wine)
  for rad,z,c in [(.191,1.04,brass),(.173,1.055,white),(.128,1.07,ivory)]:disc(*p(.53,0,z),rad,.015,c)
  disc(*p(.42,.224,1.04),.046,.172,glass,8)
  rod(p(.37,-.242,1.063),p(.67,-.242,1.063),.013,silver)
 disc(1,1,1.04,.092,.237,jade)
 for j in range(6):
  x=1+.112*cos(j);y=1+.112*sin(j)
  rod((1,1,1.24),(x,y,1.46),.012,green);disc(x,y,1.44,.083,.083,rose if j%2 else red,8)
def lounge(i):
 for x in [.24,1.76]:
  for y in [.24,1.76]:disc(x,y,0,.072,.24,walnut)
 B(1,1,.18,1.79,1.74,.38,walnut,.08)
 for j in range(2):cushion(.614+j*.78,1.07,.49,.81,1.36,.3,coral)
 for k in ([0,1] if i==3 else [1,2] if i==20 else [2,3] if i==21 else [0,2]):
  x,y=cos(k*pi/2),sin(k*pi/2)
  B(1+.79*x,1+.79*y,.49,.39 if x*x>.5 else 1.85,1.85 if x*x>.5 else .39,.91,rust,.13)
  for j in range(4):
   u=(j-1.5)*.4
   B(1+.746*x-y*u,1+.746*y+x*u,.66,.417,.417,.68,coral,.114)
def poolchair(flip):
 def pt(x,y,z):return (y,x,z) if flip else (x,y,z)
 for x in [.37,1.63]:
  for a,b in [((.14,.07),(1.67,.8)),((1.88,.07),(.31,.93)),((.12,1.25),(1.27,.37))]:rod(pt(x,*a),pt(x,*b),.047,oak)
  rod(pt(x,.53,.85),pt(x,1.55,.85),.056,walnut)
 for y,z in [(.12,1.25),(1.27,.37),(1.79,.65)]:rod(pt(.35,y,z),pt(1.65,y,z),.05,oak)
 for j in range(10):
  a=.4+j*.12
  for y,z,t,h in [(.12,1.25,1.27,.37),(1.27,.37,1.79,.65)]:face([pt(a,y,z),pt(a+.12,y,z),pt(a+.12,t,h),pt(a,t,h)],ivory if j%2 else teal)
def figure(arms):
 B(1,1,0,1.33,1.33,.13,brass);B(1,1,.13,1.17,1.17,.13,jade)
 disc(1,1,.26,.45,.11,pearl)
 for k in [-1,1]:
  T((1+.14*k,1,.36),(1+.085*k,1,1.17),.104,pearl,10,.165)
  a=(1+.233*k,1,1.61);b=(1+.41*k,1.02,1.45+.38*arms);c=(1+.53*k,1.22,1.19+.91*arms)
  T(a,b,.102,pearl,10,.074);T(b,c,.076,pearl,10,.052)
 T((1,1,1.03),(1,1,1.67),.19,pearl,14,.299)
 disc(1,1,1.67,.108,.16,pearl);cushion(1,1,1.78,.41,.43,.47,pearl)
def deck(i):
 if i in [1,4,7,10,14,16,17]:wreck(wood if i in [10,16,17] else steel)
 elif i in [5,6]:poolchair(i==6)
 elif i==3:
  disc(1,1,0,.46,.083,steel);disc(1,1,.08,.12,.94,silver);disc(1,1,.99,.91,.111,ivory,24)
 elif i in [8,9]:
  galley(20);B(1,1,1.15,1.76,1.69,.037,jade)
  for j in range(5):B(.42+j*.28,1,1.19,.047,1.49,.012,gold,0)
 elif i==15:B(1,1,0,.16,.16,2.4,white)
 elif i==12:drum(silver)
 elif i==2:
  for j in range(5):B(1,.28+.36*j,.02,1.74,.32,.44,rust)
 else:
  h=1.92 if i in [0,13] else 1.02
  for x in [.17,1.83]:
   for y in [.29,1.71]:B(x,y,0,.092,.092,h,steel)
  for j in range(3):
   z=.14+j*h*.31;B(1,1,z,1.78,1.49,.085,oak if i==0 else silver)
   for x in range(6):
    for y in [.52,1,1.48]:
     c=jade if i==0 else ivory
     disc(.33+x*.27,y,z+.09,.099,.24,c,8);disc(.33+x*.27,y,z+.33,.048,.118,c,8)

edge={30:(0,2),31:(2,0),32:(0,1),33:(1,2),34:(1,0),35:(2,1)}
def grate(c):
 B(1,1,-.15,2,2,.107,ink,0)
 for j in range(10):
  t=.1+j*.2
  B(t,1,-.045,.052,2,.053,c,0);B(1,t,-.052,2,.046,.048,c,0)
 for t in [.042,1.958]:B(1,t,-.05,2,.084,.076,silver,0);B(t,1,-.05,.084,2,.076,silver,0)
def make(n,i,r):
 west=r[53]==1
 if n=='SEA':sea();return
 if n=='DECKC':deck(i);return
 if n=='LINERA':
  if i in [65,66]:
   wall(i,True,petrol,'window' if i==65 else 'panel')
   v[:]=[(x+1.83,y,z) for x,y,z in v]
  elif i in [1,8,36,38,40,41,42,43,44,45,64]:
   wall(i,i in [8,36,40,42,44,64],ink if i in [65,66] else ivory,'port' if 40<=i<=45 and i not in [42,43] else 'window' if i in [64,65] else 'panel')
  elif i==2:floor(water,0)
  elif i<14:hull(i)
  elif i in [14,15,16,20,21,22]:stair(i>=20,i in [15,16,21,22])
  elif i in [19,24]:grate(brass)
  elif i in [51,54,63,88]:floor(carpet if i==63 else ink,0)
  elif i in [30,31,32,33,34,35]:
   a,b=edge[i]
   for z in [.27,.65,1.06]:rod((a,0,z),(b,2,z),.052 if z>1 else .029,brass if z>1 else ivory)
   rod((a,0,0),(a,0,1.08),.05,ivory)
  elif i<=35:wall(i,i in [17,18,26,27,32,33],ivory,'rail')
  elif i in [37,39,57,60,72,75,77,79,81,85,94]:wreck(walnut if i<79 else steel)
  elif i in [46,47,48,69]:
   # Low profile service lights. The markers are passable and never doorframes.
   disc(.16,.16,.006,.106,.024,brass);disc(.16,.16,.03,.073,.017,white)
  elif i in [50,68,89,90,91,98]:
   j={50:31,68:30,89:35,90:34,91:33,98:32}[i]
   a,b=edge[j];side=2 if j in [30,32,33] else 0
   pts=list(dict.fromkeys([(a,0,0),(side,0,0),(side,2,0),(b,2,0)]))
   if side==0:pts.reverse()
   face(pts,oak);face([(a,0,0),(b,2,0),(b,2,-.18),(a,0,-.18)],ivory)
  elif i in [49,52,53,62,67,87]:floor({49:oak,52:ivory,53:jade,62:carpet,67:biscuit,87:steel}[i],0)
  elif i==55:rod((0,0,0),(2,0,0),.022,brass)
  elif i in [56,58]:
   bunk(i==56,False)
   if i==56:
    B(1,.154,.53,1.57,.23,.84,walnut,.08);B(1,.235,.66,1.39,.139,.63,rose,.06)
    for j in range(5):disc(.55+.22*j,.27,1.24,.03,.03,brass)
  elif i in [59,61]:cabinet(i==61)
  elif i in [70,71,73,74]:joinery(west,False,i in [71,73],biscuit)
  elif i==76:dinner()
  elif i==78:plant(1,1,0,1.17)
  elif i==80:post(1,1)
  elif i in [82,83]:
   B(1,1,0,2,1.11,1.08,walnut);B(1,1,1.08,2,1.36,.14,jade)
   for z in [.16,.95]:B(1,1.58,z,2,.09,.067,brass)
  elif i in [84,86]:galley(6 if i==86 else 7)
  elif i==92:
   for j in range(16):
    p=lambda a:(1+.57*cos(a*pi/8),.17,1.26+.57*sin(a*pi/8))
    T(p(j),p(j+1),.142,red if j%4 else linen)
  elif i==93:
   for y in [.55,1.31]:cushion(1,y,.02,1.65,.86,.58,linen)
  elif i in [95,96]:figure(i==95)
  elif i==97:B(1,1,0,1.25,1.25,.14,jade);wreck(pearl)
 elif n=='LINERB':
  if i in [0,2,3,4,5,6,7,15,16,17,18,19,20]:
   if i in [6,7,17,18]:wall(i,west,silver,'open' if i>=17 else 'door')
   else:joinery(west,i in [0,4,5],i>=15,biscuit)
   if i==2:post(.15,.15)
  elif i in [1,22]:floor(cream if i==1 else steel,0)
  elif i==8:hull(12)
  elif i==21:grate(silver)
  elif i in [9,10,13,14]:wreck(teal if i<11 else steel)
  elif i in [11,12]:engine(9 if i==11 else 11)
  elif i==23:post(.13,.15)
 elif n=='LINERC':
  if i in [0,1,3]:crate(68 if i==1 else 69)
  elif i in [2,6,10,12,16,20,22,24,25,34,39]:wreck(wood if i in [2,10,34,39] else steel)
  elif i==4:drum(rust)
  elif i in [7,8]:equipment(29 if i==7 else 30)
  elif i in [5,9,11,13,14,15,17,18]:galley({5:0,9:1,11:2,13:4,14:5,15:6,17:7,18:8}[i])
  elif i in [19,21,23]:equipment({19:10,21:12,23:14}[i])
  elif i in [26,27,37,38]:
   for j in range(3):
    for t in [.63,1.37]:
     B(1,t,.05+j*.42,1.98,.41,.25,cream,0) if i>=37 else B(t,1,.05+j*.42,.41,1.98,.25,cream,0)
  elif i==28:post(1,1)
  elif i in [35,36]:joinery(west,False,False,jade)
  else:galley(i-9)
 elif n=='LINERD':
  if i in [0,2,8]:floor({0:carpet,2:silver,8:grey}[i],0)
  elif i==1:floor(carpet,0)
  elif i in [7,9]:grate(steel)
  elif i in [3,20,21]:lounge(i)
  elif i in [4,6,11,16,17,22]:wreck(rust)
  elif i==5:galley(20)
  elif i==10:galley(18)
  elif i in [12,13,14,15]:wall(i,west,white,'door' if i>13 else 'panel')
  elif i in [18,19]:joinery(False,True,i==19);post(.16,.12)

row=0
for name in ['LINERA','LINERB','LINERC','LINERD','DECKC','SEA']:
 col=bpy.data.collections.new(name);scene.collection.children.link(col)
 raw=(root/'TERRAIN'/(name+'.MCD')).read_bytes()
 for i in range(len(raw)//62):
  key='%s_%02d'%(name,i);v=[];faces=[];paints=[];R=random.Random(key)
  make(name,i,raw[62*i:62*i+62])
  # Keep crossing cap faces distinct at perpendicular wall joints.
  if raw[62*i+53]==1 or (name=='LINERA' and i in (65,66)):
   v[:]=[(x,y,z+.006 if z>2.32 else z) for x,y,z in v]
  if v:export(key,i)
 if name=="LINERB":
  for i in [9,11]:
   key="LINERB_%02d_drive"%(11 if i==9 else 12)
   v=[];faces=[];paints=[];R=random.Random(key)
   engine(i,True)
   export(key,24 if i==9 else 25)
 row+=math.ceil(len(raw)/62/12)*2.8+4
print('LINER',len(scene.objects),flush=True)
if len(args)>2:
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   view=area.spaces.active;view.overlay.show_overlays=False;view.shading.color_type='VERTEX'
   view.region_3d.view_location=(15,-42,0);view.region_3d.view_distance=76;view.clip_end=3000
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[2]).resolve()),compress=True)
