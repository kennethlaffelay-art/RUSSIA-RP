#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform highp vec4 SunDirection;
uniform highp vec4 DiagnosticControl;
highp vec3 diagnosticUnit(highp vec3 v){highp float scale=max(max(abs(v.x),abs(v.y)),abs(v.z));v/=scale;highp float q=inversesqrt(dot(v,v));q*=1.5-.5*dot(v,v)*q*q;v*=q;return v;}
highp vec3 pack24(highp float v){highp vec3 outv=fract(v*vec3(1.,255.,65025.));outv-=outv.yzz*vec3(1./255.,1./255.,0.);return outv;}
void main(){highp vec3 r=diagnosticUnit(SkyRay);highp vec3 s=diagnosticUnit(SunDirection.xyz);highp float value=.5+128.*(dot(r,r)-1.);if(DiagnosticControl.x>.5)value=.5+128.*(dot(s,s)-1.);if(DiagnosticControl.x>1.5)value=.5+.499*dot(r,s);gl_FragColor=vec4(pack24(clamp(value,0.,.99999)),1.);}
