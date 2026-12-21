shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Index in BLANKS, ORGANIC1..3, PSYNOM order. Doors use the map's event-driven rigs.
uniform int record;
varying vec3 wp;
varying vec3 face_axis;
varying vec3 local;
varying flat float seed;
float hash(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.103,.0973));
    a+=dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
}
float tissue(vec2 p){
    vec2 f=fract(p); f=f*f*(3.-2.*f);
    vec2 i=floor(p);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);
}
void vertex(){
    seed=hash(MODEL_MATRIX[3].xz)*6.283;
    local=VERTEX;
    face_axis=abs(NORMAL);
    float t=TIME*2.1+seed;
    // ENTRY reuses the specimen, stairs and vat. Its bubbles are spaced
    // on 0.24 m centers, so every vertex of a bubble follows the same path.
    if(record==208 || record==211){
        float center=.12+.24*floor(local.y/.24);
        float age=fract(center/2.16+seed+TIME*(record==211 ? .32 : .53));
        float radius=sin(age*3.14159);
        VERTEX.y=(local.y-center)*radius+.12+age*2.15;
        VERTEX.xz+=vec2(sin(center*6.+age*4.),cos(center*7.+age*3.))*.079;
    }else if(record==203 && local.y>1.14){
        float stroke=.5+.5*cos(t*1.32);
        VERTEX.y=1.14+(local.y-1.14)*(.36+.64*stroke);
        VERTEX.xz=vec2(1.)+(local.xz-vec2(1.))*(1.22-.22*stroke);
    }else if(record==209 && local.y>.076){
        VERTEX.y=.08+(local.y-.08)*(.96+.70*sin(t*1.82+local.x*5.));
    }else if(record==106){
        // Wrap the whole spark at once. Wrapping individual vertices stretches it into a line.
        float center=local.z;
        VERTEX.y+=.2*sin(t+center*7.);
        VERTEX.xz+=vec2(sin(t+local.z*4.),cos(t+local.x*5.))*.095;
    }else if(record==99 || record==100){
        // Neighbouring sections share the same phase, flattening into a ramp.
        float ramp=float(record-99)*.8+.4*(2.-local.z);
        VERTEX.y=mix(local.y,ramp,.94*smoothstep(-.55,.85,sin(TIME*2.45))*step(.025,local.y));
    }else if(record==101 && local.y>.43){
        float pulse=.5+.5*sin(t*1.6);
        VERTEX.y=.43+(local.y-.43)*(.59+.41*pulse);
        VERTEX.xz=vec2(1.)+(local.xz-vec2(1.))*(1.19-.19*pulse);
    }else if(record==108 && local.y>.31){
        // Retract the ribbed sleeve into its fixed lower collar.
        float stroke=smoothstep(.05,.97,sin(t*.61));
        VERTEX.y=.31+(local.y-.31)*(1.-.86*stroke);
    }else if(record==113 && local.y>1.37){
        float a=TIME*2.6;
        VERTEX.xz=vec2(1.)+mat2(vec2(cos(a),sin(a)),vec2(-sin(a),cos(a)))*(local.xz-vec2(1.));
    }else if(record==97 && local.y>1.){
        VERTEX.y=.71+(local.y-.71)*(.08+.92*pow(.5+.5*cos(t*2.),4.));
    }else if(record==107 && local.y>.055){
        VERTEX.y*=1.+.48*sin(t*2.+local.x*7.);
    }
    // Slow contractions follow the wet membrane. Keep the wall ends welded.
    bool mantle=record==7 || record==35 || record==75;
    bool west=record==2 || record==11 || record==43 || record==69;
    bool north=record==4 || record==12 || record==45 || record==68;
    float breath=sin(TIME*1.48+local.y*2.4+seed);
    if (mantle){
        VERTEX.xz+=vec2(.027)*breath*sin(clamp(local.y/2.4,0.,1.)*3.14159);
    }else if(west || north){
        float seam=sin(1.570796*(west ? local.z : local.x));
        VERTEX.xz+=(west ? vec2(1.,0.) : vec2(0.,1.))*.021*breath*seam;
    }
    // Keep the caps of the spines below the next deck, including lifted parts.
    if(record!=80) VERTEX.y=min(VERTEX.y,2.36);
    wp=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
    vec3 base=COLOR.rgb;
    // A moving door is clipped to a temporary mesh with no vertex colours.
    if(all(greaterThan(base,vec3(.98)))) base=vec3(.53,.19,.31);
    vec2 p=wp.xz+wp.y*vec2(.38,.82);
    if(record==80)p=face_axis.y>.72 ? wp.xz : vec2(wp.x+wp.z,wp.y);
    float n=tissue(p*1.83);
    float m=tissue(p*5.2+n*.7);
    float grit=tissue(p*42.);
    float vein=pow(max(0.,1.-abs(2.*m-1.)),6.);
    float t=TIME*2.1+seed;
    float pulse=.66+.34*sin(t+local.y*3.);
    float cool=step(.59,base.g)*step(.53,base.b)*step(base.r,.41);
    float warm=step(.78,base.r)*step(.49,base.g)*step(base.b,.17);
    float pink=step(.76,base.r)*step(base.g,.29)*step(.22,base.b);
    float green=step(.63,base.g)*step(base.b,.17)*step(base.r,.41);
    if(record==13 || (record>=57 && record<=61) || record==40 || (record>=70 && record<=74)){
        vec2 q=abs(local.xz-vec2(1.));
        float seams=smoothstep(.68,1.,max(q.x,q.y)+.095*(n-.5));
        float ribs=pow(max(0.,1.-abs(q.x-q.y)),7.);
        base*=vec3(1.27,1.08,.88)*(.87+.41*seams+.16*ribs);
        if(record>=57 && record<=61){
            float near_corner=length(1.-q);
            float side=(local.x-1.)*(local.z-1.);
            if(record==59 || ((record==57 || record==60) && side>0.) || ((record==58 || record==61) && side<0.))
                base=mix(base,vec3(.61,.26,.32),1.-smoothstep(.29,.49,near_corner));
        }
    }
    if(record==80)base=mix(vec3(.03,.047,.091),vec3(.19,.14,.09),smoothstep(.29,.79,n*.65+m*.35));
    float brass=step(base.b*3.,base.r)*step(.12,base.g);
    float shell=step(base.g*1.42,base.r)*step(base.g,base.b);
    float wet=step(base.r*2.,base.b)*step(.105,base.g);
    vec3 glow=base*(cool+warm+pink+green)*(.63+1.13*pulse);
    if(record==93 || record==107 || record==98){
        float r=length(local.xz-vec2(1.));
        float wave=pow(.5+.5*cos(18.*r-TIME*5.),4.);
        glow+=base*(.32+wave*1.62);
    }
    if(record==103 && length(local.xz-vec2(1.))<.765*(.5+.5*sin(t)))discard;
    if(record==112)glow+=vec3(.38,.9,.87)*smoothstep(.79,.98,max(abs(local.x-1.),abs(local.z-1.)));
    if(record==112)glow+=vec3(.02,.48,.63)*pow(.5+.5*sin(wp.z*5.+wp.x*3.-TIME*4.),3.);
    if(record==106)glow*=1.68*smoothstep(.0,.32,local.y)*(1.-smoothstep(1.73,2.12,local.y));
    if(record==113)glow+=base*(.62+.59*sin(local.y*13.-5.*TIME));
    glow+=wet*base*.48*(.31+pulse)+shell*vec3(.057,.006,.023)*vein*pulse;
    if(record==7 || record==35 || record==75 || record==43 || record==45 || record==2 || record==4){
        float flow=.5+.5*sin(wp.y*3.4+2.4*n-TIME*1.48);
        glow+=vec3(.109,.016,.043)*shell*(.3+flow)*(.34+vein);
    }
    float detail=1.-smoothstep(.018,.099,length(fwidth(p)));
    ALBEDO=base*(.73+.33*n+.18*m+.26*(grit-.5)*detail-.116*vein);
    ROUGHNESS=clamp(.57+.14*n-.26*shell-.35*wet-.15*brass,.21,.8);
    METALLIC=.06+.4*brass;
    float height=.017*n+.006*m+.0017*grit*detail-.0024*vein;
    vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
    vec3 a=cross(dy,NORMAL),b=cross(NORMAL,dx);
    float det=dot(dx,a);
    if(((record>=19 && record<=21) || (record>=28 && record<=30)) && shell>.5 && local.y>.32){
        vec3 r=(local-vec3(1.,.943,1.))/(record>=28 ? vec3(.965,.898,.922) : vec3(.922,.898,.965));
        if(abs(length(r)-1.)<.034){
            NORMAL=normalize(mat3(VIEW_MATRIX)*r);
        }
    }
    NORMAL=normalize(NORMAL-clamp((a*dFdx(height)+b*dFdy(height))*sign(det)/max(abs(det),.000001),vec3(-.19),vec3(.19)));
    if(record==209){
        float radius=length(local.xz-vec2(1.));
        float ripple=.5+.5*cos(13.*radius-4.*TIME);
        glow=vec3(1.,.53,.042)*(.22+.54*ripple+1.3*(1.-smoothstep(.16,.84,radius)));
        if(local.y>.076)glow+=vec3(2.,1.36,.4);
    }
    if(record==208 || record==211)glow+=vec3(.05,.74,1.)*(.67+pulse);
    EMISSION=glow;
}
