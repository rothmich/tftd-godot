"""Per-bank mesh recipes. X is east, Y south, Z up. Coordinates are in tactical units."""
from math import sin,cos,pi,tau,sqrt
import struct
# Shadows, structural metal, light metal, enamel, trim, oxidized edges, glass, light, wood.
PALETTE='172433 354355 85939a c2ceca 215384 b56938 133a55 64ecf0 765037 b58a58 53382d dca344 447d42 96be54 328c92 e7e4cd 983f2e d48278 789aa9 507765'

# sRGB swatches matched to artwork at depth 1 (depth 0 for the island).
# Preserve material roles across adjoining records in a bank.
SWATCHES = {
    'PLANE': {0:'06143d',1:'193989',2:'668eb3',3:'bcdff3',4:'163db1',
              5:'bc7942',6:'07194c',7:'62f7ff',11:'b59041',18:'3c68ad'},
    'ASUNK': {0:'17152a',1:'4c4650',2:'a48859',5:'d08421',8:'8a6b4e',
              9:'a88963',10:'503922',11:'efa432',18:'69543f'},
    'MSUNK': {1:'183469',2:'83c9e0',3:'ccccac',4:'0849a3',5:'bc762e',6:'13387e',
              8:'876137',9:'ac854f',10:'584224',14:'19bad0',18:'55a1b6'},
    'ISLAND': {1:'424768',2:'b3aaa7',3:'e4dac2',4:'32508e',6:'13cddd',8:'936428',
               9:'c79040',10:'653e19',11:'e1ab36',12:'49923c',13:'c8c443',15:'fff6d6',
               17:'d78995',18:'829ba7',19:'989c31'},
    'ATLANTIS': {1:'133ea2',2:'52caff',3:'b4faff',5:'d88877',6:'0d369d',8:'948860',
                 14:'1784df',17:'be8879',18:'43ceff'},
    'MU': {1:'264577',2:'c5edff',3:'b3daed',4:'163c88',6:'163274',8:'b57622',
           9:'ecb64c',12:'76b44c',18:'91bfdd'},
    'DEBRIS': {1:'1b4288',2:'5cb3de',5:'e49319',8:'a1824b',9:'cbb677',11:'f9cd21',
               14:'31bce9',17:'cf817c',18:'6f9aaf',19:'5cbda3'},
    'PYRAMID': {1:'5388ad',2:'99cad8',3:'cfebf1',4:'16596e',6:'197f81',
                11:'91ced5',14:'2affda',17:'e18bad',18:'88c2cc'},
    'GRUNGE': {0:'121937',1:'836b39',2:'a69982',3:'e9c682',4:'143a88',
               5:'c68621',6:'0b245b',7:'81faff',11:'ffb132',18:'889eb8'},
    'CRYPT': {1:'878014',3:'c2f6ff',4:'23588a',6:'194778',7:'aeffff',
              11:'ecbd26',12:'d2ce22',13:'ecea39',17:'ff9aba',18:'90d8ed'},
}

def palette_for(name,i):
    bank=name.rstrip('0123456789')
    colors=PALETTE.split()
    for slot,value in SWATCHES[bank].items():
        colors[slot]=value
    if name=='PLANE':
        if i<=9:
            colors[2]='2956ad'
            colors[3]='1940a1' if i not in (3,6,9) else '8ebde0'
        elif i==23:colors[18]='5e6737'
        elif i in (32,33,34,35,36):colors[2]='32589b'
        elif i in (37,38,39):colors[3]='7094ac'
        elif i in (47,48):colors[4]='068eb5'
    elif name=='ISLAND1':
        if i in (6,7,8,9,21,22,23,24):colors[8]='c78a24'
        if i in (17,18,19,20):colors[9]='df997d'
        if i in (42,43):colors[15]='eba1ae'
    elif name=='ISLAND2' and i in (41,42):
        colors[8],colors[9]='c8bfa7','ded5ba'
    elif name=='ATLANTIS' and 25<=i<=29:
        colors[15]='efffe5'
        colors[8],colors[9]='56c6ff','a7f8ff'
    elif name=='ATLANTIS' and 34<=i<=44:
        colors[18],colors[2]='85deff','adefff'
    elif name=='GRUNGE4' and i in (27,28,29,30,31):
        colors[4]='213669'
    if name in ('ISLAND2','ISLAND3'):
        colors[12],colors[13]='478236','aab934'
        colors[16],colors[17],colors[19]='236341','839f32','868237'
    return colors

def build(name,i,r,block,tube,face,rng,lofts):
    B,T,F,R=block,tube,face,rng
    def post(x,y,z,h,radius,c,n=12,top=None):
        T((x,y,z),(x,y,z+h),radius,c,n,top)
    def box(x,y,z,w,d,h,c):B(x,y,z,w,d,h,c,0)
    def rivets(a,b,n=5,z=.05):
        for j in range(n):
            t=(j+.5)/n
            post(a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t,z,.009,.023,1,6)
    def rim(z,c,w=.11):
        for t in (w/2,2-w/2):
            box(1,t,z,2,w,.05,c)
            box(t,1,z,w,2-2*w,.05,c)
    def wreck(c=1,count=9):
        for j in range(count):
            B(R.uniform(.32,1.68),R.uniform(.32,1.68),.12+.014*j,R.uniform(.19,.71),R.uniform(.1,.29),R.uniform(.06,.24),R.choice([c,c,5,0]),.014,R.random()*pi)
    def crate(x=1,y=1,z=.12,u=1.55):
        B(x,y,z,u,u,u*.74,8,.04)
        for t in (-.44,.44):
            for a in (-.36,.36):
                B(x+t*u,y+a*u,z,.14*u,.074*u,u*.78,9)
                B(x+a*u,y+t*u,z,.074*u,.14*u,u*.78,9)
            B(x+t*.79*u,y,z+u*.735,.084*u,u,.04,9)
    def wall(west,u,z,w,h,c,d=.14,v=.08):
        B(v if west else u,u if west else v,z,d if west else w,w if west else d,h,c,min(.013,d*.08))
    def frame(west,c,door=False,opened=False,window=False):
        for a in (.076,1.924):wall(west,a,0,.15,2.395,c,.21)
        wall(west,1,2.19,1.7,.21,c,.215)
        wall(west,1,.065,1.7,.05,2,.22)
        if opened:return
        if window:
            wall(west,1,.08,1.7,.85,c)
            wall(west,1,1.96,1.7,.31,c)
            wall(west,1,.91,1.76,.055,2,.25)
            wall(west,1,1,.055,.98,1)
        elif door:
            wall(west,1,.11,1.69,2.08,c)
            wall(west,1,1.31,.86,.57,6,.18)
            wall(west,1.62,.96,.22,.08,11,.235)
            wall(west,1,.18,1.46,.14,1,.18)
    def stair(axis,base,rise,c,steps=6):
        for j in range(steps):
            v=(j+.5)*2/steps
            if axis in (0,2):v=2-v
            B(v if axis<2 else 1,1 if axis<2 else v,base+rise*(j+1)/steps-.11,2/steps if axis<2 else 1.93,1.93 if axis<2 else 2/steps,.11,c,.013)
        for t in (.12,1.88):
            a,b=(2,0) if axis in (0,2) else (0,2)
            T((a,t,base) if axis<2 else (t,a,base),(b,t,base+rise) if axis<2 else (t,b,base+rise),.065,1,8)
    def profile(points,axis=0,c=3,holes=(),bands=None):
        # Extruded cross section, shared boundary coordinates and open damaged panels.
        def v(x,y,z):return (y,x,z) if axis else (x,y,z)
        for j,((y,z),(q,h)) in enumerate(zip(points,points[1:])):
            a,b=holes if holes and .26<(j+.5)/(len(points)-1)<.74 else (1,1)
            color=bands[j] if bands else c
            for m,n in [(0,a),(b,2)]:
                F([v(m,y,z),v(n,y,z),v(n,q,h),v(m,q,h)],color)
            if a!=b:
                for m in (a,b):T(v(m,y,z),v(m,q,h),.035,1,7)
            T(v(.04,y,z),v(.04,q,h),.028,2,7)
    def console(c=1):
        B(1,.76,.13,1.83,1.12,.87,c)
        B(1,.8,.98,1.92,1.22,.12,2)
        B(1,.38,1.08,1.8,.4,.7,0)
        for x in (.58,1.42):
            B(x,.59,1.16,.72,.05,.51,6)
            for j in range(5):box(x-.25+.122*j,.625,1.21,.063,.018,R.uniform(.08,.35),7)
        for a in range(10):B(.31+a*.15,1,1.1,.105,.19,.046,11 if a%4==0 else 1,.005)
    if name=='PLANE':
        if i<=9:
            # Taper toward the east end of the five-tile-wide aircraft nose.
            if i in (0,3,4,6,7,9):
                north=i in (0,4,7)
                def v(t,h):
                    p=2*(1-cos(t*pi/2))
                    return ((.04 if i>=7 else 1.94)*sin(t*pi/2),p if north else 2-p,h)
            else:
                def v(t,h):return (.04 if i>=7 else 1.94,t*2,h)
            for j in range(8):
                a,b=j/8,(j+1)/8
                for lo,hi,c in [(0,.44,4),(.44,.61,18),(.61,1.04,4),(1.04,1.91,6 if i<=2 else 3),(1.91,2.4,3)]:
                    if i==2 and 1<j<5 and lo<1.9:continue
                    F([v(a,lo),v(b,lo),v(b,hi),v(a,hi)],c)
                if i<=3:F([v(a,2.4),v(b,2.4),(0,v(b,2.4)[1],2.4),(0,v(a,2.4)[1],2.4)],2)
            for t in (.02,.5,.98):T(v(t,.06),v(t,2.39),.044,1,7)
            for h in (1.04,1.91):
                for j in range(8):T(v(j/8,h),v((j+1)/8,h),.032,2,7)
        elif i in (10,11,12):
            north=i!=10
            profile([(2-1.9*cos(j*pi/16) if north else 1.9*cos(j*pi/16),2.4-2.34*sin(j*pi/16)) for j in range(9)],holes=(.27,1.52) if i==12 else (),bands=[4,4,2,2,3,3,3,3])
        elif i in (13,14,23):
            box(1,1,-.09,2,2,.15,1)
            for j in range(6):B(1,(j+.5)/3,.06,2,.327,.025,2 if i!=23 else 18,.005)
            for x in (.26,1.74):box(x,1,.085,.06,2,.013,11 if i==23 else 1)
        elif i in (15,24,40,73):rim(.035,1)
        elif i in (16,17,18,19,20,21,22):
            west=False
            y=1.91 if i in (16,17,18,19) else .085
            for t in (.055,1.945):wall(west,t,0,.105,2.4,1,.151,y)
            if i in (19,22):return
            if i==18:wall(west,1,.09,1.8,2.3,2,.149,y)
            else:
                wall(west,1,.01,1.89,.84,4,.14,y)
                wall(west,1,.85,1.89,.15,11,.15,y)
                wall(west,1,1,1.89,1.4,3,.14,y)
                if i in (17,20):wall(west,1,1.29,.74,.7,6,.19,y)
            wall(west,1.64,.98,.22,.06,2,.214,y)
        elif i in (25,26,27,28):
            profile([(1.97*sin(j*pi/16) if i<27 else 2-1.97*sin(j*pi/16),2.4*cos(j*pi/16)) for j in range(9)],holes=(.18,1.57) if i in (26,28) else (.65,1.35))
            if i in (25,27):
                y=1.97*.71 if i<27 else 2-1.97*.71
                F([(.65,y-.27,1.94),(1.35,y-.27,1.94),(1.35,y+.27,1.22),(.65,y+.27,1.22)] if i<27 else [(.65,y+.27,1.94),(1.35,y+.27,1.94),(1.35,y-.27,1.22),(.65,y-.27,1.22)],6)
        elif i in (29,30,31):
            if i==31:wreck(18,6);return
            for x in (.48,1.52):
                for y in (.39,1.55):post(x,y,.09,.56,.053,1,8)
            B(1,1,.59,1.5,1.64,.19,1)
            for y in (.57,1.43):
                if i==30 and y>1:wreck(4,4);continue
                B(1,y,.75,1.33,.77,.22,18,.08)
                B(.46,y,.9,.25,.78,.81,4,.074)
                B(.46,y,1.59,.32,.64,.22,2,.065)
            for y in (.2,1,1.8):B(.98,y,.98,1.12,.086,.103,1)
        elif i in (32,33,34,35,36):
            if i in (32,33):frame(True,18,True,i==33)
            else:
                for j in range(10):wall(True,(j+.5)*.2,.05,.2,2.35 if i==34 else 2.35*sqrt(1-((j if i==35 else 9-j)/10)**2),2)
        elif i in (37,38,39):
            box(1,1,-.115,2,2,.16,3)
            rivets((.1,.13),(.1,1.87))
            box(1,1,.045,2,.053,.012,2)
        elif i in (41,42,43,44):stair(2 if i<43 else 0,1.2 if i in (41,43) else .08,1.2 if i in (41,43) else 1.12,2)
        elif i in (45,49,52):wreck(4)
        elif i==46:
            for x in (.1,1.9):
                for y in (.1,1.9):post(x,y,.06,2.29,.07,2)
            B(1,1,2.32,2,2,.08,5)
        elif i in (47,48):console(4)
        elif i in (50,51):
            B(1,1,.1,1.84,1.73,1.58,2)
            for z in (.45,.91,1.36):
                B(1,1.88,z-.22,1.61,.07,.39,3)
                B(1,1.94,z,.42,.07,.047,1)
        elif 53<=i<=64:
            # Torn wing skins expose matching spars and lines along the span.
            if i in (58,59,60,63,64):
                axis=i in (58,59,63)
                reverse=i in (59,60,64)
                profile([(0 if reverse else 2,.14),(2 if reverse else 0,.56),(2 if reverse else 0,.13),(0 if reverse else 2,.14)],axis,c=2)
                return
            for y in (.33,1.65):
                T((0,y,.26),(2,y,.26),.14,1,10)
                T((0,y,.26),(.09,y,.26),.165,5,10)
            box(1,1,.21,2,2,.08,1)
            for j in range(7):
                if i in (54,55,56,57) and j in {54:(1,2),55:(3,4,5,6),56:(0,1,2),57:(5,6)}[i]:
                    for a in (.26,1.74):
                        B(a,(j+.5)*2/7,.39,R.uniform(.36,.82),.27,R.uniform(.08,.21),1,.014)
                    continue
                box(1,(j+.5)*2/7,.42,2,2/7,.149,18 if i in (61,62) else 2)
            rivets((.125,0),(.125,2),6,.569)
        elif i in (65,66):
            # Twin halves of a nacelle. The engine axis runs along X.
            sign=1 if i==65 else -1
            y=0 if i==65 else 2
            def ring(x,t,r):return (x,y+sign*r*sin(t*pi),1.19+r*cos(t*pi))
            for j in range(16):
                a,b=j/16,(j+1)/16
                for x,u,r0,r1,c in [(0,.18,1.02,1.14,1),(.18,1.79,1.14,1.14,3),(1.79,2,1.14,1.02,2),(2,2,1.02,.84,2),(2,1.85,.84,.84,0)]:
                    F([ring(x,a,r0),ring(x,b,r0),ring(u,b,r1),ring(u,a,r1)],c)
                F([ring(1.83,a,.86),ring(1.83,b,.86),(1.83,y,1.19)],0)
                F([ring(1.86,a,.79),ring(1.86,a+.024,.79),ring(1.86,a+.07,.15)],2)
        elif i==78:crate()
        else:
            profile([(2*sin(j*pi/16),2.4*cos(j*pi/16)) for j in range(9)],axis=i%2,c=2,holes=(.3,1.61))
            wreck(4,6)
        return
    def deck(c=8,broken=False,top=.086):
        for j in range(7):
            w=R.uniform(.65,1.92) if broken and j%3!=1 else 2
            B(w/2,(j+.5)*2/7,top-.12,w,.283,.12,R.choice([c,c,9]) if c==8 else c,.009)
        for x in (.14,1.86):rivets((x,0),(x,2),7,top)
    def drum(x,y,z,rad,h,c):
        post(x,y,z,h,rad*.91,c,16,rad)
        for t in (.05,.22,.77,.94):post(x,y,z+h*t,h*.052,rad*1.025,1,16)
        post(x,y,z+h,.03,rad*.87,9 if c==8 else c,16)
    def rail(west,z,c):
        for u in (.08,1.92):
            post(.1 if west else u,u if west else .1,z,.93,.046,c,8)
        for h in (.39,.91):wall(west,1,z+h,2,.058,c,.077)
    def hullboards(west,half=False,broken=False):
        for j in range(4 if half else 8):
            n=R.uniform(.41,1.85) if broken else 2
            wall(west,n/2,.04+j*.293,n,.283,9 if j%3==0 else 8,.126,.12+.14*(j/8)**2)
        for u in (.08,1.92):
            wall(west,u,0,.135,1.2 if half else 2.4,10,.21,.26)
    if name=='ASUNK':
        if i in (0,1,9,10,23,24,33,34,36):hullboards(i in (1,9,10,23),i in (9,10,24),i in (1,10,34,36))
        elif i in (2,3,4,5,6,7,8,11,12):
            h=1.4 if i in (5,11,12) else 2.38
            for j in range(7):
                t=j/7;u=(j+1)/7
                a=(1.72*t*t+.12, h*t);b=(1.72*u*u+.12,h*u)
                if i not in (2,5,6,8):
                    for x in (0,1):
                        if i in (4,12) and R.random()<.26:continue
                        F([(x,a[0],a[1]),(x+1,a[0],a[1]),(x+1,b[0],b[1]),(x,b[0],b[1])],8 if j%3 else 9)
                for x in ((.24,1.77) if i in (3,4,11,12) else (1,)):
                    T((x,*a),(x,*b),.119,10,7)
        elif i in (13,14):stair(2,.83 if i==14 else .1,.81,8,4)
        elif i in (15,20,21,22,29):deck(8,i in (15,22))
        elif i in (16,17):
            for x in (.52,1.48):
                B(x,1,.1,.19,1.37,.4,8)
                for y in (.53,1.5):T((x-.14,y,.28),(x+.14,y,.28),.214,10,12)
            T((1,1.8,.59),(1,.07,.93),.31,1,16,.208)
            T((1,.12,.92),(1,.04,.94),.247,5,16)
            T((1,.04,.94),(1,.02,.94),.155,0,16)
        elif i in (18,19,38,47,48,49):
            if i in (47,48,49):
                post(1,1,.01,2.39 if i!=49 else 1.58,.45,8,14)
                for k in range(12):
                    a=k*tau/12
                    post(1+.445*cos(a),1+.445*sin(a),.03,2.34 if i!=49 else R.uniform(1.5,2.12),.027,10,5)
                for z in (.33,.44,.55,1.71,1.83):post(1,1,z,.073,.491,9,16)
                if i!=47:
                    for a in range(4):T((1,1,1.2),(1+.9*cos(a*pi/2),1+.9*sin(a*pi/2),.14),.131,10,6)
            else:drum(1,1,.12,.675,1.07 if i==38 else 1.74,8)
        elif i in (25,26,27,28):
            for x in (.38,1.62):post(x,1,.08,.84,.12,8)
            B(1,1,.86,2,.26,.16,9)
            if i==25:post(1,1,1,.36,.24,11)
        elif i in (30,37):
            B(1,1,.11,1.67,1.1,.56,8)
            T((.17,1,.65),(1.83,1,.65),.51,9,14)
            for x in (.3,1.6):T((x,1,.65),(x+.09,1,.65),.528,11,14)
            B(1,1.56,.57,.16,.08,.22,11)
        elif i==40:
            for z,h,rad,end in [(.1,.6,.19,.46),(.7,.5,.46,.24),(1.2,.27,.24,.25)]:post(1,1,z,h,rad,11,16,end)
            post(1,1,1.47,.02,.19,0)
        elif i==44:crate()
        elif i==42:
            post(1,1,.1,.87,.48,8)
            for u in range(7):T((1,1,.5),(R.uniform(.25,1.74),R.uniform(.35,1.66),R.uniform(1.24,2.3)),.035,9,6)
        else:wreck(8)
        return
    if name=='MSUNK1':
        if i in (0,1,2,6,7):
            h=(256-r[48])*.1
            for j in range(5):
                length=2 if i<6 else R.uniform(.86,2)
                z=h*(j+1)/5
                B(length/2,(j+.5)*.4,z-.1,length,.398,.1,8,.01)
                for x in (.18,length-.18):post(x,(j+.5)*.4,.012,z-.02,.049,1,6)
        elif 3<=i<=19:
            # Torn transverse and longitudinal hull plates.
            west=i in (4,7,8,9,10,11,12)
            for j in range(8):
                h=.4+1.48*(j/7 if i%2 else 1-j/7)
                if i in (13,14,15,16,17,18):h=R.uniform(.27,1.92)
                wall(west,(j+.5)*.25,.1,.25,h,5 if j%3==0 else 18,.117,.28+j*.153)
        elif i in (20,21,22,23):
            profile([(1-.93*cos(j*pi/12),.38+1.38*sin(j*pi/12)) for j in range(13)],i%2,18,holes=(.51,1.54) if i in (20,21) else ())
            for j in (.14,1.84):B(j,1,.12,.13,2,.22,5)
        elif i in (27,28,37):
            box(1,1,-.09,2,2,.166,0)
            for j in range(11):box(1,(j+.5)*2/11,.076,2,.088,.029,2)
            for x in (.13,1,1.87):box(x,1,.105,.065,2,.025,1)
        elif i in (35,36,47):deck(8,i==47)
        elif i in (38,39,40,41):
            west=i%2==0
            for j in range(8):
                h=2.4 if i<40 else R.uniform(.61,2.39)
                wall(west,(j+.5)/4,0,.25,h,18 if j%3 else 5,.112)
            for u in (.13,1.87):wall(west,u,0,.107,2.39,1,.191)
            for h in (.16,1.38):wall(west,1,h,2,.053,5,.162)
        elif i in (42,43,44):
            post(1,1,.01,2.38,.15,18)
            for z in (.13,1.12,2.2):post(1,1,z,.09,.21,5)
        elif i in (45,46):stair(2,.8 if i==46 else .04,.8,14,4)
        elif i in (25,26,31):
            for x in (.25,1.75):post(x,1,.12,1.96,.09,14)
            B(1,1,1.98,1.87,.81,.19,14)
            B(1,1,.76,1.8,.76,.13,1)
        elif i in (29,32,33,34):
            B(1,1,.12,1.93,1.64,.38,1)
            if i==32:
                T((1,.34,1.1),(1,1.7,1.1),.75,14,16)
                T((1,1.7,1.1),(1,1.79,1.1),.59,1,16)
                for j in range(6):T((1,1.8,1.1),(1+.52*cos(j*pi/3),1.8,1.1+.52*sin(j*pi/3)),.067,2)
            else:
                for y in (.51,1,1.49):
                    T((.22,y,1.03),(1.78,y,1.03),.27,14)
                    for x in (.31,1.69):post(x,y,.43,1.17,.137,1)
                B(1,1,1.53,1.86,1.43,.16,18)
        else:wreck(18)
        return
    if name=='MSUNK2':
        if i in (0,11,12):
            B(1,1,0,1.97,1.97,2.38,8)
            for x in (.14,1.86):wall(True,1,.1,1.84,2.21,5,.16,x)
            for j in range(7):box(.16+.28*j,1,2.38,.11,2,.02,5)
            B(1,1.98,.6,.69,.087,1.02,0)
        elif 1<=i<=10:
            west=i in (2,5,7,9,10)
            for j in range(9):
                h=2.4 if i in (1,2,4,5,7) else R.uniform(.59,2.4)
                wall(west,(j+.5)*2/9,.04,.222,h,5 if j%2 else 8)
            for h in (.23,1.2):wall(west,1,h,2,.108,10,.204)
        elif 13<=i<=16:rail(i in (14,16),.1,5)
        elif i==18:
            post(1,1,.08,1.46,.251,2)
            T((1,.62,1.49),(1,1.48,1.49),.45,18,12)
            T((1,1.48,1.49),(1,1.51,1.49),.364,0)
        elif i==20:crate()
        elif i in (22,23,24,25,26):
            for j in range(8):
                a=.16+j*.24
                T((a,.08,.11),(a,1.19,1.36),.121,11 if i<24 else 14,6)
                T((a,1.19,1.36),(a,1.9,.11),.112,9,6)
        else:wreck(5)
        return
    h=(256-r[48])*.1 if r[48]>224 else .1
    def levels():
        for j,k in enumerate(r[8:20]):
            if not k:continue
            pts=[(x,y) for y,row in enumerate(struct.unpack_from('<16H',lofts,k*32)) for x in range(16) if row&(1<<(15-x))]
            if pts:
                X,Y=zip(*pts)
                yield j,(min(X)/8,min(Y)/8,(max(X)+1)/8,(max(Y)+1)/8)
    def bounds():
        return list(levels())[-1][1] if any(r[8:20]) else (0,0,2,2)
    def frond(x,y,z,angle,length,arc,c):
        def v(t,d):
            w=sin(pi*t)*length*.135*d
            return x+cos(angle)*t*length-sin(angle)*w,y+sin(angle)*t*length+cos(angle)*w,z+arc*t+.31*length*sin(pi*t)-abs(w)*.51
        for j in range(7):
            a,b=j/7,(j+1)/7
            for e in (-1,1):
                stiffness=(1-a*a,1-b*b,1-b*b,1-a*a) if name=='ISLAND2' else None
                F([v(a,0),v(b,0),v(b,e),v(a,e)],c,R.uniform(.86,1.2),stiffness)
    def sprout(x,y,z,L,c=12):
        for j in range(6):frond(x,y,z,j*tau/6+R.random()*.46,L*R.uniform(.45,1),L*R.uniform(.4,1.21),c if j%3 else 13)
    def backing(z,c):
        # An inset underlap hides subpixel cracks without overlapping top faces.
        box(1,1,-.015,2.046,2.046,z-.007,c)
    def coast(grass):
        z=h if h>.2 else .19
        x0,y0,x1,y1=bounds() if z>.25 else (0,0,2,2)
        # Narrow crests and corner pieces follow the top collision slice.
        def ground(x,y):
            t=min(1,x/x0 if x0 else 1,y/y0 if y0 else 1,
                  (2-x)/(2-x1) if x1<2 else 1,(2-y)/(2-y1) if y1<2 else 1)
            return .08+(z-.08)*t
        if z>.25:
            def ring(t):
                return [(x+t*(u-x),y+t*(v-y),.08+(z-.08)*t)
                        for x,y,u,v in [(0,0,x0,y0),(2,0,x1,y0),(2,2,x1,y1),(0,2,x0,y1)]]
            for j in range(4):
                low,high=ring(j/4),ring((j+1)/4)
                for m in range(4):
                    F([low[m-1],low[m],high[m],high[m-1]],19 if grass and j>=2 else 8)
        if z<=.25:backing(z,8)
        box((x0+x1)/2,(y0+y1)/2,z-.037,x1-x0,y1-y0,.037,19 if grass else 9)
        if not grass:return
        def leaf(x,y,base,a,length,height,width,c):
            dx,dy=cos(a),sin(a)
            def v(t,w,h):
                return (x+t*length*dx-w*dy,y+t*length*dy+w*dx,base+h*height)
            root=v(0,0,0)
            left,right=v(.44,-width,.76),v(.44,width,.76)
            tip=v(1,0,1)
            F([root,right,tip,left],c,stiffness=(1.,.79,.23,.79))
        # Broad tussocks remain visible after the camera downsamples the blades.
        lush=name=='ISLAND2' and i in (0,1,40)
        for j in range(49):
            x=(j%7+R.uniform(.13,.87))*2/7
            y=(j//7+R.uniform(.13,.87))*2/7
            base=ground(x,y)-.018
            scale=R.uniform(.18,.44) if lush else R.uniform(.13,.32)
            a=R.random()*tau
            tint=R.choice([12,13,17,17,17])
            for k in range(5):
                length=scale*R.uniform(.42,.92)
                leaf(x,y,base,a+k*2.4,length,scale*R.uniform(.64,1.32),length*.31,
                     tint)
        count=5 if lush else 2 if i%3==0 else 1
        for j in range(count):
            a=j*2.4+R.uniform(-.4,.4)+i
            x,y=1+.65*cos(a),1+.65*sin(a)
            base=ground(x,y)-.03
            size=R.uniform(.56,.77) if lush else R.uniform(.42,.62)
            for k in range(17):
                t=k/17
                leaf(x,y,base,k*2.4+a,size*(.85-.61*t),size*(.39+.73*t),size*.16,
                     R.choice([12,16]) if k<8 else R.choice([12,17]))
    if name=='ISLAND1':
        west=r[53]==1
        if i in (0,2,17,18):
            # One unbroken face. A constant alpha tag marks siding for the filtered joints.
            c=15 if i<3 else 9
            def siding(u,v,z):return (v,u,z) if west else (u,v,z)
            box(.08 if west else 1,1 if west else .08,0,.126 if west else 2,2 if west else .126,2.4,c)
            for v in (.009,.151):
                F([siding(u,v,z) for u,z in [(0,0),(2,0),(2,2.4),(0,2.4)]],c,stiffness=(.5,)*4)
            box(.08 if west else 1,1 if west else .08,2.346,.16 if west else 2,2 if west else .16,.056,c)
        elif i in (1,3,4,5,19,20,40,41):frame(west,15 if i<6 else 9,window=True)
        elif 6<=i<=9 or 21<=i<=24:
            # MCD gives the open leaf's wall orientation. The frame stays on the closed axis.
            opened=i in (8,9,23,24)
            axis=not west if opened else west
            frame(axis,8,True,True)
            def panel(u,z,w,height,c,depth=.106,v=.08):
                # Rotate about the jamb at (.16,.08) in local wall coordinates.
                if opened:wall(not axis,u-.08,z,w,height,c,depth,.24-v)
                else:wall(axis,u,z,w,height,c,depth,v)
            panel(1,.127,1.676,2.053,8)
            for z,height in ((.29,.68),(1.16,.86)):
                for sign in (-1,1):
                    panel(1,z,1.4,height,10,.026,.08+sign*.057)
                    panel(1,z+.054,1.29,height-.108,9,.027,.08+sign*.073)
            for sign in (-1,1):
                panel(1.59,1.01,.19,.076,11,.07,.08+sign*.092)
        elif i in (10,25,30,37):
            B(1,1,0,.23,.23,2.4,9)
            for z in (.1,2.2):B(1,1,z,.32,.32,.1,15)
        elif i in (11,12,13,48):
            # A continuous subfloor closes the gaps between interior boards.
            box(1,1,-.015,2.044,2.044,.17,10)
            for j in range(6):
                B(1,(j+.5)/3,.152,2,.331,.038,2 if i==13 else R.choice([8,8,9]),.005)
        elif i==14:deck(8,True)
        elif i in (15,16,26,27,28,29):rail(i%2==1,.16,15)
        elif i in (38,39):
            for j in range(8):wall(west,(j+.5)/4,.05,.239,1.79,9)
            wall(west,1,.46,2,.11,8,.2)
        elif i in (42,43,49):
            B(1,1,.11,1.81,1.88,.42,8)
            B(1,1,.53,1.79,1.82,.26,15)
            B(1,1.25,.77,1.8,1.26,.082,17)
            B(1,.39,.77,1.23,.49,.21,15,.084)
            for x in (.13,1.87):post(x,.09,.07,1.15,.073,8)
            B(1,.1,.13,1.74,.092,.95,9)
        elif i in (36,47):wreck(8)
        else:
            B(1,1,.1,1.8,1.36,.89,8)
            B(1,1,1,1.92,1.51,.15,9)
            for x in (.59,1.41):
                B(x,1.69,.51,.73,.05,.42,10)
                B(x,1.74,.76,.18,.05,.054,11)
            if i==44:
                B(1,1,1.15,1.51,.98,1.07,1)
                B(1,1.5,1.28,1.27,.09,.79,6)
            if i==45:
                post(1,1,1.12,.51,.11,11)
                post(1,1,1.61,.48,.49,12,12,.21)
            if i in (33,34,35):sprout(1,1,1.15,.45)
        return
    if name=='ISLAND2':
        if i in (41,42):
            # One sealed slab per roof/terrace tile. Keep the underside clear of wall caps.
            backing(.19,2)
            box(1,1,.154,2,2,.036,9 if i==41 else 4)
        elif i in (43,44):stair(0,1.22 if i==43 else .09,1.16,8)
        elif i in (48,49):
            for j in range(12):
                t=j/12
                T((1+.21*(1-t)**2 if i==49 else 1,1,2.4*t),(1+.21*(1-t-1/12)**2 if i==49 else 1,1,2.4*t+.201),.25-t*.062 if i==49 else .187,8 if j%3 else 9,10)
        elif i in (45,46,47):
            if i==47:
                post(1,1,0,.4,.174,8)
                for j in range(12):
                    frond(1,1,.26,j*tau/12,1.37+.42*(j%2),-.39 if j%2 else .14,12 if j%3 else 13)
            else:
                for j in range(6):frond(.05 if i==45 else .95,.96,1.87+j*.065,j*.51+pi*.03,1.31,-1.15,12)
        else:coast(i not in (8,9,19,28,29,30,31,32,33,34,35,36,37,38))
        return
    if name=='ISLAND3':
        if i>=19:coast(i in (19,20,21,22,27,28,29,30))
        elif i in (15,16,17,18):frame(i in (17,18),14,True,i in (16,18))
        elif i in (8,10):
            B(1,1,.08,1.64,1.46,2.29,2)
            for z in (.34,.56,.78,1,1.22,1.44,1.66,1.88):B(1,1.76,z,1.39,.086,.08,1)
        elif i in (11,12,13,14):console(3)
        else:
            for j in range(5):B(1,.24+j*.38,.03,1.92,.384,.34+.37*j,18,.04)
            if i in (0,2,4):T((.14,.95,1.57),(1.86,.95,1.57),.54,1,16)
        return
    def masonry(c,top=2.4,foot=(0,0,2,2)):
        x,y,u,v=foot
        courses=max(1,round(top/.39))
        for j in range(courses):
            cuts=[0,.5,1] if j%2==0 else [0,.26,.74,1]
            if u-x<v-y:direction=1
            else:direction=0
            for a,b in zip(cuts,cuts[1:]):
                X,Y=(x+u)/2,(y+v)/2
                w,d=u-x,v-y
                if direction:X,Y,d=X,y+(a+b)*d/2,d*(b-a)
                else:X,Y,w=x+(a+b)*w/2,Y,w*(b-a)
                B(X,Y,j*top/courses,w,d,top/courses,c,.024)
    def column(height,c,cap):
        for a,b,r1,r2,m in [(0,.085,.71,.71,c),(.085,.17,.62,.43,cap),(.17,.82,.39,.345,c),(.82,.9,.42,.61,cap),(.9,1,.64,.64,c)]:
            post(1,1,height*a,height*(b-a),r1,m,14,r2)
        for j in range(12):
            a=j*tau/12
            T((1+.38*cos(a),1+.38*sin(a),height*.17),(1+.344*cos(a),1+.344*sin(a),height*.82),.032,cap,7)
    def jar(x,y,a,c):
        for z,h0,A,D in [(0,.14,.22,.34),(.14,.48,.34,.43),(.62,.24,.43,.17),(.86,.16,.17,.21)]:
            post(x,y,z*a,h0*a,A*a,c,12,D*a)
        post(x,y,1.02*a,.012,.16*a,0)
    def rise():
        x,y,u,v=bounds()
        return (0 if x+u<2 else 1) if abs(x+u-2)>abs(y+v-2) else (2 if y+v<2 else 3)
    def stair_stone(z,c):
        a=rise()
        for j in range(6):
            t=(j+.5)/3 if a%2 else 2-(j+.5)/3
            B(t if a<2 else 1,1 if a<2 else t,.01,1/3 if a<2 else 2,2 if a<2 else 1/3,z*(j+1)/6,c,.022)
    def shard(c):
        a,b,x,y=bounds()
        pts=[(a,b),(x,b),(x,y),(a,y)]
        for j in range(4):
            if R.random()>.3:
                v=pts[j]
                B(.28+.71*v[0],.28+.71*v[1],.1,.29,.29,R.uniform(.2,.79),c,.039,R.random())
    if name=='ATLANTIS':
        if i in (17,18,46,49,50):column(2.38 if i!=49 else 1.42,18,14)
        elif i in (47,48,62,63,64):
            H=h if h>.3 else 2.38
            B(1,1,0,1.96,1.96,.19,18)
            B(1,1,.19,1.58,1.58,H-.43,14)
            for x in (.19,1.81):
                for y in (.19,1.81):post(x,y,.18,H-.39,.105,18,8)
            B(1,1,H-.24,1.98,1.98,.24,3)
            for y in (.19,1.81):
                for j in range(4):B(.45+j*.36,y,.36,.16,.09,H-.74,18)
        elif i in (6,7,8,9,57,58,59,60,72,73,74,75):stair_stone(h,18)
        elif i in (15,16,23,34,35,36,37,38,39,40,41,42,43,44):
            box(1,1,-.04,2,2,.116,14)
            for x in (.5,1.5):
                for y in (.5,1.5):B(x,y,.075,1,1,.057,18 if i%3 else 2,.018)
            if i in (15,16):rim(.13,1)
            if i in (34,35,36,37,38,39):shard(14)
        elif i in (19,20,21,22,30,31,65,66,67,68):
            B(1,1,.06,1.59,1.59,.22,14)
            if i in (19,20,65,67):jar(1,1,1.47,5)
            else:sprout(1,1,.27,.99,17)
        elif i in (25,26,27,28,29,45):
            if i==45:post(1,1,.11,.4,.76,14);post(1,1,.51,.027,.54,6)
            else:
                # These mosaic fragments include the sand beneath them in ATLAN02.
                if 26<=i<=29:box(1,1,-.12,2,2,.201,15)
                wreck(18,6)
        else:
            H=h if h>.2 else 2.37
            masonry(18,H)
            if i in (0,1,2,3,12,13,14,24,71):
                for x in (.3,1,1.7):
                    T((x,1.97,H*.5),(x,2.01,H*.5),.215,14,10)
                    T((x,2.01,H*.5),(x,2.03,H*.5),.121,6,10)
            if i in (12,13,14,52,53):rim(H,14)
        return
    if name=='MU':
        if i in (18,19,22,23):stair_stone(h,2)
        elif i in (20,21,24,25,26,27,28,29,30,31,32,33):
            # Reconstruct the wedge from the contours of the original collision slices.
            for j,(a,b,x,y) in levels():B((a+x)/2,(b+y)/2,j*.2,x-a,y-b,.2,2,.015)
        elif i in (9,11):
            for x in (.22,1.78):
                for y in (.22,1.78):B(x,y,0,.37,.37,2.21,2)
            B(1,1,2.13,2,2,.27,3)
        elif i in (13,14):crate(1,1,.06,.94)
        elif i in (15,16,17):sprout(1,1,.1,.74)
        elif 40<=i<=49 or i==56:
            west=r[53]==1 or i in (41,45)
            for z in (.05,.32,1.87,2.14):wall(west,1,z,2,.24,2,.31)
            wall(west,1,.54,2,1.33,18,.22)
            for j in range(5):
                wall(west,.19+.4*j,.69,.23,.93,1,.25)
                wall(west,.19+.4*j,.78,.13,.61,2,.29)
        elif i in (38,50,51,52,53):
            if i==52:post(1,1,.05,.32,.66,2,10);shard(2)
            else:column(2.4,2,18)
        elif i>=60:
            # Edge fragments around the sand inlay.
            pts=[(0,0),(2,0),(2,2),(0,2)]
            j=i%4
            F([(*pts[j],.125),(*pts[(j+1)%4],.125),(1,1,.13)],3)
            for n in range(5):B(.22+n*.39,.2,.11,.26,.135,.047,2,.01,.31)
        elif r[53]==0 and h<.2:
            box(1,1,-.1,2,2,.19,2 if i!=4 else 6)
            if i in (1,2,3,10):rim(.09,3)
        else:masonry(2,h if h>.24 else 2.39)
        return
# Mu uses the shared masonry tools above.
    def vent(x,y,z,u,c):
        for j in range(5):
            a=R.uniform(0,tau)
            T((x,y,z),(x+cos(a)*u*.6,y+sin(a)*u*.6,z+R.uniform(.6,1.5)*u),.067,c,7,.014)
    if name=='DEBRIS':
        if i in (0,1,3):
            post(1,1,.07,1.47,.45,8)
            for a in ((0,1) if i==3 else (i,)):
                T((1,1,1.1),(a,1-a,1.1),.278,5)
            for z in (.18,1.42):post(1,1,z,.13,.54,1)
        elif i in (9,10):crate()
        elif i in (11,12,18,19):
            post(1,1,.09,.28,.68,1)
            post(1,1,.37,.18,.49,2)
            post(1,1,.55,.01,.34,0)
        elif i in (2,6,7,8,13,24,25,26,30,31):
            vent(1,1,.1,.89,17 if i%2 else 14)
            sprout(.86,1.21,.13,.53,19)
        elif i in (32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49):
            # Stratified banks, stairs and slope fragments.
            for j,(a,b,x,y) in levels():
                B((a+x)/2,(b+y)/2,j*.2,x-a,y-b,.2,9 if j%3 else 8,.027)
            if not any(r[8:20]):box(1,1,-.01,2,2,.082,9)
        elif i in (20,21,22,23):
            for j in range(4):T((1.04+j*.16,.3,.15),(.31+j*.23,1.61,1.14),.171,11,8)
        else:wreck(18 if i%2 else 8,8)
        return
    if name=='PYRAMID':
        if i==0:
            B(1,1,0,2,2,2.4,14,.022)
            for j in (0,1):
                for p in (.17,1.83):wall(j,p,.18,.079,2.02,11,.093,1.973)
                for z in (.16,2.14):wall(j,1,z,1.74,.066,11,.09,1.975)
        elif 1<=i<=14 and i!=6:
            # The three edges of a corner share exactly the same heights as their neighbors.
            k=i if i>=7 else i+6
            tall={7:[1],8:[0,1],9:[0],10:[0,3],11:[3],12:[1,2],13:[2],14:[2,3]}[k]
            edges=[(0,0),(2,0),(2,2),(0,2)]
            v=[(x,y,2.4 if j in tall else .045) for j,(x,y) in enumerate(edges)]
            for j in range(4):
                if j in tall or (j+1)%4 in tall:
                    F([v[j],v[(j+1)%4],(*edges[(j+1)%4],0),(*edges[j],0)],14)
            if len(tall)==1:
                a=tall[0]
                for j in (-1,1):F([v[a],v[(a+j)%4],v[(a+2)%4]],14)
                T(v[a],v[(a+2)%4],.032,11,7)
            else:F(v,14)
            for j in range(4):
                if j in tall and (j+1)%4 in tall:T(v[j],v[(j+1)%4],.024,7,7)
        elif i==6:
            for j in range(4):B(1,1,.31*j,2-.45*j,2-.45*j,.31,14)
        elif i in (20,21):
            wall(i==20,1,0,2,2.4,14)
            for z in (.09,2.18):wall(i==20,1,z,2,.12,11,.2)
        elif i in (22,23):post(.08,.08,0,2.4,.074,11)
        else:
            box(1,1,-.08,2,2,.16,14 if i in (15,16) else 1)
            rim(.08,5 if i==17 else 14)
            if i>=17:post(1,1,.08,.04,.68,7 if i==18 else 11,8)
        return
    def live_ring(x,y,z,rad,c=7):
        for j in range(16):
            def p(a):return (x+rad*cos(a*pi/8),y+rad*sin(a*pi/8),z)
            T(p(j),p(j+1),.033,c,6)
    def plate(c,accent):
        box(1,1,0,2,2,.072,c)
        B(1,1,.072,1.985,1.985,.021,accent,.008)
        for x in (.16,1.84):rivets((x,.05),(x,1.95),4,.092)
    def lift():
        plate(1,6)
        post(1,1,.094,.026,.83,4,20)
        for a in (.42,.66,.82):live_ring(1,1,.13,a)
    def rib(w,c,trim,opened=False):
        if not opened:
            wall(w,1,.01,2,2.38,c)
            for z in (.14,1.43,2.31):wall(w,1,z,2,.07,trim,.19)
            for u in (.33,1,1.67):
                wall(w,u,.32,.53,1.02,6,.19)
                wall(w,u,.42,.44,.82,c,.22)
                wall(w,u,1.55,.06,.61,trim,.19)
        for u in (.071,1.929):wall(w,u,0,.14,2.4,trim,.25,.125)
    if name.startswith('GRUNGE'):
        n=int(name[-1])
        w=r[53]==1
        if n==5 or n==4 and 32<=i<=35 or n==2 and i==0:
            k=i-32 if n==4 else i
            if k==0:lift()
            elif k==1:
                post(1,1,.1,.6,.86,11,12,.55)
                post(1,1,.7,.45,.55,6,12,.78)
                live_ring(1,1,1.16,.78)
            else:
                for j in range(10):post(1+.67*cos(j*2.4),1+.67*sin(j*2.4),.14+j*.16,.045,.035,7 if k==2 else 11,6)
        elif n==2 and i>=3 and i!=5:
            rib(w,6,11,i>=6)
        elif n==1 and r[53] in (1,2):
            rib(w,5,11,i in (1,3,5,7))
            if i in (18,19,20,21):
                for u in (.4,1,1.6):
                    for j in range(5):wall(w,u+.065*sin(j),.1+j*.42,.15,.44,11,.33+j*.09,.24)
                wall(w,1,1.1,1.2,.55,4,.38,.5)
                wall(w,1,1.2,.99,.13,7,.4,.51)
        elif r[53]==0 or n==1 and i in (10,17) or n==4 and i in (19,25):
            plate(1,4 if i in (17,36) else 2)
            if i==17:live_ring(1,1,.11,.8)
        elif n==1 and i==8:
            for z in (0,.4,1.8,2.26):post(.19,.19,z,.14,.19,11)
            post(.19,.19,0,2.4,.1,5)
        elif n==4 and 8<=i<=15:
            stair(rise(),max(0,h-.8),.8,11 if i<12 else 5)
            if i>=12:wreck(5,5)
        elif n==4 and 16<=i<=24:
            for j,(x,y) in enumerate(((0,1),(2,1),(1,0),(1,2))):
                if j in [(0,),(2,),(2,3),(),(3,),(0,1,2),(1,),(0,1),(0,1)][i-16]:
                    T((1,1,.19),(x,y,.19),.71,11,16)
                    T((x,y,.19),(.94*x+.06,.94*y+.06,.19),.748,5,16)
            if i not in (18,24):post(1,1,0,.85,.71,11,16,.27)
        elif n==4 and i<=3:
            B(1,1,.03,1.98,1.98,.31,5)
            B(1,1,.33,1.8,1.81,.89,4)
            for x in (.27,1,1.73):
                for y in (.27,1.73):post(x,y,.32,.88,.17,11,8)
            B(1,1,1.21,1.99,1.99,.18,11)
            if i in (0,3):
                T((0,1,1.47),(2,1,1.47),.61,11,16)
                live_ring(1,1,1.86,.49,5)
            else:
                post(1,1,1.38,.25,.83,11,12,.67)
                live_ring(1,1,1.64,.57,4)
        elif n==3 or n==4 and i in (4,7):
            B(1,1,0,1.82,1.82,.28,5)
            post(1,1,.28,.39,.84,11,12,.54)
            a=(i%4)*pi/2
            for t,u,c,rad in ((-.82,-.4,11,.42),(-.4,.81,6,.34),(.81,.94,11,.39),(.94,.96,7,.26)):
                T((1+t*cos(a),1+t*sin(a),1.13+t*.36),(1+u*cos(a),1+u*sin(a),1.13+u*.36),rad,c,12)
        elif n==4 and i in (29,30):rib(i==30,6,4)
        elif n==4 and i==26 or n==1 and i==28:console(11)
        elif n==1 and i in (23,25,27,36) or n==4 and i in (2,5,6):wreck(11,21)
        elif n==1 and i in (9,11,12,14,15,24,26) or n==4 and i in (27,28,31):
            x,y,u,v=bounds()
            B((x+u)/2,(y+v)/2,0,u-x,v-y,2.36,5 if n==1 else 4)
            for z in (.14,1.12,1.36,2.23):B((x+u)/2,(y+v)/2,z,u-x+.024,v-y+.024,.09,11)
        elif n==1 and 29<=i<=35:
            for t in (.18,1.82):
                T((1,1,.76),(t,1,.76) if i%2 else (1,t,.76),.57,11,16)
                T((t,1,.76) if i%2 else (1,t,.76),(0 if t<1 else 2,1,.76) if i%2 else (1,0 if t<1 else 2,.76),.61,6,16)
        else:
            for j,(z,d,a,b,c) in enumerate(((0,.35,.92,.63,11),(.35,.48,.63,.77,4),(.83,.09,.77,.81,7),(.92,.72,.81,.61,6),(1.64,.27,.61,.9,11),(1.91,.3,.9,.54,5))):
                if i==2 and z>.9:break
                post(1,1,z,d,a,c,12,b)
            live_ring(1,1,.86,.8)
        return
    if name.startswith('CRYPT'):
        n=int(name[-1])
        w=r[53]==1
        def vault():
            B(1,1,.01,1.96,1.96,2.36,18,.07)
            for a in (0,1):
                for t in (.04,1.96):
                    for u in (.71,1,1.29):
                        wall(a,u,.41,.14,1.55,6,.09,t)
                        wall(a,u,.51,.035,1.32,7,.102,t)
            post(1,1,2.37,.03,.55,3,8)
        if n==4:
            if 2<=i<=4:vault()
            elif i<2:lift()
            else:
                for j in range(6):post(1+.55*cos(j),1+.55*sin(j),.38*j,.045,.029,7,6)
        elif n==3:
            if i in (2,3,5,6):
                if i<5:wall(w,1,0,2,2.4,18)
                for z in (.02,2.31):wall(w,1,z,2,.07,7,.19)
            elif i in (8,9):
                B(1,1,.01,2,2,2.38,17 if i==8 else 11)
                rim(2.37,4)
            else:
                height=.79 if i in (1,11) else 1.24 if i==7 else 2.39
                for j in range(16):
                    a=j*pi/8
                    post(1+.93*cos(a),1+.93*sin(a),0,height,.064,18,6)
                post(1,1,0,height,.921,4,20)
                for z in (.03,height-.15):post(1,1,z,.14,1,6,20)
                if i in (1,11):
                    for j in range(17):
                        a=j*2.4
                        post(1+.48*cos(a),1+.48*sin(a),.77,.19+.12*sin(j),.21,17,8,.11)
                    if i==1:
                        for j in range(14):
                            def spine(t):return (1+.19*cos(t),1+.19*sin(t),.89+t*.1)
                            T(spine(j),spine(j+1),.052,7,7)
                elif i==7:
                    for j in range(8):
                        t=j*pi/16
                        post(1,1,1.24+j*.15,.15,.93*cos(t),7,20,.93*cos(t+pi/16))
                    live_ring(1,1,1.24,.94)
                elif i==4:live_ring(1,1,.35,.98)
        elif n==2 and i<24:
            # Clipped cap sections of the perimeter.
            if i==23:plate(12,13)
            else:
                x,y,u,v=bounds()
                box((x+u)/2,(y+v)/2,.004,u-x,v-y,.07,18 if i in (4,7,9,10,13,17) else 12)
                B((x+u)/2,(y+v)/2,.074,u-x,v-y,.014,13,.005)
        elif r[53]==0:
            plate(1,4 if i==6 else 12)
            if i!=6:
                B(1,1,.094,1.87,1.87,.025,13,.012)
                if i in (2,3,5,8,9,10,11,42):rim(.096,11)
        elif w or r[53]==2:
            rib(w,12 if n==1 else 18,13 if n==1 else 3)
        elif n==2:
            # Follow the actual footprint of the diagonal sarcophagus panels.
            mask=struct.unpack_from('<16H',lofts,r[8]*32)
            pts=sorted(set(((x+a)/8,(y+b)/8) for y,row in enumerate(mask) for x in range(16)
                           if row&(1<<(15-x)) for a in (0,1) for b in (0,1)))
            def chain(points):
                out=[]
                for p in points:
                    while len(out)>=2:
                        (x,y),(u,v)=out[-2:]
                        if (u-x)*(p[1]-y)>(v-y)*(p[0]-x):break
                        out.pop()
                    out.append(p)
                return out[:-1]
            hull=chain(pts)+chain(reversed(pts))
            for z,d,c in ((0,.14,4),(.14,1.96,17 if i<=33 else 12),(2.1,.09,11),(2.19,.17,4)):
                for j,(x,y) in enumerate(hull):
                    u,v=hull[j-1]
                    F([(u,v,z),(x,y,z),(x,y,z+d),(u,v,z+d)],c)
            F([(x,y,2.36) for x,y in hull],4)
            if i==29:post(1,1,2.34,.06,.52,11)
        elif i==16:vault()
        elif i in (12,13,14,15,17,24,25,26,27,38,39,40,41):
            if i<=15 or i>=38:
                for side in ([i%2] if i>=38 else [0,1]):rib(side,18 if i>=13 else 12,3 if i>=13 else 13)
            else:
                x,y,u,v=bounds()
                for a,b in ([(.1,.1),(1.9,.1),(.1,1.9),(1.9,1.9)] if i==17 else [((x+u)/2,(y+v)/2)]):
                    post(a,b,0,2.39,.14,12 if i==27 else 18,8)
                    for j in range(7):post(a,b,.36*j,.1,.16,13 if i==27 else 3,8)
        else:
            B(1,1,.01,1.97,1.97,2.36,12)
            for z in (.11,.88,1.67,2.3):rim(z,13)
            for a in (0,1):
                wall(a,1,.26,1.29,1.85,6,.08,1.99)
                for j in range(6):wall(a,.51+.19*j,.42,.079,1.41,18,.085,1.99)
        return
