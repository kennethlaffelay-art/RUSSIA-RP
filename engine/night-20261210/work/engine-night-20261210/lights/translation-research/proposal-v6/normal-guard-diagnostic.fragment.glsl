#version 100
#extension GL_OES_standard_derivatives : require
precision highp float;
varying highp vec4 rrpW_World;varying highp vec3 rrpR_World;
varying highp vec3 rrpW_Base;varying lowp vec4 Out_Color;
varying mediump vec2 Out_Tex0;uniform sampler2D Diffuse;
void main(){highp vec3 a=cross(dFdx(rrpW_World.xyz),dFdy(rrpW_World.xyz));
highp vec3 b=cross(dFdx(rrpR_World),dFdy(rrpR_World));
highp float an=max(max(abs(a.x),abs(a.y)),abs(a.z));
highp float bn=max(max(abs(b.x),abs(b.y)),abs(b.z));
gl_FragColor=vec4(an>1.e-20?1.:0.,bn>1.e-20?1.:0.,rrpW_World.w>1.e-12?1.:0.,texture2D(Diffuse,Out_Tex0).a*Out_Color.a);
if(dot(rrpW_Base,vec3(1.))< -1.e10)gl_FragColor=Out_Color;}
