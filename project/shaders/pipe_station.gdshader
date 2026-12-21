shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform bool lamp = false;
varying vec3 pos;
varying vec3 axis;

float grain(vec2 p) {
    vec3 a = fract(p.xyx * vec3(0.1031, 0.1137, 0.0973));
    a += dot(a, a.yzx + 33.33);
    return fract((a.x + a.y) * a.z);
}

float patina(vec2 p) {
    vec2 c = floor(p);
    vec2 f = smoothstep(vec2(0.), vec2(1.), fract(p));
    return mix(mix(grain(c), grain(c+vec2(1,0)), f.x),
               mix(grain(c+vec2(0,1)), grain(c+1.), f.x), f.y);
}

void vertex() {
    pos = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
    axis = abs(NORMAL);
}

void fragment() {
    vec2 uv = axis.y > max(axis.x,axis.z) ? pos.xz : vec2(axis.x > axis.z ? pos.z : pos.x, pos.y);
    vec3 paint = COLOR.rgb;
    float stain = patina(uv*2.6)*0.55 + patina(uv*9.0)*0.30 + patina(uv*33.0)*0.15;
    float oxide = smoothstep(0.61,0.82,stain) * (0.28+0.37*(1.0-axis.y));
    float fleck = (grain(floor(uv*74.0))-0.5) * (1.0-smoothstep(0.014,0.05,length(fwidth(uv))));
    ALBEDO = mix(paint,vec3(.24,.105,.036),oxide) * (1.23-.44*stain+.17*fleck);
    ROUGHNESS = .49 + stain*.35;
    METALLIC = .07;
    // Preserve the original cool instrument faces and the warm pressure hull in low light.
    EMISSION = paint * .065;
    if (lamp && paint.r > .6) {
        EMISSION = vec3(.76,1.,1.12)*1.55;
    } else if (paint.g > paint.r*1.55 && paint.b > .18) {
        float scan = smoothstep(.86,1.,cos(pos.y*11.-TIME*1.7));
        EMISSION += paint * (.38+.11*scan);
    }
}
