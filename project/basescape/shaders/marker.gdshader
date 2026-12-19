// What is laid on the ground around a room (base3d.gd): the frame round the room under the mouse or chosen, and the
// ghost of a facility being placed (green where it may go, red where not). A glowing outline with corner brackets,
// pulsing; `fill` for the ghost's translucent face.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://basescape/shaders/water.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.3, 0.9, 1.0);
uniform float strength = 1.0;
uniform float fill = 0.0;
uniform vec2 size = vec2(10.0, 10.0); // metres
uniform bool side = false; // a wall of the ghost: brighter at the foot

void fragment() {
	vec2 m = UV * size;
	vec2 d2 = min(m, size - m);
	float d = min(d2.x, d2.y);
	float line = 1.0 - smoothstep(0.12, 0.42, d);
	float corner = step(max(d2.x, d2.y), 1.8) * (1.0 - smoothstep(0.3, 0.6, d));
	float pulse = 0.75 + 0.25 * sin(TIME * 4.0);
	float a = (line * 0.8 + corner * 1.4) * pulse + fill;
	if (side) {
		a = fill * (0.35 + 0.65 * (1.0 - UV.y)) + line * 0.8 * pulse;
	}
	float dist = length(VERTEX);
	ALBEDO = colour * a * strength * exp(-dist * 0.004); // a sign for the player: dimmed, not coloured, by the water
}
