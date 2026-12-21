shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform bool deck;
uniform int liner_finish = 0;
uniform bool timber;
uniform bool fabric;
uniform bool diesel;
varying vec3 point;
varying vec3 local;
varying vec3 axis;

float hash(vec2 p) {
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise2(vec2 p) {
    vec2 a=floor(p), f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(hash(a), hash(a+vec2(1,0)),f.x),
               mix(hash(a+vec2(0,1)), hash(a+vec2(1)),f.x), f.y);
}
void vertex() {
    point=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    local=VERTEX;
    axis=abs(NORMAL);
}
void fragment() {
    // A continuous world-space finish across every deck, independent of tile UVs.
    vec2 p=axis.y>.65 ? point.xz : (axis.x>.65 ? point.zy : point.xy);
    vec2 q=mat2(vec2(.864,.5035),vec2(-.5035,.864))*p;
    float stain=noise2(q*.37);
    float cloud=noise2(q*1.17+stain*.92)*.65+noise2(p*3.63)*.35;
    float grain=noise2(p*42.0);
    float wear=noise2(q*8.2);
    float close=1.-smoothstep(.025,.10,length(fwidth(p)));
    float speck=mix(.5,noise2(q*86.0),close);
    vec3 base=COLOR.rgb;
    float shade=.74+.23*cloud+.14*grain+.14*speck;
    float gloss=.67+.18*wear;
    float height=.0028*grain+.001*speck;
    float metal=0.0;
    if (liner_finish > 0 && axis.y>.8) {
        if (liner_finish==1) {
            // Teak strips run along the vessel, independent of the tactical tile boundaries.
            float plank=p.x*3.25;
            float seam=abs(fract(plank)-.5);
            float fibre=noise2(vec2(p.x*72.+stain*4.,p.y*1.8));
            float footprint=max(.042,3.25*fwidth(p.x));
            // Integrate the caulking over a pixel, then fade to its average coverage.
            float dist=.5-seam;
            float coverage=clamp((.035+.5*footprint-dist)/footprint,0.,1.)
                         -clamp((.5*footprint-.035-dist)/footprint,0.,1.);
            float caulk=mix(coverage,.07,smoothstep(.38,.95,footprint));
            fibre=mix(.5,fibre,1.-smoothstep(.5,1.6,72.*fwidth(p.x)));
            base=vec3(.46,.264,.104)*(.79+.28*hash(vec2(floor(plank),9.))+.18*fibre);
            shade*=1.-.48*caulk;
            height+=.005*fibre-.012*caulk;
        } else {
            float pile=noise2(q*64.);
            base=vec3(.024,.105,.054)*(.74+.34*pile+.26*wear);
            if (liner_finish==2) {
                vec2 cell=abs(fract(p*.72)-.5);
                float r=length(cell);
                float leaf=length((cell-vec2(.24))*vec2(1.,1.));
                float band=abs(cell.x-cell.y);
                float gold=1.-smoothstep(.009,.027,abs(band-.049));
                base=mix(base,vec3(.24,.118,.029),gold*.78);
                base=mix(base,vec3(.148,.033,.025),1.-smoothstep(.128,.145,r));
                base=mix(base,vec3(.39,.21,.054),1.-smoothstep(.008,.024,abs(r-.139)));
                base=mix(base,vec3(.33,.159,.048),1.-smoothstep(.038,.064,r));
                base=mix(base,vec3(.025,.128,.078),1.-smoothstep(.065,.10,leaf));
            }
            gloss=.94;
            height+=.004*pile;
        }
    } else if (deck && axis.y>.8) {
        float patches=noise2(q*.59+cloud*.66);
        float scratches=noise2(q*vec2(39.,2.6)+patches*.56);
        float chips=smoothstep(.69,.88,wear*.45+grain*.29+speck*.26);
        float scuff=smoothstep(.72,.94,scratches)*(.4+.6*stain);
        shade*=.78+.25*patches+.16*cloud;
        shade*=1.-.17*scuff;
        base=mix(base,vec3(.29,.22,.16),chips*.20);
        base=mix(base,vec3(.38,.38,.32),.08*smoothstep(.52,.85,stain+grain*.12));
        gloss=.53+.28*patches+.12*wear;
        height+=.003*wear-.0035*chips-.002*scuff;
    } else if (fabric) {
        float weave=noise2(q*vec2(24.,4.));
        shade*=.81+.12*wear+.13*weave+.13*speck;
        height+=.003*weave;
        gloss=.95;
    } else if (timber) {
        float rings=noise2(vec2(p.x*20.+cloud*4.,p.y*1.75));
        float fibres=noise2(vec2(p.x*65.+rings*2.,p.y*3.));
        shade*=.64+.47*rings+.21*fibres;
        height+=.005*rings;
        gloss=.72+.13*rings;
    } else {
        float grime=1.-smoothstep(.1,.68,local.y);
        float streak=noise2(vec2(p.x*14.+.55*cloud,p.y*1.6));
        float spots=smoothstep(.67,.85,grain*.36+wear*.34+streak*.30);
        float salt=smoothstep(.62,.81,cloud*.52+streak*.28+speck*.20);
        shade*=1.-grime*(.25+.19*wear);
        shade*=.91+.16*streak;
        base=mix(base,vec3(.23,.091,.032),(.05+grime*.26)*spots+grime*.10*grain);
        base=mix(base,vec3(.54,.5,.4),.10*salt);
        height+=.002*streak-.005*spots;
        if (diesel) {
            float oil=smoothstep(.35,.83,cloud*.46+streak*.24+wear*.30);
            shade*=.98-.33*oil;
            metal=.46;
            gloss=.38+.21*wear-.15*oil;
            base=mix(base,vec3(.092,.054,.021),oil*.14);
        }
    }
    // Screen derivatives put fine relief in view space without UV seams.
    vec3 dx=dFdx(VERTEX), dy=dFdy(VERTEX);
    vec3 a=cross(dy,NORMAL), b=cross(NORMAL,dx);
    float det=dot(dx,a);
    vec3 gradient=(a*dFdx(height)+b*dFdy(height))*sign(det)/max(abs(det),.000001);
    NORMAL=normalize(NORMAL-clamp(gradient,vec3(-.16),vec3(.16))*close);
    ALBEDO=base*shade;
    METALLIC=metal;
    ROUGHNESS=clamp(gloss,.24,1.);
    SPECULAR=fabric ? .09 : .33;
}
