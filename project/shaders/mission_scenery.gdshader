shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform bool island;
uniform bool foliage;
uniform bool powered;
varying vec3 p;
varying vec3 axis;
float hash(vec2 v) {
    vec3 a=fract(v.xyx*vec3(.1031,.1137,.0973));
    a+=dot(a,a.yzx+31.32);
    return fract((a.x+a.y)*a.z);
}
float pattern(vec2 uv){
    vec2 a=floor(uv),b=smoothstep(vec2(0.),vec2(1.),fract(uv));
    return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+vec2(1,1)),b.x),b.y);
}
void vertex(){
    p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    axis=abs(NORMAL);
    // Alpha stores stiffness, so roots stay fixed even on steep ground.
    if(foliage && COLOR.a<.999){
        vec2 dir=vec2(.91,.4146);
        float along=dot(p.xz,dir);
        float across=dot(p.xz,vec2(-dir.y,dir.x));
        float local_time=TIME-along*.13+.18*pattern(p.xz*.42);
        float interval=floor(local_time/3.4);
        float age=mod(local_time,3.4)-.98*hash(vec2(interval,3.7));
        float gust=smoothstep(.0,.32,age)*(1.-smoothstep(.44,1.46,age));
        float strength=.48+.52*pattern(vec2(across*.31,interval));
        float jitter=hash(floor(p.xz*3.7));
        float flutter=sin(age*19.+jitter*6.28);
        float bend=gust*strength*(.8+.2*flutter);
        VERTEX.xz+=(1.-COLOR.a)*bend*(dir*.092+vec2(-dir.y,dir.x)*flutter*.021);
    }
}
void fragment(){
    vec2 uv=axis.y>max(axis.x,axis.z)?p.xz:vec2(axis.x>axis.z?p.z:p.x,p.y);
    float stain=pattern(uv*1.6)*.45+pattern(uv*6.8)*.3+mix(pattern(uv*24.),.5,smoothstep(.018,.043,max(length(dFdx(uv)),length(dFdy(uv)))))*.25;
    // Fade procedural detail above the current pixel sampling limit.
    float footprint=max(length(dFdx(uv)),length(dFdy(uv)));
    float fleck=mix(pattern(uv*69.),.5,smoothstep(.006,.016,footprint));
    float crust=smoothstep(.635,.85,stain)*.17;
    ALBEDO=mix(COLOR.rgb*(2.09-.58*stain+.17*(fleck-.5)),COLOR.rgb*.76,crust);
    // Alien enamel needs a warmer reflected highlight under the blue fill.
    if (powered) ALBEDO *= vec3(1.95,1.62,1.42);
    if(foliage && COLOR.g>COLOR.r*1.09 && COLOR.g>COLOR.b*1.12){
        float patch_color=pattern(p.xz*0.92);
        ALBEDO=mix(ALBEDO, vec3(.46,.52,.045),.22+.28*patch_color);
        ALBEDO*=.63+.52*patch_color;
    }
    if(island){
        // Two-sided imported faces sometimes carry inward normals.
        if (dot(NORMAL,VIEW)<0.) NORMAL=-NORMAL;
        // World-space stains continue over joins. Fine grain fades before it can shimmer.
        float mottling=pattern(uv*2.3)*.52+pattern(uv*5.9)*.32+pattern(uv*10.4)*.16;
        float rain=pattern(vec2(uv.x*6.1,uv.y*.67));
        float vertical=1.-smoothstep(.26,.8,axis.y);
        float streak=vertical*smoothstep(.54,.87,rain);
        float dirt=smoothstep(.43,.8,mottling+.12*streak);
        float base_damp=vertical*(1.-smoothstep(.05,.62,mod(p.y,2.4)));
        // Interior peach plaster and wood get a faint grain; reserve weathering for exposed slabs.
        float seam=1.;
        if(!foliage && abs(COLOR.a-.5)<.01){
            float board=p.y*3.75;
            float edge=abs(fract(board+.5)-.5);
            float aa=max(.015,fwidth(p.y)*3.75);
            float joint=1.-smoothstep(.0,.035+aa,edge);
            seam=1.-.14*joint*(1.-smoothstep(.18,.48,aa));
        }
        float warm=step(COLOR.g*1.28,COLOR.r);
        float wear=mix(.82,.24,vertical)*(1.-.65*warm);
        vec3 clean=mix(ALBEDO,COLOR.rgb*1.72,vertical*(.52+.27*warm));
        ALBEDO=clean*seam*.55*(1.+wear*(.025-.29*dirt-.09*streak));
        ALBEDO*=1.-wear*(.18*base_damp+.04*dirt);
    }
    ROUGHNESS=.48+.43*stain;
    EMISSION=COLOR.rgb*(island?.012:.065);
    if (COLOR.b>.78 && COLOR.g>.78 && COLOR.r<.56)
        EMISSION+=COLOR.rgb*(powered?.75+.17*sin(TIME*1.82+p.x*.8):.28);
}
