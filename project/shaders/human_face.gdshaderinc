// Coordinates are the standing human mesh in its rest pose, looking along +Z.
// x = model scale (zero disables), y = expression, z = phase, w = near work.
uniform vec4 face_state = vec4(0.0);

// Move the cheeks, corners of the mouth, lower jaw and brow in rest-space
// regions, keeping the same weights when the body changes pose or detail level.
vec3 face_pose(vec3 p, float weight) {
	if (weight < .01 || p.z < .055 || p.y < 2.23 || p.y > 2.53 || abs(p.x) > .134 || face_state.y < -1.5) return vec3(0.);
	float t = TIME + face_state.z*41.;
	float focus = clamp(face_state.y,0.,1.);
	float alarm = smoothstep(.66,.86,focus)*(1.-smoothstep(.9,1.18,face_state.y));
	float smile = max(0.,-face_state.y)*(.78+.22*sin(t*1.9));
	float x = abs(p.x);
	vec2 c = (vec2(x,p.y)-vec2(.041,2.317))/vec2(.029,.024);
	vec2 cheek = (vec2(x,p.y)-vec2(.069,2.35))/vec2(.041,.036);
	vec2 b = (vec2(x,p.y)-vec2(.032,2.463))/vec2(.038,.019);
	float corner = exp(-dot(c,c));
	float raise = exp(-dot(cheek,cheek));
	float jaw = (1.-smoothstep(2.303,2.318,p.y)) * (1.-smoothstep(.032,.092,x));
	float dy = corner*(.015*smile-.004*focus)+.008*smile*raise;
	dy += exp(-dot(b,b))*(.014*alarm-.007*focus+.0015*sin(t*1.35));
	dy -= jaw*(.006*alarm+.002*smoothstep(.9,1.18,face_state.y));
	return vec3(sign(p.x)*corner*.007*smile,dy,-.004*raise*smile)*weight*smoothstep(.062,.112,p.z);
}

float face_band(float d, float width, float aa) {
	return 1.0 - smoothstep(width-aa, width+aa, abs(d));
}

// Rest-space pigment stays attached to the animated mesh. Fade each band
// before its features become smaller than a pixel in tactical views.
void human_skin(vec3 p, float weight, float fp, inout vec3 colour,
		inout float rough, inout float coat) {
	if (weight < .005) return;
	float light_skin = smoothstep(.115,.53,colour.r);
	vec3 tone = mix(vec3(1.04,.98,.94),vec3(.74,.59,.53),light_skin);
	float red = 0.;
	float oil = 0.;
	if (p.y > 2.21) {
		vec2 xy = vec2(abs(p.x),p.y);
		vec2 cheek = (xy-vec2(.076,2.373))/vec2(.046,.036);
		vec2 nose = (xy-vec2(0.,2.38))/vec2(.025,.032);
		float front = smoothstep(.04,.115,p.z);
		float tip = exp(-dot(nose,nose));
		red = front*(exp(-dot(cheek,cheek))+.66*tip);
		red += .65*smoothstep(.123,.15,xy.x);
		oil = front*(tip+.48*smoothstep(2.46,2.5,p.y));
	}
	float variation = 0.;
	float pores = 0.;
	if (fp < .027) {
		float patch = complexion_noise(p*19.)-.5;
		float grain = (complexion_noise(p*87.)-.5)*(1.-smoothstep(.003,.009,fp));
		red += (.65*patch+.45*grain)*(1.-smoothstep(.009,.027,fp));
		variation = (.15*patch+.13*grain)*(1.-smoothstep(.009,.027,fp));
		if (fp < .0032) {
			pores = (complexion_noise(p*386.)-.5)*(1.-smoothstep(.001,.0032,fp));
			variation += .19*pores-.24*smoothstep(.23,.46,pores);
		}
	}
	tone *= (1.+variation)*(vec3(1.)+vec3(.053,-.126,-.106)*red);
	colour *= mix(vec3(1.),tone,weight);
	rough = mix(rough,.645-.112*oil+.15*pores+.4*variation,weight);
	coat *= 1.-.975*weight;
}

void human_face(vec3 p, float skin_weight, float eyeball, vec3 complexion,
		vec3 hair, float aa, inout vec3 pigment, inout float gloss_rough, inout float shine) {
	if (p.y < 2.26 || p.y > 2.51 || abs(p.x) > .116 || p.z < .061 || aa > .038) return;
	bool still = face_state.y < -1.5;
	float seed = face_state.z;
	float t = still ? 0.0 : TIME + 41.0*seed;
	float mood = still ? 0.0 : face_state.y;
	float stress = clamp(mood,0.,1.);
	float smile = max(0.,-mood) * (.86+.14*sin(t*1.9));
	float pain = smoothstep(.89,1.2,mood);
	float alarm = smoothstep(.66,.86,mood)*(1.-pain);
	float detail = 1.-smoothstep(.008,.038,aa);
	float x = abs(p.x);
	float edge = clamp(aa*.48,.00065,.012);
	float socket = length((vec2(x,p.y)-vec2(.051,2.429))/vec2(.039,.022));
	float shade = exp(-socket*socket);
	vec3 skin_col = pigment;
	skin_col *= 1.-shade*vec3(.25,.33,.35);
	float arch = clamp((x-.016)/.073,0.,1.);
	float brow_y = 2.456+.010*sin(arch*2.9) - .007*stress*(1.-arch) + .010*alarm*(1.-arch);
	brow_y += .003*smile + .002*sign(p.x)*sin(t*1.6)*float(!still);
	float brow = face_band(p.y-brow_y,.0054-.003*arch+.001*stress,edge);
	brow *= smoothstep(.014,.025,x)*(1.-smoothstep(.073,.092,x));
	skin_col = mix(skin_col, min(complexion*.38,hair*.18+.012),brow*.86);
	// The two lids meet below the iris centre. Eyelid shadow remains on the sclera.
	float cycle = mod(t,3.1+seed*2.3);
	float blink = smoothstep(.0,.061,cycle)*(1.-smoothstep(.073,.18,cycle));
	blink = still ? 1.0 : max(blink,pain*.88);
	float dx = (x-.051)/.022;
	float arch_eye = sqrt(max(0.,1.-dx*dx));
	float low = 2.429-.0067*arch_eye;
	float top = 2.429 + (.0073-.0038*stress+.0032*alarm-.002*smile)*arch_eye;
	top = mix(top,low,blink);
	float visible_eye = smoothstep(low-edge,low+edge,p.y)*(1.-smoothstep(top-edge,top+edge,p.y))*(1.-blink);
	float line = face_band(p.y-top,.00155,edge)*(1.-smoothstep(.7,1.15,abs(dx)));
	skin_col *= 1.-.42*line;
	// Closed lips, corners lifting at rest and tightening under strain.
	float u = clamp(x/.042,0.,1.);
	float lip_y = 2.317 + .002*exp(-pow(abs(x-.012)*105.,2.0)) + (.003*smile-.001*stress)*u*u;
	float lip = face_band(p.y-lip_y,.010*(1.-u*u),edge)*(1.-smoothstep(.032,.045,x))*smoothstep(.108,.132,p.z);
	skin_col *= mix(vec3(1.),vec3(1.01,.61,.59),lip*.62);
	float seam = face_band(p.y-lip_y,.0015+.002*alarm,edge)*(1.-smoothstep(.028,.043,x))*smoothstep(.112,.137,p.z);
	skin_col *= 1.-seam*.65;
	pigment = mix(pigment,skin_col,skin_weight*detail);
	if (eyeball > .001 && socket < 1.24) {
		float beat = t*(.62+.19*seed);
		float gaze = mix(sin(floor(beat)*7.83+seed),sin((floor(beat)+1.)*7.83+seed),smoothstep(.94,1.,fract(beat)));
		vec2 iris_at = vec2(sign(p.x)*.0505 + gaze*.004, 2.430-.003*face_state.w);
		vec2 delta = p.xy-iris_at;
		float r = length(delta);
		vec3 eye = vec3(.34,.325,.30) * (.60+.27*arch_eye);
		vec3 iris = mix(vec3(.042,.095,.104),vec3(.123,.065,.031),seed);
		iris *= .76+.23*sin(atan(delta.y,delta.x)*23.);
		eye = mix(eye,vec3(.012,.017,.016),1.-smoothstep(.009-edge,.009+edge,r));
		eye = mix(eye,iris,1.-smoothstep(.0078-edge,.0078+edge,r));
		eye = mix(eye,vec3(.003),1.-smoothstep(.004-edge,.004+edge,r));
		eye += .60*(1.-smoothstep(.00055,.0018+edge,length(delta-vec2(.0028,.0033))));
		eye *= 1.-.44*line;
		vec3 lid = complexion*vec3(.72,.58,.54)*mix(vec3(1.),vec3(.74,.59,.53),smoothstep(.115,.53,complexion.r))*(1.-.62*line);
		pigment = mix(pigment,mix(lid,eye,visible_eye),eyeball);
		gloss_rough = mix(gloss_rough,mix(.64,.34,visible_eye),eyeball);
		shine = mix(shine,.16*visible_eye,eyeball);
	}
}
