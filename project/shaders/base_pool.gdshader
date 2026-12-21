shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform sampler2D state_map : filter_linear, repeat_disable;
uniform vec2 grid;
uniform float cells_per_metre;
varying vec2 sample_uv;
varying vec2 pos;
// Travelling cross waves share world coordinates across every pool patch.
vec2 phase(vec2 p){
    return vec2(dot(p,vec2(1.75,1.23))-TIME*2.12,
                dot(p,vec2(-1.12,2.63))+TIME*1.64);
}
void vertex(){
    pos=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
    sample_uv=(pos*cells_per_metre+1.)/grid;
    float height=(textureLod(state_map,sample_uv,0.).r*255.-128.)/630.;
    VERTEX.y+=height+dot(sin(phase(pos)),vec2(.027,.014));
}
float noise_at(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float swell(vec2 p) {
    vec2 a=floor(p),u=fract(p);
    u=u*u*(3.-2.*u);
    return mix(mix(noise_at(a),noise_at(a+vec2(1,0)),u.x),
               mix(noise_at(a+vec2(0,1)),noise_at(a+vec2(1,1)),u.x),u.y);
}
void fragment(){
    vec4 wave=texture(state_map,sample_uv);
    vec2 slope=(wave.gb*255.-128.)/930.*cells_per_metre*.5;
    float h=(wave.r*255.-128.)/630.;
    vec2 w=cos(phase(pos));
    slope+=w.x*vec2(.04725,.03321)+w.y*vec2(-.01568,.03682);
    vec2 p=pos+slope*2.;
    vec2 drift=vec2(.29,.175)*TIME;
    float current=swell(p*.87+drift);
    float ripples=swell(p*vec2(1.42,3.42)-drift+current*.86);
    float focus=pow(max(0.,1.-abs(2.*ripples-1.)),8.);
    vec2 glint=vec2(current-.5,ripples-.5)*.12;
    vec3 normal=normalize(vec3(-slope.x*1.45+glint.x,1.,-slope.y*1.45+glint.y));
    NORMAL=normalize(mat3(VIEW_MATRIX)*normal);
    float rim=pow(1.-clamp(dot(VIEW,NORMAL),0.,1.),3.);
    float wake=smoothstep(.115,.58,length(slope)+wave.a*.56+abs(h));
    vec3 water=mix(vec3(.006,.091,.124),vec3(.019,.38,.349),current*.85+rim);
    water+=vec3(.06,.18,.16)*(focus*.57+rim+max(h,0.)*4.);
    // Reflected overhead strips break into arcs along the propagating wave front.
    float strip=smoothstep(.018,.119,abs(dot(slope,vec2(.8,.6))));
    float ribbon=sin(p.x*.78+p.y*1.37+current*3.8+dot(slope,vec2(8.,6.))+TIME*.9);
    float reflection=smoothstep(.81,1.,ribbon)*(.27+.73*ripples);
    water+=vec3(.13,.29,.32)*strip+vec3(.22,.40,.43)*reflection;
    water*=1.+clamp(5.*h,-.34,.34);
    ALBEDO=mix(water,vec3(.61,.96,.94),wake*.74);
    EMISSION=vec3(.062,.14,.16)*reflection+vec3(.01,.034,.04)*(1.+2.*focus+3.*wake);
    METALLIC=.035;
    ROUGHNESS=.19+.18*wake;
    SPECULAR=.49;
}
