shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform bool workstation = false;
varying vec3 world_pos;
varying vec3 axis;
varying vec3 local_pos;
varying flat float offset_time;
float hash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float grain(vec2 p) {
    vec2 i=floor(p), u=fract(p);
    u=u*u*(3.-2.*u);
    return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1)),u.x),u.y);
}
void vertex(){
    world_pos=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    axis=abs(NORMAL);
    local_pos=VERTEX;
    offset_time=hash(MODEL_MATRIX[3].xz)*12.;
}
void fragment(){
    vec2 p=axis.y>.65 ? world_pos.xz : (axis.x>.65 ? world_pos.zy : world_pos.xy);
    vec2 q=mat2(vec2(.8,.6),vec2(-.6,.8))*p;
    float near_detail=1.-smoothstep(.018,.085,length(fwidth(p)));
    float wear=grain(q*2.4)+grain(p*7.)*.4;
    float brush=mix(.5,grain(p*vec2(4.,96.)),near_detail);
    float fine=mix(.5,grain(q*54.),near_detail);
    vec3 base=COLOR.rgb;
    float light=step(.82,base.g)*step(base.r,.61)+step(.92,base.r)*step(base.b,.025)*step(base.g,.22);
    float clock=TIME+offset_time;
    // Match the mint traces, lime gauges and red indicator lenses of the Blender kit.
    float mint=step(.55,base.g)*step(base.r,.1)*step(.29,base.b);
    float lens=max(light,mint);
    float channel=floor(local_pos.x*8.)+floor(local_pos.z*5.);
    float pulse=.68+.32*sin(clock*2.3+channel);
    if (base.r>.8 && base.g<.2) pulse=.25+.75*smoothstep(.36,.52,sin(clock*3.+channel));
    vec3 glow=base*lens*pulse;
    // Draw a scrolling signal and a soft scan band only on the recessed CRT glass.
    if (workstation && axis.z>.94 && abs(local_pos.z-.8025)<.002 && local_pos.y>1.08){
        vec2 uv=local_pos.xy-vec2(1.,1.51);
        float sweep=fract(clock*.44)-.5;
        float trace=uv.y-.13*sin(uv.x*10.-clock*4.)-.06*sin(uv.x*21.-clock*3.);
        float line=1.-smoothstep(.015,.043+fwidth(uv.y),abs(trace));
        float bar=floor(uv.x*11.);
        float level=.15+.11*sin(bar*2.4+clock*2.5);
        float meter=step(.06,uv.x)*step(fract(uv.x*11.),.65)*step(uv.y+.4,level);
        glow+=vec3(.09,.53,.28)*meter;
        glow+=vec3(.025,.76,.65)*(.075+.24*exp(-abs(uv.y-sweep)*14.)+.87*line);
    }
    float h=.0019*fine+.003*wear+.0012*brush;
    ALBEDO=base*(.76+.16*wear+.14*brush+.09*fine);
    ROUGHNESS=.48+.18*wear+.07*brush;
    METALLIC=.12;
    vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
    vec3 a=cross(dy,NORMAL),b=cross(NORMAL,dx);
    float det=dot(dx,a);
    NORMAL=normalize(NORMAL-clamp((a*dFdx(h)+b*dFdy(h))*sign(det)/max(abs(det),.000001),vec3(-.18),vec3(.18)));
    EMISSION=glow*1.38;
}
