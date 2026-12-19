shader_type spatial;
render_mode unshaded;
// The globe: the map painted from the game's world (TftdGeoWorld.render_map: longitude across, latitude down) laid
// on by the direction from the middle, so it lines up with geo_math.gd's points; day and night by the sun, with a
// soft band of twilight between them as the game's terminator.

uniform sampler2D world_map : source_color, filter_linear, repeat_enable;
uniform vec3 sun_dir = vec3(0.0, 0.0, 1.0); // toward the sun, in the globe's space
uniform float night_light : hint_range(0.0, 1.0) = 0.22;

varying vec3 local_dir;

void vertex() {
	local_dir = VERTEX;
}

void fragment() {
	vec3 n = normalize(local_dir);
	float lat = asin(clamp(n.y, -1.0, 1.0));
	float lon = atan(n.x, n.z);
	vec2 uv = vec2(fract(lon / TAU), 0.5 - lat / PI);
	// No mipmaps and the same sample either side of the seam, so no line shows where longitude starts again.
	vec4 map = textureLod(world_map, uv, 0.0);
	float day = smoothstep(-0.10, 0.10, dot(n, normalize(sun_dir)));
	vec3 night = map.rgb * night_light * vec3(0.7, 0.8, 1.15);
	ALBEDO = mix(night, map.rgb, day);
}
