static const char* skyVertex=R"RRPD(#version 100
precision highp float;
attribute vec2 Position;
uniform highp mat4 RayMatrix;
varying highp vec3 SkyRay;
void main(){SkyRay=(RayMatrix*vec4(Position,1.,0.)).xyz;gl_Position=vec4(Position,0.,1.);}
)RRPD";
struct Variant{const char* name;const char* fragment;};static const Variant variants[]={
{"rsqrt",R"RRPD(#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform highp vec4 SunDirection;
uniform highp vec4 DiagnosticControl;
highp vec3 diagnosticUnit(highp vec3 v){highp float scale=max(max(abs(v.x),abs(v.y)),abs(v.z));v/=scale;v*=inversesqrt(dot(v,v));return v;}
highp vec3 pack24(highp float v){highp vec3 outv=fract(v*vec3(1.,255.,65025.));outv-=outv.yzz*vec3(1./255.,1./255.,0.);return outv;}
void main(){highp vec3 r=diagnosticUnit(SkyRay);highp vec3 s=diagnosticUnit(SunDirection.xyz);highp float value=.5+128.*(dot(r,r)-1.);if(DiagnosticControl.x>.5)value=.5+128.*(dot(s,s)-1.);if(DiagnosticControl.x>1.5)value=.5+.499*dot(r,s);gl_FragColor=vec4(pack24(clamp(value,0.,.99999)),1.);}
)RRPD"},
{"sqrt-division",R"RRPD(#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform highp vec4 SunDirection;
uniform highp vec4 DiagnosticControl;
highp vec3 diagnosticUnit(highp vec3 v){highp float scale=max(max(abs(v.x),abs(v.y)),abs(v.z));v/=scale;v/=sqrt(dot(v,v));return v;}
highp vec3 pack24(highp float v){highp vec3 outv=fract(v*vec3(1.,255.,65025.));outv-=outv.yzz*vec3(1./255.,1./255.,0.);return outv;}
void main(){highp vec3 r=diagnosticUnit(SkyRay);highp vec3 s=diagnosticUnit(SunDirection.xyz);highp float value=.5+128.*(dot(r,r)-1.);if(DiagnosticControl.x>.5)value=.5+128.*(dot(s,s)-1.);if(DiagnosticControl.x>1.5)value=.5+.499*dot(r,s);gl_FragColor=vec4(pack24(clamp(value,0.,.99999)),1.);}
)RRPD"},
{"newton-rsqrt",R"RRPD(#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform highp vec4 SunDirection;
uniform highp vec4 DiagnosticControl;
highp vec3 diagnosticUnit(highp vec3 v){highp float scale=max(max(abs(v.x),abs(v.y)),abs(v.z));v/=scale;highp float q=inversesqrt(dot(v,v));q*=1.5-.5*dot(v,v)*q*q;v*=q;return v;}
highp vec3 pack24(highp float v){highp vec3 outv=fract(v*vec3(1.,255.,65025.));outv-=outv.yzz*vec3(1./255.,1./255.,0.);return outv;}
void main(){highp vec3 r=diagnosticUnit(SkyRay);highp vec3 s=diagnosticUnit(SunDirection.xyz);highp float value=.5+128.*(dot(r,r)-1.);if(DiagnosticControl.x>.5)value=.5+128.*(dot(s,s)-1.);if(DiagnosticControl.x>1.5)value=.5+.499*dot(r,s);gl_FragColor=vec4(pack24(clamp(value,0.,.99999)),1.);}
)RRPD"},
};struct SunCase{const char* name;float sun[4];};static const SunCase cases[]={
{"enabled-day",{2.1153442562e-02f,9.6701455116e-01f,2.5384131074e-01f,9.9980002642e-01f}},
{"small-sun-axis",{2.1153443580e-12f,9.6701452401e-11f,2.5384132296e-11f,9.9980002642e-01f}},
{"large-sun-axis",{2.1153443200e+08f,9.6701450240e+09f,2.5384130560e+09f,9.9980002642e-01f}},
};
