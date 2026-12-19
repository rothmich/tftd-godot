// The caustics laid over the upper surfaces of the rooms (base3d.gd puts it as the material overlay of every roof
// mesh): the moving net of light added where a surface faces up, fading with the water between it and the eye.
// With `highlight` up (the room under the mouse) the room's edges glow too.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

#include "res://basescape/shaders/water.gdshaderinc"

uniform float strength = 0.09;
uniform float fade = 1.0; // 0: gone (the roof being faded out)
uniform float highlight = 0.0;
uniform vec3 rim_colour : source_color = vec3(0.45, 0.95, 1.0);

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	float up = clamp(wnrm.y, 0.0, 1.0);
	up *= up;
	float dist = length(wpos - INV_VIEW_MATRIX[3].xyz);
	vec3 c = caustics(wpos, TIME) * vec3(0.55, 0.95, 1.0) * strength * up * fade;
	ALBEDO = c * water_keep(dist);
	if (highlight > 0.0) {
		float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
		ALBEDO += rim_colour * (rim * 0.9 + 0.06) * highlight * (0.8 + 0.2 * sin(TIME * 4.0));
	}
}
