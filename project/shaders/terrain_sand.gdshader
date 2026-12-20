shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;

// Continuous across SAND records. The geometry carries bank height and the
// broad undulation. Finer details stay below the surface of overlapping decks.
varying vec3 world_pos;
varying vec3 world_normal;
varying float sand_height;

float hash21(vec2 p) {
    vec3 q = fract(p.xyx * vec3(0.1031,0.1030,0.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float field(vec2 p) {
    vec2 cell = floor(p);
    vec2 t = fract(p);
    t = t*t*(3.0-2.0*t);
    return mix(mix(hash21(cell), hash21(cell+vec2(1.,0.)), t.x),
               mix(hash21(cell+vec2(0.,1.)), hash21(cell+vec2(1.)), t.x), t.y);
}
void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
    sand_height = VERTEX.y;
    world_normal = MODEL_NORMAL_MATRIX * NORMAL;
}
void fragment() {
    vec2 p = world_pos.xz;
    vec2 uv = vec2(dot(p,vec2(0.94,0.342)),dot(p,vec2(-0.342,0.94)));
    float shoal = field(uv*0.17);
    float drift = field(uv*vec2(.46,.28)+11.3);
    float scour = field(uv*vec2(.83,1.27));
    float silt = field(uv*vec2(2.3,4.0)+7.1);
    float phase = 11.0*uv.y + 8.2*drift + 3.4*scour + 2.5*sin(uv.x*.61+shoal*5.);
    phase += .65*(silt-.5);
    float fade = 1.0-smoothstep(.7,3.0,fwidth(phase));
    float wave = sin(phase)+.3*sin(phase*2.0-.5);
    float strength = smoothstep(.10,.93,shoal*.56+scour*.44)*fade;
    // SAND bank tops are 0.8 units high. A separate, lifted floor starts
    // below zero in model space. Read height locally on every map level.
    float height = clamp((sand_height-.177)/.623, 0., 1.);
    float slope = smoothstep(.06,.28,length(world_normal.xz));
    // Make the transition inside the slope so it merges with the floor.
    float bank = smoothstep(.0,.13,height)*(1.-smoothstep(.87,1.,height));
    float strata = height + bank*(.11*(scour-.5)+.052*(silt-.5));
    float rise = smoothstep(.14,.93,strata);
    strength *= .55*(1.-.86*slope*bank);
    float grain = (field(p*31.)-.5)*(1.-smoothstep(.015,.09,length(fwidth(p))));
    float relief = strength*wave*.010+grain*.0014;
    vec3 dx = dFdx(VERTEX);
    vec3 dy = dFdy(VERTEX);
    vec3 tx = cross(dy,NORMAL);
    vec3 ty = cross(NORMAL,dx);
    float det = dot(dx,tx);
    vec3 grad = sign(det)*(dFdx(relief)*tx+dFdy(relief)*ty);
    float up = smoothstep(.65,.95,world_normal.y);
    NORMAL = normalize(NORMAL-up*grad/max(abs(det),.0000001));
    vec3 tint = mix(vec3(.58,.82,1.09),vec3(1.12,1.09,1.01),shoal);
    float tone = 1.+.19*wave*strength+.16*(scour-.5)+.14*(silt-.5)+.19*grain;
    // Keep the toe in cool shadow and the crown pale even on a bank
    // facing away from the light. The direction follows the terrain.
    float facing = dot(world_normal.xz,vec2(-.8,-.6));
    float foot = slope*(1.-smoothstep(.16,.53,strata));
    float crest = slope*smoothstep(.52,.87,strata);
    float shade = max(.29, 1.+bank*(-.23*slope-.32*foot+.28*crest+.82*facing));
    vec3 elevation = mix(vec3(.90,.94,.99),vec3(1.91,1.58,1.22),rise);
    ALBEDO = COLOR.rgb*mix(vec3(1.),mix(tint,vec3(1.),.41)*tone*shade*elevation,up);
    ROUGHNESS = .92;
    SPECULAR = .18;
}
