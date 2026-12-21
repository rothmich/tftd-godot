"""PIPES.MCD geometry in east, south, up coordinates. Called by build_mission_tiles.py."""
from math import sin, cos, pi, tau

COLORS = '182638 435463 96a3a4 bc5122 67d6de e4ae33 f5ce60 85562d 75614e 274964 c2d1ca 493533 397f8d e67b2f ecedbf'

def build(i, block, tube, face, rng):
    def post(x,y,a,b,r,c,n=12):
        tube((x,y,a),(x,y,b),r,c,n)

    if i in (0,21,22,23,24,50):
        # Flush welded plate. The invisible bearing floor (21) sits inside the hull.
        if i==21:
            block(1,1,-.08,2,2,.09,1,0)
        elif i in (23,24):
            block(1,1,-.09,2,2,.157,11 if i==23 else 0,0)
            for k in range(9):
                block(1,(k+.5)*2/9,.066,2,.184,.029,8 if i==23 else 1,.009)
            for x in (.11,1.89):
                block(x,1,.092,.065,2,.013,7 if i==23 else 2,0)
                for y in (.18,1.82):post(x,y,.104,.12,.026,1,6)
        else:
            block(1,1,-.09,2,2,.17,5,0)
            for x in (.42,1.58):
                for y in (.42,1.58):
                    block(x,y,.078,.84,.84,.055,6,.02)
                    post(x,y,.132,.141,.042,8,8)
            if i!=50:block(1,1,.079,2,.31,.025,13,0)
            if i!=0:block(1,1,.103,.31,2,.022,13,0)
        return

    # Pressure shell: four orientations share a rolled shoulder profile.
    # Each corner sweeps that same section through 90 degrees.
    if i in (1,2,3,4,5,6,11,12,13,14,15,20):
        corner=i in (1,4,13,20)
        def hull(u,r,h):
            if corner:
                x,y=r*cos(pi*u/4),r*sin(pi*u/4)
                return (2-x if i in (1,13) else x,2-y if i in (1,4) else y,h)
            if i in (2,3):return (u,2-r,h)
            if i in (5,6):return (r,u,h)
            if i in (11,12):return (2-r,u,h)
            return (u,r,h)
        def shell(u,r,h,w,d,t,c):
            x,y,z=hull(u,r,h)
            block(x,y,z,*((d,w) if i in (5,6,11,12) else (w,d)),t,c,.012)
        profile=[(0,.018),(1.68,.018),(1.9,.22),(1.94,.45),(1.94,1.16)]
        profile += [(.7+1.24*cos(a*pi/20),1.16+1.24*sin(a*pi/20)) for a in range(1,11)]
        profile += [(0,2.4)]
        cuts=[j/6 for j in range(13)] if corner else [0,.055,.13,1.87,1.945,2]
        for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
            A=[hull(a,r,z) for r,z in profile]
            B=[hull(b,r,z) for r,z in profile]
            for k in range(len(A)):
                c=1 if k in (0,1,2) else 7 if k==3 else 13 if k in (5,6,11,12) else 5 if k<14 else 6
                if not corner and j in (0,4):c=7
                if k==0 and corner:continue
                face([A[k-1],B[k-1],B[k],A[k]],c)
            if j==0:face(A[::-1],1)
            if b==2:face(B,1)
        if corner:
            post(2 if i in (1,13) else 0,2 if i in (1,4) else 0,.02,2.395,.089,7)
            return
        # Interior lining, utility raceways and equipment lockers.
        shell(1,.035,.15,1.96,.12,2.16,2)
        for h in (.19,.31,2.15):
            tube(hull(0,-.044,h),hull(2,-.044,h),.052,1 if h<1 else 7)
        for u in (.12,1.88):
            shell(u,.01,.11,.085,.18,2.25,1)
        if i in (3,6,12,15):
            shell(1,-.025,1.09,1.5,.126,.65,0)
            shell(1,-.105,1.18,1.32,.05,.48,12)
            shell(1,-.14,1.54,1.15,.03,.056,14)
            for u in (.34,1.66):shell(u,-.16,1.19,.046,.05,.45,10)
        else:
            for u in (.55,1.45):
                shell(u,-.025,.49,.8,.09,1.42,8)
                for h in (1.54,1.62,1.7):shell(u,-.08,h,.5,.034,.03,0)
                shell(u,-.09,.98,.18,.05,.06,10)
        # Exterior maintenance stripe, segmented retaining ribs and portholes.
        for u in (.15,1.85):
            for a,b in zip(profile[3:-2],profile[4:-1]):
                tube(hull(u,*a),hull(u,*b),.04,7,7)
        if i in (3,6,12,15):
            for a,b,r,c in [(1.87,1.96,.54,1),(1.96,1.99,.46,10),(1.99,2,.392,9)]:
                tube(hull(1,a,.94),hull(1,b,.94),r,c,20)
            for k in range(8):
                a=tau*k/8
                tube(hull(1+.497*cos(a),1.96,.94+.497*sin(a)),hull(1+.497*cos(a),1.982,.94+.497*sin(a)),.032,2,6)
        else:
            shell(1,1.94,.55,1.45,.055,.48,7)
            for j in range(5):shell(1,1.97,.58+j*.09,1.29,.055,.044,1)
        return

    if i in (7,8,9,10,16,17,18,19,27,28,29,51,52,53,54):
        west=i in (7,10,16,27,51,52)
        def part(u,h,w,t,c,d=.14):
            block(.08 if west else u,u if west else .08,h,d if west else w,w if west else d,t,c,.012)
        if i in (51,52,53,54):
            part(.06 if i in (51,54) else 1.94,0,.115,2.4,7,.19)
        elif i in (7,10,18,19):
            for u in (.09,1.91):part(u,0,.18,2.4,1,.19)
            part(1,2.21,1.68,.19,7,.2)
            part(1,.06,1.68,.06,6,.21)
            if i in (7,18):
                for u in (.565,1.435):
                    part(u,.12,.86,2.09,5)
                    part(u,.37,.74,1.67,13,.155)
                    part(u,.42,.62,1.53,10,.17)
                    part(u,1.46,.54,.39,9,.19)
                    part(u,1.025,.55,.07,3,.19)
                part(1,2.245,.62,.08,4,.215)
        elif i==29:
            for u in (.19,.55,1.42,1.74):part(u,.09,.29,rng.uniform(.11,.47),7)
        else:
            window=i in (27,28)
            part(1,.03,2,.99 if window else 2.34,5 if window else 8)
            part(1,.085,2,.16,1,.17)
            if window:
                part(1,2.04,2,.33,5)
                part(1,.94,2,.1,10,.21)
                part(1,2.01,2,.08,10,.19)
                for u in (.083,1.917):part(u,1,.166,1.1,5)
                for u in (.18,1.82):part(u,1,.05,1.07,1)
            else:part(1,1.78,2,.13,5,.17)
        return

    if i in (25,26,30,31,49):
        if i==25:
            block(1,.58,.1,1.86,.93,.22,1)
            block(1,.55,.3,1.71,.76,.68,9)
            block(1,.63,.96,1.92,1,.12,2)
            block(1,.27,1.06,1.78,.29,.85,0)
            block(1,.44,1.17,1.54,.065,.61,9)
            for j in range(9):
                block(.36+.092*j,.48,1.22,.064,.026,rng.uniform(.08,.44),12 if j%3 else 4,.003)
            for j in range(4):block(1.43,.48,1.28+j*.104,.38,.026,.036,4 if j!=2 else 5,.003)
            for j in range(2):
                for k in range(11):block(.26+k*.145,.78+j*.13,1.08,.113,.09,.04,rng.choice([1,1,1,4,13]),.006)
        if i in (25,30):
            y=1.52 if i==25 else 1
            for a,b,r,c in [(.1,.18,.38,1),(.18,.58,.095,2),(.55,.68,.4,9),(.66,.74,.39,12)]:
                post(1,y,a,b,r,c,16)
            for x in (.76,1.24):post(x,y+.25,.61,1.16,.04,2)
            block(1,y+.29,.9,.79,.18,.48,12,.075)
        if i in (26,31,49):
            for j in range(19):
                block(rng.uniform(.32,1.68),rng.uniform(.31,1.69),.1,rng.uniform(.15,.59),.17,rng.uniform(.05,.33),rng.choice([7,1,9,12]),.025,rng.random()*pi)
            if i==26:block(1,.41,.18,1.66,.65,.62,1)
        return

    if 32<=i<=39:
        north=i<=35
        def pos(t,u,h):return (u,2-t,h) if north else (2-t,u,h)
        if i in (35,39):
            for t in (.085,1.915):
                post(*pos(t,.11,0)[:2],0,.88,.046,1)
            tube(pos(.04,.11,.87),pos(1.96,.11,.87),.055,2)
            return
        base=1.2 if i in (33,34,36,38) else 0
        for j in range(5):
            h=base+(j+1)*.24
            x,y,_=pos(.2+.4*j,1,h)
            block(x,y,h-.095,1.89 if north else .4,.4 if north else 1.89,.095,1,.012)
            x,y,_=pos(.044+.4*j,1,h)
            block(x,y,h,1.88 if north else .072,.072 if north else 1.88,.022,5 if j==0 else 2,.004)
        for u in (.086,1.914):
            tube(pos(0,u,base+.004),pos(2,u,base+1.204),.075,1)
            for t in (.1,1.9):
                post(*pos(t,u,0)[:2],base+.6*t,base+.6*t+.76,.036,2)
            tube(pos(0,u,base+.76),pos(2,u,base+1.96),.045,2)
        return

    if i==45:
        for x in (.21,1.79):
            for y in (.21,1.79):
                block(x,y,0,.174,.174,2.4,7)
                for z in (.06,2.13):block(x,y,z,.31,.31,.19,1)
        for a in (.21,1.79):
            for z in (.22,1.14,2.19):
                block(1,a,z,1.58,.1,.105,7)
                block(a,1,z,.1,1.58,.105,7)
            for lo,hi in ((.21,1.79),(1.79,.21)):
                tube((a,lo,.25),(a,hi,2.21),.053,13,7)
                tube((lo,a,.25),(hi,a,2.21),.053,13,7)
        return

    if i==48:
        for a,b,r,c in [(0,.17,.44,1),(.17,.38,.32,5),(.38,2.23,.074,7),(2.19,2.3,.16,1)]:
            post(1,1,a,b,r,c)
        for x in (.69,1.31):
            tube((1,1,2),(x,1,2.22),.06,2)
            block(x,1,2.14,.36,.59,.105,14)
            block(x,1,2.245,.41,.64,.091,1)
        return

    if i in (40,46,47):
        for a,b,r,c in [(.05,2.35,.51,8),(0,.125,.65,1),(.13,.29,.58,7),(2.14,2.27,.59,7),(2.28,2.4,.65,1)]:
            post(1,1,a,b,r,c,20)
        for k in range(8):
            a=k*pi/4
            post(1+.5*cos(a),1+.5*sin(a),.26,2.14,.044,7,7)
        if i==40:return
    # 41 and 43 run east/west, 42 and 44 north/south. Junctions have four ports.
    for axis in ([0,1] if i in (46,47) else [int(i in (42,44))]):
        def pt(t,u=0,h=1.28):return (1+u,t,h) if axis else (t,1+u,h)
        for flip in (1,-1):
            def pipe(a,b,r,c):
                tube(pt(1+flip*a),pt(1+flip*b),r,c,20)
            pipe(.16 if i in (46,47) else 0,.94,.433,8)
            pipe(.735,.814,.463,7)
            pipe(.845,.965,.507,1)
            pipe(.964,.996,.457,7)
            for k in range(10):
                a=k*tau/10
                u,h=.464*cos(a),1.28+.464*sin(a)
                tube(pt(1+.96*flip,u,h),pt(1+.986*flip,u,h),.028,2,6)
            if i in (46,47):
                pipe(.997,1,.405,0)
                pipe(.51,.62,.475,13)
            else:
                for u in (-.27,.27):
                    tube(pt(1,u,1.63),pt(1+.735*flip,u,1.63),.032,13,7)
        if i in (43,44):
            for u in (-.52,.52):
                post(*pt(1,u)[:2],0,2.4,.085,7,8)
            for h in (.74,1.82):tube(pt(1,-.58,h),pt(1,.58,h),.075,1,8)
