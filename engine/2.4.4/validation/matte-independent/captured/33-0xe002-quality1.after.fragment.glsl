#version 100
precision mediump float;varying lowp vec4 Out_Color;
varying highp vec3 rrpD_Normal;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;
void main() {highp vec3 rrpD_N=rrpD_Normal;highp float rrpD_Scale=max(max(abs(rrpD_N.x),abs(rrpD_N.y)),abs(rrpD_N.z));if(rrpD_Scale>0.){rrpD_N/=rrpD_Scale;rrpD_N*=inversesqrt(dot(rrpD_N,rrpD_N));}highp vec3 rrpD_D=max(dot(DirLightDirection,rrpD_N),0.)*DirLightDiffuseColor;rrpD_D+=max(dot(DirLight2Direction,rrpD_N),0.)*DirLight2DiffuseColor;rrpD_D+=max(dot(DirLight3Direction,rrpD_N),0.)*DirLight3DiffuseColor;rrpD_D*=MaterialDiffuse.xyz;highp vec3 rrpD_RGB=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpD_D;rrpD_RGB=clamp(rrpD_RGB,0.,1.);lowp vec4 rrpD_Color=vec4(rrpD_RGB,Out_Color.a);lowp vec4 fcolor;fcolor=rrpD_Color;gl_FragColor = fcolor;}