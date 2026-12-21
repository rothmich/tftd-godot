"""Build modular aquabase terrain from TFTD MCD banks. Arguments: data_root glb_directory [library.blend]."""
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
 doc=dict(asset={'version':'2.0','generator':'Blender / X-COM Base'},scene=0,scenes=[{'nodes':[0]}],nodes=[dict(mesh=0,name=key)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2),indices=3,material=0)])],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.76))],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(data))])
 js=json.dumps(doc,separators=(',',':')).encode()
 js+=b' '*(-len(js)%4)
 (out/(key+'.glb')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data)
material=bpy.data.materials.new('X-COM Base | Enamel, phosphor and titanium');material.use_nodes=True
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


# References use A..E = XBASES01..05. Dimensions in world units (tile 2 x 2 x 2.4).
pal=list(map(color,"707c87 98a3ac 505f70 414e59 596777 8895a0 657686 1b313e 17232a 0a171e 233745 a8b5be d4dad5 edb02d 058894 97a76f 60684c 35462d 3ce9bb 9aff3a 91faff ff5212 a04a25 8b3030 b99058 274757 317378 4f837a 6891a2 d8d2b9 524443 82664a 94795c 352f32 c39347 5e9a9e 2573a3 477944 6571a0 6f496d b77397 284827 729940 61b679".split()))
grey,pale,slate,iron,deck,alloy,tile,blue,ink,black,seal,steel,ivory,gold,teal,sage,olive,moss,mint,lime,ice,red,rust,wine,brass,deep,marine,jade,glass,linen,earth,clay,sand,stone,ochre,khaki,azure,green,periwinkle,purple,pink,forest,pea,fern=range(len(pal))
def slab(c=deck,h=0):
 B(1,1,h-.165,2,2,.165,c,0)
def stripe(x,y,z,l,w,axis=0):
 for j in range(12):
  a=(j-5.5)*l/12
  B(x+(a if not axis else 0),y+(a if axis else 0),z,w if axis else l/12,l/12 if axis else w,.012,gold if j%2 else ink,0)
def grate(x,y,z,w,d,axis=0):
 B(x,y,z,w,d,.022,seal,.004)
 for j in range(9):
  B(x if axis else x+w*(j-4)/10,y+d*(j-4)/10 if axis else y,z+.02,w*.93 if axis else w*.044,d*.044 if axis else d*.93,.018,alloy,.002)
def floorplate(n,i):
 if n=='A' and i in (52,51,53) or n=='E' and i in (37,38):
  slab(iron if i in (52,37) else slate)
  if i in (53,38):wreck()
  elif i==51:
   for x in [.07,1.93]:stripe(x,1,.001,2,.14,1)
  else:
   # Straight-run perforated grating. Outer rail joins the next section.
   for j in range(9):B(1,(j+.5)*2/9,0,2,.095,.018,grey,0)
   for x in [.053,.52,1,1.48,1.947]:B(x,1,.012,.076,2,.018,alloy,0)
  return
 slab(tile if i==12 else grey if i in (13,7,10) else alloy)
 if i in (11,8):
  B(1,.16,.001,.76,.043,.008,alloy,0)
  for j in range(3):B(.65+j*.145,.22,.001,.12,.036,.006,steel,0)
  for x in [.3,1.7]:
   for y in [.3,1.7]:disc(x,y,0,.037,.013,iron,6)
 if i in (10,14):
  B(1,1,0,1.75,1.73,.012,slate,.004)
  B(1,1,.012,1.70,1.68,.009,grey,.002)
  for x in [.18,1.82]:
   for y in [.18,1.82]:disc(x,y,.022,.021,.014,iron,6)
  for x in [.23,1.77]:B(x,1,.022,.05,.35,.008,iron,0)
 if i==15:wreck()
def wall(west,i):
 # Both visible sides are dressed. Direction-specific cap avoids z-fighting at corners.
 def b(x,y,z,w,d,h,c,k=.012):
  if west:B(y,x,z,d,w,h,c,k)
  else:B(x,y,z,w,d,h,c,k)
 lit=i in (4,6,23,25)
 side=1 if i in (4,23) else -1
 if i in (7,26,30,32):
  b(1,.08,.112,2,.23,.024,steel)
  for x in [.055,1.945]:b(x,.085,.1,.11,.17,2.29,slate)
  return
 if i in (29,31):
  b(1,.08,0,2,.148,2.4,ink)
  for sign in [-1,1]:
   for x in [.54,1.46]:
    b(x,.08+sign*.08,.13,.89,.037,2.12,slate,.02)
    b(x,.08+sign*.10,.34,.74,.02,1.77,grey)
    b(x,.08+sign*.12,1.32,.47,.043,.36,black)
    b(x,.08+sign*.14,1.38,.365,.02,.23,deep)
    b(x,.08+sign*.16,.54,.09,.014,.42,gold)
   b(1,.08+sign*.099,2.26,.6,.024,.065,mint)
  for x in [.055,1.945]:b(x,.08,.07,.11,.28,2.34,alloy)
  return
 b(1,.085,0,2,.155,2.352,iron)
 b(1,.085,2.317,2,.235,.083+(.007 if west else 0),steel)
 for sign in (-1,1):
  def panel(x,z,w,h,c,t=.03,off=.083):b(x,.085+sign*off,z,w,t,h,c)
  panel(1,.19,1.968,2.1,grey if i in (3,4,22,23) else slate)
  panel(1,.02,2,.19,seal,.048,.1)
  panel(1,.2,2,.053,alloy,.044,.11)
  panel(1,2.2,1.99,.074,iron,.027,.103)
  if lit:
   pos=1+side*.57
   panel(pos,.26,.73,1.92,seal,.055,.116)
   for j in range(4):
    panel(pos,.32+j*.45,.59,.397,glass,.04,.148)
    for dx in [-.132,.132]:panel(pos+dx,.342+j*.45,.20,.35,ice,.019,.169)
  elif i in (3,22):
   panel(1,.51,1.58,1.42,deck,.025,.103)
   panel(1,.55,1.51,1.35,grey,.018,.118)
   panel(1,1.97,.67,.046,steel,.023,.107)
  else:
   for x in [.31,1.69]:panel(x,.43,.045,1.51,alloy,.022,.105)
   for z in [.5,.59,.68]:panel(1,z,.73,.037,ink,.019,.107)
   panel(1,1.83,.61,.04,brass,.015,.11)
def wreck():
 for j in range(12):
  B(R.uniform(.27,1.73),R.uniform(.33,1.67),.09,R.uniform(.2,.7),.21,R.uniform(.08,.35),R.choice([iron,slate,steel,ink,rust]),.013,R.uniform(-pi,pi))
 for j in range(3):
  rod((.22+j*.4,.32,.12),(.32+j*.48,1.7,.23+j*.11),.051,brass)
def strata():
 # Chipped basalt cross-section. Broad strata meet at the same datum across cells.
 layers=[]
 for j,(z,inset) in enumerate([(0,.042),(.22,.013),(.62,.048),(.67,.13),(1.07,.069),(1.42,.007),(1.56,.093),(1.64,.03),(2.11,.023),(2.30,.107),(2.389,.24)]):
  chain=[]
  for side in range(4):
   for t in [-.88,-.48,.09,.58]:
    x=t*(1-inset);y=-1+inset+R.uniform(0,.052)
    for r in range(side):x,y=-y,x
    chain.append((1+x,1+y,z+(R.uniform(-.047,.041) if j not in (0,10) else 0)))
  if layers:
   p=layers[-1]
   for k in range(16):
    c=[stone,earth,earth,stone,earth,earth,clay,stone,earth,clay][j-1]
    face([p[k-1],p[k],chain[k]],c,R.uniform(.74,.99))
    face([p[k-1],chain[k],chain[k-1]],c,R.uniform(.75,1))
  layers.append(chain)
 face(layers[-1],clay,.92)
 B(1,1,0,1.94,1.94,2.01,stone,0)
def rack(i):
 if i==17:
  B(1,.35,.69,1.96,.67,.14,steel)
  for x in [.13,1.87]:B(x,.3,.12,.097,.45,.61,iron)
  for x in [.43,1,1.57]:B(x,.31,.83,.42,.38,.085,seal)
  return
 if i==21:
  disc(1,1,.11,.72,.13,iron)
  T((1,1,.24),(1,1,1.27),.68,steel,18,.49)
  disc(1,1,1.23,.51,.12,slate)
  for j in range(3):disc(1,1,1.35+j*.16,.42-.11*j,.16,alloy)
  return
 h=1.34 if i==18 else .86
 B(1,1,.1,1.73,1.54,h,iron,.046)
 B(1,1,h+.075,1.88,1.69,.108,steel,.028)
 if i==19:
  B(1,.85,.98,1.21,.88,.66,grey,.084)
  B(1,1.29,1.05,1.06,.085,.49,black)
  B(1,1.341,1.1,.92,.02,.365,forest)
  for j in range(5):B(.85+j*.113,1.36,1.15+j*.05,.29,.014,.019,lime)
  B(1,1.575,.994,1.17,.35,.046,seal)
  for j in range(3):B(1,1.48+.085*j,1.014,1,.024,.036,alloy)
 else:
  for z in [.27,.52,.77]+([1.02,1.27] if i==18 else []):
   B(1,1.78,z-.107,1.55,.07,.22,slate)
   B(1,1.825,z,.48,.04,.052,steel)
   B(1.64,1.825,z,.07,.035,.047,mint)
  if i==20:
   for x in [.36,1.64]:
    B(x,.51,h+.183,.326,.51,.017,slate)
    for j in range(4):B(x,.35+j*.1,h+.2,.257,.043,.011,seal,0)
   B(1,1.51,h+.184,1.41,.054,.017,teal)
  if i==18:grate(1,1,h+.182,1.4,1,1)
def barrel(i):
 x=y=1
 c={27:ochre,21:ochre,28:jade,9:slate}.get(i,iron)
 disc(x,y,.11,.72,.12,ink)
 disc(x,y,.23,.65,1.24,c,20)
 for z in [.23,.51,1.1,1.428]:disc(x,y,z,.697,.065,brass if i==21 else steel,20)
 disc(1,1,1.49,.59,.03,c,20)
 disc(1.32,1.21,1.52,.115,.06,iron,8)
 B(1,1.655,.75,.42,.025,.24,linen)
 B(1,1.678,.81,.26,.02,.09,rust)
def bunk(i):
 # Two double bunks share one 2x2 footprint. Both halves meet at x=2.
 head=i in (3,4);p=.10 if not head else 1.9
 for y in [.16,1.84]:
  B(p,y,.08,.163,.162,2.29,slate)
  for z in [.34,1.50]:B(1,y,z,2,.133,.175,alloy,.012)
 for z in [.38,1.54]:
  B(1,1,z,2,1.64,.13,iron)
  B(1,1,z+.13,2,1.51,.156,linen,.029)
  if head:
   cushion(1.33,1,z+.28,.75,1.26,.22,ivory)
   B(1.81,1,z+.25,.12,1.62,.42,grey)
   B(.38,1,z+.27,.76,1.55,.134,khaki)
   B(.71,1,z+.39,.14,1.53,.044,linen)
  else:
   B(1,1,z+.27,2,1.55,.134,khaki)
   for x in [.32,.41]:B(x,1,z+.404,.041,1.56,.012,olive,0)
 if not head:
  for x in [.22,.79]:rod((x,1.935,.12),(x,1.935,2.29),.04,steel)
  for j in range(5):rod((.22,1.935,.3+j*.345),(.79,1.935,.3+j*.345),.036,alloy)
 else:
  for y in [.18,1.82]:rod((.34,y,2.15),(1.89,y,2.15),.045,steel)
def stairs(i):
 along=i in (23,24)
 high=i in (24,26)
 for j in range(4):
  t=(3.5-j)*.5 if along else (3.5-j)*.5
  h=(.8 if high else 0)+.2*(j+1)
  B(1 if along else t,t if along else 1,h-.085,1.93 if along else .50,.50 if along else 1.93,.1,alloy,.009)
  B(1 if along else t+.21,t+.21 if along else 1,h+.01,1.85 if along else .045,.045 if along else 1.85,.01,gold,0)
 for u in [.17,1.83]:
  z=.8 if high else 0
  rod((u,2,z) if along else (2,u,z),(u,0,z+.8) if along else (0,u,z+.8),.08,iron)



def section(col,row):
 # Trim an assembly in Blender space, retaining per-face normals and paint.
 global v,faces,paints
 verts,polys,colors=v,faces,paints
 v=[];faces=[];paints=[]
 for poly,c in zip(polys,colors):
  q=[(verts[k][0]-2*col,verts[k][1]-2*row,verts[k][2]) for k in poly]
  for axis,limit,sign in [(0,0,1),(0,2,-1),(1,0,1),(1,2,-1)]:
   if not q:break
   a=q[-1];clipped=[]
   for b in q:
    da=(a[axis]-limit)*sign;db=(b[axis]-limit)*sign
    if (da<0)!=(db<0):
     t=da/(da-db)
     clipped.append(tuple(a[j]+(b[j]-a[j])*t for j in range(3)))
    if db>=0:clipped.append(b)
    a=b
   q=clipped
  q=[p for j,p in enumerate(q) if (Vector(p)-Vector(q[j-1])).length>.00001]
  if len(q)<3:continue
  if all((Vector(q[j])-Vector(q[0])).cross(Vector(q[1])-Vector(q[0])).length<.000001 for j in range(2,len(q))):continue
  faces.append(tuple(range(len(v),len(v)+len(q))));v.extend(q);paints.append(c)
def scope(x,y,z,w=1.12,h=.77):
 B(x,y,z,w,.35,h,iron,.05)
 B(x,y+.17,z+.072,w-.13,.09,h-.144,black,.032)
 B(x,y+.22,z+.1,w-.2,.025,h-.2,deep,.01)
 for j in range(5):B(x-w*.18+.06*sin(j),y+.24,z+.15+j*(h-.3)/5,w*(.21+.1*cos(j)),.014,.023,mint,.003)
 for j in range(4):B(x+.17+j*.061,y+.24,z+.21,.027,.015,.06+.18*abs(sin(j*2)),lime,.004)
def console(i):
 # One workstation with a floating CRT hood and low input surface.
 B(1,1,.11,1.74,1.57,.2,seal)
 B(1,.78,.31,1.56,1.04,.58,slate)
 B(1,.96,.83,1.85,1.64,.15,alloy)
 B(1,1.4,.98,1.55,.55,.057,black,.014)
 for j in range(3):
  for a in range(9):
   B(.43+a*.131,1.25+.13*j,1.04,.101,.092,.023,(mint if a==8 else steel) if j==2 else grey,.007)
 scope(1,.57,.985,1.59,1.09)
 for x in [.19,1.81]:
  for y in [.4,.9]:B(x,y,1,.095,.238,.11,ink)
 for x in [.37,1.63]:
  B(x,1.309,.43,.17,.06,.28,ink)
  B(x,1.346,.58,.078,.02,.072,gold)
def containment(occupied):
 for z,r,h,c in [(.105,.86,.14,iron),(.245,.91,.099,alloy),(.344,.79,.066,forest),(.41,.69,.035,lime),(2.087,.79,.04,lime),(2.13,.863,.17,iron),(2.30,.785,.072,steel),(2.373,.61,.029,seal)]:
  disc(1,1,z,r,h,c,24)
 for j in range(8):
  a=j*tau/8
  x,y=1+.78*cos(a),1+.78*sin(a)
  rod((x,y,.392),(x,y,2.13),.044,steel if j%2==0 else green)
  if j%2:rod((x,y,.53),(x,y,2.02),.018,lime)
 for j in range(12,24):
  a,b=j*tau/24,(j+1)*tau/24
  face([(1+.756*cos(t),1+.756*sin(t),z) for t,z in [(a,.38),(b,.38),(b,2.12),(a,2.12)]],forest if j%3 else moss)
 if occupied:
  cushion(1,1,1.36,.82,.76,.59,fern)
  cushion(1,1,.82,.64,.46,.64,pea)
  for s in [-1,1]:
   cushion(1+s*.19,1.31,1.55,.21,.14,.18,ink)
   rod((1+s*.24,1,1.25),(1+s*.43,1.21,.8),.081,fern)
   rod((1+s*.13,1,.95),(1+s*.22,1.22,.56),.096,fern)
def sonar(x,y):
 # Four by three cells. Rotating antenna, green waterfall display, cable trunk and platform.
 R.seed(137)
 B(3.92,3,.11,7.72,5.86,.15,slate)
 for z,r,h,c in [(.26,1.93,.11,moss),(.37,1.85,.095,steel),(.465,1.76,.052,lime),(.518,1.64,.064,forest),(2.16,1.72,.096,olive),(2.256,1.76,.093,khaki),(2.35,1.64,.03,moss)]:disc(2,1.99,z,r,h,c,32)
 for j in range(16):
  a=tau*j/16
  u,w=2+1.68*cos(a),1.99+1.68*sin(a)
  rod((u,w,.458),(u,w,2.18),.044,pea if j%2 else khaki)
  if j%2:rod((u,w,.54),(u,w,2.14),.02,lime)
 for j in range(3):
  ring((2,1.99,.584),(1,0,0),(0,1,0),.43+j*.48,.024,lime,24)
 rod((2,1.99,.59),(3.33,1.74,.59),.061,lime)
 disc(2,1.99,.591,.16,1.57,fern)
 for j in range(4):disc(2,1.99,2.385,.53-.09*j,.018,olive if j%2 else pea)
 # The south-west cell is empty. Keep the full drum inside the L-shaped footprint.
 v[:]=[(3.29+(x-2)*.66,1.72+(y-2)*.79,z) if z>.2601 else (x,y,z) for x,y,z in v]
 for j in range(3):
  disc(3.29,1.72,2.405+j*.024,.54-.118*j,.026,brass if j!=1 else steel)
 for j in range(9):
  u,w=cos(j*tau/9),sin(j*tau/9)
  rod((3.29+u*1.17,1.72+w*1.17,.57),(3.29+u*1.17,1.72+w*1.17,2.12),.039,lime)
 B(2.94,4.92,.262,1.76,1.65,.47,olive)
 B(2.94,4.92,.733,1.8,1.65,.089,khaki)
 scope(2.94,4.61,.823,1.53,1.08)
 for j in range(6):
  B(2.43+j*.186,5.44,.828,.12,.25,.04,lime if j==2 else iron)
 for j in range(4):
  rod((2.24+j*.24,4.29,.85),(3.71,4.37+j*.31,.85),.046,[iron,brass,lime,forest][j])
 for j in range(4):
  B(.99,.41+.37*j,.28,1.51,.29,.25,olive)
  B(.99,.41+.37*j,.53,1.34,.15,.06,fern)
 for y0 in (1.19,2.82):
  B(5.43,y0,.27,1.66,1.23,.45,moss)
  B(5.43,y0,.72,1.64,1.13,.074,khaki)
  for k in range(7):B(4.39+k*.24,y0,.799,.133,.87,.038,forest)
  for k in range(2):rod((4.13,y0-.34+k*.59,.93),(6,y0-.34+k*.59,.93),.063,pea)
 for a in [0,1]:
  disc(6.96,1.36+a*1.52,.26,.70,.54,olive)
  disc(6.96,1.36+a*1.52,.8,.65,.09,khaki)
  disc(6.96,1.36+a*1.52,.89,.52,.07,ink)
  for j in range(6):
   B(6.96,1.36+a*1.52,.967,.91,.085,.047,slate,.01,j*pi/6)
 for j in range(5):
  rod((4.02,4.32+j*.225,.39),(7.8,4.32+j*.225,.39),.075,[wine,ink,gold,green,steel][j])
 for u in [4.25,6.25,7.62]:B(u,4.74,.275,.12,1.32,.265,iron)
 section(x,y)
def battery(x,y,kind):
 R.seed(99)
 B(3,3,.12,5.78,5.78,.103,iron)
 for a in [.4,5.6]:
  for b in [.4,5.6]:disc(a,b,.23,.23,.102,steel,8)
 for r,h,z,c in [(2.63,.082,.223,slate),(2.35,.102,.305,seal),(2.16,.079,.408,alloy),(1.87,.36,.488,iron)]:
  disc(3,3,z,r,h,c,32)
 for j in range(24):
  a=tau*j/24
  B(3+2.48*cos(a),3+2.48*sin(a),.31,.21,.38,.034,brass if j%3==0 else grey,.007,a)
 for yy in [1.73,4.27]:
  B(3.13,yy,.673,3.5,.65,.91,slate,.114)
  B(3.15,yy,1.58,3.17,.61,.18,alloy,.044)
  B(3.03,yy,1.76,2.34,.39,.024,seal)
  for j in range(5):B(2.42+j*.25,yy,1.79,.094,.35,.029,grey)
  for u in [2.23,4.04]:
   T((u,yy-.42,1.14),(u,yy+.42,1.14),.31,steel,12)
 B(4.32,3,.69,1.72,2.16,1.34,iron,.12)
 B(4.38,3,2.03,1.42,1.84,.12,slate)
 grate(4.38,3,2.15,1.12,1.36)
 for yy in [2.54,3.46]:
  for a,b,r,c in [(.21,4,.347,alloy),(.17,.61,.416,iron),(.155,.185,.319,black),(.143,.158,.225,red if kind=='gauss' else gold),(.72,.83,.38,steel),(1.91,2.17,.408,ink),(2.17,3.64,.392,grey)]:
   T((a,yy,1.58),(b,yy,1.58),r,c,16)
  if kind=='gauss':
   for j in range(5):T((.82+j*.209,yy,1.58),(.906+j*.209,yy,1.58),.41,rust,16)
  if kind=='sonic':
   for j in range(3):T((.35+j*.42,yy,1.58),(.54+j*.42,yy,1.58),.43,teal,16)
 for y0 in [.55,5.45]:
  for j in range(4):B(1+j*.38,y0,.238,.27,.45,.066,gold if j%2 else ink)
 section(x,y)
def reactor(x,y):
 # Generator sits on a continuous four-tile-wide circular collector.
 R.seed(133)
 for z,r,h,c in [(.119,3.92,.088,iron),(.209,3.66,.069,alloy),(.28,3.38,.12,seal),(.4,2.93,.14,slate),(.54,2.18,.096,ink),(.64,2.03,.09,teal)]:
  disc(4,4,z,r,h,c,48)
 for j in range(32):
  a=tau*j/32;u,w=cos(a),sin(a)
  B(4+u*3.1,4+w*3.1,.54,.96,.30,.068,iron if j%2 else alloy,.024,a)
  rod((4+2.09*u,4+2.09*w,.62),(4+3.81*u,4+3.81*w,.399),.047,[gold,wine,jade,ink][j%4])
 for j in range(8):
  z=.74+j*.18;r=1.93*math.sqrt(1-(j*.117)**2)
  T((4,4,z),(4,4,z+.18),r,blue if j%3 else deep,32,1.93*math.sqrt(1-((j+1)*.117)**2))
 for j in range(8):
  a=tau*j/8;u,w=cos(a),sin(a)
  for h in range(5):
   def p(k):return (4+1.96*cos(k*.23)*u,4+1.96*cos(k*.23)*w,.76+1.54*sin(k*.23))
   rod(p(h),p(h+1),.051,steel)
 disc(4,4,2.154,.73,.124,steel,24)
 disc(4,4,2.278,.57,.076,mint,24)
 section(x,y)



def dock(i):
 # A00-08 form the southern bow across the two bottom pen quadrants.
 if i<=8:
  R.seed(414)
  rings=[]
  for y,w,h in [(0,2.94,2.34),(1.54,2.79,2.34),(3.26,2.15,2.28),(4.18,1.84,2.01),(5.25,1.56,1.53),(5.94,.88,1.18)]:
   rings.append([(3+w*a,y,.138+(h-.138)*b) for a,b in [(-1,.0),(-.96,.36),(-.56,.84),(-.42,1),(.42,1),(.56,.84),(.96,.36),(1,0)]])
  for j,(a,b) in enumerate(zip(rings,rings[1:])):
   for k in range(7):face([a[k],b[k],b[k+1],a[k+1]],deep if j==3 and 1<=k<=5 else ivory if k in [1,5] else pale)
  face(rings[-1],alloy)
  for s in [-1,1]:
   rod((3+s*.65,3.19,2.29),(3+s*.49,4.24,2),.058,steel)
   for j in range(3):B(3+s*.68,1+j*.32,2.34,.46,.12,.038,slate)
  for s in [-1,1]:
   rod((3+s*1.21,3.27,2.28),(3+s*.77,4.18,2.01),.05,slate)
   rod((3+s*.45,3.27,2.30),(3+s*.34,4.18,2.035),.039,slate)
   for j in range(2):
    B(3+s*1.87,.39+j*.37,1.91,.188,.27,.148,brass)
  rod((1.835,3.27,2.287),(4.165,3.27,2.287),.056,iron)
  rod((2.21,4.18,2.026),(3.79,4.18,2.026),.051,iron)
  B(3,5.91,.52,.87,.12,.22,seal)
  section((8-i)//3,(8-i)%3)
 elif i in (9,30):
  B(1,1,.12,.19 if i==9 else 2,2 if i==9 else .19,2.28,pale)
  B(1,1,1.55,.21 if i==9 else 2,2 if i==9 else .21,.28,deep)
  B(1,1,1.48,.221 if i==9 else 2,2 if i==9 else .221,.052,gold)
 elif i in (26,27):
  B(1,1,.113,2,2,2.282,pale,0)
  for z,h,c in [(.399,.17,slate),(.57,.051,brass),(1.52,.06,grey),(2.18,.088,steel)]:
   B(1,1,z,2.003,2.003,h,c,0)
  for x in [.18,1.82]:
   for y in [.15,1.85]:disc(x,y,2.396,.03,.012,iron,6)
  if i==26:
   disc(1,1,2.395,.61,.046,slate)
   disc(1,1,2.441,.46,.025,ivory)
 elif i in (28,29):
  B(1,1,.0,1.91,1.84,1.07,alloy,.14)
  B(1,1,1.07,1.65,1.55,.13,ivory)
  if i==28:disc(1,1,1.2,.49,.107,iron)
  else:
   for x in [.65,1,1.35]:rod((x,1,1.2),(x,1,1.8+.24*x),.039,steel)
  B(1,1.932,.37,.39,.062,.69,gold)
 elif i in (10,11,12,13,14):
  B(1,1,.11,2,2,2.263,pale,.03)
  if i in (12,13):grate(1,1,2.372,1.4,1.59)
  else:B(1,1,2.374,1.84,1.69,.027,ivory)
 else:
  # Tapered hydroplanes. The inner and outer sections share the same camber.
  left=i>=18
  outer=i>=22 if left else i<=17
  a,b=(.27,1.1) if left else (1.1,.27)
  if not outer:a,b=1.1,2.23
  if outer and not left:a,b=1.1,.27
  if not outer and not left:a,b=2.23,1.1
  for u,w,c in [(0,.18,gold),(.18,2,steel if i%3 else pale)]:
   face([(0,u,a),(0,w,a),(2,w,b),(2,u,b)],c)
  for x,z in [(0,a),(2,b)]:face([(x,0,.11),(x,2,.11),(x,2,z),(x,0,z)],iron)
  for y in (0,2):face([(0,y,.118),(2,y,.118),(2,y,b),(0,y,a)],slate)
def missile_rack(i):
 # The paired records run north to south: 58 carries tails, 57 carries noses.
 # Build one open two-tier carrier, then cut on the shared tile edge.
 R.seed(5758)
 orange,amber,body,fin,band,cap,gunmetal=range(len(pal),len(pal)+7)
 pal.extend(map(color,"bf661c e5952b 70932e 567624 ffca25 89ae37 334237".split()))
 for x in [.19,1.81]:
  B(x,2,.193,.15,2.84,.13,orange,.017)
  for y in [.89,3.04]:
   B(x,y,.12,.29,.44,.091,iron,.015)
   for dy in [-.145,.145]:disc(x,y+dy,.21,.039,.025,steel,6)
 for y in [.89,3.04]:
  for x in [.094,1.906]:
   B(x,y,.221,.115,.16,1.64,orange,.017)
   B(x,y,1.854,.13,.17,.046,amber,.009)
   for z in [.312,1.215]:
    B(x,y,z-.086,.136,.23,.181,amber,.012)
    T((x-.084,y,z),(x+.084,y,z),.043,steel,6)
  for h in [.301,1.201]:
   B(1,y,h-.063,1.92,.156,.125,orange,.013)
   B(1,y,h+.055,1.91,.171,.037,amber,.007)
   for x in [.56,1.44]:
    # Rubber saddles under the round bodies, open at the top.
    for j in range(8):
     def p(k):
      a=-1.01+k*.2525
      return (x+.345*sin(a),y,h+.428-.345*cos(a))
     rod(p(j),p(j+1),.037,gunmetal)
 for x in [.118,1.882]:
  for z in [.341,1.237]:
   B(x,1.965,z,.081,2.25,.09,orange,.011)
   B(x,1.965,z+.082,.086,2.25,.022,amber,.004)
 for x in [.56,1.44]:
  for h in [.729,1.629]:
   def shell(y1,y2,a,b,c):
    T((x,y1,h),(x,y2,h),a,c,24,b)
   # Taper behind the motor, long unbroken casing, rounded nose and ID band.
   profile=[(.069,.16),(.143,.188),(.403,.236),(.69,.311),(.85,.321),
            (3.207,.321),(3.264,.32),(3.46,.30),(3.61,.268),(3.758,.218),
            (3.863,.155),(3.93,.084),(3.954,.025)]
   for j,((ya,ra),(yb,rb)) in enumerate(zip(profile,profile[1:])):
    shell(ya,yb,ra,rb,band if j==6 else cap if j>=9 else body)
   for y,r,c,w in [(.70,.32,fin,.048),(.788,.325,amber,.025),(1.21,.324,fin,.017),
                    (2.796,.324,fin,.021),(3.183,.325,band,.032)]:
    shell(y,y+w,r,r,c)
   shell(.042,.132,.174,.189,iron)
   shell(.039,.044,.128,.128,black)
   shell(.032,.041,.071,.071,slate)
   for j in range(4):
    a=pi/4+j*pi/2
    def vertex(y,r,t):return (x+cos(a)*r-sin(a)*t,y,h+sin(a)*r+cos(a)*t)
    outline=[(.084,.158),(.065,.492),(.239,.485),(.68,.27)]
    sides=[[vertex(y,r,t) for y,r in outline] for t in [-.022,.022]]
    face(sides[0],fin);face(sides[1][::-1],body)
    for k in range(4):
     face([sides[0][k-1],sides[1][k-1],sides[1][k],sides[0][k]],cap if k==2 else fin)
   # Small stencilled serial marks clear of both supports.
   for j,w in enumerate([.13,.21,.071]):
    B(x+.321,2.46, h+.048-j*.044,.009,w,.016,linen,0)
    B(x-.321,2.46, h+.048-j*.044,.009,w,.016,linen,0)
   for j in range(3):
    B(x-.052+.052*j,2.423,h+.32,.025,.17-.028*j,.01,linen,0)
 section(0,1 if i==57 else 0)
 del pal[orange:]


def rails(i):
 if i in (49,50,54,55,56):
  slab(iron);grate(1,1,.0,1.91,1.91)
  x=1.8 if i in (49,54) else .2
  if i in (54,56,49,50):
   stripe(x,1,.041,2,.32,1)
   B(x,1,.053,.085,.53,.019,mint)
  if i in (49,50,55):stripe(1,1.8,.043,2,.35)
 elif i in (57,58):missile_rack(i)
 elif i in (63,65):
  slab(slate)
  a,b=(.34,1.6) if i==63 else (1.6,.34)
  for y in [.32,1.68]:
   rod((a,y,0),(b,y,2.4),.145,ochre)
   rod((b,y,.1),(a,y,1.34),.055,steel)
  face([(a,.35,0),(a,1.65,0),(b,1.65,2.4),(b,.35,2.4)],linen)
  stripe(a,1,.03,1.91,.29,1)
 elif i in (62,67,70):
  for y in [.27,1.73]:rod((.1,y,.22),(1.94,y,1.5),.088,brass)
  B(1,1,.12,2,1.73,.16,ochre)
  B(1,1,.28,1.85,1.55,.043,iron)
  if i!=67:B(1.79,1,1.04,.17,1.68,1.29,linen)
 elif i in (59,69,71):
  for y in [.16,1.84]:
   rod((.12,y,.1),(.12,y,2.3),.091,brass)
   rod((.12,y,2.27),(1.94,y,.17),.067,ochre)
  B(.12,1,2.22,.145,1.96,.15,gold)
  if i==71:B(1,1,0,1.89,1.8,1.42,ivory)
 elif i==73:B(1,1,0,2,2,2.4,deck,0)
 elif i>=76:
  h=-int.from_bytes(bytes([raw[48]]),'little',signed=True)*.1
  if i==78:B(1,1,.1,.126,2,2.29,olive);return
  u=1 if i in (76,77,81,83,85) else -1
  for j in range(4):
   B(.25+j*.5,1,0,.5,2,max(.09,h-.3+.1*(3-j if i<=80 else j)),grey,.009)
  B(1,1+u*.93,.0,2,.13,h+.61,iron)
  B(1,1+u*.93,h+.61,2,.14,.06,steel)
  B(1,1+u*.93,h+.682,.44,.14,.029,mint)
 else:
  slab(slate)
  for x in [.14,1.86]:B(x,1,.01,.13,2,.128,brass)
  if i in (60,72,74):
   for y in [.13,1.87]:rod((.12,y,.11),(.12,y,1.23),.059,ochre)
   rod((.12,0,1.25),(.12,2,1.25),.065,gold)
def platform(i):
 # Raised MC generator / bombardment shield skirt and its access ramps.
 if i in (40,41,42,0):
  for j in range(4):
   u=.25+j*.5
   if i in (40,41):u=2-u
   B(1 if i in (40,42) else u,u if i in (40,42) else 1,.105,1.89 if i in (40,42) else .5,.5 if i in (40,42) else 1.89,.1*(j+1),grey,.009)
  for x in [.15,1.85]:
   if i in (40,42):rod((x,0,.55 if i==40 else .16),(x,2,.16 if i==40 else .55),.048,gold)
   else:rod((0,x,.16 if i==0 else .55),(2,x,.55 if i==0 else .16),.048,gold)
 else:
  def h(x,y):
   return .14+.18*min(([x] if i in (34,36,38) else [2-x] if i in (26,28,30) else [2])+([y] if i in (30,32,34) else [2-y] if i in (24,26,38) else [2]))
  p=[(x,y,h(x,y)) for x,y in [(0,0),(2,0),(2,2),(0,2)]]
  for j in range(4):
   a,b=p[j-1],p[j]
   face([a,b,(1,1,h(1,1))],alloy)
   face([a,b,(*b[:2],.1),(*a[:2],.1)],iron)
def make(n,i):
 if n=='A':
  if i<31:dock(i)
  elif 31<=i<=40 and i!=35:battery(*{31:(0,2),32:(0,1),33:(0,0),34:(1,2),36:(1,1),37:(1,0),38:(2,2),39:(2,1),40:(2,0)}[i],'standard')
  elif i in (51,52,53):floorplate(n,i)
  elif i in (35,41,42,43,44,45,46,47,48,61,64,66):slab(iron);wreck()
  else:rails(i)
 elif n=='B':
  if i in (3,4,5,6,7,22,23,24,25,26,29,30,31,32):wall(i in (3,4,5,6,7,31,32),i)
  elif i in (8,9):
   wall(True,4);wall(False,23)
   B(.19,.19,0,.36,.36,2.413,alloy)
  elif i==10:strata()
  elif i in (11,12,15,16):battery(0,1 if i in (11,16) else 0,'gauss' if i<14 else 'sonic')
  elif i in (13,14):
   for x in [.57,1.43]:
    for z in [.61,1.39]:
     T((x,0,z),(x,2,z),.203,khaki,12)
     if i==13:T((x,1.39,z),(x,1.98,z),.22,iron,12,.033)
     else:T((x,.1,z),(x,.21,z),.33,slate,8)
   for x in [.19,1.81]:B(x,1,.1,.13,1.85,1.72,slate)
  elif i in (17,18,19,20,21):rack(i)
  elif i==27:barrel(i)
  elif i in (33,35,37,39,40):sonar(*{33:(1,2),35:(1,1),37:(1,0),39:(0,0),40:(2,2)}[i])
  elif i<=2:rails([68,74,72][i])
  else:wreck()
 elif n=='C':
  if i in (0,2,4,6,8):sonar(*{0:(2,1),2:(2,0),4:(3,2),6:(3,1),8:(3,0)}[i])
  elif 10<=i<=15 or i>=33:floorplate(n,i)
  elif i in (20,21):containment(i==20)
  elif i in (16,18,23,25):
   B(1,1,.11,2,2,.19,slate)
   for j in range(4):
    t=.54+j*.29
    c=[green,gold,ink,brass][j]
    if i in (16,18):rod((t,0,.42),(t,1,.42),.085,c)
    if i in (16,23,25):rod((1,t,.413),(2,t,.413),.07,c)
    if i==18:rod((0,t,.413),(1,t,.413),.07,c)
   disc(1,1,.299,.65,.25,seal);disc(1,1,.55,.54,.04,alloy)
   grate(1,1,.59,.73,.69)
  elif i in (26,31):console(i)
  elif i in (28,29):
   B(1,1,.12,1.96,1.7,.27,iron)
   B(1,.74,.39,1.76,.66,1.51,slate)
   B(1,.74,1.9,1.83,.78,.17,alloy)
   for x in [.29,.77,1.24,1.71]:B(x,1.09,.68,.31,.05,1,deep)
   for j in range(4):rod((0,1.26+j*.13,.46),(2,1.26+j*.13,.46),.05,[teal,brass,black,steel][j])
  elif i==30:
   disc(1,1,.116,.41,.077,iron)
   disc(1,1,.19,.087,.473,steel)
   cushion(1,1,.652,.93,.93,.195,khaki)
   for j in range(5):rod((1,1,.263),(1+.54*sin(j*tau/5),1+.54*cos(j*tau/5),.15),.041,iron)
  else:wreck()
 elif n=='D':
  if i in (0,1,2,3,4,7,8):floorplate(n,i)
  elif i in (5,6):
   B(1,1,.11,1.894,1.43,.91,grey)
   B(1,1,1.02,2,1.681,.103,ivory)
   if i==6:scope(1,.52,1.13,1.21,.88)
   else:
    cushion(1,1,1.13,1.48,.99,.63,purple)
    for x in [.64,.93,1.26]:cushion(x,1,1.56,.42,.89,.36,pink)
   for j in range(3):
    for a in range(10):
     def p(k):return (k*.2,1.28+.16*cos(k*.56+j)+j*.121,1.204+.039*sin(k+j))
     rod(p(a),p(a+1),.041,[gold,ochre,olive][j])
  elif i<=23:
   coords={18:(1,0),23:(2,0),12:(3,0),20:(1,1),17:(2,1),11:(3,1),22:(0,2),15:(1,2),14:(2,2),10:(3,2),19:(0,3),16:(1,3),13:(2,3),9:(3,3)}
   if i in coords:reactor(*coords[i])
   else:wreck()
  elif i%2==0 or i==41:platform(i)
  else:wreck()
 elif n=='E':
  if i==0:platform(0)
  elif i in (1,2,3,4):bunk(i)
  elif i==9:
   B(1,1,.12,1.54,1.37,1.31,slate)
   B(1,1,1.43,1.62,1.44,.082,alloy)
   for x in [.639,1.361]:
    B(x,1.687,.22,.68,.04,1.135,grey)
    B(x,1.72,.81,.16,.08,.164,ink)
    for j in range(3):B(x,1.712,1.1+.06*j,.42,.023,.027,iron)
  elif i in (11,12,13,14):
   R.seed(457)
   for z,r,h,c in [(.12,1.93,.24,iron),(.36,1.78,.29,slate),(.65,1.61,.29,ochre),(.94,1.56,.29,gold),(1.23,1.48,.28,grey),(1.51,1.32,.22,iron),(1.73,1.13,.134,brass),(1.864,.91,.073,mint)]:disc(2,2,z,r,h,c,24)
   for j in range(12):
    a=j*tau/12
    rod((2+1.81*cos(a),2+1.81*sin(a),.32),(2+1.28*cos(a),2+1.28*sin(a),1.68),.081,seal)
   section(int(i>=13),int(i%2==1))
  elif i==19:
   B(1,1,.113,1.71,1.64,.87,slate)
   B(1,1,.97,1.79,1.71,.128,alloy)
   for x in [.36,1.64]:
    B(x,1,.16,.124,1.72,.944,steel)
    B(x,1.88,.63,.17,.079,.24,brass)
   B(1,1.835,.61,.56,.039,.19,linen)
   for j in range(5):B(.81+j*.074,1.86,.63,.032,.017,.116,ink)
  elif i in (21,28):barrel(i)
  elif i in (23,24,25,26):stairs(i)
  elif i in (29,31,33,36):
   slab(slate);grate(1,1,0,1.63,1.63)
   for y in [.1,1.9]:stripe(1,y,.005,2,.19)
   for x in [.16,1.84]:B(x,1,.036,.08,.63,.018,mint)
  elif i in (37,38):floorplate(n,i)
  else:wreck()

row=0
for bank in range(1,6):
 name='XBASES%02d'%bank
 col=bpy.data.collections.new(name);scene.collection.children.link(col)
 records=(root/'TERRAIN'/(name+'.MCD')).read_bytes()
 for i in range(len(records)//62):
  # Water records are rendered and simulated by the engine across tile boundaries.
  if (bank==3 and i>=33) or (bank==4 and i<=4):continue
  key='%s_%02d'%(name,i);v=[];faces=[];paints=[];R=random.Random(key)
  raw=records[62*i:62*i+62]
  make('ABCDE'[bank-1],i)
  if v:export(key,i)
  else:print('EMPTY',key)
 if bank==4:
  for i in [15,17]:
   key='XBASES04_%02d_feed'%i;v=[];faces=[];paints=[];R=random.Random(key)
   B(1,1,.105,2,2,.273,iron)
   for x in [.32,.66,1,1.34,1.68]:
    rod((x,0,.51),(x,2,.51),.128,brass if x==1 else slate)
    for y in [.26,1.74]:B(x,y,.381,.32,.15,.28,steel)
   for y in [.51,1.49]:B(1,y,.57,1.75,.16,.149,seal)
   for x in [.46,1.54]:B(x,.51,.722,.305,.08,.027,mint)
   if i==17:v[:]=[(2-y,x,z) for x,y,z in v]
   export(key,43 if i==15 else 44)
 row+=math.ceil(len(records)/62/12)*2.8+4
print('BASE',len(scene.objects),flush=True)
if len(args)>2:
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   view=area.spaces.active;view.overlay.show_overlays=False;view.shading.color_type='VERTEX'
   view.region_3d.view_location=(15,-39,0);view.region_3d.view_distance=71;view.clip_end=3000
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[2]).resolve()),compress=True)
