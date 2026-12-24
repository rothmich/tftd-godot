shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

// Joined pen models keep the original tile height in UV2.x.
uniform bool own_checks = false;
varying float height;
void vertex() {
    height = own_checks ? UV2.x : VERTEX.y;
}

void fragment() {
    float up = smoothstep(.85, 2.02, height);
    float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
    vec3 reflected = reflect(-VIEW, NORMAL);
    float band = height - .12 * reflected.x - .18 * reflected.y;
    float sheen = smoothstep(1.49, 1.73, band) * (1.0 - smoothstep(1.74, 1.85, band));
    vec3 tint = mix(vec3(.002, .006, .033), vec3(.008, .045, .128), up);
    ALBEDO = tint;
    ROUGHNESS = .34;
    SPECULAR = .085;
    EMISSION = tint * .26 + vec3(.055, .18, .32) * (sheen * .35 + grazing * .65);
}
