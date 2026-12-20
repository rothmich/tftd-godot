shader_type spatial;
render_mode cull_disabled;
void vertex(){
	float tail = smoothstep(-.14,.36,VERTEX.z);
	VERTEX.x += .105*tail*sin(TIME*15.+MODEL_MATRIX[3].x*1.7+MODEL_MATRIX[3].z-VERTEX.z*6.);
}
void fragment(){
	ALBEDO = COLOR.rgb;
	EMISSION = COLOR.rgb*.19;
	ROUGHNESS = .37;
	METALLIC = .23;
}
